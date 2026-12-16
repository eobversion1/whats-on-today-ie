from datetime import UTC, date, datetime
from hashlib import sha256
import re
from urllib.parse import urlsplit

from .config import CHANNELS, DUBLIN, key

CATEGORIES = {"Sport", "Films", "Soaps", "News", "TV", "Streaming", "Radio"}
STATES = {"confirmed", "announced", "unverified", "rescheduled", "cancelled"}


def iso(value):
    if value.tzinfo is None:
        raise ValueError("A timestamp must include its source timezone")
    return value.astimezone(UTC).isoformat(timespec="seconds").replace("+00:00", "Z")


def utc(value):
    parsed = datetime.fromisoformat(value)
    if parsed.tzinfo is None:
        raise ValueError("Missing timezone")
    return parsed.astimezone(UTC)


def local_date(value):
    return utc(value).astimezone(DUBLIN).date().isoformat()


def source_url(value):
    try:
        parts = urlsplit(value)
        return bool(parts.scheme == "https" and parts.hostname and not parts.username and not parts.password)
    except (TypeError, ValueError):
        return False


def listing(title, category, source, url, *, start=None, end=None, day=None, channel=None,
            platform=None, status="confirmed", identity=None, **details):
    if not isinstance(title, str) or not title.strip() or category not in CATEGORIES or not source_url(url):
        raise ValueError("Missing programme title, category or HTTPS source")
    if status not in STATES:
        raise ValueError("Unknown verification status")
    if channel is not None and channel not in CHANNELS:
        raise ValueError(f"Unknown channel: {channel}")
    title = " ".join(title.split())
    if category == "Streaming":
        if start or end or details.get("market") != "IE" or not platform or not day:
            raise ValueError("Streaming requires an Irish release date without a broadcast time")
    elif not start and status == "confirmed":
        raise ValueError("Confirmed broadcasts require start timestamps")
    if end and (not start or utc(end) <= utc(start)):
        raise ValueError("Programme end must follow the start")
    if start:
        start = iso(utc(start))
        day = local_date(start)
    if not day:
        raise ValueError("Missing programme date")
    day = date.fromisoformat(day).isoformat()
    outlet = CHANNELS.get(channel)
    if category == "Streaming":
        identity = identity or details.get("episodeId")
    return {
        "id": sha256(f"{source}|{identity or key(title)}|{channel or platform}|{start or day}".encode()).hexdigest()[:20],
        "title": title, "category": category, "source": source, "url": url,
        "start": start, "end": iso(utc(end)) if end else None, "date": day, "channel": channel,
        "platform": platform, "outlet": outlet[0] if outlet else platform, "status": status,
        "market": outlet[2] if outlet else "unverified",
        "access": outlet[1] if outlet else "unverified",
        **details,
    }


def non_live_sport(row):
    """Negative transmission evidence wins even when the title starts with Live."""
    label = key(" ".join(row.get(k) or "" for k in ("title", "broadcast", "releaseFormat")))
    if re.search(r"\b(?:highlights?|hlighlights?|hlts|netbusters|reload|urc in 60|recap)\b", label):
        return "highlights"
    if re.search(r"\b(?:preview|countdown)\b", label):
        return "preview"
    if re.search(r"\b(?:replays?|repeats?|repeated|rerun|re run|rebroadcast|re broadcast|encore|delayed|as live|recorded|archive[ds]?|darts gold)\b", label):
        return "replay"
    return None


def _sport_identity_conflict(a, b):
    """Explicit contradictions outrank a shared provider event identifier."""
    if a.get("category") != "Sport" or b.get("category") != "Sport":
        return False
    # Event IDs can be reused for a repeat or a later session. Do not
    # transfer live evidence between broadcasts, or swallow a correction.
    if a["status"] == b["status"] == "confirmed":
        if non_live_sport(a) != non_live_sport(b):
            return True
        if a.get("fixtureStart") and b.get("fixtureStart") and a["fixtureStart"] != b["fixtureStart"]:
            return True
        if a.get("channel") != b.get("channel") and any(
                x.get("endConfidence") == "confirmed" and x.get("end") and y.get("start")
                and utc(x["end"]) <= utc(y["start"]) for x, y in ((a, b), (b, a))):
            return True
    redzone = lambda row: bool(re.search(r"\bred\s*zone\b", key(row.get("title", ""))))
    if redzone(a) != redzone(b):
        return True
    def teams(row):
        values = row.get("teams") or []
        return frozenset(key(team) for team in values if isinstance(team, str)) if len(values) >= 2 else frozenset()
    left, right = teams(a), teams(b)
    # Allow aliases across feeds where some participant evidence agrees;
    # two fully disjoint explicit pairings cannot identify one fixture.
    return bool(left and right and left.isdisjoint(right))


def _linear_number_conflict(a, b):
    """Preserve explicit numbering disagreements, not inferred identities."""
    return (a["source"] == "sky-epg-authorised"
            and b["source"] in {"tvmaze-ie", "tvmaze-gb"}
            and a["id"] != b["id"]
            and a["category"] == b["category"] in {"TV", "News", "Soaps"}
            and a["status"] == b["status"] == "confirmed"
            and all(row.get("start") and row.get("channel") and not row.get("stale")
                    and row.get("publicationEligible") is not False for row in (a, b))
            and any(type(a.get(field)) is int and type(b.get(field)) is int
                    and a[field] > 0 and b[field] > 0 and a[field] != b[field]
                    for field in ("season", "episodeNumber")))


def reconciled(entries):
    """Ensure official schedules win over supplemental listings on the same outlet."""
    selected = {}
    alternatives = {}
    priority = {"xmltv": 0, "virgin": 1, "verified": 1, "sky-epg-authorised": 1.5,
                "bbc-rms-authorised": 1.5, "virgin-authorised": 1.5, "tvmaze-ie": 2, "tvmaze-gb": 3}
    # An expired confirmed supplement must not hide a current listing for
    # the identical slot. Keep cancellation/rescheduling precedence intact.
    for item in sorted(entries, key=lambda value: (value.get("status") == "confirmed" and value.get("stale") is True,
                                                    priority.get(value["source"], 4))):
        outlet = item["channel"] or item["platform"] or item.get("competition") or item["source"]
        # Same-day episodes of one series are distinct content, not duplicate slots.
        content = (item.get("episodeId") or key(item["title"])) if item["category"] == "Streaming" else key(item["title"])
        slot = (outlet, item["start"] or item["date"], content)
        if slot in selected and _linear_number_conflict(selected[slot], item):
            # Keep both providers' records for slot review. Different numbering
            # schemes are possible; disagreement does not prove a distinct airing.
            slot = (*slot, item["id"])
        if slot in selected:
            previous = selected[slot]
            previous.setdefault("corroboration", [])
            if item.get("publicationEligible") is False:
                previous["publicationEligible"] = False
            if (item["source"] != previous["source"] or item["url"] != previous["url"]) and item["status"] == previous["status"]:
                previous["corroboration"].append({"source": item["source"], "url": item["url"], **({"publicationEligible": False} if item.get("publicationEligible") is False else {})})
            if item["status"] == previous["status"]:
                # Preserve a fresh broadcaster-confirmed end on the same slot,
                # even when the editorial record wins title/source precedence.
                # Never borrow timing from a stale or non-publishable record,
                # a different category, or an incompatible explicit identity.
                compatible = (item["category"] == previous["category"] and
                              all(not item.get(f) or not previous.get(f) or
                                  item[f] == previous[f] for f in ("episodeId", "eventId")))
                if (compatible and previous["status"] == "confirmed" and previous.get("start")
                        and item.get("source") in {"xmltv", "sky-epg-authorised", "bbc-rms-authorised", "virgin-authorised"}
                        and item.get("publicationEligible") is not False and not item.get("stale")
                        and item.get("endConfidence") == "confirmed" and item.get("end")
                        and utc(item["end"]) > utc(previous["start"])
                        and (not previous.get("end") or previous.get("endConfidence") != "confirmed")):
                    previous["end"] = item["end"]
                    previous["endConfidence"] = "confirmed"
                if compatible and not item.get("stale") and item.get("publicationEligible") is not False:
                    # The verified first-run correction is authoritative for
                    # this exact dated soap or BBC One magazine slot. A secondary provider's false
                    # flag must not silently overwrite independent evidence.
                    # Explicit repeat flags on original provider-only rows
                    # remain untouched; no inference from the usual airtime.
                    verified_original = (
                        previous["source"] == "verified"
                        and (previous["category"] == "Soaps" or (
                            previous["category"] == "TV" and previous.get("channel") == "bbc-one"
                            and key(previous["title"]) in {"the one show", "one show"}))
                        and previous["status"] == "confirmed" and previous.get("start")
                        and previous.get("channel") and not previous.get("stale")
                        and previous.get("publicationEligible") is not False
                        and previous.get("verifiedAt")
                        and previous.get("originalDate") == previous["date"]
                        and key(previous.get("broadcast") or "") in {"new", "premiere", "first run", "first airing", "first broadcast"}
                    )
                    if (verified_original and item["source"] == "sky-epg-authorised"
                            and previous.get("corroboration") and item.get("id")):
                        # Keep the original bookmark and the contradictory flag
                        # as evidence, without applying it to the verified row.
                        previous["corroboration"][-1].update({
                            k: item[k] for k in ("id", "verifiedAt", "start", "end", "providerNewFlag",
                                                "providerNewLabel", "programmeId") if k in item})
                    for field in ("providerNewFlag", "providerNewLabel"):
                        if field not in previous and type(item.get(field)) is bool:
                            if verified_original and item[field] is False:
                                continue
                            previous[field] = item[field]
                # Identity and descriptive metadata need the same freshness
                # and compatibility checks as the provider's new-episode flags.
                if compatible and not item.get("stale") and item.get("publicationEligible") is not False:
                    for field in ("episodeId", "genres", "externalRating", "eventId", "seriesId", "season", "episodeNumber"):
                        if not previous.get(field) and item.get(field):
                            previous[field] = item[field]
            continue
        selected[slot] = dict(item)

    # A verified event or episode correction supersedes the old slot on that outlet.
    corrections = {}
    for item in selected.values():
        reference = item.get("eventId") or item.get("episodeId")
        if reference and item["source"] == "verified" and not (item["status"] == "confirmed" and item.get("stale")):
            corrections[(reference, item["channel"], item["platform"])] = item
    coverage = {item["eventId"]: item for item in corrections.values()
                if item.get("eventId") and item.get("timeKind") == "Coverage starts"}
    items = []
    removed = set()
    for item in selected.values():
        reference = item.get("eventId") or item.get("episodeId")
        correction = corrections.get((reference, item["channel"], item["platform"]))
        if correction and correction["id"] != item["id"] and not _sport_identity_conflict(correction, item):
            continue
        if (reference in coverage and item["source"] == "sportsdb" and item["market"] == "unverified"
                and not _sport_identity_conflict(coverage[reference], item)):
            broadcast = coverage[reference]
            if item["status"] in {"cancelled", "rescheduled"} or (item["start"] and
                broadcast.get("fixtureStart") and item["start"] != broadcast["fixtureStart"]):
                removed.add(broadcast["id"])
            else:
                broadcast.setdefault("corroboration", []).append({"source": item["source"], "url": item["url"], **({"publicationEligible": False} if item.get("publicationEligible") is False else {})})
                continue
        items.append(item)
    items = [item for item in items if item["id"] not in removed]
    sorted_items = sorted(items, key=lambda item: (item["date"], item["start"] or "", item["title"]))
    result = []
    for item in sorted_items:
        episode_id = item.get("episodeId") or item.get("eventId")
        channel = item.get("channel")
        suppressed = item["status"] in {"cancelled", "rescheduled"}
        if episode_id and channel and item["start"] and not suppressed:
            broadcast_key = (item["category"], episode_id, item["date"])
            bucket = alternatives.setdefault(broadcast_key, [])
            # A fresh confirmed offer must not disappear under an expired
            # primary when its original outlet fails. Retain the stale row
            # and its old verification for transparency; do not renew it.
            # Normal healthy grouping and explicit cancellation precedence
            # are unchanged. The new primary retains its own stable ID.
            compatible = [row for row in bucket if not _sport_identity_conflict(row, item)
                          and not (row.get("status") == item.get("status") == "confirmed"
                                   and row.get("stale") is True and item.get("stale") is not True)]
            first = compatible[-1] if compatible else None
            if first and first.get("channel") != channel:
                first.setdefault("alternatives", []).append({
                    **{name: item[name] for name in ("channel", "outlet", "start", "end", "url", "access", "market", "source")},
                    **{name: item[name] for name in ("verifiedAt", "retrievedAt", "maxAgeHours", "stale", "endConfidence") if name in item},
                    **({"publicationEligible": False} if item.get("publicationEligible") is False else {}),
                    **({"corroboration": item["corroboration"]} if item.get("corroboration") else {}),
                })
                continue
            bucket.append(item)
        result.append(item)
    return result
