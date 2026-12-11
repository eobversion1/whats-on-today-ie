"""Owner-only refresh: personal-use sources never enter the public refresh plan.

Run only where the owner has authorisation for automated personal retrieval.
The workspace must be outside the source checkout. Serve only on loopback or
an independently authenticated owner-only host. No upload or deployment here.
"""
import argparse
import concurrent.futures
import json
import logging
import os
import shutil
import time
from datetime import UTC, datetime, timedelta
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

from . import bbc_rms, film_calendar, quality, refresh, sky_epg, streaming
from .config import CHANNELS, DATA, DUBLIN, ROOT
from .model import iso, utc
from scripts.build import PUBLIC_FILES

LOG = logging.getLogger('guide.private')
FILM_URL = 'https://filmcalendar.app/api/calendar?region=IE&type=all'
CATALOG = {
    sky_epg.SOURCE: ('Sky schedules (personal use)', 'Linear TV / Sport / Radio', sky_epg.ROOT,
                     'Provider schedule, not an independent entitlement or live-event check.'),
    bbc_rms.SOURCE: ('BBC Radio 3 schedules (personal use)', 'Radio', bbc_rms.ROOT,
                     'Programme schedule only; Irish listening access is not established by this feed.'),
    film_calendar.SOURCE: ('Film Calendar Ireland (personal discovery)', 'Streaming discovery', FILM_URL,
                           'Candidate dates only; Irish platform and subscription availability unverified.'),
}
HOSTS = {'awk.epgsky.com', 'rms.api.bbc.co.uk', 'filmcalendar.app'}
DISCOVERY = streaming.DISCOVERY_SOURCES | {film_calendar.SOURCE}


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


class Deferred(ValueError):
    pass


class PrivateFetcher:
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
            raise ValueError('Unexpected private source URL')
        if self.requests >= self.budget or parts.netloc in self.blocked:
            raise Deferred('Request budget or provider pause')
        if self.last is not None:
            time.sleep(max(0, self.interval - (time.monotonic() - self.last)))
        self.last = time.monotonic()
        self.requests += 1
        try:
            request = Request(url, headers={'User-Agent': refresh.AGENT,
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


def schedule_row(row):
    """Promote validated provider timing, never a playback or redistributable claim."""
    if row.get('source') not in {sky_epg.SOURCE, bbc_rms.SOURCE} or row.get('publicationEligible') is not False:
        raise ValueError('Expected personal schedule provenance')
    _, access, market, _ = CHANNELS[row['channel']]
    if row['source'] == sky_epg.SOURCE and row['scheduleRegion'] == 'IE':
        market = 'IE'  # Irish regional service identity, not entitlement.
    return {**row, 'status': 'confirmed', 'market': market, 'access': access,
            'privateSchedule': True, 'scheduleEvidence': 'Provider schedule; viewing access may vary',
            'publicationEligible': False}


def planned_jobs(fetch, today, horizon, enabled):
    """Near-term priority, then later dates; directory identity checked once per run."""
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
            raise ValueError('Service absent or identity changed')
        compact = day.replace('-', '')
        rows = sky_epg.parse_schedule(json.loads(fetch(f'{sky_epg.ROOT}/schedule/{compact}/{sid}')),
                                      service=service, requested_day=compact)
        coverage = sky_epg.coverage(rows, requested_day=compact)
        if coverage['gapSeconds'] or coverage['overlapSeconds']:
            raise ValueError('Incomplete or overlapping Sky schedule day')
        return [schedule_row(row) for row in rows if row['date'] <= day and
                utc(row['end']).astimezone(DUBLIN).date().isoformat() >= day]

    def bbc_day(service, day):
        rows = bbc_rms.parse_schedule(json.loads(fetch(f'{bbc_rms.ROOT}/{service}/{day}')),
                                      service_id=service, requested_day=day)
        coverage = bbc_rms.coverage(rows, requested_day=day)
        if coverage['gapSeconds'] or coverage['overlapSeconds']:
            raise ValueError('Incomplete or overlapping BBC schedule day')
        return [schedule_row(row) for row in rows if row['date'] <= day and
                utc(row['end']).astimezone(DUBLIN).date().isoformat() >= day]

    # Calendar first, so an exhausted Sky budget cannot starve independent discovery.
    if 'film' in enabled:
        def calendar():
            rows = film_calendar.parse_calendar(fetch(FILM_URL))
            return film_calendar.digital_candidates(rows, start=today.isoformat(),
                end=(today + timedelta(days=horizon-1)).isoformat())
        yield refresh.Job('film-calendar:IE', film_calendar.SOURCE, None, 12, calendar)
    for offset in range(horizon):
        day = (today + timedelta(days=offset)).isoformat()
        ttl = 6 if offset == 0 else 12 if offset == 1 else 24
        if 'bbc' in enabled:
            for service in bbc_rms.SERVICES:
                yield refresh.Job(f'bbc:{service}:{day}', bbc_rms.SOURCE, day, ttl,
                                  lambda s=service,d=day: bbc_day(s,d), False)
        if 'sky' in enabled:
            for region, seeds in sky_epg.SEEDS.items():
                for sid, (channel, _, _) in seeds.items():
                    # Radio 3 is supplied by the dedicated BBC adapter when selected.
                    if channel == 'bbc-radio-3' and 'bbc' in enabled:
                        continue
                    yield refresh.Job(f'sky:{region}:{sid}:{day}', sky_epg.SOURCE, day, ttl,
                                      lambda r=region,s=sid,d=day: sky_day(r,s,d), False)


def workspace_path(path):
    path = path.expanduser().resolve()
    if path == ROOT or ROOT in path.parents or path in ROOT.parents:
        raise ValueError('Private workspace must be outside the repository')
    path.mkdir(parents=True, mode=0o700, exist_ok=True)
    if os.name == 'posix' and (path.stat().st_mode & 0o077 or path.stat().st_uid != os.getuid()):
        raise ValueError('Private workspace must be owned by you and mode 0700')
    return path


def private_refresh(workspace, now, *, horizon=7, budget=100, enabled=('sky','bbc','film'),
                    force=False, fetch=None, include_base=True):
    if not 1 <= horizon <= 7 or not set(enabled) <= {'sky','bbc','film','virgin'} or not enabled or ('virgin' in enabled and not include_base):
        raise ValueError('Invalid private source selection or horizon')
    workspace = workspace_path(workspace)
    cache = workspace / 'cache'
    cache.mkdir(mode=0o700, exist_ok=True)
    if cache.is_symlink() or (workspace/'site').is_symlink():
        raise ValueError('Private workspace must not redirect to another directory')
    today = now.astimezone(DUBLIN).date()
    start, end = today-timedelta(days=1), today+timedelta(days=horizon-1)
    previous = refresh.read_json(cache/'units.json', {})
    if not isinstance(previous, dict):
        previous = {}
    fetch = fetch if fetch is not None else PrivateFetcher(budget)
    plan = list(planned_jobs(fetch, today, horizon, enabled))
    results = {}
    # Retain today's preceding civil-day rows from the rolling cache. This is
    # display history only, not a new verification or request.
    for name, unit in previous.items():
        if unit.get('day') == start.isoformat() and unit.get('source') in CATALOG:
            if (unit['source'] == sky_epg.SOURCE and 'sky' in enabled or
                    unit['source'] == bbc_rms.SOURCE and 'bbc' in enabled):
                results[name] = unit
    # Run private requests sequentially; a failed check leaves its last good unit stale.
    for job in plan:
        old = previous.get(job.name, {})
        good = old.get('succeededAt')
        due = force or old.get('error') or not good or now - utc(good) >= timedelta(hours=job.ttl) or now < utc(good)
        if due and isinstance(fetch, PrivateFetcher) and fetch.requests >= fetch.budget:
            results[job.name] = {**old, 'source': job.source, 'day': job.day, 'error': 'Request budget deferred'}
            continue
        results[job.name] = refresh.run_job(job, old, now, force)
    if include_base:
        if 'virgin' in enabled:
            os.environ['GUIDE_PRIVATE_VIRGIN'] = '1'
        base_cache = refresh.Cache(cache/'base', now)
        # Publicly eligible sources plus the existing opt-in Virgin adapter.
        base_plan = [job for job in refresh.jobs(base_cache, start, end, today, force)
                     if (job.source in (refresh.PUBLIC_SOURCES | streaming.DISCOVERY_SOURCES)
                         and job.name != 'verified:extra') or (job.source == 'virgin' and 'virgin' in enabled)]
        with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
            futures = {pool.submit(refresh.run_job, job, previous.get(job.name, {}), now, force): job.name
                       for job in base_plan}
            results.update({futures[f]: f.result() for f in concurrent.futures.as_completed(futures)})
    document = refresh.published_snapshot(results, now, start, end,
        catalog={**refresh.SOURCES, **CATALOG}, private=True, discovery_sources=DISCOVERY)
    document['distribution'] = 'private'
    # Explicit coverage denominator per expected day; no claim of complete lineup.
    checks = {}
    for job in plan:
        if job.day:
            cell = checks.setdefault(job.day, {'planned': 0, 'freshComplete': 0, 'failedOrDeferred': 0})
            cell['planned'] += 1
            unit = results[job.name]
            if unit.get('error') or not unit.get('succeededAt'):
                cell['failedOrDeferred'] += 1
            else:
                cell['freshComplete'] += 1
    document['privateCoverage'] = {'days': checks, 'scope': 'Selected regional services, not every Irish channel'}
    previous_reference = refresh.read_json(cache/'quality-reference.json', None)
    document['quality'] = quality.assess(document, now, previous_reference)
    if document['quality']['errors']:
        LOG.error('Private release rejected: %s', '; '.join(document['quality']['errors']))
        return 1
    quality.validate(document, now)
    # Only explicit static app assets. No private inputs in site/ under the repo.
    site = workspace/'site'
    for name in PUBLIC_FILES:
        if name == 'data/schedule.json':
            continue
        target = site/name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(DATA.parent/name, target)
    film_unit = results.get('film-calendar:IE', {})
    refresh.write_json(cache/'film-candidates.json', {
        'checkedAt': film_unit.get('succeededAt'), 'error': film_unit.get('error'),
        'candidates': [row for row in film_unit.get('rows', []) if today.isoformat() <= row['date'] <= end.isoformat()]})
    refresh.write_json(cache/'streaming-candidates.json', streaming.candidate_report(results, start, end, document['listings']))
    refresh.write_json(cache/'units.json', results)
    refresh.write_json(site/'data/schedule.json', document)
    refresh.write_json(cache/'quality-reference.json', quality.reference(document, now))
    LOG.info('Private edition: %s listings. Coverage: %s', len(document['listings']), checks)
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--workspace', type=Path, required=True)
    parser.add_argument('--personal-use-authorised', action='store_true', required=True)
    parser.add_argument('--sources', default='sky,bbc,film')
    parser.add_argument('--horizon', type=int, default=7, choices=range(1,8))
    parser.add_argument('--budget', type=int, default=100, choices=range(1,121))
    parser.add_argument('--force', action='store_true')
    parser.add_argument('--no-base', action='store_true', help='Skip supplementary public feeds')
    options = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format='%(levelname)s %(message)s')
    enabled = tuple(options.sources.split(','))
    if 'virgin' in enabled:
        os.environ['GUIDE_PRIVATE_VIRGIN'] = '1'
    return private_refresh(options.workspace, datetime.now(UTC), horizon=options.horizon,
        budget=options.budget, enabled=enabled, force=options.force, include_base=not options.no_base)


if __name__ == '__main__':
    raise SystemExit(main())
