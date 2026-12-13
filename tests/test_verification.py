from unittest import TestCase

from guide.sport import classify, reconcile_rugby
from guide.streaming import confirmed_release


class VerificationTests(TestCase):
    def test_exact_irish_coverage_match_keeps_fixture_and_both_sources(self):
        common = dict(category="Sport", market="IE", status="confirmed", channel="premier-sports-1",
                      competition="European Champions Cup", start="2026-12-12T19:45:00Z",
                      end="2026-12-12T22:30:00Z")
        fixture = classify(dict(common, source="verified", title="Bristol Bears vs Munster", id="match",
                           url="https://example.test/coverage", broadcast="Live", timeKind="Coverage starts",
                           fixtureStart="2026-12-12T20:00:00Z", fixtureVerifiedAt="2026-12-12T12:00:00Z",
                           fixtureUrl="https://league.test/game", rightsUrl="https://example.test/ie"))
        epg = classify(dict(common, source="sky-epg-authorised", scheduleRegion="IE", id="epg",
                            title="Live Champions Cup: Bristol v Munster", url="https://epg.test/slot"))
        result, = reconcile_rugby([epg, fixture])
        self.assertEqual(result["fixtureStart"], fixture["fixtureStart"])
        self.assertEqual(result["start"], fixture["start"])
        self.assertEqual(result["corroboration"][0]["url"], epg["url"])
        for change in (dict(stale=True), dict(publicationEligible=False), dict(sportKind="replay"),
                       dict(channel="premier-sports-2"), dict(scheduleRegion="GB"), dict(teams=[]),
                       dict(end="2026-12-12T21:00:00Z"), dict(competition="Six Nations")):
            self.assertEqual(len(reconcile_rugby([fixture, {**epg, **change}])), 2)
        self.assertEqual(len(reconcile_rugby([{**fixture, "rightsUrl": None}, epg])), 2)
        self.assertEqual(classify({**epg, "title": "Live World Darts Championship Hlts"})["sportKind"], "highlights")

    def test_irish_release_evidence_required_for_confirmation(self):
        row = dict(category="Streaming", date="2026-12-13", status="confirmed", market="IE", platform="Netflix",
                   source="verified", rightsUrl="https://example.test/ie", broadcast="Premiere")
        self.assertTrue(confirmed_release(row))
        for change in (dict(broadcast="Catalogue"), dict(access="pay-per-view"), dict(verifiedAt=None, stale=True),
                       dict(releaseFormat="New rental"), dict(releaseFormat="Trailer"), dict(rightsUrl=None),
                       dict(source="tvmaze-web-global"), dict(market="GB"), dict(platform=" "),
                       dict(date=None), dict(date="2026-02-31"), dict(releaseFormat="UK only"),
                       dict(broadcast="New announcement"), dict(access="PPV"), dict(access="To own")):
            self.assertFalse(confirmed_release({**row, **change}))

    def test_credits_match_episode_url_and_expire_independently(self):
        from datetime import timedelta
        from guide import sources
        from guide.model import utc
        for episode, credits in sources.EPISODE_CREDITS.items():
            row = {k: credits[k] for k in ("title", "date", "url")}
            row.update(source="tvmaze-gb", episodeId=episode, category="TV", status="confirmed")
            now = utc(credits["checkedAt"])
            for field in sources.CREDIT_FIELDS:
                self.assertEqual(sources.episode_credits(row, now).get(field), credits.get(field))
            for change in (dict(episodeId="another"), dict(url="https://example.test/"), dict(stale=True),
                           dict(date="2027-01-01"), dict(source="sky-epg-authorised"), dict(status="cancelled")):
                self.assertNotIn("creditsVerifiedAt", sources.episode_credits({**row, **change}, now))
            for hours in (-1, 37):
                self.assertNotIn("hosts", sources.episode_credits(row, now+timedelta(hours=hours)))
        self.assertEqual(sources.credit_names(["One", "Two", "One"]), ["One", "Two"])
        with self.assertRaises(ValueError):
            sources.credit_names([{"name":"Someone"}])

    def test_live_observation_requires_timestamp_and_source(self):
        import json
        from tempfile import TemporaryDirectory
        from pathlib import Path
        from guide.sources import verified_entries
        row = dict(title="Concert", category="Radio", channel="rte-lyric", url="https://example.test/schedule",
                   start="2026-12-11T14:00:00Z", ongoingUrl="https://example.test/live",
                   ongoingVerifiedAt="2026-12-11T17:05:00Z")
        with TemporaryDirectory() as temp:
            path = Path(temp)/"live.json"
            path.write_text(json.dumps([row]))
            self.assertEqual(next(verified_entries(path))["ongoingUrl"], row["ongoingUrl"])
            for change in (dict(ongoingUrl=None), dict(ongoingVerifiedAt=None), dict(status="cancelled"),
                           dict(ongoingVerifiedAt="2026-12-11T12:00:00Z")):
                path.write_text(json.dumps([{**row, **change}]))
                with self.assertRaises(ValueError):
                    list(verified_entries(path))
