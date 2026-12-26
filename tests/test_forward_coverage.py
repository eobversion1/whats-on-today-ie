"""Forward allocation under the 26 December request backlog."""
from collections import Counter
from datetime import datetime, timedelta, UTC
from unittest import TestCase

from guide import bbc_rms, public_epg as epg, sky_epg
from guide.model import iso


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
