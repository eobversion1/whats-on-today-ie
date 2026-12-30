"""V397.6: two adjacent days lost 39 checks in the 29 December run."""
from datetime import datetime, timedelta, UTC
from unittest import TestCase
from guide import public_epg as epg
from guide.model import iso
from scripts.operational_watch import coverage_backlog, forward_losses


class ForwardCoverage(TestCase):
    def test_simultaneous_batches_only_advance_current_forward_rows(self):
        now = datetime(2026, 12, 29, 18, 48, tzinfo=UTC)
        plan = list(epg.planned_jobs(None, now.date(), 7, ("sky", "bbc"), now))
        results = {j.name: dict(rows=[{}], succeededAt=iso(now - timedelta(hours=23))) for j in plan}
        def candidates():
            return list(epg.forward_renewals(plan, results, now, now.date()))
        first, second = "2026-12-31", "2027-01-01"
        jobs = candidates()
        self.assertEqual([j.day for j in jobs], [first, second] * 68)
        self.assertEqual(jobs[0].name, "sky:IE:2816:" + first)
        for job, delta in zip(jobs, (dict(error="ScheduleGapError"), dict(rows=[]),
                                     dict(succeededAt=iso(now-timedelta(hours=24))),
                                     dict(succeededAt=iso(now-timedelta(hours=19))),
                                     dict(partialCoverageSeconds=60), dict(deferredAt=iso(now)))):
            results[job.name].update(delta)
        self.assertFalse(set(j.name for j in jobs[:6]) & {j.name for j in candidates()})
        for j in jobs:
            if j.day == second:
                results[j.name]["error"] = "DeferredError"
        self.assertEqual(candidates(), [])

    def test_two_large_gaps_distinct_from_one_distant_day_and_provider_pause(self):
        start = datetime(2026, 12, 29, 22, 18, 33, tzinfo=UTC)
        now = start + timedelta(minutes=15)
        checks = {(start.date()+timedelta(days=n)).isoformat():
                  {str(i): {"status": "deferred" if i < count else "complete"} for i in range(68)}
                  for n, count in enumerate([0, 0, 16, 23, 3, 0, 0])}
        data = {"attemptedAt": iso(start), "channelChecks": checks,
                "sources": [{"id": epg.SKY, "errors": ["ScheduleGapError", "DeferredError"]},
                            {"id": epg.BBC, "errors": ["DeferredError"]}]}
        self.assertFalse(coverage_backlog(data, now-timedelta(seconds=1)))
        self.assertTrue(coverage_backlog(data, now))
        data["sources"][0]["errors"].append("HTTP 429")
        self.assertFalse(coverage_backlog(data, now))
        data["sources"][0]["errors"].pop()
        for i in range(3):
            checks["2026-12-31"][str(i)]["status"] = "failed"
        self.assertFalse(coverage_backlog(data, now))

    def test_compare_overlapping_dates_and_ignore_small_or_elapsed_changes(self):
        now = datetime(2026, 12, 30, tzinfo=UTC)
        def report(days):
            return {"days": [dict(day=d, timelineCount=n, editionCount=m) for d,n,m in days]}
        a = report([("2026-12-29",35,32),("2026-12-31",29,27),("2027-01-01",45,37),("2027-01-02",33,30)])
        b = report([("2026-12-31",22,20),("2027-01-01",32,25),("2027-01-02",29,26),("2027-01-05",0,0)])
        losses = list(forward_losses(a,b,now))
        self.assertEqual(len(losses),2)
        self.assertIn("timeline 29 to 22",losses[0])
        self.assertIn("cards 37 to 25",losses[1])
        self.assertEqual(list(forward_losses(b,a,now)),[])
