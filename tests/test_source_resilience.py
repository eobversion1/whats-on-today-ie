"""Offline regression: an outlet outage must not conceal a current alternate."""
from datetime import UTC, datetime, timedelta
from unittest import TestCase
from guide.model import listing, reconciled, iso
from guide.quality import fresh
from scripts.source_review import dependencies

NOW = datetime(2026, 12, 16, 23, tzinfo=UTC)


def broadcast(source, channel, start, end):
    return listing("Synthetic episode", "TV", source, "https://example.test/guide",
                   start=start, end=end, channel=channel, episodeId="test:episode",
                   verifiedAt=iso(NOW), retrievedAt=iso(NOW), maxAgeHours=12,
                   stale=False, endConfidence="confirmed")


class AlternateRecoveryTests(TestCase):
    def setUp(self):
        self.primary = broadcast("sky-epg-authorised", "bbc-one", "2026-12-17T19:00:00Z",
                                 "2026-12-17T20:00:00Z")
        self.backup = broadcast("tvmaze-gb", "bbc-one-ni", "2026-12-17T19:30:00Z",
                                "2026-12-17T20:30:00Z")

    def test_outage_and_recovery(self):
        healthy, = reconciled([self.primary, self.backup])
        self.assertEqual(healthy["id"], self.primary["id"])
        self.assertEqual(healthy["alternatives"][0]["channel"], self.backup["channel"])
        stale = {**self.primary, "stale": True}
        for order in ([stale, self.backup], [self.backup, stale]):
            result = reconciled(order)
            self.assertEqual(len(result), 2)
            self.assertEqual({r["id"] for r in result}, {self.primary["id"], self.backup["id"]})
            surviving, = [r for r in result if fresh(r, NOW)]
            self.assertEqual(surviving, self.backup)
            self.assertEqual(next(r for r in result if r["id"] == stale["id"]), stale)
        restored, = reconciled([self.primary, self.backup])
        self.assertEqual(restored, healthy)
        self.assertFalse(any(fresh(r, NOW) for r in reconciled([stale, {**self.backup, "stale": True}])))

    def test_dependency_counts_distinct_visible_offers_not_corroboration(self):
        healthy, = reconciled([self.primary, self.backup])
        doc = {"listings": [healthy, {**self.primary, "source":"verified",
                 "corroboration":[{"source":"unapproved"}]}, {**self.backup, "stale":True}]}
        channels, unique = dependencies(doc, NOW)
        self.assertEqual(channels, {"bbc-one":{"sky-epg-authorised","verified"},
                                    "bbc-one-ni":{"tvmaze-gb"}})
        self.assertEqual(unique, {"tvmaze-gb":1})
        self.assertEqual(dependencies(doc, NOW+timedelta(hours=13)), ({}, {}))
