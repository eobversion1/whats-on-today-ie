from copy import deepcopy
from datetime import UTC, datetime
from unittest import TestCase

from guide import sky_epg as sky
from guide.config import CHANNELS, CHANNEL_IDS
from guide.refresh import PUBLIC_SOURCES, SOURCES, published_snapshot
from guide.model import reconciled, listing
from scripts.publication_policy import check_public


def epoch(value):
    return int(datetime.fromisoformat(value).timestamp())


def directory(region='IE', sid='2816'):
    # Synthetic directory records matching only the curated identity seeds.
    _, title, fmt = sky.SEEDS[region][sid]
    return {'services': [{'sid': sid, 't': title, 'sf': fmt, 'adult': False, 'avail': ['BROADCAST']}]}


def service(region='IE', sid='2816'):
    return sky.services(directory(region, sid), region=region)[sid]


def event(start='2026-12-11T00:00:00Z', duration=3600, eid='synthetic-1', title='Synthetic programme', **extras):
    return {'st': epoch(start), 'd': duration, 'eid': eid, 't': title, **extras}


def schedule(*events, sid='2816', day='20261211'):
    return {'date': day, 'schedule': [{'sid': sid, 'events': list(events)}]}


def parse(*events, sid='2816', region='IE', day='20261211'):
    return sky.parse_schedule(schedule(*events, sid=sid, day=day), service=service(region, sid), requested_day=day)


class DirectoryTests(TestCase):
    def test_seed_channel_ids_exist_and_are_unique(self):
        ids = [seed[0] for region in sky.SEEDS.values() for seed in region.values()]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertTrue(all(channel in CHANNELS for channel in ids))

    def test_generic_sky_sports_alias_not_overwritten(self):
        self.assertEqual(CHANNEL_IDS["sky sports"], "sky-sports")
        self.assertEqual(CHANNEL_IDS["sky sports plus"], "sky-sports-plus")

    def test_region_explicit_and_never_uses_uk_instead_of_irish(self):
        self.assertEqual(service('IE', '1250').channel, 'channel-4')
        self.assertEqual(service('NI', '1246').channel, 'channel-4-ni')
        self.assertEqual(service('NI', '6510').channel, 'utv')
        self.assertEqual(sky.services(directory('NI', '6510'), region='IE'), {})
        self.assertEqual(sky.services(directory('IE', '1250'), region='GB-LONDON'), {})

    def test_adult_unknown_renamed_or_nonbroadcast_services_are_ignored(self):
        for change in ({'adult': True}, {'sid': '999999'}, {'t': 'Changed service'}, {'sf': 'SD'}, {'avail': ['OTT']}, {'avail': 'BROADCAST'}):
            raw = directory()
            raw['services'][0].update(change)
            self.assertEqual(sky.services(raw, region='IE'), {})

    def test_greats_candidate_and_documented_favourites_rebrand(self):
        self.assertEqual(service("IE", "4015").channel, "sky-cinema-greats")
        raw = directory("IE", "4015")
        raw["services"][0].update(t="Favourites HD", c="307", sg=6, xsg=6)
        validated = sky.services(raw, region="IE")["4015"]
        self.assertEqual(validated.channel, "sky-cinema-greats")
        row, = sky.parse_schedule(schedule(event(title="Raiders Of The Lost Ark", eg=6), sid="4015"),
                                   service=validated, requested_day="20261211")
        self.assertEqual(row["category"], "Films")
        self.assertEqual(row["outlet"], "Sky Cinema Favourites HD · 307")
        from guide.public_epg import schedule_row
        self.assertEqual(schedule_row(row)["outlet"], "Sky Cinema Favourites HD · 307")
        for changed in ({"t":"Unrelated HD"},{"c":"308"},{"sf":"SD"},{"sg":5},{"xsg":5},
                        {"adult":True},{"avail":["OTT"]}):
            candidate = deepcopy(raw)
            candidate["services"][0].update(changed)
            self.assertEqual(sky.services(candidate, region="IE"), {})
        self.assertEqual(sky.services(raw, region="GB-LONDON"), {})

    def test_duplicate_invalid_directory(self):
        raw = directory()
        raw['services'].append(deepcopy(raw['services'][0]))
        with self.assertRaises(ValueError):
            sky.services(raw, region='IE')
        with self.assertRaises(ValueError):
            sky.services(directory(), region='unknown')


class ScheduleTests(TestCase):
    def test_boundary_rows_have_actual_irish_dates_and_stable_identity(self):
        row, = parse(event('2026-12-10T23:30:00Z', 7200))
        self.assertEqual(row['date'], '2026-12-10')
        self.assertEqual(row['end'], '2026-12-11T01:30:00Z')
        self.assertEqual(row['status'], 'unverified')
        self.assertEqual(row['access'], 'unverified')
        self.assertEqual(row['market'], 'unverified')
        self.assertIs(row['publicationEligible'], False)
        self.assertEqual(row['source'], 'sky-epg')

    def test_same_programme_uuid_different_airings_survive(self):
        a, b = parse(event(programmeuuid='same'), event('2026-12-11T03:00:00Z', eid='other', programmeuuid='same'))
        self.assertEqual(a['programmeId'], b['programmeId'])
        self.assertNotEqual(a['id'], b['id'])
        self.assertEqual(len(reconciled([a, b])), 2)

    def test_adjacent_dates_deduplicate_cross_midnight_event(self):
        raw = event('2026-12-11T23:30:00Z', 7200)
        a, = parse(raw)
        b, = parse(raw, day='20261212')
        self.assertNotEqual(a['url'], b['url'])
        self.assertEqual(a['id'], b['id'])
        self.assertEqual(sky.merge_schedules([a], [b]), [a])

    def test_conflicting_slot_is_not_silently_discarded(self):
        with self.assertRaisesRegex(ValueError, 'Conflicting'):
            parse(event(), event(eid='replacement'))

    def test_radio_without_programme_uuid_uses_event_and_service(self):
        row, = parse(event(title='Synthetic classical music'), region='GB-LONDON', sid='2113')
        self.assertEqual(row['category'], 'Radio')
        self.assertNotIn('programmeId', row)
        self.assertEqual(row['channel'], 'bbc-radio-3')
        self.assertEqual(row['scheduleRegion'], 'GB-LONDON')

    def test_provider_flags_are_not_promoted_to_verified_claims(self):
        row, = parse(event(title='New: Synthetic series', new=False, hd=False, canl=True, eg=6))
        self.assertTrue(row['providerNewLabel'])
        self.assertFalse(row['providerNewFlag'])
        self.assertFalse(row['providerHDFlag'])
        self.assertEqual(row['providerFormat'], 'HD')
        self.assertEqual(row['category'], 'Films')
        self.assertNotIn('broadcast', row)
        self.assertFalse(row['providerLiveLabel'])

    def test_live_highlights_studio_and_typo_classification(self):
        cases = [('Live: Synthetic Highlights', 'live-labelled highlights'),
                 ('NFL Synthetic Hlights', 'unclassified'),
                 ('NFL Synthetic Hlights'.replace('Hlights','Hlighlights'), 'highlights'),
                 ('Live NFL Fantasy', 'live-labelled studio'),
                 ('Live: Synthetic A v Synthetic B', 'live-labelled, event type unverified')]
        for title, expected in cases:
            row, = parse(event(title=title, eg=7, canl=True), sid='4022')
            self.assertEqual(row['coverageType'], expected)
            self.assertNotIn('broadcast', row)
            self.assertNotIn('fixtureStart', row)

    def test_wrong_date_sid_empty_bad_duration_and_stale_payload(self):
        for payload in (schedule(event(), day='20261210'), schedule(event(), sid='1120'), schedule(),
                        schedule(event(duration=0)), schedule(event(duration=True)),
                        schedule(event('2026-07-09T08:57:36Z')), schedule(event('2026-12-10T12:00:00Z'))):
            with self.subTest(payload=payload):
                with self.assertRaises(ValueError):
                    sky.parse_schedule(payload, service=service(), requested_day='20261211')

    def test_dst_civil_day_coverage_23_and_25_hours(self):
        for day, start, hours in [('20260329','2026-03-29T00:00:00Z',23),('20261025','2026-10-24T23:00:00Z',25)]:
            rows = parse(event(start, hours*3600), day=day)
            self.assertEqual(sky.coverage(rows, requested_day=day), {'daySeconds': hours*3600, 'gapSeconds': 0, 'overlapSeconds': 0, 'intersectingRows': 1})

    def test_gap_and_overlap_reported_not_assumed_complete(self):
        rows = parse(event(duration=3600),event('2026-12-11T00:30:00Z',3600,eid='overlap'))
        metrics = sky.coverage(rows, requested_day='20261211')
        self.assertEqual(metrics['overlapSeconds'],1800)
        self.assertEqual(metrics['gapSeconds'],22*3600+1800)

    def test_not_registered_for_fetch_or_production_snapshot(self):
        self.assertNotIn(sky.SOURCE, SOURCES)
        self.assertNotIn(sky.SOURCE, PUBLIC_SOURCES)
        now = datetime(2026,12,11,tzinfo=UTC)
        data = published_snapshot({'offline': {'source': sky.SOURCE, 'day': '2026-12-11', 'rows': parse(event()), 'succeededAt': now.isoformat()}}, now, now.date(), now.date())
        self.assertEqual(data['listings'], [])


class PublicationTests(TestCase):
    def setUp(self):
        self.allowed = listing('Synthetic allowed', 'TV', 'tvmaze-ie', 'https://example.test/allowed', channel='rte-one', start='2026-12-11T00:00:00Z')
        self.blocked, = parse(event())
        self.data = {'distribution': 'public', 'listings': [self.allowed], 'sources': []}

    def test_eligible_record_passes(self):
        check_public(self.data)

    def test_rejects_restricted_top_level_and_nested_source(self):
        for rows in ([self.blocked], [{**self.allowed, 'alternatives': [self.blocked]}],
                     [{**self.allowed, 'corroboration': [self.blocked]}],
                     [{**self.allowed, 'alternatives': [{'url':'https://example.test/missing-source'}]}],
                     [{**self.allowed, 'publicationEligible': False}]):
            with self.assertRaises(ValueError):
                check_public({**self.data, 'listings': rows})

    def test_active_restricted_source_diagnostics_rejected(self):
        with self.assertRaises(ValueError):
            check_public({**self.data, 'sources': [{'id':'sky-epg','status':'ok'}]})

    def test_duplicate_slot_cannot_erase_ineligibility(self):
        blocked = {**self.blocked, "title": self.allowed["title"], "url": self.allowed["url"]}
        rows = reconciled([self.allowed, blocked])
        self.assertEqual(len(rows), 1)
        with self.assertRaises(ValueError):
            check_public({**self.data, "listings": rows})

    def test_reconciled_alternatives_preserve_provenance(self):
        a = {**self.allowed, 'episodeId': 'synthetic'}
        b = listing('Synthetic allowed', 'TV', 'tvmaze-gb', 'https://example.test/alternative', channel='rte-one-plus-1', start='2026-12-11T01:00:00Z', episodeId='synthetic')
        rows = reconciled([a, b])
        self.assertEqual(rows[0]['alternatives'][0]['source'], 'tvmaze-gb')
        check_public({**self.data, 'listings': rows})


class LondonSoapDirectoryTests(TestCase):
    def test_london_identity_requires_correct_region_label_and_format(self):
        row = directory('GB-LONDON','3000')
        self.assertEqual(sky.services(row, region='GB-LONDON')['3000'].channel, 'bbc-one')
        self.assertEqual(sky.services(row, region='IE'), {})
        for change in ({'t':'BBC One NI HD'}, {'sf':'SD'}, {'adult':True}, {'avail':['OTT']}):
            bad = deepcopy(row)
            bad['services'][0].update(change)
            self.assertEqual(sky.services(bad, region='GB-LONDON'), {})
