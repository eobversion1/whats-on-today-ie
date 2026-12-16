"""Only exact, fresh, corroborated overnight non-live schedule revisions."""
from datetime import datetime, UTC
from unittest import TestCase
from guide.reconciliation import amended_overnight_sport
from guide.quality import schedule_audit


class OvernightRevisionTests(TestCase):
    def setUp(self):
        self.now = datetime(2026, 12, 16, 23, tzinfo=UTC)
        self.old = dict(id="old", title="Example sailing programme", category="Sport", source="sky-epg-authorised",
                        market="IE", scheduleRegion="IE", skyServiceId="4040", skyEventId="event", programmeId="programme",
                        channel="tnt-sports-4", date="2026-12-20", start="2026-12-20T23:15:00Z",
                        end="2026-12-21T00:15:00Z", endConfidence="confirmed", status="confirmed", sportKind="other",
                        verifiedAt="2026-12-16T20:00:00Z", url="https://awk.epgsky.com/hawk/linear/schedule/20261220/4040")
        self.new = dict(self.old, id="new", start="2026-12-20T23:00:00Z", end="2026-12-21T00:00:00Z",
                        verifiedAt="2026-12-16T21:00:00Z", url=self.old["url"].replace("20261220","20261221"))
        self.next = dict(self.new, id="next", title="Example pool programme", date="2026-12-21",
                         start="2026-12-21T00:00:00Z", end="2026-12-21T01:30:00Z",
                         skyEventId="next-event", programmeId="next-programme")

    def test_correct_revision_preserves_successor_and_old_provenance(self):
        rows = [self.old, self.new, self.next]
        after = amended_overnight_sport(rows, self.now)
        self.assertEqual(len(after), 2)
        self.assertEqual(after[1], self.next)
        self.assertEqual(after[0]["id"], "new")
        self.assertEqual(after[0]["verifiedAt"], self.new["verifiedAt"])
        self.assertEqual(after[0]["corroboration"][0]["id"], "old")
        self.assertEqual(after[0]["originalStart"], self.old["start"])
        self.assertEqual(schedule_audit({"listings": rows}, self.now)["overlappingStarts"], 2)
        self.assertEqual(schedule_audit({"listings": after}, self.now)["overlappingStarts"], 0)

    def test_uncertain_or_live_records_remain_distinct(self):
        for change in (dict(stale=True), dict(publicationEligible=False), dict(sportKind="live-event"),
                       dict(skyEventId="different"), dict(programmeId="different"),
                       dict(verifiedAt="2026-12-16T19:00:00Z"), dict(endConfidence="estimated"),
                       dict(fixtureStart="2026-12-20T23:00:00Z"), dict(broadcast="Live"),
                       dict(providerNewFlag=True), dict(url=self.old["url"]),
                       dict(end="2026-12-21T00:05:00Z"), dict(alternatives=[{"id":"other"}])):
            with self.subTest(change=change):
                rows = [self.old, {**self.new, **change}, self.next]
                self.assertEqual(amended_overnight_sport(rows, self.now), rows)
        for change in (dict(stale=True), dict(skyEventId=self.new["skyEventId"]),
                       dict(start="2026-12-21T00:05:00Z"), dict(verifiedAt=self.old["verifiedAt"]),
                       dict(url=self.old["url"])):
            rows = [self.old, self.new, {**self.next, **change}]
            self.assertEqual(amended_overnight_sport(rows, self.now), rows)
        self.assertEqual(amended_overnight_sport([self.old, self.new], self.now), [self.old, self.new])
        obstruction = dict(self.next, id="obstruction", start="2026-12-20T22:30:00Z", end="2026-12-20T23:05:00Z")
        rows = [self.old, self.new, self.next, obstruction]
        self.assertEqual(amended_overnight_sport(rows, self.now), rows)
