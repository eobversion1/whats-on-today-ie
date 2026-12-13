"""Conservative release gates, independent of provider eligibility and metadata.

Compare the *same* remaining dates, not yesterday's sport with today's sport.
A reference contains only timing, classification and source identifiers, not titles.
"""
from collections import defaultdict
from datetime import date, timedelta

from .config import CHANNELS, DUBLIN
from .model import CATEGORIES, STATES, iso, source_url, utc
from .streaming import DISCOVERY_SOURCES, confirmed_release

REFERENCE_HOURS = 36
LINEAR = {"TV", "Films", "News", "Soaps", "Radio"}


def occasion(day):
    if day.strftime("%m-%d") in {"12-24", "12-25", "12-26", "12-31", "01-01", "03-17"}:
        return True
    if day.month == 2 and day.year >= 2023:
        first = day.replace(day=1)
        return day.day == 1 if first.weekday() == 4 else day.weekday() == 0 and day.day <= 7
    if day.month in (5, 6, 8, 10):
        return day.weekday() == 0 and (day.day >= 25 if day.month == 10 else day.day <= 7)
    if day.month not in (3, 4):
        return False
    # Gregorian Easter (Meeus/Jones/Butcher). Keep in sync with festiveDate.
    a = day.year % 19
    b, c = divmod(day.year, 100)
    g = (b - (b + 8) // 25 + 1) // 3
    h = (19 * a + b - b // 4 - g + 15) % 30
    offset = (32 + 2 * (b % 4) + 2 * (c // 4) - h - c % 4) % 7
    month, index = divmod(h + offset - 7 * ((a + 11 * h + 22 * offset) // 451) + 114, 31)
    return (day - date(day.year, month, index + 1)).days in (0, 1)


def advance_announcement(row, now):
    """Only vetted, still-current festive dates can sit outside the EPG window."""
    day = date.fromisoformat(row["date"])
    return (row.get("source") == "verified" and row.get("status") == "announced"
            and not row.get("start") and not row.get("end") and row.get("verifiedAt")
            and row.get("category") in {"TV", "Films", "Radio"} and row.get("channel") in CHANNELS
            and source_url(row.get("url")) and row.get("significance") in (4, 5)
            and occasion(day)
            and 0 < (day - now.astimezone(DUBLIN).date()).days <= 28 and fresh(row, now))


def fresh(row, now):
    if row.get("stale") or row.get("publicationEligible") is False:
        return False
    try:
        stamp = utc(row.get("verifiedAt") or row["retrievedAt"])
        hours = row.get("maxAgeHours", 36)
        ceiling = 336 if row.get("source") == "verified" and row.get("status") == "announced" and not row.get("start") else 48
        return 0 <= (now - stamp).total_seconds() <= min(ceiling, max(1, hours)) * 3600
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
                     for row in document["listings"] if network(row) and fresh(row, now) and remaining(row, now)]}


def groups(rows, now):
    tomorrow = (now.astimezone(DUBLIN).date() + timedelta(days=1)).isoformat()
    result = defaultdict(list)
    for row in rows:
        if row["date"] <= tomorrow and remaining(row, now):
            result[(row["date"], row["category"])].append(row)
    return result


# One mutually exclusive reason per same-outlet slot. These are review signals,
# never merge instructions. Only counts cross the public diagnostic boundary.
SLOT_REASONS = {
    "season-disagreement": "season numbering differs",
    "episode-disagreement": "episode numbering differs",
    "event-disagreement": "event identity differs",
    "edition-disagreement": "edition or release year differs",
    "end-disagreement": "confirmed end times differ",
    "shared-identity": "shared identity requires review",
    "insufficient-identity": "insufficient shared identity evidence",
}


def slot_reason(rows):
    def differs(field):
        return len({r[field] for r in rows if r.get(field) is not None}) > 1

    # Provider season schemes can legitimately differ. Do not equate that
    # disagreement with a proven different episode.
    for field, reason in (("season", "season-disagreement"),
                          ("episodeNumber", "episode-disagreement"),
                          ("eventId", "event-disagreement"),
                          ("releaseYear", "edition-disagreement")):
        if differs(field):
            return reason
    if len({utc(r["end"]) for r in rows
            if r.get("endConfidence") == "confirmed" and r.get("end")}) > 1:
        return "end-disagreement"
    # Exact shared event/episode identity is a corroboration signal only.
    # A reusable programme/series ID or matching title is not sufficient.
    for field in ("episodeId", "eventId"):
        values = [r.get(field) for r in rows]
        if all(values) and len(set(values)) == 1:
            return "shared-identity"
    return "insufficient-identity"


def slot_conflict_reasons(rows, now):
    """Count potential same-outlet slot collisions without choosing a winner.

    Distinct channels, later repeats, untimed releases and stale/blocked entries
    are excluded. Never copy titles, identifiers or programme details into
    diagnostics. Reason counts are deterministic and partition the slot total.
    """
    slots = defaultdict(list)
    for row in rows:
        if row.get("status") != "confirmed" or not fresh(row, now) or not remaining(row, now):
            continue
        if row.get("channel") and row.get("start"):
            slots[(row["channel"], iso(utc(row["start"])))].append(row)
    counts = dict.fromkeys(SLOT_REASONS, 0)
    for group in slots.values():
        if len(group) > 1:
            counts[slot_reason(group)] += 1
    return counts


def slot_audit(rows, now):
    """Compatibility count of distinct same-outlet simultaneous starts."""
    return sum(slot_conflict_reasons(rows, now).values())


def schedule_audit(document, now):
    """Report aggregate review signals. Never choose a winner or infer missing shows."""
    today = now.astimezone(DUBLIN).date().isoformat()
    intervals = defaultdict(set)
    covered = set()
    release_issues = fixture_issues = 0
    for row in document["listings"]:
        if row.get("status") != "confirmed" or row.get("publicationEligible") is False:
            continue
        if row["category"] == "Streaming":
            if fresh(row, now) and remaining(row, now) and not confirmed_release(row):
                release_issues += 1
            continue
        if row.get("fixtureStart") and row.get("start") and fresh(row, now) and remaining(row, now):
            kickoff = utc(row["fixtureStart"])
            if ((row.get("timeKind") == "Coverage starts" and kickoff < utc(row["start"]))
                    or (row.get("timeKind") == "Event start" and kickoff != utc(row["start"]))
                    or (row.get("end") and kickoff >= utc(row["end"]))):
                fixture_issues += 1
        for offer in (row, *row.get("alternatives", [])):
            if (not offer.get("channel") or not offer.get("start") or not fresh(offer, now)
                    or offer.get("status", "confirmed") != "confirmed"):
                continue
            start = utc(offer["start"])
            channel = offer["channel"]
            day = start.astimezone(DUBLIN).date().isoformat()
            covered.add((day, channel))
            if offer.get("endConfidence") != "confirmed" or not offer.get("end"):
                continue
            end = utc(offer["end"])
            covered.add(((end-timedelta(seconds=1)).astimezone(DUBLIN).date().isoformat(), channel))
            if end > now:
                intervals[channel].add((start, end))

    overlaps = 0
    for slots in intervals.values():
        # Simultaneous starts are handled separately by slot_audit.
        latest = {}
        for start, end in slots:
            latest[start] = max(latest.get(start, end), end)
        until = None
        for start, end in sorted(latest.items()):
            if until and start < until:
                overlaps += 1
            until = max(until, end) if until else end
    missing = incomplete = 0
    for day, checks in document.get("channelChecks", {}).items():
        if day < today:
            continue
        for channel, check in checks.items():
            if check["status"] != "complete":
                incomplete += 1
            elif (day, channel) not in covered:
                missing += 1
    reasons = slot_conflict_reasons(document["listings"], now)
    return {"startConflicts": sum(reasons.values()), "startConflictReasons": reasons, "overlappingStarts": overlaps,
            "incompleteChecks": incomplete, "completeWithoutFreshSlots": missing,
            "fixtureTimeConflicts": fixture_issues, "releaseEvidenceGaps": release_issues}


def assess(document, now, previous=None):
    rows = document["listings"]
    usable = [row for row in rows if network(row) and fresh(row, now) and remaining(row, now)]
    stale = sum(not fresh(row, now) for row in rows if remaining(row, now))
    errors, warnings, losses = [], [], []
    if not usable:
        errors.append("No fresh confirmed network-backed current or upcoming listings.")
    feeds = {s["id"]: s for s in document["sources"]}
    failed = {k for k, s in feeds.items() if s["status"] in {"failed", "partial"} and k not in DISCOVERY_SOURCES}
    if failed:
        warnings.append("One or more listing feeds failed or returned partial coverage.")
    if stale:
        warnings.append("Some current or upcoming listings have older verification.")
    audit = schedule_audit(document, now)
    collisions = audit["startConflicts"]
    if collisions:
        warnings.append(f"{collisions} potential same-channel start-time conflicts or duplicate listings; review required.")
        warnings.append("Slot review signals: " + "; ".join(
            f"{count} {SLOT_REASONS[reason]}" for reason, count in audit["startConflictReasons"].items() if count) + ".")
    for field, label in (("overlappingStarts", "possible same-channel overlaps"),
                         ("completeWithoutFreshSlots", "complete channel checks without fresh slots"),
                         ("fixtureTimeConflicts", "fixture times inconsistent with coverage"),
                         ("releaseEvidenceGaps", "streaming records without new-release evidence")):
        if audit[field]:
            warnings.append(f'{audit[field]} {label}.')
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
            "audit": audit, "freshNetworkRows": len(usable), "staleRows": stale,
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
        if not start <= day <= end and not (day > end and advance_announcement(row, now)):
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
