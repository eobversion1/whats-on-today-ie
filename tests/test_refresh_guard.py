"""Reproduce the 23–24 December timing and budget failures without a network."""
from datetime import timedelta
from unittest import TestCase
from unittest.mock import Mock

from guide import editorial_renewal as renewal, public_epg as epg, refresh
from guide.model import iso
from scripts.editorial_ledger import merge, protected_channels
from scripts.operational_watch import original_check_due, stamp
from test_editorial_renewal import MANUAL, SKY, NOW, at
from operational_week import FixtureFeed


class RefreshGuardTests(TestCase):
    def test_six_minutes_before_cache_boundary(self):
        first = stamp("2026-12-24T00:16:30Z")
        now = stamp("2026-12-24T06:10:38Z")
        day = "2026-12-24"
        outlets = {("rte-one", day), ("itv1", day), ("bbc-one", day)}
        cache = Mock()
        cache.request.return_value = "User-agent: *\nDisallow: /"
        def run(previous, clock, exhausted=False):
            feed = FixtureFeed(clock)
            if exhausted:
                feed.requests = feed.budget
            return epg.units(cache, previous, clock, clock.date(), 1, fetch=feed, originals=outlets)
        old = run({}, first)
        before = run(old, first + timedelta(hours=4) - timedelta(seconds=1))
        after = run(old, now)
        blocked = run(old, now, exhausted=True)
        for service in ("IE:2816", "GB-LONDON:3000", "GB-LONDON:6504"):
            key = "sky:" + service + ":" + day
            self.assertEqual(before[key]["succeededAt"], iso(first))
            self.assertEqual(blocked[key]["succeededAt"], iso(first))
            self.assertEqual(after[key]["succeededAt"], iso(now))
            self.assertEqual(after[key]["maxAgeHours"], 12)
        self.assertEqual(after["sky:IE:1270:" + day]["succeededAt"], iso(first))

    def test_optional_renewal_preserves_exact_provenance_and_refuses_weaker_proof(self):
        bindings = renewal.capture_bindings([MANUAL, SKY], {}, NOW)
        now = at("2026-12-18T17:35:00Z")
        self.assertTrue(renewal.fresh(MANUAL, now + timedelta(hours=4)))
        new = dict(SKY, verifiedAt="2026-12-18T17:30:00Z")
        result = renewal.renew_rows([MANUAL, new], bindings, now)[0]
        self.assertEqual(result["verifiedAt"], new["verifiedAt"])
        self.assertEqual(result["originalEvidenceVerifiedAt"], MANUAL["verifiedAt"])
        self.assertEqual(result["maxAgeHours"], 12)
        for change in (dict(stale=True), dict(programmeId="sky:other"),
                       dict(verifiedAt="2026-12-18T10:30:00Z")):
            self.assertEqual(renewal.renew_rows([MANUAL, {**new, **change}], bindings, now)[0], MANUAL)
        self.assertEqual(renewal.renew_rows([MANUAL, new], {}, now)[0], MANUAL)

    def test_missed_hour_warns_early_without_reclassifying_failures(self):
        day = "2026-12-24"
        checked = day + "T00:16:30Z"
        row = dict(MANUAL, date=day, originalDate=day, start=day+"T21:00:00Z",
                   end=day+"T21:30:00Z", verifiedAt=checked, maxAgeHours=12)
        check = {"status": "complete", "checkedAt": checked}
        sky = {"id": epg.SKY, "errors": ["ScheduleIdentityError"]}
        data = {"sources": [sky, {"id": epg.BBC}], "listings": [row],
                "attemptedAt": day+"T06:10:38Z", "channelChecks": {day: {"rte-one": check}}}
        now = stamp(day+"T07:25:38Z")
        self.assertFalse(original_check_due(data, now - timedelta(seconds=1)))
        self.assertTrue(original_check_due(data, now))
        self.assertFalse(original_check_due(data, stamp(day+"T08:17:00Z")))
        for state in ("failed", "deferred"):
            check["status"] = state
            self.assertFalse(original_check_due(data, now))
        check["status"] = "complete"
        for error in ("HTTP 429", "TimeoutError", "HTTP 403"):
            sky["errors"] = [error]
            self.assertFalse(original_check_due(data, now))

    def test_main_event_late_join_survives_cold_cache_and_budget_pressure(self):
        now = stamp("2026-12-23T19:37:16Z")
        day = "2026-12-27"
        key = "darts:2026-12-27T21:00:00.000Z"
        slot = dict(key=key, title="Live World Darts Championship", source=epg.SKY,
                    channel="sky-sports-main-event", start=day+"T21:00:00Z", end=day+"T23:00:00Z",
                    verifiedAt="2026-12-22T16:54:52Z", expiresAt="2026-12-24T16:54:52Z",
                    platform=None, manualOnly=False, stages=["magazine", "timeline"])
        report = {"snapshot":iso(now), "days":[{"day":day, "watchSlots":[slot]}]}
        ledger = merge(None, report, {}, now)
        protected = protected_channels(ledger, now)
        self.assertEqual(protected, {("sky-sports-main-event", day)})
        jobs = list(epg.planned_jobs(None, now.date(), 7, ("sky","bbc","film")))
        ordered = epg.priority_plan(jobs, now.date())
        name = "sky:IE:4007:" + day
        for force in (False, True):
            def first(previous, channels):
                plan = epg.fair_forward_plan(ordered, previous, now, now.date(), force,
                                             protected=channels)
                return {j.name for j in plan[:97]}
            self.assertNotIn(name, first({}, set()))
            self.assertIn(name, first({}, protected))
            self.assertNotIn(name, first({name: {"succeededAt":iso(now)}}, protected))
        self.assertFalse(protected_channels(ledger, stamp(slot["end"])))
        ledger["changes"][key] = {"status":"cancelled"}
        self.assertFalse(protected_channels(ledger, now))
