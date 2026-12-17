"""Queue authorized Vibe Science announcements in Buffer. No third-party dependencies."""
import json
import os
import re
import sys
import urllib.request
from urllib.error import HTTPError, URLError
from pathlib import Path

REPO = "psalovsky/vibe_science"
GH = "https://api.github.com/repos/" + REPO
WEB = "https://github.com/" + REPO
BUFFER = "https://api.buffer.com"
MUTATION = """mutation Queue($input: CreatePostInput!) {
  createPost(input: $input) {
    ... on PostActionSuccess { post { id dueAt } }
    ... on MutationError { message }
  }
}"""


def request(url, token, payload=None, method=None, github=False):
    headers = {"Authorization": "Bearer " + token, "Content-Type": "application/json",
               "User-Agent": "VibeSciencePublisher"}
    if github:
        headers.update({"Accept": "application/vnd.github+json",
                        "X-GitHub-Api-Version": "2022-11-28"})
    req = urllib.request.Request(url, data=None if payload is None else json.dumps(payload).encode(),
                                 headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return json.load(resp)
    except HTTPError as exc:
        # Never log credentials, request headers, or remote response bodies.
        raise RuntimeError(f"API request failed: HTTP {exc.code}") from None
    except (URLError, TimeoutError):
        raise RuntimeError("API request failed or timed out; reconcile before retrying.") from None


def gh(path, payload=None, method=None):
    return request(GH + path, os.environ["GH_TOKEN"], payload, method, github=True)


def weighted(text):
    # Conservative weight: all non-ASCII characters count double; canonical URL counts 23.
    words = re.sub(r"https://github\.com/psalovsky/vibe_science(?:/issues/\d+)?", "x" * 23, text)
    return sum(1 if ord(c) < 128 else 2 for c in words)


def make_post(number, issue, curated):
    if str(number) in curated:
        return curated[str(number)]
    if number == 0:
        return curated["intro"]
    # Announce the title as a question/discussion, never infer scientific results from an issue body.
    title = re.sub(r"https?://\S+", "", issue["title"])
    title = " ".join(title.replace("@", "").split())
    prefix = "Open research discussion: "
    suffix = " " + WEB + "/issues/" + str(number)
    while title and weighted(prefix + title + suffix) > 280:
        title = title[:-1]
    return prefix + (title.strip() or "New Vibe Science issue") + suffix


def authorized(event, event_name, actor):
    if event_name == "workflow_dispatch":
        return actor == "psalovsky"
    if event_name != "issues":
        return False
    if event.get("action") == "opened":
        return event.get("issue", {}).get("user", {}).get("login") == "psalovsky"
    return (event.get("action") == "labeled" and actor == "psalovsky"
            and event.get("label", {}).get("name") == "share-on-x")


def existing_receipt(issue_number, marker):
    page = 1
    while True:
        comments = gh(f"/issues/{issue_number}/comments?per_page=100&page={page}")
        for comment in comments:
            if comment.get("user", {}).get("login") == "github-actions[bot]" and marker in comment.get("body", ""):
                return True
        if len(comments) < 100:
            return False
        page += 1


def main():
    event = json.loads(Path(os.environ["GITHUB_EVENT_PATH"]).read_text())
    name = os.environ["GITHUB_EVENT_NAME"]
    actor = os.environ["GITHUB_ACTOR"]
    if os.environ.get("GITHUB_REPOSITORY") != REPO or not authorized(event, name, actor):
        print("Not an authorized publication event.")
        return
    manual = name == "workflow_dispatch"
    number = int(event["inputs"]["issue_number"]) if manual else int(event["issue"]["number"])
    dry = manual and str(event["inputs"].get("dry_run", "true")).lower() != "false"
    queue_issue(number, dry)


def queue_issue(number, dry=False):
    if number < 0:
        raise ValueError("Invalid issue number")
    issue = gh(f"/issues/{number}") if number else {}
    if "pull_request" in issue:
        raise ValueError("Pull requests are not research issues")
    curated = json.loads(Path("social/x-launch-posts.json").read_text())
    post = make_post(number, issue, curated)
    if weighted(post) > 280:
        raise ValueError("Post exceeds X length limit")
    if dry or os.environ.get("X_AUTOPUBLISH_ENABLED") != "true":
        print("PREVIEW ONLY: " + post)
        return
    # Explicit migration holds: do not duplicate posts already published or scheduled elsewhere.
    external = json.loads(Path("social/x-external-publications.json").read_text())
    if str(number) in external:
        print("Publication held: already published or scheduled via another provider. Reconcile the external record before removing this hold.")
        return
    from buffer_channel import resolve_target
    from buffer_daily import scheduled, next_slot
    key = os.environ.get("BUFFER_API_KEY")
    channel, org = resolve_target(key, os.environ.get("BUFFER_X_CHANNEL_ID"))
    # Use issue #6 (the community project) as the receipt ledger for the one-time intro.
    ledger = number or 6
    marker = f"<!-- vibe-science-x:v1:{number} -->"
    if existing_receipt(ledger, marker):
        print("Publication already claimed; check receipt/Buffer queue. No duplicate submission.")
        return
    rows = scheduled(key, channel, org)
    if any(p.get("text") == post for p in rows):
        raise RuntimeError("Matching post already exists in Buffer; reconcile before submitting.")
    due_at = next_slot(rows)
    # Reserve BEFORE the external mutation. An ambiguous timeout never causes an automatic retry.
    receipt = gh(f"/issues/{ledger}/comments", {"body": marker + "\nX queue submission pending. If interrupted, reconcile in Buffer before clearing this receipt."})
    result = request(BUFFER, key, {"query": MUTATION, "variables": {"input": {
        "text": post, "channelId": channel, "schedulingType": "automatic",
        "mode": "customScheduled", "dueAt": due_at, "assets": [], "tagIds": [], "needsApproval": False,
        "aiAssisted": True
    }}})
    created = (result.get("data") or {}).get("createPost") or {}
    record = created.get("post") or {}
    if result.get("errors") or not record.get("id"):
        raise RuntimeError("Buffer did not confirm queue submission; inspect Buffer and reconcile the pending receipt before retrying.")
    gh(f"/issues/comments/{receipt['id']}", {"body": marker + "\nQueued in Buffer for X. Buffer post ID: " + str(record["id"]) + "; scheduled: " + str(record.get("dueAt")) + ". Queue acceptance is not confirmation of publication."}, method="PATCH")
    print(f"Issue #{number}: Buffer confirmed queue submission; scheduled {record.get('dueAt')}.")


if __name__ == "__main__":
    main()
