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
        row = dict(category="Streaming", status="confirmed", market="IE", platform="Netflix",
                   source="verified", rightsUrl="https://example.test/ie", broadcast="Premiere")
        self.assertTrue(confirmed_release(row))
        for change in (dict(broadcast="Catalogue"), dict(access="pay-per-view"), dict(verifiedAt=None, stale=True),
                       dict(releaseFormat="New rental"), dict(releaseFormat="Trailer"), dict(rightsUrl=None),
                       dict(source="tvmaze-web-global"), dict(market="GB")):
            self.assertFalse(confirmed_release({**row, **change}))
