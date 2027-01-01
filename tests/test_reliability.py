"""Regression cases for January's missed refresh, gaps and numbering schemes."""
import json
from datetime import datetime, timedelta
from unittest import TestCase
from unittest.mock import Mock, patch

from guide import public_epg as epg, refresh, sources
from guide.model import iso, listing
from guide.reconciliation import reconcile_tv
from scripts.overnight_watch import watch
from scripts.reliability import sample, window
from test_sky_epg import parse, event

NOW = datetime.fromisoformat('2027-01-01T22:42:41Z')
DAY = '2027-01-01'


class ReliabilityTests(TestCase):
    def test_six_hour_evening_gap_without_cron(self):
        run = dict(id=53167212194, head_sha="b"*40, run_attempt=1, event="schedule", head_branch="main",
                   updated_at="2027-01-01T16:40:00Z", conclusion="success", path=".github/workflows/refresh.yml")
        manifest = dict(workflowRunId=str(run["id"]), workflowRunAttempt="1", sourceCommit=run["head_sha"],
                        sourceCheckedAt="2027-01-01T16:38:45Z")
        clock = datetime.fromisoformat(run["updated_at"])
        def sleep(seconds):
            nonlocal clock
            clock += timedelta(seconds=seconds)
        def simulate(event):
            return watch(dict(run, event=event), lambda *_: json.dumps(manifest), lambda: clock, sleep, all_hours=True)
        self.assertFalse(simulate("workflow_dispatch"))
        self.assertTrue(simulate("schedule"))
        self.assertEqual(iso(clock), "2027-01-01T18:38:45Z")
        manifest["workflowRunId"] = str(run["id"]+1)
        self.assertFalse(simulate("push"))

    def test_evening_gap_keeps_unbroken_remainder_and_reports_partial(self):
        for sid, missing in (("2816", 1200), ("4018", 600), ("4015", 4800), ("1262", 21600)):
            start = iso(NOW.replace(hour=0, minute=0, second=0) + timedelta(seconds=missing))
            rows = parse(event(start, 43200-missing, "a"), event(DAY+"T12:00:00Z",43200,"b"),
                         sid=sid, day="20270101")
            name = "sky:IE:"+sid+":"+DAY
            job = refresh.Job(name, epg.SKY, DAY, 6, lambda: epg.checked_sky_day(rows, DAY, NOW), False)
            unit = refresh.run_job(job, {}, NOW, False)
            self.assertEqual(unit["partialCoverageSeconds"], missing)
            self.assertTrue(epg.valid_cached_epg_unit(name, unit))
            self.assertFalse(epg.valid_cached_epg_unit(name, dict(unit, partialCoverageSeconds=60)))
            self.assertEqual(epg.channel_checks({name:unit})[DAY][rows[0]["channel"]]["status"],"failed")
            self.assertFalse(refresh.published_snapshot({name:unit}, NOW, NOW.date(), NOW.date())["listings"][-1]["stale"])
            old = dict(unit, rows=[dict(unit["rows"][0], start=DAY+"T00:00:00Z")])
            old.pop("partialCoverageSeconds")
            self.assertEqual(refresh.run_job(job, old, NOW, True)["error"],"ScheduleGapError")
            with self.assertRaises(epg.ScheduleGapError):
                epg.checked_sky_day(rows, DAY, NOW.replace(hour=17))
            for change in (dict(start=DAY+"T12:01:00Z"), dict(start=DAY+"T11:59:00Z"),
                           dict(end=DAY+"T23:59:00Z"), dict(channel="unknown"), dict(skyEventId=None)):
                with self.assertRaises((epg.ScheduleGapError, epg.ScheduleOverlapError)):
                    epg.checked_sky_day([rows[0],dict(rows[1],**change)], DAY, NOW)

    def test_one_authorised_virgin_read_supplies_real_tomorrow_gaps_only(self):
        tomorrow = "2027-01-02"
        cache = Mock()
        cache.request.return_value = "User-agent: *\nAllow: /"
        def show(day, channel):
            return listing("Programme", "TV", "virgin", sources.VIRGIN_GUIDE, channel=channel,
                           start=day+"T20:00:00Z", end=day+"T20:30:00Z")
        def plan(*_):
            for day in [DAY, tomorrow]:
                for sid, c in [("3881","vm-one"),("1046","vm-two"),("2817","vm-three"),("1316","vm-four")]:
                    def supply(day=day, channel=c):
                        if day == tomorrow and channel == "vm-one":
                            raise epg.ScheduleGapError()
                        return [{"channel":channel}]
                    yield refresh.Job(f"sky:IE:{sid}:{day}", epg.SKY, day, 3, supply, False)
        items = [show(d, c) for d in [DAY,tomorrow] for c in epg.VIRGIN_CHANNELS]
        with patch.object(epg, "planned_jobs", side_effect=plan), patch.object(sources, "virgin", return_value=items):
            units = epg.units(cache, {}, NOW, NOW.date(), 2, fetch=lambda u:None)
        self.assertEqual(cache.request.call_count, 2)
        visible = epg.publication_units(units, NOW)
        self.assertNotIn("virgin-authorised:"+DAY, visible)
        backup, = visible["virgin-authorised:"+tomorrow]["rows"]
        self.assertEqual((backup["channel"], backup["date"], backup["source"]), ("vm-one",tomorrow,epg.VIRGIN))
        self.assertEqual(epg.channel_checks(units)[tomorrow]["vm-one"]["status"],"failed")

    def test_only_exact_dated_subjects_resolve_numbering(self):
        day = '2027-01-03'
        shared = dict(start=day+"T13:15:00Z", end=day+"T13:50:00Z", date=day, verifiedAt=iso(NOW),
                      category="TV", channel="bbc-one", market="GB", status="confirmed", season=2027)
        a = dict(shared, id="a", source=epg.SKY, programmeId="sky:a", skyEventId="a", seriesId="sky:s",
                 endConfidence="confirmed", title="Songs of Praise: Faith and Fitness", episodeNumber=52,
                 scheduleRegion="GB-LONDON", skyServiceId="3000", providerNewFlag=False)
        b = dict(shared, id="b", title="Songs of Praise", source="tvmaze-gb", broadcast="New",
                 episodeNumber=1, episodeId="tvmaze:3860779", originalDate=day, endConfidence="estimated",
                 url="https://www.tvmaze.com/episodes/3860779/songs-of-praise-2027-01-03-faith-and-fitness")
        result, = reconcile_tv([b,a],NOW)
        self.assertEqual(result["corroboration"][0]["episodeNumber"], 1)
        self.assertEqual(result["episodeNumber"],52)
        self.assertNotIn("broadcast",result)
        for change in (dict(broadcast="Repeat"), dict(stale=True), dict(episodeId="tvmaze:99"),
                       dict(url=b["url"]+"-x"), dict(originalDate=DAY), dict(end=day+"T13:45:00Z")):
            self.assertEqual(len(reconcile_tv([a,dict(b,**change)],NOW)),2)
        self.assertEqual(len(reconcile_tv([a, b, dict(a,id="c")], NOW)),3)

    def test_rolling_counts_deduplicate_exclude_future_and_expire(self):
        data = {"attemptedAt":iso(NOW), "quality":{"staleRows":9,"audit":{"startConflicts":14}},
                "channelChecks":{f"2027-01-0{i}":{"a":{"status":"complete"}, "b":{"status":"deferred"}}
                                for i in range(1,8)}}
        latest = sample(10,data)
        self.assertEqual((latest["complete"],latest["total"],latest["deferred"]), (7,14,7))
        history = [dict(latest, run=abs(i)+100 if i < 0 else i, at=iso(NOW-timedelta(days=i))) for i in [-1,1,7,30]]
        self.assertEqual([x["run"] for x in window(history+[latest],latest,7)], [1,10])
        self.assertEqual([x["run"] for x in window(history,latest,30)], [7,1,10])
        del data["channelChecks"]["2027-01-07"]["a"]
        with self.assertRaises(ValueError):
            sample(11,data)
