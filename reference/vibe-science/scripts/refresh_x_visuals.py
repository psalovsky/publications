"""Update the existing launch queue without duplicating posts.
Replacement of the two published posts is authorized by the owner after confirming deletion.
"""
import json
import os
from pathlib import Path
from datetime import datetime, timedelta, timezone
from buffer_channel import resolve_target
from buffer_daily import scheduled, next_slot, as_local
from queue_x import BUFFER, REPO, gh, request, existing_receipt

EDIT = """mutation Update($input: EditPostInput!) {
 editPost(input: $input) {
   ... on PostActionSuccess { post { id text dueAt assets { id mimeType } } }
   ... on MutationError { message }
 }
}"""
CREATE = """mutation Create($input: CreatePostInput!) {
 createPost(input: $input) {
   ... on PostActionSuccess { post { id text dueAt assets { id mimeType } } }
   ... on MutationError { message }
 }
}"""
IDS = ["6b16a0e18263a50bd96a41ca","6b16a1b5525e89171c6342d4","6b16a1b85720d5019c249f4a","6b16a1baa9bc98d39db6ecc0","6b16a1bcfbe82883f88438d1","6b16a1bf525e89171c63488b","6b16a1c15720d5019c24a6aa"]

def artwork(number):
    item = json.loads(Path("social/x-visual-assets.json").read_text())[str(number)]
    url = "https://raw.githubusercontent.com/" + REPO + "/" + os.environ["GITHUB_SHA"] + "/" + item["path"]
    # Confirm that the public artwork exists before attaching it.
    import urllib.request
    with urllib.request.urlopen(url, timeout=30) as resp:
        if resp.headers.get_content_type() != "image/jpeg" or resp.read(2) != b"\xff\xd8":
            raise RuntimeError("Artwork is not a valid JPEG.")
    return [{"image": {"url": url}}]

def mutate(key, field, gql, payload):
    res = request(BUFFER, key, {"query": gql, "variables": {"input": payload}})
    result = ((res.get("data") or {}).get(field) or {})
    post = result.get("post") or {}
    if res.get("errors") or not post.get("id") or len(post.get("assets") or []) != 1 or not (post["assets"][0].get("mimeType") or "").startswith("image/"):
        raise RuntimeError(field + " failed or image attachment not confirmed; reconcile before retry.")
    return post

def main():
    if os.environ.get("GITHUB_REPOSITORY") != REPO or os.environ.get("GITHUB_ACTOR") != "psalovsky":
        raise RuntimeError("Owner authorization required.")
    if os.environ.get("X_AUTOPUBLISH_ENABLED") != "true":
        raise RuntimeError("Autopublishing disabled.")
    key = os.environ.get("BUFFER_API_KEY")
    channel, org = resolve_target(key, os.environ.get("BUFFER_X_CHANNEL_ID"))
    curated = json.loads(Path("social/x-launch-posts.json").read_text())
    rows = scheduled(key, channel, org)
    for n, pid in enumerate(IDS, 2):
        found = [p for p in rows if p["id"] == pid and p["text"] == curated[str(n)] and p["channelId"] == channel]
        if len(found) != 1:
            raise RuntimeError(f"Issue #{n}: original scheduled post not found; no replacement created.")
    for n, pid in enumerate(IDS, 2):
        before = next(p for p in rows if p["id"] == pid)
        post = mutate(key, "editPost", EDIT, {"id": pid, "assets": artwork(n)})
        if post["id"] != pid or post["text"] != before["text"] or as_local(post["dueAt"]) != as_local(before["dueAt"]):
            raise RuntimeError(f"Issue #{n}: unexpected edit result.")
        print(f"Verified issue #{n}: original text and time preserved, image attached.")
    for n in (0, 1):
        ledger = n or 6
        marker = f"<!-- vibe-science-x:visual-replacement:v1:{n} -->"
        if existing_receipt(ledger, marker):
            print(f"Replacement #{n} already claimed; skip.")
            continue
        rows = scheduled(key, channel, org)
        post_text = curated["intro" if n == 0 else str(n)]
        if any(p["text"] == post_text for p in rows):
            raise RuntimeError("Matching replacement already queued; reconcile first.")
        media = artwork(n)
        due = (datetime.now(timezone.utc) + timedelta(minutes=15)).isoformat(timespec="seconds").replace("+00:00","Z") if n == 0 else next_slot(rows)
        receipt = gh(f"/issues/{ledger}/comments", {"body": marker + "\nOwner confirmed deletion of old X post. Visual replacement submission pending; reconcile before retry."})
        post = mutate(key, "createPost", CREATE, {"channelId": channel, "text": post_text, "schedulingType": "automatic", "mode": "customScheduled", "dueAt": due, "assets": media, "needsApproval": False, "tagIds": [], "aiAssisted": True})
        gh(f"/issues/comments/{receipt['id']}", {"body": marker + "\nVisual replacement queued in Buffer. Post ID: " + post["id"] + "; scheduled: " + str(post["dueAt"]) + ". Delivery not yet confirmed."}, method="PATCH")
        print(f"Replacement #{n}: image confirmed; scheduled {post['dueAt']}.")
if __name__ == "__main__":
    main()
