"""Offline BBC RMS broadcast parsing. No requests, jobs, or publication activation.

The two Radio 3 services were sampled on 2026-12-11. The source returned an
explicit -30/+7 day request limit; this is an observed constraint, not a promise
of coverage or permission. All parsed rows are blocked from public distribution.
"""
from datetime import UTC, date, datetime, time, timedelta
import re

from .config import CHANNELS, DUBLIN
from .model import iso, listing, utc

SOURCE = "bbc-rms"
ROOT = "https://rms.api.bbc.co.uk/v2/broadcasts/schedules"
SERVICES = {
    "bbc_radio_three": "bbc-radio-3",
    "bbc_radio_three_unwind": "bbc-radio-3-unwind",
}
PAST_DAYS = 30
FUTURE_DAYS = 7


def _date(value):
    if not isinstance(value, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
        raise ValueError("Expected YYYY-MM-DD")
    return date.fromisoformat(value)


def _text(value):
    return value.strip() if isinstance(value, str) else ""


def _object(value):
    return value if isinstance(value, dict) else {}


def _bounds(day):
    return (datetime.combine(day, time.min, tzinfo=DUBLIN).astimezone(UTC),
            datetime.combine(day + timedelta(days=1), time.min, tzinfo=DUBLIN).astimezone(UTC))


def supported_day(requested_day, *, today):
    """Plan against the observed inclusive date window; never call the network."""
    day = _date(requested_day)
    reference = _date(today)
    return reference - timedelta(days=PAST_DAYS) <= day <= reference + timedelta(days=FUTURE_DAYS)


def _timestamp(value):
    if not isinstance(value, str):
        raise ValueError("Missing broadcast timestamp")
    return utc(value)


def parse_schedule(payload, *, service_id, requested_day):
    """Parse a saved schedule, using top-level broadcast timing and network.

    This API does not include an explicit requested-day field. Check that the
    response intersects that day and all entries lie within a bounded adjacent
    day window. Coverage must be checked separately: a partially matching stale
    response is not proof that the upstream request was current or complete.
    Nested playable metadata is optional and is never evidence of Irish access.
    """
    day = _date(requested_day)
    channel = SERVICES.get(service_id)
    if not channel or channel not in CHANNELS:
        raise ValueError("Unrecognised BBC service")
    if not isinstance(payload, dict) or not isinstance(payload.get("data"), list) or not payload["data"]:
        raise ValueError("Empty or malformed BBC schedule")
    lo, hi = _bounds(day)
    rows = []
    for raw in payload["data"]:
        if not isinstance(raw, dict) or raw.get("type") != "broadcast_summary":
            raise ValueError("Unexpected BBC schedule record")
        network = _object(raw.get("network"))
        if raw.get("service_id") != service_id or network.get("id") != service_id:
            raise ValueError("Wrong BBC broadcast service")
        titles = _object(raw.get("titles"))
        title, broadcast_id = _text(titles.get("primary")), _text(raw.get("id"))
        if not title or not broadcast_id:
            raise ValueError("Missing BBC broadcast title or identity")
        start, end = _timestamp(raw.get("start")), _timestamp(raw.get("end"))
        duration = raw.get("duration")
        if type(duration) is not int or not 0 < duration <= 36 * 3600 or (end - start).total_seconds() != duration:
            raise ValueError("Inconsistent BBC broadcast duration")
        if start < lo - timedelta(days=1) or end > hi + timedelta(days=1):
            raise ValueError("BBC broadcast outside expected date window")
        details = dict(bbcServiceId=service_id, bbcBroadcastId=broadcast_id,
                       publicationEligible=False, market="unverified", access="unverified",
                       sourceTimezone="UTC", endConfidence="confirmed", broadcastDuration=duration)
        for field, raw_field in (("subtitle", "secondary"), ("episodeTitle", "tertiary")):
            if value := _text(titles.get(raw_field)):
                details[field] = value
        synopses = _object(raw.get("synopses"))
        # Preserve provider text only in offline rows; do not generate running-order events.
        for length in ("short", "medium", "long"):
            if value := _text(synopses.get(length)):
                details.setdefault("providerSynopses", {})[length] = value
        if details.get("providerSynopses"):
            details["synopsis"] = next(details["providerSynopses"][length]
                                       for length in ("medium", "short", "long")
                                       if length in details["providerSynopses"])
        if urn := _text(raw.get("urn")):
            details["programmeId"] = urn  # shared content identity, not airing identity
        container = _object(raw.get("container"))
        if brand_id := _text(container.get("id")):
            details["bbcContainerId"] = brand_id
        # An image template is metadata, not permission to display or download it.
        if template := _text(raw.get("image_url")):
            if template.startswith("https://ichef.bbci.co.uk/images/"):
                details["providerImageTemplate"] = template
        playable = _object(raw.get("playable_item"))
        details["providerPlayableItemPresent"] = bool(playable)
        if playable:
            if playable_id := _text(playable.get("id")):
                details["bbcPlayableId"] = playable_id
            if original := _text(_object(playable.get("network")).get("id")):
                details["bbcOriginalServiceId"] = original
            playable_duration = _object(playable.get("duration")).get("value")
            if type(playable_duration) is int and playable_duration > 0:
                details["providerPlayableDuration"] = playable_duration
            # These are provider-specific domestic metadata, not playback claims.
            release = _object(playable.get("release"))
            availability = _object(playable.get("availability"))
            for field, value in (("providerReleaseDate", release.get("date")),
                                 ("providerAvailabilityFrom", availability.get("from")),
                                 ("providerAvailabilityTo", availability.get("to"))):
                if isinstance(value, str):
                    try:
                        details[field] = iso(_timestamp(value))
                    except ValueError:
                        pass  # optional metadata cannot invalidate the broadcast
        # Do not expose watchUrl, a media URL or playback/rights claim.
        rows.append(listing(title, "Radio", SOURCE, f"{ROOT}/{service_id}/{requested_day}",
                            start=iso(start), end=iso(end), channel=channel,
                            identity=f"{service_id}:{broadcast_id}", status="unverified", **details))
    if not any(utc(row["start"]) < hi and utc(row["end"]) > lo for row in rows):
        raise ValueError("BBC response has no requested-day coverage")
    return merge_schedules(rows)


def merge_schedules(*batches):
    """Deduplicate adjacent-date copies; retain repeat airings on either service.

    Reject conflicting same-channel/start records rather than selecting a winner
    from an unverified source. Different broadcasts of the same programme are
    retained even when they share a content URN.
    """
    slots = {}
    for batch in batches:
        for row in batch:
            if row.get("source") != SOURCE or row.get("publicationEligible") is not False:
                raise ValueError("Only offline BBC rows can be merged")
            slot = (row["bbcServiceId"], row["start"])
            old = slots.get(slot)
            if old:
                if {k: v for k, v in old.items() if k != "url"} != {k: v for k, v in row.items() if k != "url"}:
                    raise ValueError("Conflicting BBC broadcast slot")
            else:
                slots[slot] = row
    return sorted(slots.values(), key=lambda row: (row["start"], row["channel"], row["bbcBroadcastId"]))


def coverage(rows, *, requested_day):
    """Report missing and overlapping seconds within one Irish civil day."""
    lo, hi = _bounds(_date(requested_day))
    if any(row.get("source") != SOURCE for row in rows) or len({row["bbcServiceId"] for row in rows}) > 1:
        raise ValueError("Coverage requires a single BBC service")
    intervals = sorted((max(lo, utc(row["start"])), min(hi, utc(row["end"]))) for row in rows
                       if utc(row["start"]) < hi and utc(row["end"]) > lo)
    cursor = lo
    gap = overlap = 0
    for start, end in intervals:
        if start > cursor:
            gap += int((start - cursor).total_seconds())
        elif start < cursor:
            overlap += int((min(end, cursor) - start).total_seconds())
        cursor = max(cursor, end)
    gap += int((hi - cursor).total_seconds())
    return {"daySeconds": int((hi - lo).total_seconds()), "gapSeconds": gap,
            "overlapSeconds": overlap, "intersectingRows": len(intervals)}
