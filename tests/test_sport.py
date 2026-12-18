from datetime import UTC, date, datetime
from unittest import TestCase

from guide.model import listing
from guide.refresh import published_snapshot
from guide.sport import classify


class SportTests(TestCase):
    def row(self, title, **fields):
        return {'category': 'Sport', 'title': title, 'source': 'sky-epg',
                'status': 'unverified', 'publicationEligible': False,
                'market': 'unverified', 'access': 'unverified', **fields}

    def test_worlds_end_and_collision_remain_distinct_across_irish_midnight(self):
        from pathlib import Path
        from guide.sources import verified_entries
        path = Path(__file__).resolve().parents[1] / "guide" / "launch_announcements.json"
        events = {r["eventId"]: classify(r) for r in verified_entries(path) if r.get("eventId")}
        main = events["aew:worlds-end-2026"]
        self.assertEqual(main["preliminaryStart"], "2026-12-19T23:30:00Z")
        self.assertEqual(main["start"], "2026-12-20T00:00:00Z")
        self.assertEqual(main["sportKind"], "live-event")
        retrospective = events["aew:collision-2026-12-19"]
        self.assertEqual(retrospective["start"], "2026-12-19T22:00:00Z")
        self.assertNotIn(retrospective["sportKind"], ("live-event", "live-labelled-event"))

    def test_nfl_abbreviated_pair(self):
        row = classify(self.row('Live NFL Eagles @ Steelers'))
        self.assertEqual(row['teams'], ['Philadelphia Eagles', 'Pittsburgh Steelers'])
        self.assertEqual(row['sportKind'], 'live-labelled-event')
        self.assertIn('Eagles', row['sportAliases'])

    def test_nba_pair(self):
        row = classify(self.row('NBA Celtics vs Bulls'))
        self.assertEqual(row['teams'], ['Boston Celtics', 'Chicago Bulls'])
        self.assertEqual(row['sportKind'], 'event-unverified')

    def test_rugby_truncated_title(self):
        row = classify(self.row('United Rugby Championship:...', synopsis='...Munster v Connacht. Leinster feature later.'))
        self.assertEqual(row['teams'], ['Munster', 'Connacht'])
        self.assertNotIn('Leinster', row['sportAliases'])
        self.assertIn('Munster Rugby', row['sportAliases'])
        self.assertIn('URC', row['sportAliases'])

    def test_truncated_description_requires_continuation(self):
        row = classify(self.row('URC:...', synopsis='A look at Munster v Connacht.'))
        self.assertNotIn('teams', row)

    def test_multi_league_highlights_not_live(self):
        row = classify(self.row('Live: UEL & UCoL Highlights', synopsis='Munster v Connacht.'))
        self.assertEqual(row['sportKind'], 'highlights')
        self.assertNotIn('competition', row)
        self.assertNotIn('teams', row)

    def test_typo_highlights(self):
        row = classify(self.row('NFL 49ers @ Eagles Hlighlights'))
        self.assertEqual(row['sportKind'], 'highlights')
        self.assertEqual(row['teams'], ['San Francisco 49ers', 'Philadelphia Eagles'])

    def test_live_studio_and_preview(self):
        for title, expected in [('Live NFL Fantasy', 'studio'), ('Live NFL Good Morning Football', 'studio'),
                                ('Champions Cup Preview Show', 'preview'), ('Live: NFL News', 'studio')]:
            with self.subTest(title=title):
                row = classify(self.row(title, synopsis='Eagles @ Steelers and Munster v Leinster.'))
                self.assertEqual(row['sportKind'], expected)
                self.assertNotIn('teams', row)

    def test_explicit_replay_and_documentary(self):
        self.assertEqual(classify(self.row('NFL Eagles @ Steelers', broadcast='Repeat'))['sportKind'], 'replay')
        self.assertEqual(classify(self.row('49 Hours 2027'))['sportKind'], 'documentary')

    def test_named_session_without_team_pair(self):
        self.assertEqual(classify(self.row('Live Snooker: Synthetic Cup'))['sportKind'], 'live-labelled-event')
        self.assertEqual(classify(self.row('Live World Darts Championship'))['sportKind'], 'live-labelled-event')

    def test_championship_aliases_and_negative_coverage_evidence(self):
        for title in ("Live PDC World Darts Championship", "Live World Championship Darts",
                      "Live Darts World Championship"):
            row = self.row(title)
            self.assertEqual(classify(row)["sportKind"], "live-labelled-event")
            self.assertEqual(classify(row)["competition"], "World Darts Championship")
            for label in ("Delayed", "Full-length replay", "Archive", "As live", "Re-run"):
                self.assertEqual(classify(dict(row, broadcast=label))["sportKind"], "replay")
            self.assertEqual(classify(dict(row, title=title + " Hlts"))["sportKind"], "highlights")

    def test_ambiguous_live_at_is_not_a_match(self):
        self.assertNotEqual(classify(self.row('Live: A look at the stadium'))['sportKind'], 'live-labelled-event')

    def test_no_team_inference_without_competition(self):
        self.assertNotIn('teams', classify(self.row('Lions v Sharks')))
        self.assertNotIn('teams', classify(self.row('Live NFL Hawks @ Celtics')))

    def test_exact_team_alias_not_substring(self):
        row = classify(self.row('NFL Eagle Scouts @ Steelers'))
        self.assertNotIn('teams', row)

    def test_existing_participants_preserved(self):
        row = classify(self.row('NFL Eagles @ Steelers', teams=['Original A', 'Original B']))
        self.assertEqual(row['teams'], ['Original A', 'Original B'])

    def test_verified_coverage_keeps_rights_and_times(self):
        row = self.row('Eagles at Steelers', source='verified', status='confirmed',
                       competition='NFL', teams=['Philadelphia Eagles', 'Pittsburgh Steelers'],
                       broadcast='Live', timeKind='Coverage starts', start='2026-12-11T19:00:00Z',
                       fixtureStart='2026-12-11T20:00:00Z', market='IE', access='additional subscription',
                       rightsUrl='https://example.test/rights', eventId='synthetic-event')
        output = classify(row)
        self.assertEqual(output['sportKind'], 'live-event')
        self.assertEqual({k: output[k] for k in row}, row)
        self.assertNotIn('sportKind', row)

    def test_unverified_source_never_becomes_confirmed(self):
        row = self.row('Live NFL Eagles @ Steelers', providerLiveLabel=True, broadcast='Live')
        output = classify(row)
        self.assertEqual(output['status'], 'unverified')
        self.assertFalse(output['publicationEligible'])
        self.assertNotIn('fixtureStart', output)
        self.assertNotIn('rightsUrl', output)
        self.assertEqual(output['market'], 'unverified')

    def test_fixture_not_broadcast(self):
        row = classify(self.row('NFL Eagles @ Steelers', timeKind='Fixture start'))
        self.assertEqual(row['sportKind'], 'fixture')

    def test_non_sport_unchanged(self):
        row = {'category': 'TV', 'title': 'Live NFL Fantasy'}
        self.assertEqual(classify(row), row)

    def test_cancelled_status_preserved(self):
        row = classify(self.row('Live NFL Eagles @ Steelers', status='cancelled'))
        self.assertEqual(row['status'], 'cancelled')

    def test_repeat_airings_keep_distinct_identity(self):
        original = self.row('NFL Eagles @ Steelers Highlights', id='short', start='2026-12-11T10:00Z')
        repeat = {**original, 'id': 'long', 'start': '2026-12-11T20:00Z'}
        self.assertNotEqual(classify(original)['id'], classify(repeat)['id'])
        self.assertEqual(classify(original)['teams'], classify(repeat)['teams'])

    def test_snapshot_applies_classifier(self):
        now = datetime(2026, 12, 11, 10, tzinfo=UTC)
        day = date(2026, 12, 11)
        row = listing('NFL Eagles @ Steelers Highlights', 'Sport', 'verified', 'https://example.test/source',
                      start='2026-12-11T20:00:00Z', channel='sky-sports-nfl')
        data = published_snapshot({'test': {'source': 'verified', 'day': day.isoformat(), 'rows': [row],
                                            'attemptedAt': now.isoformat(), 'succeededAt': now.isoformat()}}, now, day, day)
        actual, = data['listings']
        self.assertEqual(actual['sportKind'], 'highlights')
        self.assertIn('Philadelphia Eagles', actual['teams'])
        self.assertEqual(actual['source'], 'verified')


class VerifiedDartsSessionTests(TestCase):
    def test_explicit_session_and_irish_rights_required(self):
        from guide.sport import classify
        row = dict(category='Sport', title='Live World Darts Championship', competition='World Darts Championship',
                   source='verified', status='confirmed', market='IE', channel='sky-sports-darts',
                   broadcast='Live', timeKind='Event start', start='2026-12-12T19:00:00Z',
                   fixtureStart='2026-12-12T19:00:00Z', fixtureUrl='https://example.test/fixture',
                   fixtureVerifiedAt='2026-12-12T12:00:00Z', rightsUrl='https://example.test/rights')
        self.assertEqual(classify(row)['sportKind'], 'live-event')
        for change in ({'market':'GB'}, {'fixtureUrl':None}, {'rightsUrl':None}, {'fixtureStart':'2026-12-12T20:00:00Z'}, {'broadcast':'Replay'}):
            self.assertNotEqual(classify({**row, **change})['sportKind'], 'live-event')


class RedZoneSessionTests(TestCase):
    def test_live_redzone_is_a_named_session(self):
        for channel in ('sky-sports-mix', 'sky-sports-nfl', 'sky-sports-main-event'):
            for title in ('Live NFL RedZone', 'Live NFL Red Zone'):
                with self.subTest(channel=channel, title=title):
                    row = {'category': 'Sport', 'title': title, 'channel': channel,
                           'source': 'sky-epg-authorised', 'status': 'confirmed'}
                    self.assertEqual(classify(row)['sportKind'], 'live-labelled-event')
                    self.assertEqual(classify(row)['competition'], 'NFL')
                    self.assertEqual(classify({**row, 'title': 'NFL RedZone Highlights'})['sportKind'], 'highlights')
                    self.assertNotEqual(classify({**row, 'broadcast': 'Replay'})['sportKind'], 'live-labelled-event')
                    self.assertNotEqual(classify({**row, 'channel': 'unrelated-channel'})['sportKind'], 'live-labelled-event')
