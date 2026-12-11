"""Offline discovery from the sampled Irish Film Calendar ICS feed.

No network requests, production jobs, automatic promotion, or artwork retrieval.
This deliberately implements the observed all-day VEVENT subset, not a general
recurring-calendar engine. A calendar date and platform label are not rights proof.
"""
from datetime import date, datetime, timedelta, UTC
import re
from urllib.parse import urlsplit

from .config import key
from .model import iso
from .streaming import PLATFORMS

SOURCE = 'film-calendar'
FEED = 'https://filmcalendar.app/api/calendar?region=IE&type=all'
UID = re.compile(r'tmdb-([1-9][0-9]{0,11})-(theatrical|digital|both)@film-calendar')
SUFFIX = {'theatrical': ' (Theatrical)', 'digital': ' (Digital)', 'both': ' (Theatrical + Digital)'}
MAX_BYTES = 8 * 1024 * 1024


def unfold(payload):
    """Unfold physical lines before UTF-8 decoding (even a split codepoint)."""
    if isinstance(payload, str):
        payload = payload.encode('utf-8')
    if not isinstance(payload, bytes) or len(payload) > MAX_BYTES:
        raise ValueError('Invalid or oversized calendar')
    raw = re.sub(rb'(?:\r\n|\n)[ \t]', b'', payload)
    return raw.decode('utf-8-sig').splitlines()


def unescape(value):
    return re.sub(r'\\([nN,;\\])', lambda m: '\n' if m[1].lower() == 'n' else m[1], value)


def _day(value):
    if not isinstance(value, str) or not re.fullmatch(r'[0-9]{8}', value):
        raise ValueError('Calendar event must have an all-day date')
    return datetime.strptime(value, '%Y%m%d').date()


def _stamp(value):
    if not re.fullmatch(r'[0-9]{8}T[0-9]{6}Z', value or ''):
        raise ValueError('Expected UTC calendar DTSTAMP')
    return iso(datetime.strptime(value, '%Y%m%dT%H%M%SZ').replace(tzinfo=UTC))


def _get(properties, name, params=(), required=True):
    fields = properties.get(name, [])
    if not fields and not required:
        return None
    if len(fields) != 1 or fields[0][0] != params:
        raise ValueError(f'Missing, duplicate or unsupported {name}')
    return fields[0][1]


def _parse_event(props):
    match = UID.fullmatch(_get(props, 'UID'))
    if not match:
        raise ValueError('Unexpected Film Calendar UID')
    movie_id, release = int(match[1]), match[2]
    if any(field in props for field in ('RRULE', 'RDATE', 'EXDATE', 'RECURRENCE-ID', 'DURATION', 'EXRULE')):
        raise ValueError('Recurring or duration-based events are unsupported')
    day = _day(_get(props, 'DTSTART', ('VALUE=DATE',)))
    end = _get(props, 'DTEND', ('VALUE=DATE',), required=False)
    if end is not None and _day(end) != day + timedelta(days=1):
        raise ValueError('Expected a single all-day release date')
    stamp = _stamp(_get(props, 'DTSTAMP'))
    title = unescape(_get(props, 'SUMMARY'))
    suffix = SUFFIX[release]
    if not title.endswith(suffix) or not title[:-len(suffix)].strip():
        raise ValueError('Film Calendar title/release type mismatch')
    title = title[:-len(suffix)].strip()
    url = _get(props, 'URL', ('VALUE=URI',))
    parsed = urlsplit(url)
    if (parsed.scheme != 'https' or parsed.netloc != 'filmcalendar.app' or parsed.query or parsed.fragment
            or not re.fullmatch(rf'/ie/film/{movie_id}-[^/]+', parsed.path)):
        raise ValueError('Film Calendar URL/region/identity mismatch')
    status = _get(props, 'STATUS', required=False)
    if status not in (None, 'CONFIRMED', 'TENTATIVE', 'CANCELLED'):
        raise ValueError('Unsupported calendar event status')
    seq = _get(props, 'SEQUENCE', required=False)
    if seq is not None and not re.fullmatch(r'[0-9]{1,9}', seq):
        raise ValueError('Invalid calendar sequence')
    # Only the first line is a provider claim. Never search the synopsis for a
    # streaming brand (or retain its synopsis, cast, artwork or marketing copy).
    description = unescape(_get(props, 'DESCRIPTION', required=False) or '')
    first_line = description.split('\n', 1)[0].strip()
    platform = None
    if release in ('digital', 'both') and first_line.startswith('Streaming on '):
        platform = PLATFORMS.get(key(first_line[len('Streaming on '):]))
    return {'source': SOURCE, 'calendarUid': match[0], 'tmdbId': movie_id, 'mediaType': 'movie',
            'title': title, 'date': day.isoformat(), 'releaseType': release, 'calendarRegion': 'IE',
            'platform': platform, 'providerClaim': 'streaming' if platform else None,
            'irishAvailability': 'unverified', 'market': 'unverified', 'status': 'unverified',
            'publicationEligible': False, 'url': url, 'calendarTimestamp': stamp,
            'calendarSequence': int(seq or 0), 'calendarStatus': status}


def parse_calendar(payload):
    """Return offline-only candidates; exact duplicate UIDs collapse, conflicts fail.

    Reject unsupported recurrence/time fields rather than guessing release times.
    Calendar timestamps are source metadata, NOT independent availability checks.
    """
    lines = [line for line in unfold(payload) if line]
    if not lines or lines[0].upper() != 'BEGIN:VCALENDAR' or lines[-1].upper() != 'END:VCALENDAR':
        raise ValueError('Expected complete VCALENDAR')
    top, current, events = {}, None, {}
    for line in lines[1:-1]:
        if line.upper() == 'BEGIN:VEVENT':
            if current is not None:
                raise ValueError('Nested VEVENT')
            current = {}
            continue
        if line.upper() == 'END:VEVENT':
            if current is None:
                raise ValueError('Unexpected END:VEVENT')
            row = _parse_event(current)
            uid = row['calendarUid']
            if uid in events and events[uid] != row:
                raise ValueError('Conflicting calendar event versions')
            events[uid] = row
            current = None
            continue
        name, sep, value = line.partition(':')
        if not sep:
            raise ValueError('Malformed calendar content line')
        prop, *params = name.upper().split(';')
        if prop in ('BEGIN', 'END'):
            raise ValueError('Unsupported calendar component')
        (top if current is None else current).setdefault(prop, []).append((tuple(params), value))
    if current is not None or _get(top, 'VERSION') != '2.0':
        raise ValueError('Incomplete or unsupported calendar')
    labels = [_get(top, name, required=False) for name in ('NAME', 'X-WR-CALNAME')]
    if not any(labels) or any(unescape(label) != 'Film Calendar · Ireland' for label in labels if label is not None):
        raise ValueError('Expected Irish Film Calendar')
    return sorted((row for row in events.values() if row['calendarStatus'] != 'CANCELLED'),
                  key=lambda row: (row['date'], row['tmdbId'], row['releaseType']))


def digital_candidates(rows, *, start, end):
    """Select local review candidates, including digital releases with unknown provider.

    Theatrical-only releases are outside the streaming section. Keep all-day dates,
    distinct release types and provider uncertainty. Never produce a listing.
    """
    lo, hi = date.fromisoformat(start), date.fromisoformat(end)
    if hi < lo:
        raise ValueError('Invalid release window')
    return [row.copy() for row in rows if row['releaseType'] in ('digital', 'both')
            and lo <= date.fromisoformat(row['date']) <= hi]
