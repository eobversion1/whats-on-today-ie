"""Optional, bounded build-time TMDB enrichment; never supplies schedule/rights facts."""
import json
import logging
import os
import re
import time
from datetime import timedelta
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import HTTPRedirectHandler, Request, build_opener

from .config import key
from .model import iso, utc

LOG = logging.getLogger('guide.tmdb')
API = 'https://api.themoviedb.org/3'
NOTICE = 'This product uses the TMDB API but is not endorsed or certified by TMDB.'
LOGO = 'tmdb-logo.png'
PNG = b'\x89PNG\r\n\x1a\n'


class StopRequests(Exception):
    """Stop a batch without affecting schedule publication."""


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None  # Bearer token must not follow redirects.


def approved_logo(site):
    try:
        logo = Path(site) / LOGO
        return logo.is_file() and 8 < logo.stat().st_size <= 512 * 1024 and logo.read_bytes().startswith(PNG)
    except OSError:
        return False


class Client:
    def __init__(self, token, *, limit=24, seconds=60, opener=None):
        if not token or any(c.isspace() for c in token):
            raise ValueError('Missing or malformed TMDB credential')
        self._token = token
        self.limit = limit
        self.deadline = time.monotonic() + seconds
        self.calls = 0
        self.opener = opener or build_opener(NoRedirect())

    def get(self, route, **params):
        if not re.fullmatch(r'/(?:search/(?:movie|tv)|(?:movie|tv)/[1-9]\d*|find/tt\d+)', route):
            raise ValueError('Unexpected TMDB route')
        remaining = self.deadline - time.monotonic()
        if self.calls >= self.limit or remaining < 1:
            raise StopRequests('budget')
        self.calls += 1
        url = API + route + ('?' + urlencode(params) if params else '')
        if self._token in url:
            raise StopRequests('unexpected credential in query')
        req = Request(url, headers={
            'Authorization': 'Bearer ' + self._token, 'Accept': 'application/json'})
        try:
            with self.opener.open(req, timeout=min(6, remaining)) as resp:
                if resp.geturl() != req.full_url:
                    raise StopRequests('redirect')
                raw = resp.read(2 * 1024 * 1024 + 1)
                if len(raw) > 2 * 1024 * 1024:
                    raise StopRequests('oversized response')
                data = json.loads(raw)
                if not isinstance(data, dict):
                    raise StopRequests('invalid response')
                if self._token in json.dumps(data, ensure_ascii=False):
                    raise StopRequests('unexpected credential echo')
                return data
        except HTTPError as exc:
            if exc.code == 404:
                return {}
            raise StopRequests(f'HTTP {exc.code}') from None
        except (OSError, URLError, ValueError, TypeError):
            raise StopRequests('network or response error') from None


def integer(value):
    return value if type(value) is int and value > 0 else None


def year_of(value):
    if type(value) is int and 1870 <= value <= 2200:
        return value
    if isinstance(value, str) and re.match(r'^\d{4}(?:-|$)', value):
        year = int(value[:4])
        return year if 1870 <= year <= 2200 else None
    return None


def identity(row):
    """Only explicit media type, stable IDs or a known original release year qualify."""
    if row.get('status') != 'confirmed' or row.get('stale'):
        return None
    category = row.get('category')
    kind = row.get('mediaType')
    if category == 'Films':
        if kind == 'tv':
            return None
        kind = 'movie'
    elif category == 'Streaming' and kind not in {'movie', 'tv'}:
        kind = 'tv' if str(row.get('seriesId') or '').startswith('tvmaze:show:') else None
    elif category not in {'TV', 'Streaming'}:
        return None
    if kind not in {'movie', 'tv'}:
        return None
    title = row.get('title')
    if not isinstance(title, str) or not key(title):
        return None
    # Never infer the original year from a broadcast date or a title-only editorial record.
    year = year_of(row.get('releaseYear'))
    imdb = row.get('imdbId')
    imdb = imdb if isinstance(imdb, str) and re.fullmatch(r'tt\d{5,12}', imdb) else None
    tmdb = integer(row.get('tmdbId'))
    if not (year or imdb or tmdb):
        return None
    return kind, title, year, imdb, tmdb


def matches(obj, kind, title, year=None):
    if not isinstance(obj, dict) or obj.get('adult') is True or not integer(obj.get('id')):
        return False
    names = ('title', 'original_title') if kind == 'movie' else ('name', 'original_name')
    if not any(isinstance(obj.get(n), str) and key(obj[n]) == key(title) for n in names):
        return False
    date_field = 'release_date' if kind == 'movie' else 'first_air_date'
    return year is None or year_of(obj.get(date_field)) == year


def text(value, limit=160):
    return ' '.join(value.split())[:limit] if isinstance(value, str) else ''


def names(values, limit):
    if not isinstance(values, list):
        return []
    return list(dict.fromkeys(text(v.get('name')) for v in values if isinstance(v, dict) and text(v.get('name'))))[:limit]


def resolve(client, ident, now):
    kind, title, year, imdb, tmdb = ident
    if tmdb:
        mid = tmdb
        method = 'tmdb-id'
    elif imdb:
        found = client.get('/find/' + imdb, external_source='imdb_id')
        results = found.get('movie_results' if kind == 'movie' else 'tv_results', [])
        hits = [v for v in results if matches(v, kind, title, year)]
        if len(hits) != 1:
            return None
        mid = hits[0]['id']
        method = 'imdb-id'
    else:
        result = client.get('/search/' + kind, query=title, include_adult='false',
                            **{('year' if kind == 'movie' else 'first_air_date_year'): year})
        # Do not pick a popular result from a truncated/ambiguous search.
        if result.get('total_pages') != 1:
            return None
        hits = [v for v in result.get('results', []) if matches(v, kind, title, year)]
        if len(hits) != 1:
            return None
        mid = hits[0]['id']
        method = 'exact-title-year'
    data = client.get(f'/{kind}/{mid}', append_to_response='credits,external_ids')
    if data.get('id') != mid or not matches(data, kind, title, year):
        return None
    if imdb and (data.get('external_ids') or {}).get('imdb_id') != imdb:
        return None
    credits = data.get('credits') or {}
    directors = names([v for v in credits.get('crew', []) if isinstance(v, dict) and v.get('job') == 'Director'], 3) if kind == 'movie' else []
    cast = names(credits.get('cast'), 5)
    rating = data.get('vote_average')
    rating = rating if type(rating) in {int, float} and 0 <= rating <= 10 else None
    votes = integer(data.get('vote_count')) or 0
    poster = data.get('poster_path')
    # Retain only a validated relative path; no images are fetched or displayed in this increment.
    poster = poster if isinstance(poster, str) and re.fullmatch(r'/[A-Za-z0-9_-]+\.(?:jpg|jpeg|png)', poster) else None
    return {'id': mid, 'mediaType': kind, 'url': f'https://www.themoviedb.org/{kind}/{mid}',
            'year': year_of(data.get('release_date' if kind == 'movie' else 'first_air_date')),
            'runtime': integer(data.get('runtime')) if kind == 'movie' else None,
            'director': ', '.join(directors) or None, 'cast': cast, 'genres': names(data.get('genres'), 12),
            'rating': rating if votes else None, 'voteCount': votes, 'posterPath': poster,
            'matchMethod': method, 'checkedAt': iso(now)}


# Cached metadata is untrusted input too. Reuse only the exact resolver schema.
METADATA_FIELDS = frozenset({"id", "mediaType", "url", "year", "runtime", "director",
    "cast", "genres", "rating", "voteCount", "posterPath", "matchMethod", "checkedAt"})


def valid_metadata(data, now):
    if not isinstance(data, dict) or set(data) != METADATA_FIELDS:
        return False
    kind, mid = data["mediaType"], data["id"]
    if kind not in ("movie", "tv") or not integer(mid):
        return False
    if data["url"] != f"https://www.themoviedb.org/{kind}/{mid}":
        return False
    if data["year"] is not None and (type(data["year"]) is not int or not year_of(data["year"])):
        return False
    if data["runtime"] is not None and (kind != "movie" or not integer(data["runtime"])):
        return False
    if data["director"] is not None and (kind != "movie" or not isinstance(data["director"], str)
            or not data["director"].strip() or len(data["director"]) > 484):
        return False
    for field, limit in (("cast", 5), ("genres", 12)):
        values = data[field]
        if (not isinstance(values, list) or len(values) > limit
                or any(not isinstance(v, str) or not v.strip() or len(v) > 160 for v in values)):
            return False
    votes, rating = data["voteCount"], data["rating"]
    if type(votes) is not int or votes < 0:
        return False
    if rating is not None and (type(rating) not in (int, float) or not 0 <= rating <= 10 or not votes):
        return False
    poster = data["posterPath"]
    if poster is not None and (not isinstance(poster, str) or not re.fullmatch(r"/[A-Za-z0-9_-]+\.(?:jpg|jpeg|png)", poster)):
        return False
    if data["matchMethod"] not in ("tmdb-id", "imdb-id", "exact-title-year"):
        return False
    try:
        return timedelta(0) <= now - utc(data["checkedAt"]) <= timedelta(days=30)
    except (TypeError, ValueError, OverflowError):
        return False


def cache_entry_valid(entry, now):
    if not isinstance(entry, dict) or set(entry) != {"checkedAt", "metadata"}:
        return False
    try:
        if not timedelta(0) <= now - utc(entry["checkedAt"]) <= timedelta(days=30):
            return False
        data = entry["metadata"]
        return data is None or (valid_metadata(data, now) and data["checkedAt"] == entry["checkedAt"])
    except (TypeError, ValueError, OverflowError):
        return False


def enrich(rows, cache, now, client, *, today):
    """Mutates eligible rows with whitelisted metadata only, returns cache and diagnostics."""
    cache = cache if isinstance(cache, dict) else {}
    new_cache = {}
    # Retain recent entries across runs, bound disk growth; never store raw responses.
    for k, entry in cache.items():
        if isinstance(k, str) and cache_entry_valid(entry, now):
            new_cache[k] = entry
    groups = {}
    for row in rows:
        if row.get('date', '') < today:
            continue
        ident = identity(row)
        if ident:
            # Include known title/year for disambiguation; shared across repeated airings.
            k = json.dumps(ident, ensure_ascii=False, separators=(',', ':'))
            groups.setdefault(k, (ident, []))[1].append(row)
    ordered = sorted(groups.items(), key=lambda pair: (min(r['date'] for r in pair[1][1]), pair[1][0][0] != 'movie', pair[0]))
    stop = None
    matched = 0
    for k, (ident, related) in ordered:
        old = new_cache.get(k, {})
        data = old.get('metadata')
        if data and (data["mediaType"] != ident[0] or (ident[2] and data["year"] != ident[2])
                     or (ident[4] and data["id"] != ident[4])):
            old, data = {}, None
            new_cache.pop(k, None)
        age = now - utc(old['checkedAt']) if old else timedelta(days=999)
        fresh = old and age <= timedelta(days=7 if data else 1)
        if not fresh and stop is None:
            try:
                data = resolve(client, ident, now)
                if data is not None and not valid_metadata(data, now):
                    data = None
                    raise ValueError("Invalid metadata record")
                new_cache[k] = {'checkedAt': iso(now), 'metadata': data}
            except StopRequests as exc:
                stop = str(exc)
            except (TypeError, ValueError, KeyError, AttributeError, ArithmeticError):
                stop = 'malformed metadata'
        if data:
            for row in related:
                row['tmdb'] = dict(data)
                matched += 1
    trimmed = dict(sorted(new_cache.items(), key=lambda pair: pair[1]['checkedAt'], reverse=True)[:1500])
    return trimmed, {'status': 'partial' if stop else 'ok', 'eligibleTitles': len(groups),
                     'enrichedListings': matched, 'requests': client.calls, 'reason': stop}


def apply(document, cache_dir, now, today, *, site, read_json, write_json):
    """Explicit enablement and approved-logo gate. Never log credential or payload."""
    token = os.environ.get('TMDB_READ_ACCESS_TOKEN', '')
    if os.environ.get('TMDB_METADATA_ENABLED') != '1':
        return {'status': 'disabled'}
    if not approved_logo(site):
        return {'status': 'disabled', 'reason': 'approved TMDB logo required'}
    if not token or any(c.isspace() for c in token):
        return {'status': 'disabled', 'reason': 'credential missing or malformed'}
    path = cache_dir / 'tmdb-metadata.json'
    try:
        cache, report = enrich(document['listings'], read_json(path, {}), now, Client(token), today=today)
        write_json(path, cache)
        return report
    except (OSError, TypeError, ValueError, KeyError, AttributeError, ArithmeticError):
        # Metadata is optional; do not make a healthy schedule fail due to enrichment.
        for row in document['listings']:
            row.pop('tmdb', None)
        LOG.warning('TMDB enrichment unavailable; schedule preserved')
        return {'status': 'failed', 'reason': 'metadata cache or response error'}
