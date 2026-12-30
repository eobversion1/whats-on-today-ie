"""Forward allocation under the 26 December request backlog."""
from collections import Counter
from datetime import datetime, timedelta, UTC
from unittest import TestCase

from guide import bbc_rms, public_epg as epg, sky_epg
from guide.model import iso
from scripts.operational_watch import coverage_backlog, forward_losses


def outlet(job):
    parts = job.name.split(':')
    if job.source == epg.BBC:
        return bbc_rms.SERVICES[parts[1]]
    return sky_epg.SEEDS[parts[1]][parts[2]][0]


class ForwardCoverageTests(TestCase):
    def setUp(self):
        self.now = datetime(2026, 12, 26, 12, 55, tzinfo=UTC)
        self.days = [(self.now.date() + timedelta(days=i)).isoformat() for i in range(7)]
        self.jobs = list(epg.planned_jobs(None, self.now.date(), 7, ('sky', 'bbc', 'film')))

    def plan(self, previous, force=False):
        ordered = epg.priority_plan(self.jobs, self.now.date(), previous)
        result = epg.fair_forward_plan(ordered, previous, self.now, self.now.date(), force)
        self.assertCountEqual([j.name for j in self.jobs], [j.name for j in result])
        return result

    def test_december_26_current_totals_mask_missing_broadcasters(self):
        # Pages 51948287438. Reproduce Tuesday's exact 12 missing services
        # and the shape of the surrounding days without storing programmes.
        today, sun, mon, tue, wed, eve, jan = self.days
        missing = {'bbc-one', 'itv1', 'bbc-one-ni', 'bbc-two-ni', 'rte-one', 'rte2',
                   'tg4', 'vm-one', 'film4', 'channel-4', 'bbc-radio-3', 'bbc-radio-3-unwind'}
        key = missing | {'5', 'gold'}
        tmr = {'bbc-news', 'itv4', 'rte-news', 'sky-sports-news', 'sky-sports-racing'}
        other = [outlet(j) for j in self.jobs if j.day == wed and outlet(j) not in key]
        gaps = {today: set(), sun: tmr, mon: set(), tue: missing, wed: key | set(other[:20]),
                eve: set(other[2:]) | key, jan: set(other) | key}
        old = {}
        for job in self.jobs:
            if not job.day:
                continue
            if outlet(job) in gaps[job.day]:
                old[job.name] = {'error': 'DeferredError'}
            else:
                old[job.name] = {'succeededAt': iso(self.now), 'rows': [{}]}
        for force in (False, True):
            with self.subTest(force=force):
                due = [j for j in self.plan(old, force) if j.day and old[j.name].get('error')]
                # Four requests reserved for calendar and regional directories.
                early = {(j.day, outlet(j)) for j in due[:96]}
                self.assertEqual(len(early), 96)
                for day in self.days:
                    self.assertFalse({(day, c) for c in gaps[day] & key} - early, day)
                self.assertTrue(all((sun, c) in early for c in tmr))
                self.assertEqual(old['sky:IE:2816:' + tue], {'error': 'DeferredError'})

    def test_new_year_weight_is_bounded_and_only_applies_after_initial_coverage(self):
        free = [j for j in self.plan({}) if j.day and j.day >= self.days[2]
                and tuple(j.name.split(':')[1:3]) not in epg.PRIORITY_SOAP_JOBS
                and not (j.day == self.days[2] and tuple(j.name.split(':')[1:3]) in epg.PRIORITY_SKY_JOBS)]
        self.assertEqual(Counter(j.day for j in free[:110]), {d: 22 for d in self.days[2:]})
        counts = Counter(j.day for j in free[:180])
        for day in self.days[-2:]:
            self.assertGreater(counts[day], counts[self.days[3]])
            self.assertLessEqual(counts[day] - min(counts.values()), 6)
            order = [outlet(j) for j in free if j.day == day]
            self.assertLess(order.index('5'), order.index('sky-one'))
            self.assertLess(order.index('sky-cinema-greats'), order.index('sky-one'))
            self.assertLess(order.index('sky-arts'), order.index('sky-one'))
        self.assertEqual(epg._forward_weight('2027-01-02', 45), 45)

    def test_fill_essential_gaps_before_unrelated_checks_on_an_empty_date(self):
        tue, jan = self.days[3], self.days[-1]
        old = {j.name: {'succeededAt': iso(self.now), 'rows': [{}]}
               for j in self.jobs if j.day and j.day != jan}
        for channel in ('rte-one', '5', 'bbc-radio-3-unwind'):
            name = next(j.name for j in self.jobs if j.day == tue and outlet(j) == channel)
            old[name] = {'error': 'DeferredError'}
        due = [j for j in self.plan(old) if j.day and not old.get(j.name, {}).get('succeededAt')]
        self.assertEqual({outlet(j) for j in due[:20] if j.day == tue},
                         {'rte-one', '5', 'bbc-radio-3-unwind'})
        self.assertTrue(any(j.day == jan for j in due[:3]))


class ForwardCoverage(TestCase):
    def test_simultaneous_batches_only_advance_current_forward_rows(self):
        now = datetime(2026, 12, 29, 18, 48, tzinfo=UTC)
        plan = list(epg.planned_jobs(None, now.date(), 7, ("sky", "bbc"), now))
        results = {j.name: dict(rows=[{}], succeededAt=iso(now - timedelta(hours=23))) for j in plan if j.day in ("2026-12-31", "2027-01-01")}
        def candidates():
            return list(epg.forward_renewals(plan, results, now, now.date()))
        first, second = "2026-12-31", "2027-01-01"
        jobs = candidates()
        self.assertEqual([j.day for j in jobs], [first, second] * 68)
        self.assertEqual(jobs[0].name, "sky:IE:2816:" + first)
        night = now.replace(hour=22)
        rollover = {j.name: dict(rows=[{}], succeededAt=iso(night - timedelta(hours=20))) for j in plan}
        self.assertEqual(list(epg.forward_renewals(plan, rollover, night, night.date())), [])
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

    def test_distributed_thirty_december_backlogs_and_early_rotation(self):
        for hour, counts in [(7, [5, 12, 12, 12, 0]), (10, [6, 10, 12, 13, 0])]:
            start = datetime(2026, 12, 30, hour, 52, tzinfo=UTC)
            days = [(start.date() + timedelta(days=i)).isoformat() for i in range(7)]
            checks = {day: {str(i): {"status": "deferred" if i < n else "complete"}
                            for i in range(68)} for day, n in zip(days, [0, 0] + counts)}
            sky = {"id": epg.SKY, "errors": ["ScheduleGapError", "DeferredError"]}
            data = {"attemptedAt": iso(start), "channelChecks": checks,
                    "sources": [sky, {"id": epg.BBC, "errors": ["DeferredError"]}]}
            now = start + timedelta(minutes=15)
            self.assertFalse(coverage_backlog(data, now - timedelta(seconds=1)))
            self.assertTrue(coverage_backlog(data, now))
            sky["errors"].append("HTTP 429")
            self.assertFalse(coverage_backlog(data, now))
            sky["errors"].pop()
            for unit in checks[days[4]].values():
                unit["status"] = "failed"
            self.assertFalse(coverage_backlog(data, now))
            plan = list(epg.planned_jobs(None, start.date(), 7, ("sky", "bbc"), start))
            units = {}
            for day, count in zip(days[2:], counts):
                for job in [j for j in plan if j.day == day][:count]:
                    units[job.name] = dict(rows=[{}], succeededAt=iso(start-timedelta(hours=22)))
            advanced = list(epg.forward_renewals(plan, units, start, start.date()))
            self.assertEqual([j.day for j in advanced[:4]], days[2:6])
            self.assertCountEqual([j.name for j in advanced], units.keys())
            for j in advanced[:8]:
                units[j.name]["deferredAt"] = iso(start)
            self.assertEqual(list(epg.forward_renewals(plan, units, start, start.date())), [])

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

    def test_quiet_run_reduces_next_peak_within_budget(self):
        """Reproduce a quiet refresh followed by the same-day and forward TTLs falling due."""
        from unittest.mock import Mock, patch
        from operational_week import FixtureFeed

        now = datetime(2026, 12, 29, 18, 48, 49, tzinfo=UTC)
        peak = now.replace(hour=22, minute=18, second=33)
        cache = Mock()
        cache.request.side_effect = AssertionError("unexpected network fallback")

        def run(previous, clock):
            feed = FixtureFeed(clock)
            result = epg.units(cache, previous, clock, clock.date(), 7, fetch=feed)
            self.assertLessEqual(feed.requests, 100)
            return result

        units = {}
        for _ in range(7):
            units = run(units, now)
        days = ["2026-12-31", "2027-01-01"]
        # Give 25 and 27 checks the old 18:57 batch time from run 52589463835.
        # Exclude the fixture's intentionally missing Sky service.
        for day, size in zip(days, (25, 27)):
            group = [u for u in units.values() if u.get("day") == day and not u.get("error")]
            self.assertGreaterEqual(len(group), size)
            for unit in group[:size]:
                unit.update(succeededAt="2026-12-28T18:57:42Z", attemptedAt="2026-12-28T18:57:42Z")
                unit.pop("deferredAt", None)
        for unit in units.values():
            if unit.get("day") == "2026-12-29" and not unit.get("error"):
                unit.update(succeededAt="2026-12-29T15:54:00Z", attemptedAt="2026-12-29T15:54:00Z")

        def backlog():
            quiet = run(units, now)
            busy = epg.channel_checks(run(quiet, peak))
            return sum(c["status"] == "deferred" for day in days for c in busy[day].values())

        with patch.object(epg, "forward_renewals", return_value=[]):
            self.assertGreater(backlog(), 0)
        self.assertEqual(backlog(), 0)

    def test_december_30_noon_splits_the_next_near_term_peak(self):
        # Pages 52745515252 had 66 current and 58 next-day checks about
        # to expire. Run 52786961739 could only check 28 of those 58.
        now = datetime(2026, 12, 30, 12, 1, 23, tzinfo=UTC)
        plan = list(epg.planned_jobs(None, now.date(), 2, ("sky", "bbc"), now))
        current = [j for j in plan if j.ttl == 6][:66]
        tomorrow = [j for j in plan if j.ttl == 12][:58]
        units = {j.name: dict(rows=[{}], succeededAt="2026-12-30T07:52:51Z") for j in current}
        for idx, job in enumerate(tomorrow):
            stamp = "2026-12-30T00:11:10Z" if idx < 43 else "2026-12-30T00:16:52Z"
            units[job.name] = dict(rows=[{}], succeededAt=stamp)

        def renew(at=now):
            return list(epg.near_renewals(plan, units, at, at.date(), 100))

        self.assertEqual(renew(), tomorrow[:32])
        self.assertLessEqual(52 + len(renew()), 100)
        self.assertLessEqual(58 - len(renew()), 28)
        for job, delta in zip(tomorrow, (dict(error="ScheduleOverlapError"), dict(rows=[]),
                              dict(deferredAt=iso(now)), dict(partialCoverageSeconds=60),
                              dict(succeededAt=iso(now)), dict(succeededAt=iso(now-timedelta(hours=12))))):
            units[job.name].update(delta)
        self.assertEqual(renew(), tomorrow[6:32])
        for job in current:
            units[job.name]["succeededAt"] = iso(now)
        self.assertEqual(renew(), [])
        night = now.replace(hour=22)
        for job in current + tomorrow:
            units[job.name]["succeededAt"] = iso(night - timedelta(hours=job.ttl-2))
        self.assertEqual(renew(night), [])

    def test_report_distinguishes_retained_rows_from_failed_days_without_cache(self):
        import io
        from contextlib import redirect_stdout
        from scripts.source_review import report

        day = "2026-12-31"
        checked = "2026-12-30T00:11:10Z"
        row = dict(date=day, channel="sky-sports-premier-league", stale=True,
                   title="PRIVATE TEST TITLE", start=day+"T09:00:00Z")
        doc = dict(listings=[row]*38 + [dict(row, date="2026-12-29", start="2026-12-29T09:00:00Z")],
                   channelChecks={day: {row["channel"]: dict(status="failed", checkedAt=checked,
                       failureKind="overlapping schedule"), "times-radio": dict(status="failed",
                       failureKind="incomplete day")}})
        buf = io.StringIO()
        with redirect_stdout(buf):
            report(doc, datetime(2026, 12, 30, 22, 3, 30, tzinfo=UTC))
        self.assertIn("overlapping schedule", buf.getvalue())
        self.assertIn(checked + ", 38 older", buf.getvalue())
        self.assertIn("incomplete day), last check with data none, 0 older", buf.getvalue())
        self.assertNotIn(row["title"], buf.getvalue())
