"""Schedule one Vibe Science announcement per day at 10:00 Stockholm time."""
import json
from datetime import datetime, timedelta, time, timezone
from zoneinfo import ZoneInfo
from buffer_channel import query

TZ = ZoneInfo("Europe/Stockholm")

def scheduled(key, channel, org):
    rows, cursor = [], None
    while True:
        after = ", after: " + json.dumps(cursor) if cursor else ""
        q = ("query { posts(first: 50" + after + ", input: {organizationId: " + json.dumps(org)
             + ", filter: {status: [scheduled], channelIds: [" + json.dumps(channel)
             + "]}}) { edges { node { id text dueAt status channelId } } pageInfo { hasNextPage endCursor } } }")
        data = query(key, q)["posts"]
        rows.extend(e["node"] for e in data["edges"])
        if not data["pageInfo"]["hasNextPage"]:
            return rows
        cursor = data["pageInfo"]["endCursor"]

def as_local(value):
    return datetime.fromisoformat(value.replace("Z", "+00:00")).astimezone(TZ)

def next_slot(rows, ignore_id=None):
    tomorrow = datetime.now(TZ).date() + timedelta(days=1)
    occupied = {as_local(p["dueAt"]).date() for p in rows if p["id"] != ignore_id and p.get("dueAt")}
    day = tomorrow
    while day in occupied:
        day += timedelta(days=1)
    return datetime.combine(day, time(10), TZ).astimezone(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")
