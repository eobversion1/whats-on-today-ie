"""Synthetic end-to-end publication rejection tests; no restricted source data or requests."""
from datetime import datetime, UTC, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import json
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from guide.model import listing
from guide.refresh import published_snapshot
from guide.config import DUBLIN
from scripts import build as builder


def main():
    now = datetime.now(UTC)
    day = (now+timedelta(minutes=30)).astimezone(DUBLIN).date()
    stamp = now.isoformat()
    allowed = listing('Synthetic authorised listing', 'TV', 'tvmaze-ie', 'https://example.test/allowed',
                      start=(now+timedelta(minutes=30)).isoformat(), channel='rte-one')
    data = published_snapshot({'test': {'source': 'tvmaze-ie', 'day': day.isoformat(), 'rows': [allowed],
                                         'attemptedAt': stamp, 'succeededAt': stamp}}, now, day, day)
    data['distribution'] = 'public'
    with TemporaryDirectory() as temp:
        temp = Path(temp)
        site, dist, edition = temp/'site', temp/'dist', temp/'edition'
        shutil.copytree(ROOT/'site', site, ignore=shutil.ignore_patterns('schedule.json', 'private-profile.json', 'tmdb-logo.png'))
        schedule = site/'data/schedule.json'
        schedule.write_text(json.dumps(data))
        validate = [sys.executable, str(ROOT/'scripts/check_publication.py'), str(schedule)]
        cmd = ['node', str(ROOT/'scripts/github_edition.mjs'), str(dist), str(edition),
               'ireland-guide-1-1.html', 'example/synthetic-guide']
        with patch.multiple(builder, ROOT=temp, SITE=site, DIST=dist):
            subprocess.run(validate, check=True)
            builder.build(None, public=True)
            subprocess.run(cmd, check=True)
            print('PASS: clean public Pages build and portable edition still work.')
            rejected_quality = {**data, 'quality': {'status': 'rejected'}}
            schedule.write_text(json.dumps(rejected_quality))
            assert subprocess.run(validate, capture_output=True).returncode != 0
            try:
                builder.build(None, public=True)
            except ValueError as exc:
                assert 'Refresh rejected' in str(exc)
            else:
                raise AssertionError('Pages accepted rejected quality status')
            (dist/'data/schedule.json').write_text(json.dumps(rejected_quality))
            assert subprocess.run(cmd, capture_output=True).returncode != 0
            print('PASS: validator, Pages and portable edition reject an explicitly failed quality gate.')

            blocked = {**allowed, 'id': 'synthetic-restricted', 'source': 'sky-epg', 'publicationEligible': False}
            bbc = {**blocked, 'source': 'bbc-rms', 'id': 'synthetic-bbc'}
            film = {**blocked, 'source': 'film-calendar', 'id': 'synthetic-film-calendar'}
            cases = [('private payload on otherwise permitted row', [{**allowed, 'privateProfile': {'marker': 'SYNTHETIC_PRIVATE_NEVER_PUBLISH'}}]),
                     ('nested private payload', [{**allowed, 'corroboration': [{'source': allowed['source'], 'url': allowed['url'], 'rawResponse': 'SYNTHETIC_PRIVATE_NEVER_PUBLISH'}]}]),
                     ('top-level Film Calendar row', [allowed, film]),
                     ('nested Film Calendar corroboration', [{**allowed, 'corroboration': [film]}]),
                     ('nested Film Calendar alternative', [{**allowed, 'alternatives': [film]}]),
                     ('top-level Sky row', [allowed, blocked]),
                     ('top-level BBC row', [allowed, bbc]),
                     ('nested BBC corroboration', [{**allowed, 'corroboration': [bbc]}]),
                     ('nested BBC alternative', [{**allowed, 'alternatives': [bbc]}]),
                     ('nested corroboration', [{**allowed, 'corroboration': [blocked]}]),
                     ('nested alternative', [{**allowed, 'alternatives': [blocked]}]),
                     ('missing alternative provenance', [{**allowed, 'alternatives': [{'url':'https://example.test/missing'}]}]),
                     ('explicitly blocked authorised-source row', [{**allowed, 'publicationEligible': False}])]
            documents = [(label, {**data, 'listings': rows}) for label, rows in cases]
            for label, ident, fields in [
                ('unsupported provider with populated diagnostics', 'xmltv', {'channels':['Synthetic private lineup']}),
                ('discovery diagnostics with candidate records', 'tvmaze-web-global', {'rows':[{'title':'Synthetic candidate'}]}),
            ]:
                sources = [{**s, **fields} if s['id'] == ident else s for s in data['sources']]
                documents.append((label, {**data, 'sources':sources}))
            from guide.quality import SLOT_REASONS
            valid_counts = dict.fromkeys(SLOT_REASONS, 0)
            for label, counts, total in [
                ("unexpected conflict reason", {**valid_counts, "rawTitle": 1}, 1),
                ("raw conflict payload", {**valid_counts, "insufficient-identity": ["private title"]}, 1),
                ("negative conflict count", {**valid_counts, "insufficient-identity": -1}, -1),
                ("boolean conflict count", {**valid_counts, "insufficient-identity": True}, 1),
                ("inconsistent conflict total", valid_counts, 1),
            ]:
                documents.append((label, {**data, "quality": {"status": "accepted",
                    "audit": {"startConflicts": total, "startConflictReasons": counts}}}))
            for label, document in documents:
                schedule.write_text(json.dumps(document))
                assert subprocess.run(validate, capture_output=True).returncode != 0, label
                try:
                    builder.build(None, public=True)
                except ValueError:
                    pass
                else:
                    raise AssertionError(f'Pages accepted {label}')
                (dist/'data/schedule.json').write_text(json.dumps(document))
                assert subprocess.run(cmd, capture_output=True).returncode != 0, label
                print(f'PASS: validator, Pages and portable edition reject {label}.')


if __name__ == '__main__':
    main()
