"""Fetch and validate dated schedules, then atomically publish a rolling snapshot."""
import argparse
import concurrent.futures
import json
import logging
import os
import tempfile
import threading
import time
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from email.utils import parsedate_to_datetime
from hashlib import sha256
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
from urllib.robotparser import RobotFileParser

from .reconciliation import reviewed_linear_listings, misassigned_iplayer_extra, amended_films, amended_overnight_sport, reconcile_tv, reviewed_slots, reviewed_transmissions, reviewed_radio_revision
from . import sources, radio, licensed_feed, streaming, tmdb, sport, quality, public_epg, liveradio, editorial_renewal
from xml.etree.ElementTree import ParseError
from .config import DATA, DUBLIN, ROOT
from .model import iso, reconciled, source_url, utc

LOG = logging.getLogger("guide")
AGENT = "WhatsOnTodayIreland/1.0"
RELEASE_SERVICES = ["Netflix", "Disney+", "Prime Video", "Apple TV", "HBO Max", "NOW",
                    "Paramount+", "MUBI", "RTÉ Player", "Virgin Media Play", "TG4 Player"]
SPORTDB = "https://www.thesportsdb.com/api/v1/json/123"
SOURCES = {
    "virgin": ("Virgin Media Television", "Linear TV", sources.VIRGIN_GUIDE, "Private personal use"),
    "tvmaze-ie": ("TVmaze Ireland", "Linear TV", "https://www.tvmaze.com/api", "Irish episodes only"),
    "tvmaze-gb": ("TVmaze UK", "Linear TV", "https://www.tvmaze.com/api", "UK linear schedules. Provider access varies in Ireland."),
    "tvmaze-web-ie": ("TVmaze Irish web", "Streaming", "https://www.tvmaze.com/api", "Ireland-tagged episodes only"),
    "tvmaze-web-global": ("TVmaze global discovery", "Streaming discovery", "https://www.tvmaze.com/api", "Candidates only; Irish availability requires separate evidence."),
    "tvmaze-web-gb": ("TVmaze UK web discovery", "Streaming discovery", "https://www.tvmaze.com/api", "Candidates only; UK release dates do not establish Irish rights."),
    "sportsdb": ("TheSportsDB", "Sport", "https://www.thesportsdb.com/documentation", "Partial fixtures. An event time and Irish rights are checked independently."),
    "jolpica": ("Jolpica F1", "Sport", "https://github.com/jolpica/jolpica-f1", "Race schedules only"),
    "rnz": ("Radio New Zealand Limited", "Radio", "https://www.rnz.co.nz/about/legal", "Selected RNZ Concert broadcasts from licensed dated XML schedules."),
    liveradio.SOURCE: ("LiveRadio.ie RTÉ Gold", "Radio", liveradio.URL, "Owner-authorised dated supplementary RTÉ Gold schedule; partial days possible."),
    "xmltv": ("Authorised XMLTV", "Linear TV", "https://wiki.xmltv.org/", "Coverage depends on the channels supplied by your licensed provider."),
    "verified": ("Verified announcements", "Cross-category", "https://premiersportsireland.com/", "Individually checked broadcasts. The date on each record shows when its source was last verified."),
    **public_epg.CATALOG,
}
PUBLIC_DISCOVERY = streaming.DISCOVERY_SOURCES | public_epg.DISCOVERY


@dataclass(frozen=True)
class Job:
    name: str
    source: str
    day: str | None
    ttl: int
    run: object
    allow_empty: bool = True


def read_json(path, default):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


def valid_cached_history(unit, now):
    """Reject malformed or impossible cache history before it is reused."""
    if not isinstance(unit, dict):
        return False
    rows = unit.get("rows", [])
    if not isinstance(rows, list) or any(not isinstance(row, dict) for row in rows):
        return False
    if unit.get("error") is not None and not isinstance(unit["error"], str):
        return False
    if "maxAgeHours" in unit and (type(unit["maxAgeHours"]) not in (int, float)
                                   or not 1 <= unit["maxAgeHours"] <= 48):
        return False
    try:
        times = {key: utc(unit[key]) for key in ("succeededAt", "attemptedAt", "deferredAt")
                 if unit.get(key) is not None}
        if any(stamp > now for stamp in times.values()):
            return False
        if rows and "succeededAt" not in times:
            return False
        ordered = [times[key] for key in ("succeededAt", "attemptedAt", "deferredAt") if key in times]
        return all(a <= b for a, b in zip(ordered, ordered[1:]))
    except (TypeError, ValueError, OverflowError):
        return False


def write_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, mode="w", encoding="utf-8", delete=False) as handle:
        temporary = Path(handle.name)
        try:
            json.dump(data, handle, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
            handle.write("\n")
            handle.flush()
            os.replace(temporary, path)
        finally:
            temporary.unlink(missing_ok=True)


class Cache:
    """Conditional HTTP reads backed by local response metadata and last-good snapshots."""

    def __init__(self, path, now):
        self.path = path
        self.now = now
        self.sports_lock = threading.Lock()
        self.next_sports_request = 0.0

    def pace_sports_request(self):
        # The free fixture API can throttle simultaneous team lookups from a shared runner.
        with self.sports_lock:
            delay = self.next_sports_request - time.monotonic()
            if delay > 0:
                time.sleep(delay)
            self.next_sports_request = time.monotonic() + 2.2

    def request(self, url, ttl, force=False, retain_body=True):
        cache_file = self.path / "http" / (sha256(url.encode()).hexdigest() + ".json")
        cached = read_json(cache_file, {}) if retain_body else {}
        cached_at = None
        try:
            if isinstance(cached, dict) and isinstance(cached.get("body"), str):
                stamp = utc(cached.get("checkedAt"))
                if stamp <= self.now:
                    cached_at = stamp
        except (TypeError, ValueError, OverflowError):
            pass
        if cached_at is None:
            cached = {}
        if cached_at is not None and not force and self.now - cached_at < timedelta(hours=ttl):
            return cached["body"]
        headers = {"User-Agent": AGENT, "Accept": "application/json, text/html;q=0.8, text/plain;q=0.8"}
        for field in ("ETag", "Last-Modified"):
            value = cached.get(field)
            if isinstance(value, str) and value and "\r" not in value and "\n" not in value:
                headers["If-None-Match" if field == "ETag" else "If-Modified-Since"] = value
        for attempt in range(3):
            try:
                if url.startswith(SPORTDB + "/"):
                    self.pace_sports_request()
                with urlopen(Request(url, headers=headers), timeout=12) as response:
                    response_url = response.geturl()
                    if not source_url(response_url):
                        raise ValueError("Unexpected upstream redirect")
                    body = response.read(8 * 1024 * 1024 + 1)
                    if len(body) > 8 * 1024 * 1024:
                        raise ValueError("Source response exceeds the size limit")
                    cache = {"body": body.decode(response.headers.get_content_charset() or "utf-8"),
                             "checkedAt": iso(self.now), "ETag": response.headers.get("ETag"),
                             "Last-Modified": response.headers.get("Last-Modified")}
                    if retain_body:
                        write_json(cache_file, cache)
                    return cache["body"]
            except HTTPError as error:
                if error.code == 304 and cached:
                    cached["checkedAt"] = iso(self.now)
                    write_json(cache_file, cached)
                    return cached["body"]
                if error.code not in {429, 500, 502, 503, 504} or attempt == 2:
                    raise
                delay = retry_after(error.headers.get("Retry-After"), datetime.now(UTC))
                if delay > 15:
                    raise
                time.sleep(max(delay, 1 + attempt))
            except (TimeoutError, URLError):
                if attempt == 2:
                    raise
                time.sleep(1 + attempt)


def retry_after(value, now):
    if not value:
        return 0
    if value.isdigit():
        return int(value)
    try:
        return max(0, (parsedate_to_datetime(value) - now).total_seconds())
    except (TypeError, ValueError):
        return 0


def jobs(cache, start, end, today, force):
    def get_json(url):
        return json.loads(cache.request(url, 0, force=force))

    days = [(start + timedelta(days=index)).isoformat() for index in range((end - start).days + 1)]
    for day in days:
        distance = (date.fromisoformat(day) - today).days
        for market in ("IE", "GB"):
            origin = f"tvmaze-{market.lower()}"
            url = f"https://api.tvmaze.com/schedule?country={market}&date={day}"
            yield Job(f"{origin}:{day}", origin, day, 3 if distance < 2 else 12,
                      lambda url=url, market=market, day=day: sources.tvmaze(get_json(url), market=market, day=day))
        url = f"https://api.tvmaze.com/schedule/web?country=IE&date={day}"
        yield Job(f"tvmaze-web-ie:{day}", "tvmaze-web-ie", day, 6 if distance < 2 else 24,
                  lambda url=url, day=day: sources.tvmaze(get_json(url), market="IE", day=day, web=True))

        # Discover relevant global and UK releases only for the near-term window.
        # Keep Ireland-tagged releases as the only automatically published web listings.
        if 0 <= distance <= 7:
            for market, origin in ((None, "tvmaze-web-global"), ("GB", "tvmaze-web-gb")):
                # The all-country pilot sample added no GB releases. Keep the
                # supplementary UK check to today and tomorrow until it proves useful.
                if market == "GB" and distance > 1:
                    continue
                url = f"https://api.tvmaze.com/schedule/web?country={market or ''}&date={day}"
                yield Job(f"{origin}:{day}", origin, day, 6 if distance < 2 else 24,
                          lambda url=url, market=market, day=day: streaming.discover(get_json(url), market=market, day=day))

        if date.fromisoformat(day).weekday() >= 4 and 0 <= distance <= 8:
            url = f"{SPORTDB}/eventsday.php?d={day}&s=Rugby"
            yield Job(f"sportsdb:{day}:Rugby", "sportsdb", day, 12,
                      lambda url=url, day=day: sources.sportsdb(get_json(url), queried_date=day))

    def get_gold():
        robots = RobotFileParser()
        robots.parse(cache.request("https://www.liveradio.ie/robots.txt", 24).splitlines())
        if not robots.can_fetch(AGENT, liveradio.URL):
            raise liveradio.ScheduleError("robots-excluded")
        return liveradio.dated_schedule(cache.request(liveradio.URL, 0, force=force, retain_body=False), today)

    yield Job(liveradio.SOURCE, liveradio.SOURCE, None, 6, get_gold, allow_empty=False)

    # New Zealand's calendar leads Ireland. Fetch an extra NZ day for Irish evenings.
    radio_lock = threading.Lock()
    last_request = [0.0]

    def get_concert(nz_day):
        with radio_lock:
            time.sleep(max(0, 7 - (time.monotonic() - last_request[0])))
            last_request[0] = time.monotonic()
            url = radio.ROOT + nz_day.strftime("%Y%m%d") + ".xml"
            doc = cache.request(url, 0, force=force, retain_body=False)
        return list(radio.concert(doc, nz_day.isoformat()))

    for offset in range(5):
        nz_day = today + timedelta(days=offset)
        yield Job(f"rnz:{nz_day}", "rnz", None, 12, lambda nz_day=nz_day: get_concert(nz_day))

    team_ids = ("134860", "134870", "134925", "134948", "135597", "135600", "135601", "135605")
    for team_id in team_ids:
        url = f"{SPORTDB}/eventsnext.php?id={team_id}"
        yield Job(f"sportsdb:team:{team_id}", "sportsdb", None, 12,
                  lambda url=url: sources.sportsdb(get_json(url), queried_date=today.isoformat()))

    def get_virgin():
        robots_url = "https://www.virginmediatelevision.ie/robots.txt"
        robots = RobotFileParser()
        robots.parse(cache.request(robots_url, 24).splitlines())
        if not robots.can_fetch(AGENT, sources.VIRGIN_GUIDE):
            raise ValueError("Virgin Media's robots policy excludes the schedule")
        rows = sources.virgin(cache.request(sources.VIRGIN_GUIDE, 0, force=force, retain_body=False))
        if not any(row["date"] == today.isoformat() for row in rows):
            raise ValueError("Virgin Media returned a guide without today's date")
        return rows

    if os.environ.get("GUIDE_PRIVATE_VIRGIN") == "1":
        yield Job("virgin", "virgin", None, 2.8, get_virgin, allow_empty=False)
    for year in sorted({start.year, end.year}):
        url = f"https://api.jolpi.ca/ergast/f1/{year}.json"
        yield Job(f"jolpica:{year}", "jolpica", None, 24, lambda url=url: sources.f1(get_json(url)))

    if path := os.environ.get("GUIDE_XMLTV_PATH"):
        provenance = os.environ.get("GUIDE_XMLTV_PROVENANCE")
        yield Job("xmltv", "xmltv", None, 0, lambda path=path, provenance=provenance: sources.xmltv(path, provenance=provenance), allow_empty=False)
    elif feed_url := os.environ.get("GUIDE_XMLTV_URL"):
        provenance = os.environ.get("GUIDE_XMLTV_PROVENANCE")
        yield Job("xmltv", "xmltv", None, 3,
                  lambda: licensed_feed.read_feed(feed_url, provenance), allow_empty=False)
    launch_announcements = ROOT / "guide" / "launch_announcements.json"
    yield Job("verified:launch", "verified", None, 0, lambda: sources.verified_entries(launch_announcements))
    yield Job("verified:editorial", "verified", None, 0,
              lambda: sources.verified_entries(ROOT / "guide" / "editorial_broadcasts.json"))
    if path := os.environ.get("GUIDE_VERIFIED_PATH"):
        yield Job("verified:extra", "verified", None, 0, lambda path=path: sources.verified_entries(path))


def defer_job(job, previous, now):
    """A provider pause/budget limit is not a new successful or failed check."""
    if (not valid_cached_history(previous, now) or
            previous.get("source") != job.source or previous.get("day") != job.day):
        previous = {}
    deferred = {**previous, "source": job.source, "day": job.day,
                "deferredAt": iso(now), "maxAgeHours": max(12, min(48, 2 * job.ttl))}
    error = previous.get("error")
    # Retain the last genuine failure and its timestamp until a real recheck.
    if error and error != "DeferredError":
        return deferred
    good = previous.get("succeededAt")
    if not error and good and timedelta(0) <= now - utc(good) < timedelta(hours=job.ttl):
        return deferred
    return {**deferred, "error": "DeferredError"}


def run_job(job, previous, now, force):
    # A renamed/reassigned job must not inherit rows from a different feed/date.
    if (not valid_cached_history(previous, now) or
            previous.get("source") != job.source or previous.get("day") != job.day):
        previous = {}
    good = previous.get("succeededAt")
    if good and not previous.get("error") and not force and timedelta(0) <= now - utc(good) < timedelta(hours=job.ttl):
        return {**previous, "maxAgeHours": max(12, min(48, 2 * job.ttl))}
    attempted = iso(now)
    try:
        result = job.run()
        rows = list(result)
        if not rows and not job.allow_empty:
            raise ValueError("No programme rows found")
        LOG.info("%s: %s usable rows", job.name, len(rows))
        unit = {"source": job.source, "day": job.day, "rows": rows, "attemptedAt": attempted, "succeededAt": attempted, "maxAgeHours": max(12, min(48, 2 * job.ttl))}
        if isinstance(result, public_epg.PartialDay):
            # A leading gap may be a lost carry-in, never silently delete
            # earlier same-day starts already observed in a full response.
            if public_epg.evening_gap(rows, job.day, now):
                first = min(utc(r["start"]) for r in rows if r["date"] == job.day)
                if any(r.get("date") == job.day and utc(r["start"]) < first
                       for r in previous.get("rows", [])):
                    raise public_epg.ScheduleGapError("Missing earlier same-day transmissions")
            unit["partialCoverageSeconds"] = result.gap_seconds
            if not public_epg.valid_cached_epg_unit(job.name, unit):
                raise ValueError("Invalid partial coverage evidence")
            LOG.info("%s: individually checked slots; incomplete day (%ss leading gap)",
                     job.name, result.gap_seconds)
        return unit
    except public_epg.DeferredError:
        LOG.info("%s: check deferred", job.name)
        return defer_job(job, previous, now)
    except (OSError, ParseError, ValueError, KeyError, TypeError, ArithmeticError, AttributeError) as error:
        # Keep network error text short and avoid including credentials or local paths.
        explanation = f"HTTP {error.code}" if isinstance(error, HTTPError) else type(error).__name__
        if job.source == liveradio.SOURCE and isinstance(error, liveradio.ScheduleError):
            LOG.warning("%s: validation reason %s", job.name, str(error))
        LOG.warning("%s: %s", job.name, explanation)
        retained = {k: v for k, v in previous.items() if k != "deferredAt"}
        return {**retained, "source": job.source, "day": job.day, "attemptedAt": attempted, "error": explanation, "maxAgeHours": max(12, min(48, 2 * job.ttl))}


def published_snapshot(units, now, start, end):
    units = public_epg.publication_units(units, now)
    rows = []
    diagnostics = []
    for source, (name, kind, url, note) in SOURCES.items():
        subset = [unit for unit in units.values() if unit["source"] == source]
        checks = {}
        selected_rows = []
        dates = set()
        for unit in subset:
            day = unit["day"]
            old = unit.get("succeededAt")
            error = unit.get("error")
            records = unit.get("rows", [])
            for checked in {day} if day else {item["date"] for item in records}:
                health = checks.setdefault(checked, {"ok": 0, "failed": 0})
                health["failed" if error else "ok"] += 1
                if unit.get("partialCoverageSeconds") and not error:
                    health["failed"] += 1
            if old:
                dates.update({day} if day else (item["date"] for item in records))
            for item in records:
                if (start.isoformat() <= item["date"] <= end.isoformat()
                        or source == "verified" and not error and item["date"] > end.isoformat()
                        and quality.advance_announcement({**item, "maxAgeHours": 336}, now)):
                    verified = item.get("verifiedAt") if source == "verified" else item.get("verifiedAt") or old
                    age_limit = (336 if item.get("status") == "announced" and not item.get("start") else 36) if source == "verified" else unit.get("maxAgeHours", 36)
                    enriched = {**item, "retrievedAt": old, "verifiedAt": verified, "maxAgeHours": age_limit}
                    stale = bool(error) or (source == "verified" and not verified) or not quality.fresh(enriched, now)
                    selected_rows.append({**enriched, "stale": stale})
        discovery = source in PUBLIC_DISCOVERY
        if not discovery:
            if source == "verified":
                # Prefer the most recently checked supplement for the same slot
                # (e.g. RTÉ Gold). Never renew the check by reading it again.
                selected_rows.sort(key=lambda row: row.get("verifiedAt") or "", reverse=True)
            rows.extend(selected_rows)
        has_error = any(unit.get("error") or unit.get("partialCoverageSeconds") for unit in subset)
        succeeded = ([item["verifiedAt"] for item in selected_rows if item.get("verifiedAt")] if source == "verified" else
                     [unit["succeededAt"] for unit in subset if unit.get("succeededAt")])
        attempts = [unit["attemptedAt"] for unit in subset if unit.get("attemptedAt")]
        diagnostics.append({
            "id": source, "name": name, "kind": kind, "url": url, "note": note, "count": 0 if discovery else len(selected_rows),
            **({"candidateCount": len(selected_rows)} if discovery else {}),
            "status": ("unsupported" if not subset else "partial" if has_error and succeeded else
                       "failed" if has_error else "ok" if selected_rows else "empty"),
            "lastAttempt": max(attempts, default=None), "lastSuccess": max(succeeded, default=None),
            "checks": {day: ("partial" if counts["failed"] and counts["ok"] else "failed" if counts["failed"] else "ok")
                       for day, counts in sorted(checks.items()) if start.isoformat() <= day <= end.isoformat()},
            "errors": sorted({unit["error"] for unit in subset if unit.get("error")} |
                             ({"IncompleteDay"} if any(unit.get("partialCoverageSeconds") for unit in subset) else set())),
            "range": [min(dates), max(dates)] if dates else None,
            "channels": sorted({item["outlet"] for item in selected_rows if item.get("channel")}),
            "competitions": sorted({item["competition"] for item in selected_rows if item.get("competition")}),
        })

    # The publisher alone renews exact verified originals from real current
    # feed checks. The independent manual catalogue keeps its actual timestamps.
    bindings = units.get("verified:editorial", {}).get("evidenceBindings", {})
    rows = editorial_renewal.renew_rows(rows, bindings, now)
    rows = [r for r in rows if not misassigned_iplayer_extra(r)]
    combined = reconciled(public_epg.deduplicate(rows))
    classified = [sources.episode_credits(sport.classify(row), now) for row in combined]
    broadcasts = sport.reconcile_rugby(amended_overnight_sport(amended_films(classified, now), now))
    resolved = reviewed_slots(reconcile_tv(broadcasts, now), now)
    listings = reviewed_radio_revision(reviewed_transmissions(resolved, now), now)
    listings = reviewed_linear_listings(listings, now)
    return {
        "schemaVersion": 1, "market": "IE", "timezone": DUBLIN.key,
        "attemptedAt": iso(now), "lastSuccessful": max((row["lastSuccess"] for row in diagnostics if row["lastSuccess"] and row["id"] not in PUBLIC_DISCOVERY), default=None),
        "range": [start.isoformat(), end.isoformat()], "listings": listings, "sources": diagnostics,
        "streamingCoverage": {"services": RELEASE_SERVICES, "complete": False,
                              "byDate": streaming.coverage_by_platform(units, start, end, listings, RELEASE_SERVICES),
                              "filmCandidatesByDate": streaming.film_candidate_counts(units, start, end, listings)},
    }


PUBLIC_SOURCES = {liveradio.SOURCE, "tvmaze-ie", "tvmaze-gb", "tvmaze-web-ie", "verified", "rnz", "jolpica"} | public_epg.LISTING_SOURCES


def refresh(output, cache_dir, now, horizon, force, public=False):
    # Jobs are serialised by Actions or the standalone scheduler. Reject a
    # runner with an older clock before spending any of the feed budget.
    reference_path = cache_dir / "quality-reference.json"
    previous_reference = read_json(reference_path, None)
    if (previous_reference and previous_reference.get("distribution") == ("public" if public else "private")
            and previous_reference.get("at") and now < utc(previous_reference["at"])):
        LOG.error("A newer publication is already recorded")
        return 1
    today = now.astimezone(DUBLIN).date()
    start, end = today - timedelta(days=1), today + timedelta(days=horizon - 1)
    state_path = cache_dir / "units.json"
    cached_units = read_json(state_path, {})
    previous = {name: unit for name, unit in cached_units.items()
                if valid_cached_history(unit, now)} if isinstance(cached_units, dict) else {}
    if not isinstance(cached_units, dict) or len(previous) != len(cached_units):
        LOG.warning("Ignored malformed cached unit history")
    if public:
        # The reference migration must not reintroduce a mismatched EPG unit.
        previous = {name: unit for name, unit in previous.items()
                    if unit.get("source") not in public_epg.LISTING_SOURCES
                    or public_epg.valid_cached_epg_unit(name, unit)}
    cache = Cache(cache_dir, now)
    plan = list(jobs(cache, start, end, today, force))
    if public:
        plan = [job for job in plan if job.source in (PUBLIC_SOURCES | streaming.DISCOVERY_SOURCES) and job.name != "verified:extra"]
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
        futures = {pool.submit(run_job, job, previous.get(job.name, {}), now, force): job.name for job in plan}
        results = {futures[future]: future.result() for future in concurrent.futures.as_completed(futures)}
    editorial_unit = results.get("verified:editorial")
    restored = None
    ledger_path = cache_dir / "restored-editorial-ledger.json"
    if public and ledger_path.is_file():
        from scripts.editorial_ledger import validated
        restored = validated(json.loads(ledger_path.read_text()), now)
        if utc(restored["snapshot"]) > now:
            raise ValueError("restored ledger newer than refresh clock")
    if public and os.environ.get("GUIDE_AUTHORISED_EPG") == "1":
        # A reservation supplies no rows, no credentials and no proof of airing.
        originals = {(r["channel"], r["date"]) for r in (editorial_unit or {}).get("rows", [])
                     if not editorial_unit.get("error") and editorial_renewal.original(r)
                     and editorial_renewal.within_week(r, now)}
        protected = set()
        if restored:
            from scripts.editorial_ledger import protected_channels
            protected = protected_channels(restored, now)
        results.update(public_epg.units(cache, previous, now, today, horizon, force,
                                        originals=originals, protected=protected))
    if public and editorial_unit and not editorial_unit.get("error"):
        previous_bindings = previous.get("verified:editorial", {}).get("evidenceBindings", {})
        if restored:
            previous_bindings = {**previous_bindings, **restored["bindings"]}
            LOG.info("Restored %s durable editorial identities independently of cache",
                     len(restored["bindings"]))
        editorial_unit["evidenceBindings"] = editorial_renewal.capture_bindings(
            editorial_renewal.enriched_units(results, now), previous_bindings, now)
        LOG.info("Bound %s independently verified original transmissions to exact provider identities",
                 len(editorial_unit["evidenceBindings"]))
    document = published_snapshot(results, now, start, end)
    if public:
        document["distribution"] = "public"
        document["channelChecks"] = public_epg.channel_checks(results)
    if previous_reference is None and previous:
        # Upgrade from the old cache. Use its actual check time, never today's time.
        previous_snapshot = published_snapshot({k: v for k, v in previous.items()
                                                if not public or v.get("source") in PUBLIC_SOURCES and k != "verified:extra"}, now, start, end)
        if public:
            previous_snapshot["distribution"] = "public"
        if previous_snapshot["lastSuccessful"]:
            previous_reference = quality.reference(previous_snapshot, now)
            previous_reference["at"] = previous_snapshot["lastSuccessful"]
    document["quality"] = quality.assess(document, now, previous_reference)
    if document["quality"]["errors"]:
        LOG.error("Release rejected: %s", "; ".join(document["quality"]["errors"]))
        for loss in document["quality"]["degradedGroups"]:
            LOG.error("Coverage loss: %s", loss)
        # Do not replace either accepted reference or output on rejection.
        return 1
    quality.validate(document, now)
    if public:
        from scripts.publication_policy import check_public
        check_public(document)
    # The candidate queue lives outside site/ and is never part of PUBLIC_FILES.
    write_json(cache_dir / "streaming-candidates.json", streaming.candidate_report(results, start, end, document["listings"]))
    write_json(cache_dir / "film-release-candidates.json", streaming.film_candidate_report(results, start, end, document["listings"]))
    write_json(state_path, results)
    document["metadata"] = {"tmdb": tmdb.apply(document, cache_dir, now, today.isoformat(),
                                                site=DATA.parent, read_json=read_json, write_json=write_json)}
    LOG.info("TMDB metadata: %s", document["metadata"]["tmdb"])
    write_json(output, document)
    write_json(reference_path, quality.reference(document, now))
    cutoff = now.timestamp() - 3 * 86400
    for cached_path in (cache_dir / "http").glob("*.json"):
        if cached_path.stat().st_mtime < cutoff:
            cached_path.unlink(missing_ok=True)
    LOG.info("Published %s listings. Window %s to %s.", len(document["listings"]), *document["range"])
    return 0 if document["lastSuccessful"] else 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=DATA / "schedule.json")
    parser.add_argument("--cache", type=Path, default=ROOT / ".cache")
    parser.add_argument("--horizon", type=int, default=14, choices=range(1, 15))
    parser.add_argument("--force", action="store_true", help="Rerun checks while retaining conditional HTTP headers")
    parser.add_argument("--due", action="store_true", help="Run only around the configured Irish refresh hours")
    parser.add_argument("--public", action="store_true", help="Use the public edition’s approved sources")
    options = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    now = datetime.now(UTC)
    if options.due and now.astimezone(DUBLIN).hour not in {6, 9, 12, 15, 18, 21}:
        LOG.info("Outside the scheduled Irish refresh hours")
        return 0
    return refresh(options.output, options.cache, now, options.horizon, options.force, public=options.public)


if __name__ == "__main__":
    raise SystemExit(main())
