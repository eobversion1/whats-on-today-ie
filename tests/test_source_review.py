from datetime import datetime, UTC
import unittest
from guide.quality import slot_audit
from scripts.source_review import review


class SourceReviewTest(unittest.TestCase):
    def test_exact_slot_population_and_coverage_gaps(self):
        now = datetime(2026, 12, 16, 12, tzinfo=UTC)
        def row(source, **extra):
            return dict(date="2026-12-16", start="2026-12-16T19:00:00Z",
                        end="2026-12-16T20:00:00Z", channel="bbc-one",
                        status="confirmed", retrievedAt="2026-12-16T11:00:00Z",
                        source=source, **extra)
        rows = [row("sky", season=2), row("tvmaze", season=3),
                row("old", stale=True), row("blocked", publicationEligible=False)]
        document = {"listings": rows, "channelChecks": {
            "2026-12-15": {"bbc-one": {"status": "failed"}},
            "2026-12-16": {"bbc-one": {"status": "complete"},
                           "sky-sports-golf": {"status": "failed"}}}}
        counts, gaps = review(document, now)
        self.assertEqual(sum(counts.values()), slot_audit(rows, now))
        self.assertEqual(dict(counts), {
            ("2026-12-16", "bbc-one", "season-disagreement", ("sky", "tvmaze")): 1})
        self.assertEqual(gaps, [("2026-12-16", "sky-sports-golf", "failed")])
        self.assertNotIn("old", str(counts))
        self.assertNotIn("blocked", str(counts))
