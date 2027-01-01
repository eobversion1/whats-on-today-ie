"""Bounded public EPG retrieval for sources expressly authorised by the owner.

The offline parsers remain restricted. Only the minimal schedule facts produced
here may enter the public edition. Never use private Site credentials or caches.
"""
import json
import logging
import re
import time
from datetime import date, timedelta
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

from . import bbc_rms, film_calendar, sky_epg
from .config import CHANNELS, DUBLIN
from .model import listing, iso, utc
from .sport import classify

SKY = 'sky-epg-authorised'
BBC = 'bbc-rms-authorised'
FILM = 'film-calendar-discovery'
VIRGIN = 'virgin-authorised'
VIRGIN_CHANNELS = {'vm-one', 'vm-two', 'vm-three', 'vm-four'}
VIRGIN_CACHE_SCOPE = 'unfiltered-day-v1'
LISTING_SOURCES = {SKY, BBC, VIRGIN}
FILM_URL = 'https://filmcalendar.app/api/calendar?region=IE&type=all'
CATALOG = {
    SKY: ('Sky EPG (authorised)', 'Linear TV / Sport / Radio', sky_epg.ROOT,
          'Owner-confirmed permission for this guide. Scheduled times, not an independent live-event or entitlement check.'),
    BBC: ('BBC Radio 3 schedules (authorised)', 'Radio', bbc_rms.ROOT,
          'Programme schedule only; Irish listening access is not established by this feed.'),
    VIRGIN: ('Virgin Media schedule (authorised)', 'Linear TV', 'https://www.virginmediatelevision.ie/tv-guide',
             'Owner-confirmed schedule permission; subject to provider access policy.'),
    FILM: ('Film Calendar Ireland', 'Streaming discovery', FILM_URL,
           'Candidate dates only; Irish platform and subscription availability unverified.'),
}
HOSTS = {'awk.epgsky.com', 'rms.api.bbc.co.uk', 'filmcalendar.app'}
DISCOVERY = {FILM}


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


class DeferredError(ValueError):
    pass


class ScheduleGapError(ValueError):
    pass


class ScheduleOverlapError(ValueError):
    pass


class ScheduleIdentityError(ValueError):
    pass


def coverage_error(coverage):
    if coverage["overlapSeconds"]:
        raise ScheduleOverlapError("Overlapping schedule day")
    if coverage["gapSeconds"]:
        raise ScheduleGapError("Incomplete schedule day")


class EPGFetcher:
    """One bounded, paced client; no redirects, retries, login or raw-body cache."""
    def __init__(self, budget=100, interval=1.5, opener=None):
        if not 1 <= budget <= 120 or interval < 1:
            raise ValueError('Unsafe request budget or interval')
        self.budget = budget
        self.interval = interval
        self.opener = opener or build_opener(NoRedirect())
        self.requests = 0
        self.last = None
        self.blocked = set()

    def __call__(self, url):
        parts = urlsplit(url)
        if (parts.scheme != 'https' or parts.netloc not in HOSTS or parts.fragment
                or parts.username or parts.password):
            raise ValueError('Unexpected EPG source URL')
        if self.requests >= self.budget or parts.netloc in self.blocked:
            raise DeferredError('Request budget or provider pause')
        if self.last is not None:
            time.sleep(max(0, self.interval - (time.monotonic() - self.last)))
        self.last = time.monotonic()
        self.requests += 1
        try:
            request = Request(url, headers={'User-Agent': 'WhatsOnTodayIreland/1.0',
                'Accept': 'application/json, text/calendar, text/plain'})
            with self.opener.open(request, timeout=12) as response:
                if response.geturl() != url:
                    raise ValueError('Unexpected provider redirect')
                body = response.read(8 * 1024 * 1024 + 1)
                if len(body) > 8 * 1024 * 1024:
                    raise ValueError('Provider response exceeds limit')
                return body.decode('utf-8-sig')
        except HTTPError as error:
            if error.code in {401, 403, 429, 503}:
                self.blocked.add(parts.netloc)
            raise
        except OSError:
            # Avoid repeatedly contacting a host with a connection failure.
            self.blocked.add(parts.netloc)
            raise


# Derive only a closed programme form from explicit language. No provider
# prose, names, claims about quality or results cross the publication boundary.
FORMS = (
    ("retrospective", r"\b(?:a retrospective|looks? back at the career|celebrates? the life of)\b"),
    ("behind the scenes", r"\b(?:behind.the.scenes (?:look|documentary)|making.of documentary)\b"),
    ("documentary", r"\b(?:this documentary|one.off documentary|feature.length documentary|documentary (?:examines|explores|tells|traces))\b"),
    ("interview", r"\b(?:in.depth interview|exclusive interview with|in conversation with)\b"),
    ("concert", r"\b(?:in concert|orchestral concert|concert recorded|performs? live at)\b"),
    ("stand-up", r"\bstand.up (?:comedy )?special\b"),
)


def schedule_row(row):
    """Build a new allowlisted record, never flip the offline parser's flag.

    Programme facts, bounded form tags and derived sports classification only. No raw descriptions,
    artwork, playback data, private preferences or credentials are retained.
    """
    sources = {sky_epg.SOURCE: SKY, bbc_rms.SOURCE: BBC, 'virgin': VIRGIN}
    source = sources.get(row.get('source'))
    if source is None or (source != VIRGIN and row.get('publicationEligible') is not False):
        raise ValueError('Unexpected schedule provenance')
    _, access, market, _ = CHANNELS[row['channel']]
    if source == SKY and row.get('scheduleRegion') == 'IE':
        market = 'IE'
    fields = {k: row[k] for k in ('scheduleRegion', 'skyServiceId', 'skyEventId',
              'bbcServiceId', 'bbcBroadcastId', 'programmeId', 'seriesId',
              'season', 'episodeNumber', 'teams', 'competition',
              'sportAliases', 'coverageType') if k in row}
    if source == SKY and row.get("outlet"):
        for service, outlet in sky_epg.BRANDED_OUTLETS.items():
            if (row.get("skyServiceId") == service.sid and row.get("scheduleRegion") == service.region
                    and row["channel"] == service.channel and row["outlet"] == outlet):
                fields["outlet"] = outlet
                break
    if source == SKY and row.get("category") == "TV" and isinstance(row.get("synopsis"), str):
        for form, pattern in FORMS:
            if re.search(pattern, row["synopsis"][:1500], re.I):
                fields["programmeForm"] = form
                break
    # Preserve only explicit boolean new-episode evidence, not provider descriptions.
    for flag in ('providerNewFlag', 'providerNewLabel'):
        if type(row.get(flag)) is bool:
            fields[flag] = row[flag]
    result = listing(row['title'], row['category'], source, row['url'],
                     start=row['start'], end=row['end'], channel=row['channel'],
                     identity=row['id'], status='confirmed', market=market,
                     access=access, sourceTimezone=row.get('sourceTimezone', 'UTC'),
                     endConfidence='confirmed', publicationEligible=True,
                     scheduleEvidence='Provider schedule; viewing access may vary', **fields)
    return classify(result)


class PartialDay(list):
    """Individually checked slots with a known, elapsed leading coverage gap."""
    def __init__(self, rows, gap_seconds):
        super().__init__(rows)
        self.gap_seconds = gap_seconds


def elapsed_greats_gap(rows, requested_day, now):
    """Narrow exception: a small, entirely elapsed start-of-day omission.

    The rest of the civil day must be continuous and non-overlapping. Never
    infer the missing programme, accept a future gap or change another outlet.
    Return the actual missing seconds, not a successful full-day check.
    """
    if not now or not rows or any(
        r.get("scheduleRegion") != "IE" or r.get("skyServiceId") != "4015" or
        r.get("channel") != "sky-cinema-greats" for r in rows):
        return 0
    day = date.fromisoformat(requested_day)
    lo, hi = sky_epg._bounds(day)
    if day > now.astimezone(DUBLIN).date():
        return 0
    coverage = sky_epg.coverage(rows, requested_day=requested_day.replace("-", ""))
    starts = [max(lo, utc(r["start"])) for r in rows
              if utc(r["start"]) < hi and utc(r["end"]) > lo]
    if not starts:
        return 0
    first = min(starts)
    leading = int((first-lo).total_seconds())
    return leading if (0 < leading <= 1800 and first <= now and
                       coverage["gapSeconds"] == leading and
                       coverage["overlapSeconds"] == 0) else 0


def evening_gap(rows, day, now):
    """Late Sky responses can omit the broadcast carried in from yesterday.

    Accept individually supplied slots only when all missing time precedes
    the first slot and the rest of the Irish day is continuous through midnight.
    A partial response is never a successful full-day service check.
    """
    if not now or not rows:
        return 0
    local = now.astimezone(DUBLIN)
    if local.hour < 18 or day != local.date().isoformat():
        return 0
    lo, hi = sky_epg._bounds(local.date())
    region, sid = rows[0].get("scheduleRegion"), rows[0].get("skyServiceId")
    seed = sky_epg.SEEDS.get(region, {}).get(sid)
    if not seed or any(r.get("scheduleRegion") != region or r.get("skyServiceId") != sid
                       or r.get("channel") != seed[0] or not r.get("skyEventId")
                       or r.get("endConfidence") != "confirmed" for r in rows):
        return 0
    intervals = sorted((utc(r["start"]), utc(r["end"])) for r in rows
                       if utc(r["start"]) < hi and utc(r["end"]) > lo)
    if len(intervals) < 2:
        return 0
    first = intervals[0][0]
    if not lo < first <= min(now, lo + timedelta(hours=6)):
        return 0
    cursor = first
    for start, end in intervals:
        if start != cursor or end <= start:
            return 0
        cursor = end
    return int((first-lo).total_seconds()) if cursor >= hi else 0


def elapsed_schedule_gap(rows, day, now):
    """Report partial coverage only for a documented, elapsed gap."""
    gap = elapsed_greats_gap(rows, day, now) or evening_gap(rows, day, now)
    if gap or not now or day != "2026-12-25" or now < utc(day + "T06:05:00Z"):
        return gap
    # Sky's Irish RTÉ News schedule leaves five minutes between EuroNews
    # blocks. Do not join the blocks or infer what aired in the interval.
    if not rows or any(r.get("scheduleRegion") != "IE" or r.get("skyServiceId") != "2804"
                       or r.get("channel") != "rte-news" for r in rows):
        return 0
    left, right = utc(day + "T06:00:00Z"), utc(day + "T06:05:00Z")
    if (not any(r["title"] == "EuroNews" and utc(r["end"]) == left for r in rows)
            or not any(r["title"] == "EuroNews" and utc(r["start"]) == right for r in rows)
            or any(utc(r["start"]) < right and utc(r["end"]) > left for r in rows)):
        return 0
    coverage = sky_epg.coverage(rows, requested_day="20261225")
    return 300 if coverage["gapSeconds"] == 300 and not coverage["overlapSeconds"] else 0


def checked_sky_day(rows, day, now=None):
    """Keep normal full-day validation; disclose a verified partial day."""
    coverage = sky_epg.coverage(rows, requested_day=day.replace("-", ""))
    gap = elapsed_schedule_gap(rows, day, now) if coverage["gapSeconds"] else 0
    if not gap:
        if coverage["overlapSeconds"]:
            logging.getLogger(__name__).warning(
                "Sky %s %s: %ss overlapping, %ss missing across %s supplied slots; day withheld",
                rows[0]["skyServiceId"] if rows else "unknown", day,
                coverage["overlapSeconds"], coverage["gapSeconds"], coverage["intersectingRows"])
        elif coverage["gapSeconds"]:
            # Record only aggregate coverage, never the source response.
            logging.getLogger(__name__).warning(
                "Sky %s %s: %ss missing across %s supplied slots; day withheld",
                rows[0]["skyServiceId"] if rows else "unknown", day,
                coverage["gapSeconds"], coverage["intersectingRows"])
        coverage_error(coverage)
    selected = [schedule_row(row) for row in rows if row['date'] <= day and
                utc(row['end']).astimezone(DUBLIN).date().isoformat() >= day]
    return PartialDay(selected, gap) if gap else selected


def planned_jobs(fetch, today, horizon, enabled, now=None):
    """Near-term priority, then later dates; directory identity checked once per run."""
    from . import refresh
    directories = {}
    def directory(region):
        if region not in directories:
            try:
                url = f'{sky_epg.ROOT}/services/{sky_epg.DIRECTORIES[region]}'
                directories[region] = sky_epg.services(json.loads(fetch(url)), region=region)
            except (OSError, ValueError, TypeError, KeyError) as error:
                directories[region] = error
        result = directories[region]
        if isinstance(result, Exception):
            raise result
        return result

    def sky_day(region, sid, day):
        service = directory(region).get(sid)
        if service is None:
            raise ScheduleIdentityError('Service absent or identity changed')
        compact = day.replace('-', '')
        rows = sky_epg.parse_schedule(json.loads(fetch(f'{sky_epg.ROOT}/schedule/{compact}/{sid}')),
                                      service=service, requested_day=compact)
        return checked_sky_day(rows, day, now)

    def bbc_day(service, day):
        rows = bbc_rms.parse_schedule(json.loads(fetch(f'{bbc_rms.ROOT}/{service}/{day}')),
                                      service_id=service, requested_day=day)
        coverage = bbc_rms.coverage(rows, requested_day=day)
        coverage_error(coverage)
        return [schedule_row(row) for row in rows if row['date'] <= day and
                utc(row['end']).astimezone(DUBLIN).date().isoformat() >= day]

    # Calendar first, so an exhausted Sky budget cannot starve independent discovery.
    if 'film' in enabled:
        def calendar():
            rows = film_calendar.parse_calendar(fetch(FILM_URL))
            return film_calendar.digital_candidates(rows, start=today.isoformat(),
                end=(today + timedelta(days=horizon-1)).isoformat())
        yield refresh.Job('film-calendar:IE', FILM, None, 12, calendar)
    for offset in range(horizon):
        day = (today + timedelta(days=offset)).isoformat()
        ttl = 6 if offset == 0 else 12 if offset == 1 else 24
        if 'bbc' in enabled:
            for service in bbc_rms.SERVICES:
                yield refresh.Job(f'bbc:{service}:{day}', BBC, day, ttl,
                                  lambda s=service,d=day: bbc_day(s,d), False)
        if 'sky' in enabled:
            for region, seeds in sky_epg.SEEDS.items():
                for sid, (channel, _, _) in seeds.items():
                    # Radio 3 is supplied by the dedicated BBC adapter when selected.
                    if channel == 'bbc-radio-3' and 'bbc' in enabled:
                        continue
                    yield refresh.Job(f'sky:{region}:{sid}:{day}', SKY, day, ttl,
                                      lambda r=region,s=sid,d=day: sky_day(r,s,d), False)


# Give the next two days of key sport coverage priority over filling every
# entertainment channel tomorrow. No extra requests or cadence changes.
PRIORITY_SPORT_CHANNELS = {
    'sky-sports-nfl', 'sky-sports-main-event', 'sky-sports-plus', 'sky-sports-mix',
    'sky-sports-darts', 'tnt-sports-1', 'tnt-sports-2', 'tnt-sports-3',
    'tnt-sports-4', 'premier-sports-1', 'premier-sports-2',
}
PRIORITY_SKY_JOBS = {
    (region, sid) for region, seeds in sky_epg.SEEDS.items()
    for sid, (channel, _, _) in seeds.items() if channel in PRIORITY_SPORT_CHANNELS
}


PRIORITY_MEDIA_JOBS = {
    (region, sid) for region, seeds in sky_epg.SEEDS.items()
    for sid, (channel, _, _) in seeds.items()
    if channel.startswith('sky-cinema-') or channel in
       {'film4','talking-pictures','sky-arts','sky-atlantic','rte-radio-1','rte-lyric','gold'}
}


PRIORITY_WEEKLY_CHANNELS = {
    'rte-one','rte2','tg4','vm-one','bbc-one','bbc-one-ni','bbc-two-ni','itv1','channel-4',
    'film4','rte-radio-1','rte-lyric','gold','sky-sports-nfl','premier-sports-1','premier-sports-2',
    'tnt-sports-1','tnt-sports-2','sky-sports-main-event','sky-sports-darts',
}
PRIORITY_WEEKLY_JOBS = {
    (region,sid) for region,seeds in sky_epg.SEEDS.items()
    for sid,(channel,_,_) in seeds.items() if channel in PRIORITY_WEEKLY_CHANNELS
}


# Reserve coverage for the two preferred original soap outlets across the
# existing seven-day horizon. This changes ordering, not request limits,
# freshness requirements, source authorisation or first-run evidence.
PRIORITY_SOAP_JOBS = {
    (region, sid) for region, seeds in sky_epg.SEEDS.items()
    for sid, (channel, _, _) in seeds.items() if channel in {"bbc-one", "itv1"}
}


SECONDARY_WEEKLY_JOBS = {
    (region, sid) for region, seeds in sky_epg.SEEDS.items()
    for sid, (channel, _, _) in seeds.items()
    if channel in {"vm-two", "vm-three", "vm-four", "5", "bbc-four", "sky-arts", "sky-one"}
}


def _observed_darts(previous, day):
    # A previous live label reserves a check only. Publication still needs
    # a current, independently eligible transmission on the same day.
    return any(row.get("date") == day and row.get("status") == "confirmed"
               and row.get("sportKind") == "live-labelled-event"
               and row.get("competition") == "World Darts Championship"
               for row in previous.get(f"sky:IE:3835:{day}", {}).get("rows", []))


def priority_plan(plan, today, previous=None):
    today = today.isoformat()
    previous = previous or {}
    def last_check(job):
        old = previous.get(job.name, {})
        # Do not let a repeatedly failing day consume the front of a tier.
        # A budget deferral is not a real provider check.
        if old.get("error") and old["error"] != "DeferredError":
            return old.get("attemptedAt") or old.get("succeededAt") or ""
        return old.get("succeededAt") or ""
    def rank(job):
        if job.day is None:
            return (0, '', '')
        if job.day == today:
            # Rotate within the highest-priority day; a missed service should
            # not remain behind repeatedly checked peers when a budget is tight.
            return (1, '', last_check(job))
        parts = job.name.split(':')
        sports = len(parts) == 4 and parts[0] == 'sky' and tuple(parts[1:3]) in PRIORITY_SKY_JOBS
        from datetime import date
        offset = (date.fromisoformat(job.day) - date.fromisoformat(today)).days
        media = parts[0] == 'bbc' or (len(parts) == 4 and parts[0] == 'sky' and
                                       tuple(parts[1:3]) in PRIORITY_MEDIA_JOBS)
        weekly = parts[0] == 'bbc' or (len(parts) == 4 and parts[0] == 'sky' and
                                       tuple(parts[1:3]) in PRIORITY_WEEKLY_JOBS)
        # Reserve near-term coverage for core channels and BBC radio before
        # specialist film channels. Within a tier, fill the oldest or absent
        # successful checks first, rather than repeatedly starving the same channel.
        soap = len(parts) == 4 and parts[0] == 'sky' and tuple(parts[1:3]) in PRIORITY_SOAP_JOBS
        tier = (2 if sports and offset <= 2 else 3 if weekly and offset == 1 else
                4 if media and offset <= 2 else 4.5 if soap else 5 if weekly else
                6 if parts[0] == "sky" and tuple(parts[1:3]) in SECONDARY_WEEKLY_JOBS else 7)
        last = last_check(job)
        # For the remainder of the week, fill untouched dates before repeating
        # successful checks on nearer dates. Near-term tiers retain date order.
        if tier in (4.5, 5, 6):
            return (tier, last, job.day)
        return (tier, job.day, last)
    ordered = sorted(plan, key=rank)
    # At rollover the shorter TTL can make two entire service days due at
    # once. Today's checks still lead. Interleave established tomorrow
    # rechecks by service type so a bounded run doesn't lose a whole
    # category and cause the same-date quality gate to reject today's work.
    tomorrow = (date.fromisoformat(today) + timedelta(days=1)).isoformat()
    groups = {}
    for job in ordered:
        if job.day != tomorrow or not previous.get(job.name, {}).get("rows"):
            continue
        parts = job.name.split(":")
        if job.source == BBC:
            group = "radio"
        elif job.source == SKY and len(parts) == 4:
            seed = sky_epg.SEEDS.get(parts[1], {}).get(parts[2])
            if not seed:
                continue
            channel, _, fmt = seed
            group = ("radio" if fmt == "RA" else
                     "sport" if channel.startswith(("sky-sports-", "tnt-sports-", "premier-sports-")) else
                     "film" if channel.startswith("sky-cinema-") or channel in {"film4", "talking-pictures"} else
                     "tv")
        else:
            continue
        groups.setdefault(group, []).append(job.name)
    if len(groups) < 2:
        return ordered
    # A single outlet can carry all soap episodes on a quiet weekend.
    # Preserve these sparse schedules within the general TV group.
    if "tv" in groups:
        groups["tv"].sort(key=lambda name: not any(
            row.get("category") == "Soaps" for row in previous[name]["rows"]))
    # Otherwise keep existing priorities within each group. Uncached jobs
    # and later dates retain their original order after these rechecks.
    share = {name: position / len(names) for names in groups.values()
             for position, name in enumerate(names, 1)}
    # Rollover interleaving can push the entire second day's sport behind
    # every cached recheck tomorrow. Protect the single Darts unit when it
    # already carries live championship sessions. Never promote cached rows.
    second = (date.fromisoformat(today) + timedelta(days=2)).isoformat()
    darts = f"sky:IE:3835:{second}"
    if _observed_darts(previous, second):
        share[darts] = 0  # stable sort retains all of today's jobs first
    return sorted(ordered, key=lambda job: 0 if job.day in (None, today) else share.get(job.name, 2))


# Dated priorities only apply inside the existing seven-day window.
CHRISTMAS_DAYS = frozenset({"2026-12-24", "2026-12-25", "2026-12-26"})
NEW_YEAR_DAYS = frozenset({"2026-12-31", "2027-01-01"})
HOLIDAY_DAYS = CHRISTMAS_DAYS | NEW_YEAR_DAYS

# BBC One and ITV1 already have fixed positions, as do near-term sports.
# These are the remaining essential outlets in the movable forward queue.
FORWARD_CHANNELS = (
    "rte-one", "rte2", "bbc-one-ni", "vm-one", "tg4", "bbc-two-ni",
    "channel-4", "5", "film4", "bbc-radio-3-unwind", "bbc-radio-3", "gold",
)
FORWARD_RANK = {channel: rank for rank, channel in enumerate(FORWARD_CHANNELS)}


def _essential_rank(job):
    parts = job.name.split(":")
    if job.source == BBC:
        channel = bbc_rms.SERVICES[parts[1]]
    else:
        channel = sky_epg.SEEDS[parts[1]][parts[2]][0]
    return FORWARD_RANK.get(channel)


def _forward_order(job, previous, recovered):
    parts = job.name.split(":")
    service = tuple(parts[1:3])
    if parts[0] == "bbc" or service in PRIORITY_WEEKLY_JOBS:
        # Even below the cross-day floor, serve a previously missed core
        # channel before a routine core recheck on the same holiday.
        if job.day in CHRISTMAS_DAYS and previous.get(job.name, {}).get("error") == "DeferredError":
            return -1
        return 0
    if (previous.get(job.name, {}).get("error") == "ScheduleIdentityError"
            and service in recovered):
        return 1
    if job.day in HOLIDAY_DAYS and parts[0] == "sky":
        channel = sky_epg.SEEDS[parts[1]][parts[2]][0]
        if (channel in {"5", "sky-arts", "sky-cinema-greats", "sky-cinema-premiere",
                        "sky-sports-mix", "sky-sports-plus"}
                or job.day in CHRISTMAS_DAYS and channel == "sky-cinema-christmas"):
            return 2
        if channel.startswith("sky-cinema-") or service in SECONDARY_WEEKLY_JOBS:
            return 3
    return 4


def _forward_weight(day, count):
    # First fill the same 22-check floor everywhere. Then give holiday
    # dates a bounded lead of up to six checks, without changing any TTL.
    if day in HOLIDAY_DAYS:
        return count - min(6, max(0, count - 22) / 3)
    return count


def fair_forward_plan(ordered, previous, now, today, force=False, *, originals=(), protected=()):
    """Distribute due forward checks by coverage, not just age of the last check.

    Balance the forward slots before reserving due dated originals and
    known live darts, including protected alternative outlets.
    A cached, failed or deferred row never acquires a new success timestamp.
    """
    from collections import defaultdict, deque
    from heapq import heappop, heappush

    first_forward = today + timedelta(days=2)
    queues = defaultdict(deque)
    current = defaultdict(int)
    movable = set()

    def current_check(job):
        old = previous.get(job.name, {})
        stamp = old.get("succeededAt")
        return bool(stamp and not old.get("error") and not old.get("partialCoverageSeconds") and
                    timedelta(0) <= now - utc(stamp) < timedelta(hours=job.ttl))

    # A forced recovery can exhaust the whole budget on still-current
    # checks. First process the normal due queue in its protected order.
    # Spend remaining requests on rechecks, without renewing deferred data.
    if force:
        ordered = sorted(ordered, key=lambda job: job.day is not None and current_check(job))

    # A new successful directory match on a nearer date permits a priority
    # retry, never reuse of another day's schedule or verification time.
    recovered = {tuple(j.name.split(":")[1:3]) for j in ordered
                 if j.source == SKY and j.day in (today.isoformat(), (today + timedelta(days=1)).isoformat())
                 and current_check(j)}
    for job in ordered:
        if job.day is None or date.fromisoformat(job.day) < first_forward:
            continue
        if current_check(job):
            current[job.day] += 1
            continue
        parts = job.name.split(":")
        sky_key = tuple(parts[1:3]) if len(parts) == 4 and parts[0] == "sky" else None
        fixed_priority = (sky_key in PRIORITY_SOAP_JOBS or
                     job.day == first_forward.isoformat() and sky_key in PRIORITY_SKY_JOBS)
        if fixed_priority:
            continue
        queues[job.day].append(job)
        movable.add(job.name)

    # Count missing core services separately. A date with 56 current checks
    # can still be missing every main broadcaster. Fill the largest essential
    # gap first, then balance total coverage. Nearest date wins ties.
    heap = []
    gaps = defaultdict(int)

    def enqueue(day, count):
        weight = -gaps[day] if gaps[day] else _forward_weight(day, count)
        heappush(heap, (weight, day, count))

    def gap_rank(job):
        _, region, sid, day = job.name.split(":")
        channel = sky_epg.SEEDS[region][sid][0]
        when = date.fromisoformat(day)
        # A near radio outage and Monday's overnight NFL coverage used
        # to miss cross-date rotation, even after a full provider retry.
        if channel == "times-radio" and when <= today + timedelta(days=3):
            return 0
        if when.weekday() >= 5 and channel.startswith("sky-sports-"):
            return 1 if channel in {"sky-sports-nfl", "sky-sports-main-event"} else 2
        if when.weekday() == 0 and channel in {"sky-sports-nfl", "sky-sports-main-event"}:
            return 3
        return 4

    priority_retries = []
    for day, jobs in queues.items():
        essential, other = [], []
        for job in jobs:
            (essential if _essential_rank(job) is not None else other).append(job)
        essential.sort(key=_essential_rank)
        # On an established date, give a limited number of old, empty
        # service days another chance ahead of routine non-core backfill.
        # Rotate by real last attempt. Never displace the essential tier,
        # fixed sports/soap slots or protected events. Do not retry in-run.
        def missed_gap(job):
            old = previous.get(job.name, {})
            return (job.source == SKY and old.get("error") == "ScheduleGapError"
                    and not old.get("rows") and old.get("attemptedAt")
                    and now - utc(old["attemptedAt"]) >= timedelta(hours=2))
        retries = []
        if current[day] >= 22:
            retries = sorted((j for j in other if missed_gap(j)),
                             key=lambda j: (previous[j.name]["attemptedAt"], gap_rank(j)))[:2]
            priority_retries.extend(j for j in retries if gap_rank(j) < 4)
        other.sort(key=lambda j: (-0.5, retries.index(j)) if j in retries
                   else (_forward_order(j, previous, recovered), 0))
        queues[day] = deque(essential + other)
        gaps[day] = len(essential)
        enqueue(day, current[day])
    balanced = deque()
    while heap:
        _, day, count = heappop(heap)
        balanced.append(queues[day].popleft())
        if gaps[day]:
            gaps[day] -= 1
        if queues[day]:
            enqueue(day, count + 1)
    # A newly added date can still be ten checks behind Christmas Eve.
    # Counting every missing service equally previously let low-priority
    # channels on that date displace deferred Irish and regional networks.
    # Recover up to six deferred core checks per holiday, round-robin.
    # Leave the initial 22-check floor, protected slots and retries intact.
    catch_up = defaultdict(list)
    for job in balanced:
        if (_forward_order(job, previous, recovered) == -1
                and len(catch_up[job.day]) < 6):
            catch_up[job.day].append(job)
    if catch_up and min(current[day] for day in queues) >= 22:
        first = [jobs[i] for i in range(6) for day, jobs in sorted(catch_up.items())
                 if i < len(jobs)]
        selected = {job.name for job in first}
        balanced = deque(first + [job for job in balanced if job.name not in selected])
    # A nearly complete day can be stranded behind routine backfill on
    # another day. Advance at most two of the existing rotated gap checks
    # across dates, only after the floor, essential and holiday catch-up.
    if priority_retries and min(current[day] for day in queues) >= 22:
        first = sorted(priority_retries, key=lambda j: (previous[j.name]["attemptedAt"],
                                                        gap_rank(j), j.day))[:2]
        selected = {j.name for j in first}
        core = [j for j in balanced if _essential_rank(j) is not None
                or _forward_order(j, previous, recovered) == -1]
        keep = selected | {j.name for j in core}
        balanced = deque(core + first + [j for j in balanced if j.name not in keep])
    plan = [balanced.popleft() if job.name in movable else job for job in ordered]

    # A full rollover can leave as few as 29 requests after today's checks
    # and directories. Keep today first. Reserve only due dated original
    # outlets, protected sport outlets and previously observed Darts days.
    reserved = set(originals) | set(protected)

    def reserve(job):
        if force and job.day and current_check(job):
            return 3
        if not job.day or job.day <= today.isoformat():
            return 0
        if job.source == SKY and not current_check(job):
            _, region, sid, day = job.name.split(":")
            if ((region, sid) == ("IE", "3835") and _observed_darts(previous, day)
                    or (sky_epg.SEEDS[region][sid][0], day) in reserved):
                return 1
        return 2

    return sorted(plan, key=reserve)


def valid_cached_epg_unit(name, unit):
    """Match cached listing evidence to its original service and requested day.

    Adjacent-day boundary records are valid; their schedule link identifies
    the requested day, not necessarily the programme's own start date.
    """
    try:
        if not isinstance(unit, dict):
            return False
        source, day = unit.get('source'), unit.get('day')
        if date.fromisoformat(day).isoformat() != day:
            return False
        parts = name.split(':')
        expected = {'source': source, 'publicationEligible': True}
        if source == SKY and len(parts) == 4 and parts[0] == 'sky' and parts[3] == day:
            region, sid = parts[1:3]
            channel = sky_epg.SEEDS[region][sid][0]
            expected.update(channel=channel, scheduleRegion=region, skyServiceId=sid,
                            url=f"{sky_epg.ROOT}/schedule/{day.replace('-', '')}/{sid}")
        elif source == BBC and len(parts) == 3 and parts[0] == 'bbc' and parts[2] == day:
            service = parts[1]
            expected.update(channel=bbc_rms.SERVICES[service], bbcServiceId=service,
                            url=f'{bbc_rms.ROOT}/{service}/{day}')
        elif source == VIRGIN and name == 'virgin-authorised:' + day:
            pass
        else:
            return False
        rows = unit.get('rows', [])
        if not isinstance(rows, list) or bool(rows) != bool(unit.get('succeededAt')):
            return False
        for row in rows:
            if not isinstance(row, dict) or any(row.get(k) != v for k, v in expected.items()):
                return False
            if source == VIRGIN and row.get('channel') not in VIRGIN_CHANNELS:
                return False
            start, end = utc(row['start']), utc(row['end'])
            if end <= start or start.astimezone(DUBLIN).date().isoformat() != row['date']:
                return False
            # Legacy Virgin caches may have contained extra dated rows. Their
            # authorised subset is retained on migration failure; new scope
            # records and all Sky/BBC records must match their requested day.
            if source != VIRGIN or unit.get('fallbackScope') == VIRGIN_CACHE_SCOPE:
                if not row['date'] <= day <= end.astimezone(DUBLIN).date().isoformat():
                    return False
        if "partialCoverageSeconds" in unit:
            gap = unit["partialCoverageSeconds"]
            if (source != SKY or type(gap) is not int or not 0 < gap <= 6 * 3600 or
                    not unit.get("succeededAt") or
                    elapsed_schedule_gap(rows, day, utc(unit["succeededAt"])) != gap):
                return False
        return True
    except (AttributeError, KeyError, TypeError, ValueError, OverflowError):
        return False


def sky_covered_channels(units, day, now):
    """Only current successful Sky evidence can suppress fallback listings."""
    from . import quality
    return {row['channel'] for unit in units.values()
            if unit.get('source') == SKY and unit.get('day') == day
            and not unit.get('error')
            and quality.fresh({'retrievedAt': unit.get('succeededAt'),
                               'maxAgeHours': unit.get('maxAgeHours', 36)}, now)
            for row in unit.get('rows', []) if row.get('channel') in VIRGIN_CHANNELS}


def publication_units(units, now):
    """Project fallback rows without narrowing the persistent cache."""
    selected = {}
    covered_by_day = {}
    for name, unit in units.items():
        if unit.get('source') != VIRGIN:
            selected[name] = unit
            continue
        day = unit.get('day')
        if day not in covered_by_day:
            covered_by_day[day] = sky_covered_channels(units, day, now)
        covered = covered_by_day[day]
        if VIRGIN_CHANNELS <= covered:
            continue
        selected[name] = {**unit, 'rows': [row for row in unit.get('rows', [])
                                           if row.get('channel') in VIRGIN_CHANNELS - covered]}
    return selected


def early_original_check(job, old, now, today, originals):
    """Leave four hours for a delayed run before the four-hour review gate.

    Today's evidence lasts 12 hours. A refresh just inside the usual six-hour
    cache interval can otherwise leave only two hours before that gate.
    Keep the usual expiry and deferral policy even for an early attempt.
    """
    if (job.source != SKY or job.day != today.isoformat() or old.get("error")
            or not old.get("succeededAt")):
        return False
    _, region, sid, day = job.name.split(":")
    return ((sky_epg.SEEDS[region][sid][0], day) in originals
            and timedelta(hours=4) <= now - utc(old["succeededAt"]) < timedelta(hours=job.ttl))


def renewal_window(job, unit, now, today):
    """Only complete, unexpired batches due within four hours on this Irish date."""
    if (unit.get("error") or unit.get("partialCoverageSeconds") or not unit.get("rows")
            or not unit.get("succeededAt") or unit.get("deferredAt")):
        return False
    due = utc(unit["succeededAt"]) + timedelta(hours=job.ttl)
    return due.astimezone(DUBLIN).date() == today and now < due <= now + timedelta(hours=4)


def near_renewals(plan, results, now, today, budget):
    """Split colliding six- and twelve-hour batches using idle capacity.

    Only advance tomorrow. Today's checks still run at their normal cadence.
    Count the same Irish date only, so midnight still forces its own checks.
    """
    # Avoid moving the next 12-hour batch into the last six hours of
    # today or renewing so late that tomorrow's rollover check is skipped.
    if ((now + timedelta(hours=6)).astimezone(DUBLIN).date() != today
            or (now + timedelta(hours=12)).astimezone(DUBLIN).date() == today):
        return
    tomorrow = (today + timedelta(days=1)).isoformat()
    intervals = {today.isoformat(): 6, tomorrow: 12}
    current = 0
    upcoming = []
    for job in plan:
        if job.source not in (SKY, BBC) or intervals.get(job.day) != job.ttl:
            continue
        if not renewal_window(job, results.get(job.name, {}), now, today):
            continue
        if job.day == tomorrow:
            upcoming.append(job)
        else:
            current += 1
    # Reserve eight requests for directories, calendar, retries and dated
    # originals. Keep the protected ordering already established by the plan.
    excess = current + len(upcoming) - (budget - 8)
    if current and excess > 0:
        yield from upcoming[:excess]


def forward_renewals(plan, results, now, today):
    """Spread simultaneous forward batches over otherwise quiet runs.

    Inspect actual successful checks *after* normal work. Only bring forward
    the final four hours of a 24h cache interval. Never retry a failure or
    an already-attempted request. Rotate across the affected days, core outlets first.
    """
    days = [(today + timedelta(days=n)).isoformat() for n in range(2, 7)]
    groups = {day: [] for day in days}
    for job in plan:
        if job.day not in groups or job.source not in (SKY, BBC) or job.ttl != 24:
            continue
        if renewal_window(job, results.get(job.name, {}), now, today):
            groups[job.day].append(job)
    # Match the distributed catch-up threshold without advancing isolated
    # dates or spending any requests before normal due work. Preserve the
    # V397.6 paired-date ordering when only those dates are under pressure.
    batches = [group for group in groups.values() if len(group) >= 5]
    if len(batches) >= 3 and sum(map(len, batches)) >= 34:
        active = batches
    elif min(len(groups[day]) for day in days[:2]) >= 14:
        active = [groups[day] for day in days[:2]]
    else:
        return

    def rank(job):
        core = _essential_rank(job)
        if core is not None:
            return (0, core)
        if job.source == SKY and tuple(job.name.split(":")[1:3]) in PRIORITY_SKY_JOBS:
            return (1, 0)
        return (2, 0)

    from itertools import zip_longest
    for pair in zip_longest(*(sorted(group, key=rank) for group in active)):
        for job in pair:
            if job is not None:
                yield job


def units(cache, previous, now, today, horizon, force=False, fetch=None, *, originals=(), protected=()):
    """Fair, bounded daily checks; keep accepted historical units, not raw bodies."""
    from . import refresh, sources
    from urllib.robotparser import RobotFileParser
    fetch = fetch if fetch is not None else EPGFetcher(budget=100)
    # Quarantine mismatched units before either cache reuse or priority
    # ordering. Do not refresh their timestamps or claim channel coverage.
    previous = {name: unit for name, unit in previous.items()
                if refresh.valid_cached_history(unit, now) and
                (not (unit.get('source') in LISTING_SOURCES or
                      name.startswith(('sky:', 'bbc:', 'virgin-authorised:')))
                 or valid_cached_epg_unit(name, unit))}
    plan = priority_plan(planned_jobs(fetch, today, min(horizon, 7), ('sky','bbc','film'), now), today, previous)
    plan = fair_forward_plan(plan, previous, now, today, force, originals=originals, protected=protected)
    results = {name: unit for name, unit in previous.items()
               if unit.get('source') in LISTING_SOURCES and unit.get('day') == (today-timedelta(days=1)).isoformat()}
    for job in plan:
        old = previous.get(job.name, {})
        if old.get('source') != job.source or old.get('day') != job.day:
            old = {}
        if isinstance(fetch, EPGFetcher) and fetch.requests >= fetch.budget:
            results[job.name] = refresh.defer_job(job, old, now)
            continue
        early = not force and early_original_check(job, old, now, today, originals)
        if early:
            refresh.LOG.info("Early dated original check: %s", job.name)
        results[job.name] = refresh.run_job(job, old, now, force or early)

    # The Sky Irish lineup includes the four Virgin Media services. Only use
    # the separately authorised Virgin adapter as a fallback if coverage is missing.
    day = today.isoformat()
    covered = sky_covered_channels(results, day, now)
    name = 'virgin-authorised:' + day
    old = previous.get(name, {})
    if old.get('source') != VIRGIN or old.get('day') != day:
        old = {}
    tomorrow = (today + timedelta(days=1)).isoformat()
    future_name = "virgin-authorised:" + tomorrow
    # The same authorised response may supply tomorrow, too. Only request
    # it for a real shortfall, never to fill an invented future grid.
    forward_loss = horizon > 1 and any(
        c in VIRGIN_CHANNELS and record["status"] == "failed"
        for c, record in channel_checks(results).get(tomorrow, {}).items())
    future = previous.get(future_name, {})
    if horizon > 1 and future:
        results[future_name] = future
    if not VIRGIN_CHANNELS <= covered or forward_loss:
        supplied = []
        def virgin():
            robots = RobotFileParser()
            robots.parse(cache.request('https://www.virginmediatelevision.ie/robots.txt', 24).splitlines())
            if not robots.can_fetch(refresh.AGENT, sources.VIRGIN_GUIDE):
                raise ValueError('Provider access policy excludes the schedule')
            rows = sources.virgin(cache.request(sources.VIRGIN_GUIDE, 0, force=force, retain_body=False))
            if not any(row['date'] == day for row in rows):
                raise ValueError('Wrong Virgin schedule date')
            supplied.extend(rows)
            # Cache all authorised channels for the requested day, independent
            # of the transient Sky coverage. Keep genuine overnight overlap.
            return [schedule_row(row) for row in rows
                    if row['channel'] in VIRGIN_CHANNELS and row['date'] <= day
                    and (utc(row['end']) - timedelta(microseconds=1)).astimezone(DUBLIN).date().isoformat() >= day]
        job = refresh.Job(name, VIRGIN, day, 3, virgin, False)
        # Legacy units held only a previously missing subset. Recheck once
        # rather than treating that subset as a complete reusable response.
        unit = refresh.run_job(job, old, now,
                               force or old.get('fallbackScope') != VIRGIN_CACHE_SCOPE)
        if not unit.get('error') and unit.get('succeededAt'):
            unit = {**unit, 'fallbackScope': VIRGIN_CACHE_SCOPE}
        results[name] = unit
        if horizon > 1 and supplied and not unit.get("error"):
            # Never migrate an overnight carry-out to a second civil day.
            # Never give cached or absent future rows a new timestamp.
            dated = [r for r in supplied if r["channel"] in VIRGIN_CHANNELS and r["date"] == tomorrow
                     and utc(r["start"]).astimezone(DUBLIN).date().isoformat() == tomorrow
                     and utc(r["end"]) > utc(r["start"])]
            if dated:
                job = refresh.Job(future_name, VIRGIN, tomorrow, 3,
                                  lambda: [schedule_row(r) for r in dated], False)
                projected = refresh.run_job(job, future, now, True)
                if not projected.get("error") and valid_cached_epg_unit(future_name, projected):
                    results[future_name] = {**projected, "fallbackScope": VIRGIN_CACHE_SCOPE}
    elif old:
        # Keep the cache available if Sky coverage changes on the next run;
        # publication_units suppresses it while Sky is current.
        results[name] = old
    if isinstance(fetch, EPGFetcher) and not force and not fetch.blocked:
        # Leave space for a directory lookup and the schedule itself.
        # run_job retains original verification times on unsuccessful reads.
        from itertools import chain, islice
        advanced = near = 0
        renewals = chain(near_renewals(plan, results, now, today, fetch.budget),
                         forward_renewals(plan, results, now, today))
        for job in islice(renewals, 48):
            if fetch.blocked or fetch.budget - fetch.requests < 2:
                break
            results[job.name] = refresh.run_job(job, results[job.name], now, True)
            advanced += 1
            near += job.ttl == 12
        if near:
            refresh.LOG.info("Tomorrow checks advanced to split near-term batches: %s", near)
        if advanced:
            refresh.LOG.info("Forward checks brought forward within budget: %s", advanced)
    if isinstance(fetch, EPGFetcher):
        refresh.LOG.info("EPG budget: %s/%s requests; %s deferred units",
                         fetch.requests, fetch.budget,
                         sum(unit.get("error") == "DeferredError" for unit in results.values()))
        for name, unit in results.items():
            error = unit.get("error")
            old = previous.get(name, {})
            if (error in ("ScheduleGapError", "ScheduleOverlapError", "ScheduleIdentityError")
                    and old.get("error") == error and unit.get("attemptedAt") == iso(now)
                    and old.get("attemptedAt") and old["attemptedAt"] != unit["attemptedAt"]
                    and not unit.get("deferredAt")):
                refresh.LOG.warning("Repeated %s for %s (previous attempt %s, last success %s)",
                                    error, name, old["attemptedAt"], unit.get("succeededAt") or "none")
        checks = channel_checks(results)
        for day, services in sorted(checks.items()):
            counts = {state: sum(v["status"] == state for v in services.values())
                      for state in ("complete", "failed", "deferred")}
            refresh.LOG.info("EPG coverage %s: %s complete, %s failed, %s deferred",
                             day, counts["complete"], counts["failed"], counts["deferred"])
    return results


def deduplicate(rows):
    """Prefer a fresh boundary copy, retaining repeat airings on different slots."""
    chosen, other = {}, []
    for row in rows:
        if row.get('source') not in LISTING_SOURCES:
            other.append(row)
            continue
        slot = (row['source'], row['channel'], row['start'])
        old = chosen.get(slot)
        rank = lambda r: (not r.get('stale'), r.get('retrievedAt') or '')
        if old is None or rank(row) > rank(old):
            chosen[slot] = row
        elif rank(row) == rank(old) and row['id'] != old['id']:
            raise ValueError('Conflicting adjacent EPG schedule records')
    return other + list(chosen.values())

def channel_checks(units):
    """Public schedule coverage facts, independent of title or recommendation count."""
    checks = {}
    for name, unit in units.items():
        parts = name.split(':')
        day = unit.get('day')
        if not day:
            continue
        if unit.get('source') == SKY and len(parts) == 4:
            seed = sky_epg.SEEDS.get(parts[1], {}).get(parts[2])
            channel = seed[0] if seed else None
        elif unit.get('source') == BBC and len(parts) == 3:
            channel = bbc_rms.SERVICES.get(parts[1])
        else:
            continue
        if not channel:
            continue
        state = ('deferred' if unit.get('error') == 'DeferredError' else
                 'failed' if unit.get('error') or unit.get("partialCoverageSeconds") or not unit.get('succeededAt') else 'complete')
        record = {'status':state, 'rows':len(unit.get('rows', []))}
        failure_kinds = {'ScheduleGapError':'incomplete day', 'ScheduleOverlapError':'overlapping schedule', 'ScheduleIdentityError':'service identity changed'}
        if unit.get('error') in failure_kinds:
            record['failureKind'] = failure_kinds[unit['error']]
        elif unit.get("partialCoverageSeconds") and not unit.get("error"):
            record["failureKind"] = "incomplete day"
            record["partialCoverageSeconds"] = unit["partialCoverageSeconds"]
        if unit.get('succeededAt') and unit.get('maxAgeHours'):
            record.update(checkedAt=unit['succeededAt'], maxAgeHours=unit['maxAgeHours'])
        day_checks = checks.setdefault(day, {})
        rank = {'complete':2, 'failed':1, 'deferred':0}
        old = day_checks.get(channel)
        if old is None or (rank[state], record['rows']) > (rank[old['status']], old['rows']):
            day_checks[channel] = record
    return checks
