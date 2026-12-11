"""Synthetic TMDB API fixtures; no network access or real credential."""
from datetime import UTC, datetime, timedelta
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch
from urllib.error import HTTPError
import json
import os

from guide import tmdb

NOW = datetime(2026, 12, 11, 12, tzinfo=UTC)
DAY = '2026-12-11'
TOKEN = 'synthetic-test-secret-never-publish'
MOVIE = {'id': 42, 'title': 'Synthetic Film', 'release_date': '1998-06-01', 'adult': False,
         'runtime': 108, 'vote_average': 8.3, 'vote_count': 1234,
         'poster_path': '/example.jpg', 'genres': [{'name': 'Drama'}, {'name': 'Crime'}],
         'credits': {'cast': [{'name': 'Synthetic Actor'}], 'crew': [{'job': 'Director', 'name': 'Synthetic Director'}]},
         'external_ids': {'imdb_id': 'tt1234567'}, 'overview': 'Never export this spoiler.'}


def row(**extra):
    return {'date': DAY, 'status': 'confirmed', 'category': 'Films', 'title': 'Synthetic Film',
            'releaseYear': 1998, 'market': 'IE', 'channel': 'film4', 'source': 'verified', **extra}


class FakeClient:
    def __init__(self, *responses):
        self.responses = iter(responses)
        self.calls = 0
        self.routes = []

    def get(self, route, **params):
        self.calls += 1
        self.routes.append((route, params))
        value = next(self.responses)
        if isinstance(value, Exception):
            raise value
        return value


class TMDBTests(TestCase):
    def test_title_year_and_credits(self):
        client = FakeClient({'total_pages': 1, 'results': [MOVIE]}, MOVIE)
        actual = tmdb.resolve(client, tmdb.identity(row()), NOW)
        self.assertEqual(actual['id'], 42)
        self.assertEqual(actual['matchMethod'], 'exact-title-year')
        self.assertEqual(actual['runtime'], 108)
        self.assertEqual(actual['director'], 'Synthetic Director')
        self.assertEqual(actual['cast'], ['Synthetic Actor'])
        self.assertEqual(actual['voteCount'], 1234)
        self.assertNotIn('overview', actual)
        self.assertEqual(client.routes[0][1]['year'], 1998)

    def test_ambiguous_search_rejected(self):
        client = FakeClient({'total_pages': 1, 'results': [MOVIE, {**MOVIE, 'id': 43}]})
        self.assertIsNone(tmdb.resolve(client, tmdb.identity(row()), NOW))
        self.assertEqual(client.calls, 1)

    def test_incomplete_search_rejected(self):
        client = FakeClient({'total_pages': 2, 'results': [MOVIE]})
        self.assertIsNone(tmdb.resolve(client, tmdb.identity(row()), NOW))

    def test_remake_mismatch_rejected(self):
        client = FakeClient({'total_pages': 1, 'results': [MOVIE]}, {**MOVIE, 'release_date': '2026-01-01'})
        self.assertIsNone(tmdb.resolve(client, tmdb.identity(row()), NOW))

    def test_missing_original_year_and_id_rejected(self):
        self.assertIsNone(tmdb.identity(row(releaseYear=None)))
        self.assertIsNone(tmdb.identity(row(releaseYear=None, originalDate=DAY)))
        self.assertIsNone(tmdb.identity(row(stale=True)))
        self.assertIsNone(tmdb.identity(row(status='unverified')))
        self.assertIsNone(tmdb.identity(row(mediaType='tv')))

    def test_stable_id_and_title(self):
        client = FakeClient(MOVIE)
        result = tmdb.resolve(client, tmdb.identity(row(tmdbId=42, releaseYear=None)), NOW)
        self.assertEqual(result['matchMethod'], 'tmdb-id')
        self.assertEqual(client.calls, 1)
        self.assertIsNone(tmdb.resolve(FakeClient({**MOVIE, 'id': 50}), tmdb.identity(row(tmdbId=42)), NOW))

    def test_imdb_match_rechecked(self):
        client = FakeClient({'movie_results': [MOVIE]}, MOVIE)
        result = tmdb.resolve(client, tmdb.identity(row(imdbId='tt1234567')), NOW)
        self.assertEqual(result['matchMethod'], 'imdb-id')
        client = FakeClient({'movie_results': [MOVIE]}, {**MOVIE, 'external_ids': {'imdb_id': 'tt9999999'}})
        self.assertIsNone(tmdb.resolve(client, tmdb.identity(row(imdbId='tt1234567')), NOW))

    def test_tv_uses_series_year_not_episode_date(self):
        tv = {'id': 7, 'name': 'Synthetic Series', 'first_air_date': '2023-02-01', 'vote_count': 150,
              'vote_average': 8, 'external_ids': {'imdb_id': 'tt2222222'}}
        item = row(category='Streaming', title='Synthetic Series', mediaType='tv', releaseYear='2023-02-01', tmdbId=7)
        result = tmdb.resolve(FakeClient(tv), tmdb.identity(item), NOW)
        self.assertEqual((result['mediaType'], result['year']), ('tv', 2023))
        self.assertIsNone(result['runtime'])

    def test_cache_shared_by_airings_and_does_not_change_schedule(self):
        rows = [row(start='2026-12-11T19:00:00Z'), row(start='2026-12-11T22:00:00Z')]
        client = FakeClient({'total_pages': 1, 'results': [MOVIE]}, MOVIE)
        cache, report = tmdb.enrich(rows, {}, NOW, client, today=DAY)
        self.assertEqual((report['requests'], report['enrichedListings'], len(cache)), (2, 2, 1))
        self.assertEqual(rows[1]['start'], '2026-12-11T22:00:00Z')
        self.assertEqual(rows[0]['market'], 'IE')
        self.assertEqual(rows[0]['source'], 'verified')
        _, report = tmdb.enrich([row()], cache, NOW + timedelta(hours=3), FakeClient(), today=DAY)
        self.assertEqual((report['requests'], report['enrichedListings']), (0, 1))

    def test_rate_limit_stops_batch_and_preserves_rows(self):
        rows = [row(), row(title='Synthetic Second')]
        client = FakeClient(tmdb.StopRequests('HTTP 429'))
        _, report = tmdb.enrich(rows, {}, NOW, client, today=DAY)
        self.assertEqual(report['status'], 'partial')
        self.assertEqual(report['requests'], 1)
        self.assertFalse(any('tmdb' in item for item in rows))

    def test_invalid_poster_not_propagated(self):
        result = tmdb.resolve(FakeClient({**MOVIE, 'poster_path': 'https://other.invalid/poster.jpg'}),
                              tmdb.identity(row(tmdbId=42)), NOW)
        self.assertIsNone(result['posterPath'])

    def test_missing_logo_and_opt_in_gate(self):
        with TemporaryDirectory() as tmp:
            with patch.dict(os.environ, {'TMDB_METADATA_ENABLED': '0', 'TMDB_READ_ACCESS_TOKEN': TOKEN}):
                report = tmdb.apply({'listings': [row()]}, Path(tmp), NOW, DAY, site=tmp, read_json=None, write_json=None)
                self.assertEqual(report['status'], 'disabled')
            with patch.dict(os.environ, {'TMDB_METADATA_ENABLED': '1', 'TMDB_READ_ACCESS_TOKEN': TOKEN}):
                report = tmdb.apply({'listings': [row()]}, Path(tmp), NOW, DAY, site=tmp, read_json=None, write_json=None)
                self.assertIn('logo', report['reason'])

    def test_client_header_no_token_in_url_and_budget(self):
        class Response(BytesIO):
            def geturl(self):
                return 'https://api.themoviedb.org/3/movie/42'
        class Opener:
            def open(self, request, timeout):
                self.request = request
                return Response(json.dumps(MOVIE).encode())
        opener = Opener()
        client = tmdb.Client(TOKEN, limit=1, opener=opener)
        self.assertEqual(client.get('/movie/42')['id'], 42)
        self.assertEqual(opener.request.get_header('Authorization'), 'Bearer ' + TOKEN)
        self.assertNotIn(TOKEN, opener.request.full_url)
        with self.assertRaises(tmdb.StopRequests):
            client.get('/movie/42')
        with self.assertRaises(ValueError):
            client.get('https://untrusted.invalid/movie/42')

    def test_client_does_not_expose_http_exception_body(self):
        class Opener:
            def open(self, req, timeout):
                raise HTTPError(req.full_url, 401, TOKEN, {}, None)
        with self.assertRaisesRegex(tmdb.StopRequests, '^HTTP 401$'):
            tmdb.Client(TOKEN, opener=Opener()).get('/movie/42')

    def test_client_rejects_credential_echo(self):
        class Response(BytesIO):
            def geturl(self):
                return 'https://api.themoviedb.org/3/movie/42'
        class Opener:
            def open(self, req, timeout):
                return Response(json.dumps({'unexpected': TOKEN}).encode())
        with self.assertRaisesRegex(tmdb.StopRequests, 'credential echo'):
            tmdb.Client(TOKEN, opener=Opener()).get('/movie/42')
