"""Owner-approved one-time launch queue. Re-running cannot create duplicate posts."""
import json
import os
from pathlib import Path
from queue_x import BUFFER, REPO, request, gh, queue_issue
from buffer_channel import resolve_target
from buffer_daily import scheduled, next_slot, as_local

POST_ID = "6b16a0e18263a50bd96a41ca"
EDIT = """mutation Reschedule($input: EditPostInput!) {
  editPost(input: $input) {
    ... on PostActionSuccess { post { id dueAt } }
    ... on MutationError { message }
  }
}"""

def main():
    if os.environ.get("GITHUB_REPOSITORY") != REPO or os.environ.get("GITHUB_ACTOR") != "psalovsky":
        raise RuntimeError("Owner authorization required.")
    if os.environ.get("X_AUTOPUBLISH_ENABLED") != "true":
        raise RuntimeError("Autopublishing is disabled.")
    key = os.environ.get("BUFFER_API_KEY")
    channel, org = resolve_target(key, os.environ.get("BUFFER_X_CHANNEL_ID"))
    curated = json.loads(Path("social/x-launch-posts.json").read_text())
    rows = scheduled(key, channel, org)
    current = [p for p in rows if p["id"] == POST_ID and p["channelId"] == channel and p["text"] == curated["2"]]
    if len(current) != 1:
        raise RuntimeError("Expected queued Vortex Plasma post not found; reconcile before rescheduling.")
    post = current[0]
    # Only move the original post to an earlier available 10:00 slot.
    due = next_slot(rows, ignore_id=POST_ID)
    if as_local(due) < as_local(post["dueAt"]) or (as_local(due).date() == as_local(post["dueAt"]).date() and as_local(post["dueAt"]).hour != 10):
        result = request(BUFFER, key, {"query": EDIT, "variables": {"input": {
            "id": POST_ID, "mode": "customScheduled", "dueAt": due
        }}})
        record = ((result.get("data") or {}).get("editPost") or {}).get("post") or {}
        if result.get("errors") or record.get("id") != POST_ID or not record.get("dueAt") or as_local(record["dueAt"]) != as_local(due):
            raise RuntimeError("Buffer did not confirm the requested schedule; reconcile before retrying.")
        comments = gh("/issues/2/comments?per_page=100")
        receipt = [c for c in comments if c.get("user", {}).get("login") == "github-actions[bot]" and "<!-- vibe-science-x:v1:2 -->" in c.get("body", "")]
        if len(receipt) == 1:
            gh("/issues/comments/" + str(receipt[0]["id"]), {"body": "<!-- vibe-science-x:v1:2 -->\nQueued in Buffer for X. Buffer post ID: " + POST_ID + "; scheduled: " + record["dueAt"] + ". Queue acceptance is not confirmation of publication."}, method="PATCH")
        print("Issue #2 rescheduled: " + record["dueAt"])
    for number in range(3, 9):
        queue_issue(number)
    rows = scheduled(key, channel, org)
    for number in range(2, 9):
        found = [p for p in rows if p.get("text") == curated[str(number)]]
        if len(found) != 1:
            raise RuntimeError(f"Issue #{number} not uniquely verified in queue.")
        print(f"Verified issue #{number}: {found[0]['dueAt']}")

if __name__ == "__main__":
    main()
