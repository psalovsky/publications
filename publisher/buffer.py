"""Buffer API access for the Vibe Science channels. Standard library only.

Channel identities are copied from psalovsky/vibe_science (scripts/*.py, commit aabbaaf).
Every write is preceded by a read that verifies the exact channel.
"""
import json
import urllib.request
from datetime import datetime, time, timedelta, timezone
from urllib.error import HTTPError, URLError
from zoneinfo import ZoneInfo

API = "https://api.buffer.com"
TZ = ZoneInfo("Europe/Stockholm")
FREE_QUEUE_LIMIT = 10

CHANNELS = {
    "x": {"service": "twitter", "name": "vibescience_", "service_ids": {"2129650997819564032"}, "id": None},
    "instagram": {"service": "instagram", "name": "vibe_science_", "service_ids": None,
                  "id": "6b16e2355ead0a865d4779ab"},
    "linkedin": {"service": "linkedin", "name": "vibe-science-research",
                 "service_ids": {"145558663", "urn:li:organization:145558663"},
                 "id": "6b16cc8b5ead0a865d462ace"},
}

MUTATION = """mutation Queue($input: CreatePostInput!) {
  createPost(input: $input) {
    ... on PostActionSuccess { post { id dueAt status } }
    ... on MutationError { message }
  }
}"""


def request(token, payload):
    req = urllib.request.Request(API, data=json.dumps(payload).encode(), headers={
        "Authorization": "Bearer " + token, "Content-Type": "application/json",
        "User-Agent": "VibeSciencePublications"})
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return json.load(resp)
    except HTTPError as exc:
        # Never log credentials, headers or remote bodies.
        raise RuntimeError(f"Buffer request failed: HTTP {exc.code}") from None
    except (URLError, TimeoutError):
        raise RuntimeError("Buffer request failed or timed out; reconcile before retrying.") from None


def query(token, graphql):
    result = request(token, {"query": graphql})
    if result.get("errors") or not result.get("data"):
        raise RuntimeError("Buffer GraphQL read failed; check the API key.")
    return result["data"]


def _normalized(name):
    return name.strip().lstrip("@").lower()


def resolve(token, network):
    """Return (channel_id, organization_id) for the verified channel of a network."""
    spec = CHANNELS[network]
    matches = []
    for org in query(token, "query { account { organizations { id } } }")["account"]["organizations"]:
        graphql = ("query { channels(input: { organizationId: " + json.dumps(org["id"]) +
                   " }) { id name service serviceId isDisconnected isLocked isQueuePaused } }")
        for ch in query(token, graphql)["channels"]:
            if spec["id"] and ch["id"] != spec["id"]:
                continue
            if ch["service"] != spec["service"] or _normalized(ch["name"]) != spec["name"]:
                continue
            if spec["service_ids"] and str(ch["serviceId"]) not in spec["service_ids"]:
                continue
            if not ch["serviceId"]:
                continue
            matches.append((ch, org["id"]))
    if len(matches) != 1:
        raise RuntimeError(f"Expected exactly one verified Vibe Science {network} channel, found {len(matches)}.")
    ch, org = matches[0]
    if ch["isDisconnected"] or ch["isLocked"] or ch["isQueuePaused"]:
        raise RuntimeError(f"The Vibe Science {network} channel is disconnected, locked or paused.")
    return ch["id"], org


def scheduled(token, channel, org):
    rows, cursor = [], None
    while True:
        after = ", after: " + json.dumps(cursor) if cursor else ""
        q = ("query { posts(first: 50" + after + ", input: {organizationId: " + json.dumps(org) +
             ", filter: {status: [scheduled], channelIds: [" + json.dumps(channel) +
             "]}}) { edges { node { id text dueAt status channelId } } pageInfo { hasNextPage endCursor } } }")
        data = query(token, q)["posts"]
        rows.extend(e["node"] for e in data["edges"])
        if not data["pageInfo"]["hasNextPage"]:
            return rows
        cursor = data["pageInfo"]["endCursor"]


def next_slot(rows, now=None):
    """Next day without a scheduled post, at 10:00 Europe/Stockholm, as UTC ISO."""
    today = (now or datetime.now(TZ)).astimezone(TZ).date()
    occupied = {datetime.fromisoformat(r["dueAt"].replace("Z", "+00:00")).astimezone(TZ).date()
                for r in rows if r.get("dueAt")}
    day = today + timedelta(days=1)
    while day in occupied:
        day += timedelta(days=1)
    return (datetime.combine(day, time(10), TZ).astimezone(timezone.utc)
            .isoformat(timespec="seconds").replace("+00:00", "Z"))


def create_post(token, network, channel, text, due, image_url=None):
    assets = [{"image": {"url": image_url}}] if image_url else []
    payload = {
        "text": text, "channelId": channel, "schedulingType": "automatic",
        "mode": "customScheduled", "dueAt": due, "assets": assets, "tagIds": [],
        "needsApproval": False, "aiAssisted": True,
    }
    if network == "instagram":
        payload["metadata"] = {"instagram": {"type": "post", "shouldShareToFeed": True, "isAiGenerated": True}}
    result = request(token, {"query": MUTATION, "variables": {"input": payload}})
    created = (result.get("data") or {}).get("createPost") or {}
    post = created.get("post") or {}
    if result.get("errors") or not post.get("id"):
        detail = created.get("message") or "no post ID returned"
        raise RuntimeError(f"Buffer did not confirm the {network} post: {detail}. Reconcile before retrying.")
    return post
