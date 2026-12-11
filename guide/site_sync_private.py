"""Refresh an independently verified owner-private Site; never publish to Pages."""
import argparse
import json
import logging
import sys
import tempfile
from datetime import UTC, datetime
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import Request, build_opener

from . import quality, refresh
from .private_refresh import NoRedirect, private_refresh

MAX_BYTES = 8 * 1024 * 1024


def sync(settings, *, opener=None, updater=private_refresh, now=None):
    if settings.get('ownerOnlyVerified') is not True:
        raise ValueError('Verify the live Site audience is owner-only before running')
    parts = urlsplit(settings['url'])
    if (parts.scheme != 'https' or not parts.hostname or not parts.hostname.endswith('.chatgpt.site')
            or parts.username or parts.password or parts.port or parts.query or parts.fragment
            or parts.path not in ('', '/')):
        raise ValueError('Expected the verified owner-private Site origin')
    token = settings['token']
    if not isinstance(token, str) or not token or '\n' in token or '\r' in token:
        raise ValueError('Missing Site service credential')
    origin = f'https://{parts.hostname}'
    opener = opener or build_opener(NoRedirect())
    now = now or datetime.now(UTC)

    def remote(path, payload=None):
        data = json.dumps(payload, ensure_ascii=False, separators=(',', ':')).encode() if payload is not None else None
        if data is not None and len(data) > MAX_BYTES:
            raise ValueError('Private snapshot exceeds host limit; previous publication retained')
        request = Request(origin + path, data=data, headers={'OAI-Sites-Authorization': f'Bearer {token}',
                          'Content-Type': 'application/json'})
        with opener.open(request, timeout=60) as response:
            if response.geturl() != origin + path:
                raise ValueError('Unexpected Site redirect')
            body = response.read(MAX_BYTES + 1)
            if len(body) > MAX_BYTES:
                raise ValueError('Site response exceeds host limit')
            return json.loads(body)

    previous = remote('/data/schedule.json')
    units = remote('/api/cache')
    if not isinstance(units, dict) or previous.get('schemaVersion') != 1 or previous.get('market') != 'IE':
        raise ValueError('Invalid existing private snapshot or cache')
    # The old Site's snapshot predates the explicit distribution field.
    if previous.get('distribution') == 'public':
        raise ValueError('Refusing to overwrite a public snapshot')
    with tempfile.TemporaryDirectory(prefix='private-guide-') as directory:
        workspace = Path(directory)
        refresh.write_json(workspace/'cache/units.json', units)
        if previous.get('lastSuccessful'):
            prior = {**previous, 'distribution': 'private'}
            ref = quality.reference(prior, now)
            ref['at'] = previous['lastSuccessful']
            refresh.write_json(workspace/'cache/quality-reference.json', ref)
        # Begin with a three-day window to fit the existing Site's 8 MiB request cap.
        if updater(workspace, now, horizon=3, budget=100,
                   enabled=('sky', 'bbc', 'film', 'virgin')) != 0:
            raise RuntimeError('Refresh quality gate rejected new private snapshot')
        schedule = refresh.read_json(workspace/'site/data/schedule.json', {})
        if schedule.get('distribution') != 'private':
            raise ValueError('Expected private snapshot')
        quality.validate(schedule, now)
        if not any(r.get('privateSchedule') and not r.get('stale') for r in schedule['listings']):
            raise RuntimeError('No fresh Sky or BBC schedules; previous Site retained')
        payload = {'schedule': schedule, 'units': refresh.read_json(workspace/'cache/units.json', {})}
        result = remote('/api/schedule', payload)
        health = remote('/api/health')
        stored = remote('/data/schedule.json')
        if (result.get('attemptedAt') != schedule['attemptedAt'] or
                health.get('attemptedAt') != schedule['attemptedAt'] or not health.get('persisted') or
                stored.get('distribution') != 'private' or stored.get('attemptedAt') != schedule['attemptedAt'] or
                len(stored.get('listings', [])) != len(schedule['listings'])):
            raise RuntimeError('Private publication readback failed')
        return {'persisted': True, 'attemptedAt': schedule['attemptedAt'], 'count': len(schedule['listings']),
                'privateCoverage': schedule.get('privateCoverage'),
                'sources': [{'id': s['id'], 'count': s['count'], 'status': s['status']} for s in schedule['sources']]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--stdin', action='store_true', required=True)
    parser.parse_args()
    logging.basicConfig(level=logging.INFO, format='%(levelname)s %(message)s')
    try:
        result = sync(json.loads(sys.stdin.readline()))
        print(json.dumps(result, ensure_ascii=False))
        return 0
    except (OSError, ValueError, RuntimeError, KeyError, TypeError) as error:
        # Never echo credential-bearing request objects or arbitrary response bodies.
        print(f'Private Site refresh failed: {type(error).__name__} {getattr(error, "code", "")}', file=sys.stderr)
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
