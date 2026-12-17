"""Mirror approved articles with the 'findaivalue' channel into a WorkLeverage checkout.

Run from the WorkLeverage repository (FindAIValue site):
    python3 <publications>/publisher/findaivalue.py <workleverage-checkout>

Writes apps/web/content/insights/<slug>/index.md and copies images to
apps/web/public/insights/<slug>/. Folders created here carry a marker file; a marked
folder whose article is no longer approved (or no longer lists the channel) is removed.
Nothing outside those two folders is touched. Prints the changed slugs.
"""
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from article import all_articles  # noqa: E402

MARK = ".from-publications"
IMAGES = (".png", ".jpg", ".jpeg", ".svg", ".gif", ".webp")


def render(article):
    meta = article.meta
    keys = ["title", "date", "summary", "topic", "evidence", "image", "image_alt"]
    lines = ["---"] + [f"{k}: {meta[k]}" for k in keys if meta.get(k)]
    if article.home != "findaivalue":
        lines.append(f"canonical: {article.public_url()}")
    return "\n".join(lines) + "\n---\n\n" + article.body.strip() + "\n"


def sync(repo):
    web = Path(repo) / "apps" / "web"
    content, public = web / "content" / "insights", web / "public" / "insights"
    if not web.is_dir():
        raise SystemExit(f"{repo} is not a WorkLeverage checkout")
    wanted = {a.slug: a for a in all_articles()
              if a.status == "approved" and "findaivalue" in a.channels and not a.validate()}
    changed = []
    for slug, article in wanted.items():
        out, img = content / slug, public / slug
        if out.exists() and not (out / MARK).exists():
            print(f"skip {slug}: folder exists and was not created by publications", file=sys.stderr)
            continue
        out.mkdir(parents=True, exist_ok=True)
        (out / MARK).write_text("Managed by psalovsky/publications; edit the article there.\n")
        text = render(article)
        if not (out / "index.md").exists() or (out / "index.md").read_text(encoding="utf-8") != text:
            (out / "index.md").write_text(text, encoding="utf-8")
            changed.append(slug)
        files = [f for f in article.folder.iterdir() if f.suffix.lower() in IMAGES]
        if files:
            img.mkdir(parents=True, exist_ok=True)
            for f in files:
                if not (img / f.name).exists() or (img / f.name).read_bytes() != f.read_bytes():
                    shutil.copy2(f, img / f.name)
                    changed.append(slug)
    for marker in content.glob(f"*/{MARK}") if content.exists() else []:
        slug = marker.parent.name
        if slug not in wanted:
            shutil.rmtree(marker.parent)
            shutil.rmtree(public / slug, ignore_errors=True)
            changed.append(slug)
    for slug in sorted(set(changed)):
        print(slug)


if __name__ == "__main__":
    sync(sys.argv[1] if len(sys.argv) > 1 else ".")
