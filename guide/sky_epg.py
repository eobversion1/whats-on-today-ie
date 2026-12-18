"""Offline Sky schedule parsing only. No fetching, jobs, credentials or activation switch.
All rows are explicitly ineligible for publication pending source authorisation.
"""
from dataclasses import dataclass
from datetime import UTC, datetime, time, timedelta
import re

from .config import CHANNELS, DUBLIN, category_for, key
from .model import iso, listing, utc
from .sky_services import SEEDS
from .sport import classify

SOURCE = "sky-epg"
ROOT = "https://awk.epgsky.com/hawk/linear"
DIRECTORIES = {"IE": "4104/50", "NI": "4104/33", "GB-LONDON": "4101/1"}


@dataclass(frozen=True)
class Service:
    sid: str
    channel: str
    region: str
    name: str
    format: str


def services(payload, *, region):
    """Select only observed priority identities from an explicitly named region.

    Unknown IDs, adult, non-broadcast and changed service identities are not guessed.
    Caller must supply the actual directory response for this region; it contains
    no self-authenticating region field. A changed identity needs review.
    """
    if region not in SEEDS or not isinstance(payload, dict) or not isinstance(payload.get("services"), list):
        raise ValueError("Invalid Sky directory or region")
    found = {}
    seen = set()
    for raw in payload["services"]:
        if not isinstance(raw, dict) or not isinstance(raw.get("sid"), str) or not raw["sid"].isdigit():
            raise ValueError("Invalid service ID")
        sid = raw["sid"]
        if sid in seen:
            raise ValueError("Duplicate service ID")
        seen.add(sid)
        seed = SEEDS[region].get(sid)
        if (not seed or raw.get("adult") is not False or not isinstance(raw.get("avail"), list)
                or "BROADCAST" not in raw["avail"]):
            continue
        channel, name, fmt = seed
        # Observed Irish cinema rebrand. Retain the canonical service for
        # saved access settings, but never accept a rename by SID alone.
        if (region == "IE" and sid == "4018" and channel == "sky-cinema-family"
                and raw.get("t") == "SkyJumanjiHD" and raw.get("c") == "304"
                and raw.get("sg") == raw.get("xsg") == 6 and raw.get("sf") == fmt == "HD"):
            found[sid] = Service(sid, channel, region, raw["t"], fmt)
            continue
        # Sky's November 2026 lineup notice identifies Favourites HD as a
        # temporary rename of Greats on 307. Accept only the exact candidate
        # identity, HD broadcast format and cinema group; do not infer a new SID.
        if (region == "IE" and sid == "4015" and channel == "sky-cinema-greats"
                and raw.get("t") == "Favourites HD" and raw.get("c") == "307"
                and raw.get("sg") == raw.get("xsg") == 6 and raw.get("sf") == fmt == "HD"):
            found[sid] = Service(sid, channel, region, raw["t"], fmt)
            continue
        # 18 Dec 2026 ROI directory and the dated Thriller schedule agree.
        if (region == "IE" and sid == "4062" and channel == "sky-cinema-thriller"
                and raw.get("t") == "Sky Bourne HD" and raw.get("c") == "309"
                and raw.get("sg") == raw.get("xsg") == 6 and raw.get("sf") == fmt == "HD"):
            found[sid] = Service(sid, channel, region, raw["t"], fmt)
            continue
        if raw.get("t") != name or raw.get("sf") != fmt:
            continue  # Do not silently remap a renamed or reassigned service.
        if channel not in CHANNELS:
            raise ValueError("Unregistered canonical channel")
        found[sid] = Service(sid, channel, region, name, fmt)
    return found


def _day(value):
    if not isinstance(value, str) or not re.fullmatch(r"\d{8}", value):
        raise ValueError("Expected YYYYMMDD")
    return datetime.strptime(value, "%Y%m%d").date()


def _bounds(day):
    return (datetime.combine(day, time.min, tzinfo=DUBLIN).astimezone(UTC),
            datetime.combine(day + timedelta(days=1), time.min, tzinfo=DUBLIN).astimezone(UTC))


def _text(value):
    return value.strip() if isinstance(value, str) else ""


def _coverage(title):
    """Conservative provider-label classification, not a fixture or rights claim."""
    t = key(title)
    live = t.startswith("live ")
    if re.search(r"\b(?:highlights?|hlighlights?)\b", t):
        return "live-labelled highlights" if live else "highlights"
    if re.search(r"\b(?:replay|re run|repeat)\b", t):
        return "replay-labelled"
    if re.search(r"\b(?:preview|magazine|analysis|fantasy|talk|news|good morning football)\b", t):
        return "live-labelled studio" if live else "studio or preview"
    if live:
        return "live-labelled, event type unverified"
    return "unclassified"


def parse_schedule(payload, *, service, requested_day):
    """Return existing listing-model rows, deliberately marked unverified/private.

    Validate date, service, event identity, timestamps and duration. Keep boundary
    broadcasts from adjacent dates; all timestamps are converted from UTC epochs.
    At least one event must overlap the requested Irish civil day.
    """
    day = _day(requested_day)
    seed = SEEDS.get(service.region, {}).get(service.sid)
    branded = service == Service("4018", "sky-cinema-family", "IE", "SkyJumanjiHD", "HD")
    favourites = service == Service("4015", "sky-cinema-greats", "IE", "Favourites HD", "HD")
    bourne = service == Service("4062", "sky-cinema-thriller", "IE", "Sky Bourne HD", "HD")
    if not seed or (not branded and not favourites and not bourne and list(seed) != [service.channel, service.name, service.format]):
        raise ValueError("Service identity has not been validated")
    if not isinstance(payload, dict) or payload.get("date") != requested_day:
        raise ValueError("Wrong schedule date")
    schedules = payload.get("schedule")
    if not isinstance(schedules, list) or len(schedules) != 1 or not isinstance(schedules[0], dict) or schedules[0].get("sid") != service.sid:
        raise ValueError("Wrong schedule service")
    events = schedules[0].get("events")
    if not isinstance(events, list) or not events:
        raise ValueError("Empty or invalid schedule")
    lo, hi = _bounds(day)
    rows = []
    for event in events:
        if not isinstance(event, dict):
            raise ValueError("Invalid event")
        title, event_id = _text(event.get("t")), _text(event.get("eid"))
        st, duration = event.get("st"), event.get("d")
        if not title or not event_id or type(st) is not int or type(duration) is not int or not 0 < duration <= 36 * 3600:
            raise ValueError("Invalid event title, identity, timestamp or duration")
        try:
            start = datetime.fromtimestamp(st, UTC)
            end = start + timedelta(seconds=duration)
        except (OverflowError, OSError, ValueError) as error:
            raise ValueError("Invalid event timestamp") from error
        if start < lo - timedelta(days=1) or end > hi + timedelta(days=1):
            raise ValueError("Schedule event outside expected boundary window")
        # Genre numbers are observed hints only; radio format takes precedence.
        default = "Films" if event.get("eg") == 6 else "Sport" if event.get("eg") == 7 or service.channel.startswith(("sky-sports-", "tnt-sports-", "premier-sports-")) else "TV"
        category = "Radio" if service.format == "RA" else category_for(title, default)
        details = dict(scheduleRegion=service.region, skyServiceId=service.sid,
                       skyEventId=event_id, publicationEligible=False,
                       sourceTimezone="UTC", endConfidence="confirmed",
                       market="unverified", access="unverified", providerFormat=service.format,
                       providerLiveLabel=key(title).startswith("live "),
                       providerNewLabel=key(title).startswith("new "))
        if branded:
            details["outlet"] = "Sky Jumanji HD · 304"
        if favourites:
            details["outlet"] = "Sky Cinema Favourites HD · 307"
        if bourne:
            details["outlet"] = "Sky Bourne HD · 309"
        if isinstance(event.get("new"), bool):
            details["providerNewFlag"] = event["new"]
        if isinstance(event.get("hd"), bool):
            details["providerHDFlag"] = event["hd"]
        for field, raw in (("programmeId", "programmeuuid"), ("seriesId", "seriesuuid"), ("seasonId", "seasonuuid")):
            if value := _text(event.get(raw)):
                details[field] = f"sky:{value}"
        for field, raw in (("season", "seasonnumber"), ("episodeNumber", "episodenumber"), ("providerGenre", "eg"), ("providerSubgenre", "esg")):
            if type(event.get(raw)) is int and event[raw] >= 0:
                details[field] = event[raw]
        if synopsis := _text(event.get("sy")):
            details["synopsis"] = synopsis
        if category == "Sport":
            details["coverageType"] = _coverage(title)
        # programmeId is NOT episodeId/eventId: shared content is not a shared broadcast.
        # Avoid existing reconciler's alternative-broadcast collapsing for this source.
        rows.append(listing(title, category, SOURCE, f"{ROOT}/schedule/{requested_day}/{service.sid}",
                            start=iso(start), end=iso(end), channel=service.channel,
                            identity=f"{service.sid}:{event_id}", status="unverified", **details))
    if not any(utc(row["start"]) < hi and utc(row["end"]) > lo for row in rows):
        raise ValueError("Schedule contains no requested-day coverage")
    return merge_schedules([classify(row) for row in rows])


def merge_schedules(*batches):
    """Deduplicate repeated boundary rows, not repeat airings. Reject conflicting slots."""
    selected = {}
    for batch in batches:
        for row in batch:
            if row.get("source") != SOURCE or row.get("publicationEligible") is not False:
                raise ValueError("Only offline Sky rows can be merged")
            slot = (row["skyServiceId"], row["start"])
            previous = selected.get(slot)
            if previous:
                # Adjacent daily URLs may differ. Reject conflicts rather than guess a correction.
                if {k: v for k, v in previous.items() if k != "url"} != {k: v for k, v in row.items() if k != "url"}:
                    raise ValueError("Conflicting Sky schedule slot")
            else:
                selected[slot] = row
    return sorted(selected.values(), key=lambda row: (row["start"], row["channel"], row["skyEventId"]))


def coverage(rows, *, requested_day):
    """Coverage metrics for one service and Irish civil day, including DST days."""
    lo, hi = _bounds(_day(requested_day))
    if len({row["skyServiceId"] for row in rows}) > 1:
        raise ValueError("Coverage must be computed for one service")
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
