"""Queue authorized Vibe Science research announcements on Instagram."""
import json
import os
from pathlib import Path

from buffer_channel import query
from buffer_daily import next_slot, scheduled
from queue_x import BUFFER, MUTATION, REPO, WEB, existing_receipt, gh, make_post, request

CHANNEL_ID = "6b16e2355ead0a865d4779ab"
HANDLE = "vibe_science_"


def resolve_target(key):
    for org in query(key, "query { account { organizations { id } } }")["account"]["organizations"]:
        org_id = json.dumps(org["id"])
        graphql = "query { channels(input: { organizationId: " + org_id + " }) { id name service serviceId isDisconnected isLocked isQueuePaused } }"
        for channel in query(key, graphql)["channels"]:
            if channel["id"] != CHANNEL_ID:
                continue
            if (channel["service"] != "instagram" or channel["name"].strip().lstrip("@").lower() != HANDLE
                    or not channel["serviceId"]
                    or any(channel[field] for field in ("isDisconnected", "isLocked", "isQueuePaused"))):
                raise RuntimeError(
                    "Vibe Science channel verification failed: "
                    f"service={channel['service']!r}, name={channel['name']!r}, "
                    f"serviceId={channel['serviceId']!r}, disconnected={channel['isDisconnected']}, "
                    f"locked={channel['isLocked']}, paused={channel['isQueuePaused']}."
                )
            return org["id"]
    raise RuntimeError("Vibe Science Instagram channel is unavailable to this Buffer API key.")


def main():
    event = json.loads(Path(os.environ["GITHUB_EVENT_PATH"]).read_text())
    if os.environ.get("GITHUB_REPOSITORY") != REPO or os.environ.get("GITHUB_ACTOR") != "psalovsky":
        return
    manual = os.environ["GITHUB_EVENT_NAME"] == "workflow_dispatch"
    if not manual and (event.get("action") != "labeled"
                       or event.get("label", {}).get("name") != "share-on-instagram"):
        return
    inputs = event.get("inputs") or {}
    number = int(inputs["issue_number"] if manual else event["issue"]["number"])
    dry = (str(inputs.get("dry_run", "true")).lower() != "false" if manual
           else os.environ.get("INSTAGRAM_AUTOPUBLISH_ENABLED") != "true")
    if manual and number == -1:
        for launch_number in (0, 2, 3, 4, 5, 6, 7, 8, 1):
            queue_issue(launch_number, dry, immediate=launch_number == 0)
        return
    queue_issue(number, dry)


def queue_issue(number, dry, immediate=False):
    if number < 0:
        raise ValueError("Invalid issue number")
    issue = gh(f"/issues/{number}") if number else {}
    if "pull_request" in issue or (number and issue["user"]["login"] != "psalovsky"):
        raise ValueError("Only issues authored by psalovsky may be published.")

    curated = json.loads(Path("social/x-launch-posts.json").read_text())
    if number == 0:
        post = (
            "What if scientific exploration became as accessible as vibe coding?\n\n"
            "Vibe Science is an open research community for people who want to turn curiosity "
            "into testable hypotheses, reproducible experiments and open discussion. We share "
            "our methods and results, including findings that challenge our starting assumptions.\n\n"
            "What would you test next? Explore the project via the link in bio."
        )
    else:
        source = WEB + f"/issues/{number}"
        post = make_post(number, issue, curated).removesuffix(source).strip()
        post += "\n\nWhat would you test next? Explore the research via the link in bio."
    visual = json.loads(Path("social/x-visual-assets.json").read_text()).get(str(number))
    assets = []
    if visual:
        path = visual["path"].removeprefix("docs/")
        url = "https://psalovsky.github.io/vibe_science/" + path
        assets = [{"image": {"url": url}}]

    post += "\n\n#VibeScience #OpenScience #Research"
    if not assets:
        raise ValueError("Instagram requires an image; add this issue to the visual catalog.")

    key = os.environ.get("BUFFER_API_KEY")
    if not key:
        raise RuntimeError("BUFFER_API_KEY secret is missing.")
    org = resolve_target(key)
    rows = scheduled(key, CHANNEL_ID, org)
    due = None if immediate else next_slot(rows)
    if dry:
        print(f"PREVIEW ONLY ({due or 'immediate'})\n{post}\nAssets: {assets}")
        return
    if not immediate and len(rows) >= 10:
        raise RuntimeError("The Instagram queue has reached its free-plan capacity.")
    ledger = number or 6
    marker = f"<!-- vibe-science-instagram:v{2 if number == 0 else 1}:{number} -->"
    if existing_receipt(ledger, marker) or any(row.get("text") == post for row in rows):
        print("Already queued or claimed. Check Buffer before clearing any receipt.")
        return
    receipt = gh(f"/issues/{ledger}/comments", {
        "body": marker + "\nInstagram submission pending. Reconcile in Buffer before clearing this receipt."
    })
    result = request(BUFFER, key, {"query": MUTATION.replace("id dueAt", "id dueAt status assets { source }"), "variables": {"input": {
        "text": post, "channelId": CHANNEL_ID, "schedulingType": "automatic",
        "mode": "shareNow" if immediate else "customScheduled",
        **({"dueAt": due} if due else {}), "assets": assets, "tagIds": [],
        "needsApproval": False, "aiAssisted": True,
        "metadata": {"instagram": {"type": "post", "shouldShareToFeed": True, "isAiGenerated": True}},
    }}})
    created = (result.get("data") or {}).get("createPost") or {}
    record = created.get("post") or {}
    if result.get("errors") or not record.get("id"):
        details = result.get("errors") or created.get("message") or "No post ID returned"
        raise RuntimeError(f"Buffer did not confirm submission: {details}. Reconcile before retrying.")
    summary = (f"Issue #{number}: Buffer accepted post {record['id']} "
               f"(status={record.get('status')}, due={record.get('dueAt')}, "
               f"attachments={len(record.get('assets') or [])}).")
    gh(f"/issues/comments/{receipt['id']}", {"body": marker + "\n" + summary}, method="PATCH")
    print(summary)


if __name__ == "__main__":
    main()
