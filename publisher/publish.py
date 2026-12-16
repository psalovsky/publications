"""Publish approved articles: Vibe Science site first, then X, Instagram and LinkedIn via Buffer.

Pull model: this script runs inside psalovsky/vibe_science (daily or on a manual run),
with that repository's own BUFFER_API_KEY and GITHUB_TOKEN; publications holds no secrets.
Safe by default: nothing is sent unless the matching repository variable is "true" and
the run is not a dry run. Every step is recorded in the ledger (LEDGER_PATH, kept in
vibe_science); a "pending" record is never retried automatically.
"""
import json
import os
import subprocess
import sys
import tempfile
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import buffer  # noqa: E402
import vibe_site as site_render  # noqa: E402
from article import ARTICLES, NETWORKS, ROOT, Article, all_articles  # noqa: E402

RUNNER = "psalovsky/vibe_science"  # the only repository allowed to publish
OWNER = "psalovsky"
LEDGER = Path(os.environ.get("LEDGER_PATH") or ROOT / "published.json")
FLAGS = {"site": "SITE_PUBLISH_ENABLED", "x": "X_AUTOPUBLISH_ENABLED",
         "instagram": "INSTAGRAM_AUTOPUBLISH_ENABLED", "linkedin": "LINKEDIN_AUTOPUBLISH_ENABLED"}


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def load_ledger():
    return json.loads(LEDGER.read_text(encoding="utf-8")) if LEDGER.exists() else {}


def save_ledger(ledger, message):
    LEDGER.write_text(json.dumps(ledger, ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    if os.environ.get("GITHUB_ACTIONS") != "true":
        return
    repo = LEDGER.parent
    git(repo, "add", LEDGER.name)
    if subprocess.run(["git", "diff", "--cached", "--quiet"], cwd=repo).returncode:
        git(repo, "commit", "-m", message)
        push_main(repo)


def push_main(cwd, tries=4):
    """Push to main; if main moved (an article PR merged meanwhile), rebase and retry. Never force."""
    for attempt in range(tries):
        if subprocess.run(["git", "push", "origin", "HEAD:main"], cwd=cwd).returncode == 0:
            return
        if attempt == tries - 1:
            break
        time.sleep(3 * (attempt + 1))
        git(cwd, "pull", "--rebase", "origin", "main")
    raise RuntimeError("Could not push to main after retries.")


def git(cwd, *args):
    subprocess.run(["git", "-c", "user.name=github-actions[bot]",
                    "-c", "user.email=41898282+github-actions[bot]@users.noreply.github.com", *args],
                   cwd=cwd, check=True)


def enabled(channel):
    return os.environ.get(FLAGS[channel]) == "true"


def wait_live(urls, minutes=12):
    deadline = time.time() + minutes * 60
    pending = [u for u in urls if u]
    while pending and time.time() < deadline:
        for url in list(pending):
            try:
                with urllib.request.urlopen(urllib.request.Request(url, method="HEAD"), timeout=20) as r:
                    if r.status == 200:
                        pending.remove(url)
            except Exception:
                pass
        if pending:
            time.sleep(20)
    if pending:
        raise RuntimeError("The site did not serve these URLs in time: " + ", ".join(pending))


def is_live(url):
    try:
        with urllib.request.urlopen(urllib.request.Request(url, method="HEAD"), timeout=20) as r:
            return r.status == 200
    except Exception:
        return False


def select(event_name, slug):
    if slug:
        folder = ARTICLES / slug
        if not (folder / "article.md").is_file():
            raise SystemExit(f"No article {slug}")
        return [Article(folder)]
    if event_name == "pull_request":  # PR check: validate drafts too, nothing is sent
        return all_articles()
    return [a for a in all_articles() if a.status == "approved"]


def publish_site(article, entry, dry, site_dir, wanted):
    record = entry.get("site")
    if record and record.get("status") == "published":
        return record["url"], record.get("image")
    if not wanted:
        # Social-only run: never write the site; posts wait until the article is on it.
        with tempfile.TemporaryDirectory() as tmp:
            url, image = site_render.render_article(article, tmp)
        print(f"[site] skipped (not in channels); links would point to {url}")
        return url, image
    if dry or not enabled("site"):
        with tempfile.TemporaryDirectory() as tmp:
            url, image = site_render.render_article(article, tmp)
        print(f"[site] PREVIEW: would publish {url}")
        return url, image
    if not site_dir:
        raise RuntimeError("SITE_DIR (checkout of psalovsky/vibe_science) is not set.")
    docs = Path(site_dir) / "docs"
    url, image = site_render.render_article(article, docs)
    git(site_dir, "add", "docs")
    if subprocess.run(["git", "diff", "--cached", "--quiet"], cwd=site_dir).returncode:
        git(site_dir, "commit", "-m", f"Publish article: {article.meta['title']}")
        push_main(site_dir)
    wait_live([url, image])
    entry["site"] = {"status": "published", "url": url, "image": image, "at": now()}
    print(f"[site] published {url}")
    return url, image


def publish_social(article, network, entry, ledger, url, image, dry):
    record = entry.get(network)
    if record:
        print(f"[{network}] already {record['status']}; skipping. Reconcile in Buffer before editing the ledger.")
        return
    text = article.post_text(network, url)
    use_image = image if network == "instagram" or article.meta.get("attach_image", "true") != "false" else None
    key = os.environ.get("BUFFER_API_KEY")
    if dry or not enabled(network):
        reason = "dry run" if dry else f"{FLAGS[network]} is not true"
        due = "next free 10:00 Europe/Stockholm"
        if key:
            channel, org = buffer.resolve(key, network)
            due = buffer.next_slot(buffer.scheduled(key, channel, org))
        print(f"[{network}] PREVIEW ({reason}), due {due}, image {use_image}:\n{text}\n")
        return
    if not key:
        raise RuntimeError("BUFFER_API_KEY secret is missing.")
    channel, org = buffer.resolve(key, network)
    rows = buffer.scheduled(key, channel, org)
    if any(r.get("text") == text for r in rows):
        entry[network] = {"status": "queued", "note": "identical text already in Buffer", "at": now()}
        save_ledger(ledger, f"Record {network} queue for {article.slug}")
        return
    if len(rows) >= buffer.FREE_QUEUE_LIMIT:
        raise RuntimeError(f"The {network} Buffer queue is full ({len(rows)} posts).")
    due = buffer.next_slot(rows)
    entry[network] = {"status": "pending", "due": due, "at": now()}
    save_ledger(ledger, f"Claim {network} post for {article.slug}")
    post = buffer.create_post(key, network, channel, text, due, use_image)
    entry[network] = {"status": "queued", "buffer_id": post["id"], "due": post.get("dueAt") or due, "at": now()}
    save_ledger(ledger, f"Queue {network} post for {article.slug}")
    print(f"[{network}] queued in Buffer: {post['id']} due {entry[network]['due']}")


def main():
    event_name = os.environ.get("GITHUB_EVENT_NAME", "local")
    slug = os.environ.get("SLUG", "").strip()
    dry = os.environ.get("DRY_RUN", "true").lower() != "false"
    if event_name == "pull_request":
        dry = True  # read-only validation is open to any contributor
    elif os.environ.get("GITHUB_ACTIONS") == "true":
        manual_ok = event_name != "workflow_dispatch" or os.environ.get("GITHUB_ACTOR") == OWNER
        if os.environ.get("GITHUB_REPOSITORY") != RUNNER or not manual_ok:
            print("Not an authorized publication run.")
            return
    only = [c.strip() for c in os.environ.get("ONLY_CHANNELS", "").split(",") if c.strip()]
    articles = select(event_name, slug)
    failed = False
    for article in articles:
        errors = article.validate()
        if errors:
            print(f"{article.slug}: NOT VALID\n  - " + "\n  - ".join(errors))
            failed = True
    if failed:
        raise SystemExit(1)
    ledger = load_ledger()
    for article in articles:
        if article.status != "approved" and not dry:
            raise SystemExit(f"{article.slug} is not approved (status: {article.status}).")
        channels = [c for c in article.channels if not only or c in only]
        print(f"== {article.slug} ({article.status}) → {', '.join(channels)}")
        entry = ledger.setdefault(article.slug, {})
        url, image = publish_site(article, entry, dry, os.environ.get("SITE_DIR"), "site" in channels)
        if "site" in entry:
            save_ledger(ledger, f"Record site publication of {article.slug}")
        if article.home == "findaivalue":
            # FindAIValue pulls the article itself; posts wait until that page answers.
            url = article.public_url()
            if "site" not in channels or not image:
                name = article.meta.get("image")
                image = f"{site_render.FAV}{article.slug}/{site_render.quote(name)}" if name else None
            live = dry or is_live(url)
        else:
            live = entry.get("site", {}).get("status") == "published"
        for network in NETWORKS:
            if network not in channels:
                continue
            if not live and not dry and enabled(network):
                print(f"[{network}] waiting: {url} is not live yet.")
                continue
            publish_social(article, network, entry, ledger, url, image, dry)
        if not entry:
            ledger.pop(article.slug)


if __name__ == "__main__":
    main()
