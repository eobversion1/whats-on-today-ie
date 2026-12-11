"""Local synthetic publication test: never uses real TMDB data, logo or credentials."""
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
    record = listing('Synthetic Film', 'Films', 'tvmaze-gb', 'https://example.test/fixture',
                     start=(now+timedelta(minutes=30)).isoformat(), channel='film4', releaseYear=1998)
    publication = published_snapshot({'test': {'source': 'tvmaze-gb', 'day': day.isoformat(), 'rows': [record],
                                                 'attemptedAt': stamp, 'succeededAt': stamp}}, now, day, day)
    publication['distribution'] = 'public'
    publication['listings'][0]['tmdb'] = {'id': 42, 'mediaType': 'movie', 'year': 1998, 'rating': 8.3,
        'voteCount': 1234, 'genres': ['Drama', 'Crime'], 'cast': ['Synthetic Actor'], 'director': 'Synthetic Director',
        'url': 'https://www.themoviedb.org/movie/42', 'checkedAt': stamp}
    publication['metadata'] = {'tmdb': {'status': 'ok', 'enrichedListings': 1}}
    with TemporaryDirectory() as temp:
        temp = Path(temp)
        site, dist, edition = temp/'site', temp/'dist', temp/'edition'
        shutil.copytree(ROOT/'site', site, ignore=shutil.ignore_patterns('schedule.json', 'private-profile.json', 'tmdb-logo.png'))
        (site/'data/schedule.json').write_text(json.dumps(publication))
        with patch.multiple(builder, ROOT=temp, SITE=site, DIST=dist):
            try:
                builder.build(None, public=True)
            except ValueError as exc:
                assert 'attribution logo' in str(exc)
            else:
                raise AssertionError('Public build published metadata without attribution asset')
            # Synthetic stand-in ONLY: a real deployment requires the approved original logo.
            shutil.copyfile(site/'icon-192.png', site/'tmdb-logo.png')
            builder.build(None, public=True)
            assert (dist/'tmdb-logo.png').is_file()
            cmd = ['node', str(ROOT/'scripts/github_edition.mjs'), str(dist), str(edition),
                   'ireland-guide-1-1.html', 'example/synthetic-guide']
            subprocess.run(cmd, check=True)
            html = (edition/'ireland-guide-1-1.html').read_text()
            assert 'const tmdbLogo = "data:image/png;base64,' in html
            assert 'This product uses the TMDB API but is not endorsed or certified by TMDB.' in html
            assert 'Synthetic Director' in html and 'Synthetic Actor' in html
            assert 'This product uses the TMDB API' in (edition/'notes.md').read_text()
            assert 'synthetic-test-secret-never-publish' not in html
            assert not list(dist.rglob('*metadata.json'))
            (dist/'tmdb-logo.png').unlink()
            failed = subprocess.run(cmd, capture_output=True, text=True)
            assert failed.returncode != 0
            print('PASS: public and portable metadata publication requires logo; approved-asset mechanism tested with synthetic PNG stand-in, offline embedding and notice verified.')
            publication['listings'][0].pop('tmdb')
            (site/'data/schedule.json').write_text(json.dumps(publication))
            (site/'tmdb-logo.png').unlink()
            builder.build(None, public=True)
            subprocess.run(cmd, check=True)
            assert not (dist/'tmdb-logo.png').exists()
            print('PASS: disabled metadata does not require logo, leaves ordinary publication working.')


if __name__ == '__main__':
    main()
