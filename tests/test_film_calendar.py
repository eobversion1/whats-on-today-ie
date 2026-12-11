"""Synthetic Film Calendar fixtures; no third-party catalogue data."""
from unittest import TestCase
from guide.film_calendar import parse_calendar, digital_candidates, unescape
from guide.tmdb import identity
from guide.refresh import PUBLIC_SOURCES
from scripts.publication_policy import ALLOWED, DISCOVERY


def event(*, uid='tmdb-123-digital@film-calendar', day='20261211',
          title='Synthetic Film (Digital)', description='Streaming on Netflix',
          url='https://filmcalendar.app/ie/film/123-synthetic-film', extra=''):
    return '\r\n'.join(['BEGIN:VEVENT', 'UID:'+uid, 'SEQUENCE:0', 'DTSTAMP:20261211T150000Z',
        'DTSTART;VALUE=DATE:'+day, 'SUMMARY:'+title, 'DESCRIPTION:'+description,
        'URL;VALUE=URI:'+url, *([extra] if extra else []), 'END:VEVENT'])


def calendar(*events, region='Ireland'):
    return '\r\n'.join(['BEGIN:VCALENDAR','VERSION:2.0','NAME:Film Calendar · '+region,
                       *events,'END:VCALENDAR',''])


class FilmCalendarTests(TestCase):
    def test_exact_tmdb_identity_and_date_only(self):
        row, = parse_calendar(calendar(event()))
        self.assertEqual((row['tmdbId'],row['mediaType'],row['date'],row['platform']),
                         (123,'movie','2026-12-11','Netflix'))
        self.assertNotIn('start',row)
        self.assertNotIn('end',row)
        self.assertNotIn('releaseYear',row)
        self.assertEqual(row['calendarTimestamp'],'2026-12-11T15:00:00Z')
        self.assertEqual(row['irishAvailability'],'unverified')
        self.assertFalse(row['publicationEligible'])
        self.assertIsNone(identity(row))

    def test_folded_utf8_and_escaped_text(self):
        raw=calendar(event(title=r'Synthetic\, A\; B\\C (Digital)')).encode()
        raw=raw.replace('·'.encode(),b'\xc2\r\n \xb7').replace(b'Synthetic\\,',b'Synthetic\\\r\n ,')
        self.assertEqual(parse_calendar(raw)[0]['title'],r'Synthetic, A; B\C')
        self.assertEqual(unescape(r'A\nB\NC'), 'A\nB\nC')

    def test_folded_url(self):
        raw=calendar(event()).replace('/123-synthetic-film','/123-syn\r\n thetic-film')
        self.assertEqual(parse_calendar(raw)[0]['url'],'https://filmcalendar.app/ie/film/123-synthetic-film')

    def test_provider_alias(self):
        self.assertEqual(parse_calendar(calendar(event(description='Streaming on Apple TV+')))[0]['platform'],'Apple TV')

    def test_unknown_provider_not_inferred_from_synopsis(self):
        for text in (r'Digital\n\nSynthetic Netflix story', 'Streaming on Unknown', ''):
            row,=parse_calendar(calendar(event(description=text)))
            self.assertIsNone(row['platform'])
            self.assertNotIn('description',row)
            self.assertNotIn('synopsis',row)

    def test_separate_theatrical_and_digital_identity(self):
        a=event(uid='tmdb-123-theatrical@film-calendar',title='Synthetic Film (Theatrical)',description='In cinemas')
        b=event()
        rows=parse_calendar(calendar(a,b))
        self.assertEqual(len(rows),2)
        self.assertEqual(len({r['calendarUid'] for r in rows}),2)
        self.assertEqual([r['releaseType'] for r in digital_candidates(rows,start='2026-12-11',end='2026-12-11')],['digital'])

    def test_both_release_retained_without_claim_of_platform(self):
        row,=parse_calendar(calendar(event(uid='tmdb-123-both@film-calendar',title='Synthetic Film (Theatrical + Digital)',description='In cinemas + Digital')))
        self.assertIsNone(row['platform'])
        self.assertEqual(len(digital_candidates([row],start='2026-12-11',end='2026-12-11')),1)

    def test_date_window_and_empty_calendar(self):
        rows=parse_calendar(calendar(event(day='20261212')))
        self.assertEqual(digital_candidates(rows,start='2026-12-11',end='2026-12-11'),[])
        self.assertEqual(parse_calendar(calendar()),[])
        with self.assertRaises(ValueError):
            digital_candidates(rows,start='2026-12-12',end='2026-12-11')

    def test_duplicate_and_conflict(self):
        self.assertEqual(len(parse_calendar(calendar(event(),event()))),1)
        with self.assertRaises(ValueError):
            parse_calendar(calendar(event(),event(day='20261212')))

    def test_cancelled_and_tentative(self):
        self.assertEqual(parse_calendar(calendar(event(extra='STATUS:CANCELLED'))),[])
        self.assertEqual(parse_calendar(calendar(event(extra='STATUS:TENTATIVE')))[0]['status'],'unverified')

    def test_wrong_region(self):
        with self.assertRaises(ValueError):
            parse_calendar(calendar(event(),region='United Kingdom'))

    def test_wrong_url_or_id(self):
        for url in ('https://filmcalendar.app/gb/film/123-name','https://filmcalendar.app/ie/film/124-name',
                    'https://filmcalendar.app.evil.test/ie/film/123-name','http://filmcalendar.app/ie/film/123-name',
                    'https://filmcalendar.app/ie/film/123-name?x=secret'):
            with self.subTest(url=url), self.assertRaises(ValueError):
                parse_calendar(calendar(event(url=url)))

    def test_invalid_uid_or_release_type(self):
        for item in (event(uid='tmdb-0-digital@film-calendar'),event(uid='tmdb-123-other@film-calendar'),event(title='Synthetic Film (Theatrical)')):
            with self.assertRaises(ValueError):
                parse_calendar(calendar(item))

    def test_invalid_or_timed_date(self):
        for item in (event(day='20260230'),event(day='20261211T000000Z'),event().replace('DTSTART;VALUE=DATE','DTSTART')):
            with self.assertRaises(ValueError):
                parse_calendar(calendar(item))

    def test_explicit_single_day_end(self):
        self.assertEqual(len(parse_calendar(calendar(event(extra='DTEND;VALUE=DATE:20261212')))),1)
        with self.assertRaises(ValueError):
            parse_calendar(calendar(event(extra='DTEND;VALUE=DATE:20261213')))

    def test_recurrence_not_supported(self):
        for extra in ('RRULE:FREQ=DAILY','RECURRENCE-ID;VALUE=DATE:20261211','DURATION:P1D','EXDATE;VALUE=DATE:20261211'):
            with self.assertRaises(ValueError):
                parse_calendar(calendar(event(extra=extra)))

    def test_invalid_stamp_and_duplicate_field(self):
        for item in (event().replace('20261211T150000Z','20261211'), event(extra='SUMMARY:Other')):
            with self.assertRaises(ValueError):
                parse_calendar(calendar(item))

    def test_incomplete_or_nested_components(self):
        for raw in ('not a calendar', calendar(event()).replace('END:VEVENT',''), calendar(event(extra='BEGIN:VALARM'))):
            with self.assertRaises(ValueError):
                parse_calendar(raw)

    def test_production_source_not_enabled(self):
        self.assertNotIn('film-calendar',PUBLIC_SOURCES)
        self.assertNotIn('film-calendar',ALLOWED | DISCOVERY)
