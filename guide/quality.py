"""Conservative release gates, independent of provider eligibility and metadata.

Compare the *same* remaining dates, not yesterday's sport with today's sport.
A reference contains only timing, classification and source identifiers, not titles.
"""
from collections import defaultdict
from datetime import date, timedelta

from .config import DUBLIN
from .model import CATEGORIES, STATES, iso, utc
from .streaming import DISCOVERY_SOURCES

REFERENCE_HOURS = 36
LINEAR = {"TV", "Films", "News", "Soaps", "Radio"}


def fresh(row, now, *, private=False):
    if row.get("stale") or (not private and row.get("publicationEligible") is False):
        return False
    try:
        stamp = utc(row.get("verifiedAt") or row["retrievedAt"])
        hours = row.get("maxAgeHours", 36)
        return 0 <= (now - stamp).total_seconds() <= min(48, max(1, hours)) * 3600
    except (KeyError, TypeError, ValueError, OverflowError):
        return False


def current(row, now):
    today = now.astimezone(DUBLIN).date().isoformat()
    return row["date"] >= today or bool(row.get("end") and utc(row["end"]) > now)


def network(row):
    return (row.get("source") not in DISCOVERY_SOURCES | {"verified", None}
            and row.get("status") == "confirmed")


def remaining(row, now):
    # A broadcast without a known end is not assumed to be on air.
    return current(row, now) and (not row.get("start") or utc(row.get("end") or row["start"]) > now)


def reference(document, now):
    return {"version": 1, "at": iso(now), "distribution": document.get("distribution", "private"),
            "rows": [{k: row.get(k) for k in ("source", "category", "date", "start", "end", "channel")}
                     for row in document["listings"] if network(row) and fresh(row, now, private=document.get("distribution") == "private") and remaining(row, now)]}


def groups(rows, now):
    tomorrow = (now.astimezone(DUBLIN).date() + timedelta(days=1)).isoformat()
    result = defaultdict(list)
    for row in rows:
        if row["date"] <= tomorrow and remaining(row, now):
            result[(row["date"], row["category"])].append(row)
    return result


def assess(document, now, previous=None):
    rows = document["listings"]
    private = document.get("distribution") == "private"
    usable = [row for row in rows if network(row) and fresh(row, now, private=private) and remaining(row, now)]
    stale = sum(not fresh(row, now, private=private) for row in rows if remaining(row, now))
    errors, warnings, losses = [], [], []
    if not usable:
        errors.append("No fresh confirmed network-backed current or upcoming listings.")
    feeds = {s["id"]: s for s in document["sources"]}
    failed = {k for k, s in feeds.items() if s["status"] in {"failed", "partial"} and k not in DISCOVERY_SOURCES}
    if failed:
        warnings.append("One or more listing feeds failed or returned partial coverage.")
    if stale:
        warnings.append("Some current or upcoming listings have older verification.")
    ref_at = None
    if previous and previous.get("version") == 1 and previous.get("distribution") == document.get("distribution", "private"):
        age = (now - utc(previous["at"])).total_seconds() / 3600
        if 0 <= age <= REFERENCE_HOURS:
            ref_at = previous["at"]
            old = groups(previous["rows"], now)
            new = groups(usable, now)
            for (day, category), before in sorted(old.items()):
                if not document["range"][0] <= day <= document["range"][1]:
                    continue
                after = new[(day, category)]
                # At least four expected rows, at least 75% loss. A healthy empty
                # sport/streaming check is not a failure; require outage evidence.
                sources = {r["source"] for r in before}
                outage = any(feeds.get(s, {}).get("checks", {}).get(day) in {"failed", "partial"}
                             or feeds.get(s, {}).get("status") in {"failed", "unsupported"}
                             or s not in feeds for s in sources)
                linear_collapse = category in LINEAR and len(before) >= 4
                channels_before = {r["channel"] for r in before if r.get("channel")}
                channels_after = {r["channel"] for r in after if r.get("channel")}
                lost_channels = len(channels_before - channels_after)
                row_collapse = len(before) >= 4 and len(after) * 4 <= len(before)
                channel_collapse = len(channels_before) >= 3 and lost_channels * 3 >= 2 * len(channels_before)
                if (row_collapse or channel_collapse) and (outage or linear_collapse):
                    losses.append({"date": day, "category": category, "before": len(before), "after": len(after),
                                   "channelsBefore": len(channels_before), "channelsAfter": len(channels_after)})
            if losses:
                errors.append("Material loss of same-date near-term coverage versus the last accepted reference.")
        else:
            warnings.append("Previous comparison reference expired; coverage comparison unavailable.")
    if ref_at is None:
        warnings.append("No comparable recent accepted coverage reference.")
    return {"status": "rejected" if errors else "partial" if failed or stale else "accepted",
            "freshNetworkRows": len(usable), "staleRows": stale,
            "lastFreshVerification": max((r.get("verifiedAt") or r["retrievedAt"] for r in usable), default=None),
            "referenceAt": ref_at, "degradedGroups": losses, "errors": errors, "warnings": warnings}


def validate(document, now):
    if document.get("market") != "IE" or document.get("timezone") != "Europe/Dublin" or document.get("schemaVersion") != 1:
        raise ValueError("Unexpected schedule format")
    rows = document["listings"]
    if len({r["id"] for r in rows}) != len(rows):
        raise ValueError("Listing identifiers must be unique")
    if any(r["category"] not in CATEGORIES or r.get("status") not in STATES for r in rows):
        raise ValueError("Unexpected listing category or status")
    start, end = map(date.fromisoformat, document["range"])
    if start > end:
        raise ValueError("Invalid snapshot date range")
    for row in rows:
        day = date.fromisoformat(row["date"])
        if not start <= day <= end:
            raise ValueError("Listing outside snapshot date range")
        if row.get("start") and utc(row["start"]).astimezone(DUBLIN).date() != day:
            raise ValueError("Incorrect local listing date")
        if row.get("end") and (not row.get("start") or utc(row["end"]) <= utc(row["start"])):
            raise ValueError("Invalid broadcast duration")
    if document.get("quality", {}).get("status") == "rejected":
        raise ValueError("Refresh rejected; retain previous deployment")
    if utc(document["attemptedAt"]) > now + timedelta(minutes=5):
        raise ValueError("Snapshot timestamp is in the future")
    result = assess(document, now)
    if result["errors"]:
        raise ValueError(result["errors"][0])
    return result
