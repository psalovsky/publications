"""Read-only Buffer discovery, restricted to the verified Vibe Science X account."""
import json
import os

from queue_x import BUFFER, request

HANDLE = "vibescience_"
SERVICE_ID = "2129650997819564032"


def query(key, graphql):
    result = request(BUFFER, key, {"query": graphql})
    if result.get("errors") or not result.get("data"):
        raise RuntimeError("Buffer GraphQL read failed; check API key and read permissions.")
    return result["data"]


def resolve_target(key, configured_id=None):
    if not key:
        raise RuntimeError("BUFFER_API_KEY secret is missing.")
    organizations = query(key, "query { account { organizations { id } } }")["account"]["organizations"]
    matches = {}
    for org in organizations:
        org_id = json.dumps(org["id"])
        graphql = "query { channels(input: { organizationId: " + org_id + " }) { id name service serviceId isDisconnected isLocked isQueuePaused } }"
        for channel in query(key, graphql)["channels"]:
            if (channel["service"] == "twitter"
                    and channel["name"].strip().lstrip("@").lower() == HANDLE
                    and str(channel["serviceId"]) == SERVICE_ID):
                matches[channel["id"]] = (channel, org["id"])
    if len(matches) != 1:
        raise RuntimeError("Expected exactly one connected @VibeScience_ channel with the verified X account ID.")
    channel, organization = next(iter(matches.values()))
    if configured_id and configured_id != channel["id"]:
        raise RuntimeError("Configured Buffer channel ID does not match @VibeScience_.")
    if channel["isDisconnected"] or channel["isLocked"] or channel["isQueuePaused"]:
        raise RuntimeError("The Vibe Science Buffer channel is disconnected, locked or paused.")
    return channel["id"], organization


def resolve_channel(key, configured_id=None):
    return resolve_target(key, configured_id)[0]


if __name__ == "__main__":
    resolve_channel(os.environ.get("BUFFER_API_KEY"), os.environ.get("BUFFER_X_CHANNEL_ID"))
    print("Verified: Buffer API reached; exact @VibeScience_ X account matched; channel is active and queue is not paused. No posts submitted.")
