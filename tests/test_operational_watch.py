"""Regression coverage for the December 15 operational incident."""
import unittest
import shutil
from scripts.operational_watch import gate
import hashlib
import json
from pathlib import Path
import tempfile
from datetime import datetime, timezone, timedelta
from scripts.operational_watch import age_reasons, projection_reasons, recovery_blocker, exact_findings, expiry_findings, snapshot_identity

UTC = timezone.utc
DAY = "2026-12-15"
BUILD = datetime(2026, 12, 15, 1, 22, tzinfo=UTC)


def report(count, day=DAY, failures=()):
    return {"days": [{"day": day, "timelineCount": count}], "failures": list(failures)}


class TestOperationalWatch(unittest.TestCase):
    def test_unverified_coverage_prompts_do_not_trigger_blind_recovery(self):
        evidence = report(30)
        evidence["days"][0]["reviewNotes"] = ["Check TG4", "Check Raw"]
        recover, operator, notes = expiry_findings(evidence, BUILD)
        self.assertFalse(recover or operator)
        self.assertEqual(notes, [DAY+" · Check TG4", DAY+" · Check Raw"])

    def test_detect_missed_refresh_before_freshness_cliff(self):
        data = {"attemptedAt": BUILD.isoformat()}
        self.assertFalse(age_reasons(data, BUILD + timedelta(hours=4, minutes=59)))
        self.assertTrue(age_reasons(data, BUILD + timedelta(hours=5)))
        self.assertTrue(age_reasons(data, BUILD + timedelta(hours=12, minutes=54)))

    def test_actual_incident_shape(self):
        self.assertTrue(projection_reasons(report(47), report(4),
                                           BUILD + timedelta(hours=12, minutes=54)))

    def test_early_depletion_even_when_snapshot_recent(self):
        self.assertTrue(projection_reasons(report(40), report(30), BUILD))
        self.assertFalse(projection_reasons(report(40), report(37), BUILD))

    def test_visible_timeline_and_pre_curation_losses_are_independent(self):
        before, after = report(35), report(35)
        before["days"][0]["eligibleCount"] = 45
        after["days"][0]["eligibleCount"] = 45
        self.assertFalse(projection_reasons(before, after, BUILD))
        after["days"][0]["eligibleCount"] = 33
        self.assertIn("eligibility", projection_reasons(before, after, BUILD)[0])
        after["days"][0].update(eligibleCount=45, timelineCount=25)
        self.assertIn("timeline", projection_reasons(before, after, BUILD)[0])

    def test_quiet_day_is_not_a_failure(self):
        self.assertFalse(projection_reasons(report(3), report(3), BUILD))
        self.assertFalse(projection_reasons(report(0), report(0), BUILD))
        self.assertTrue(projection_reasons(report(3), report(0), BUILD))

    def test_civil_date_rollover(self):
        tomorrow = BUILD + timedelta(days=1)
        self.assertTrue(projection_reasons(report(47), report(47), tomorrow))
        self.assertFalse(projection_reasons(report(9, "2026-12-16"),
                                            report(9, "2026-12-16"), tomorrow))

    def test_editorial_contract_failure(self):
        self.assertTrue(projection_reasons(report(47), report(47, failures=["missing"]), BUILD))

    def test_invalid_future_clock(self):
        self.assertTrue(age_reasons({"attemptedAt": (BUILD + timedelta(hours=1)).isoformat()}, BUILD))

    def test_recovery_is_bounded_and_new(self):
        def run(status, event, age):
            return {"status": status, "event": event,
                    "created_at": (BUILD - timedelta(hours=age)).isoformat()}
        self.assertIsNone(recovery_blocker([], BUILD))
        self.assertTrue(recovery_blocker([run("queued", "schedule", 0)], BUILD))
        self.assertTrue(recovery_blocker([run("completed", "workflow_dispatch", 1)], BUILD))
        self.assertIsNone(recovery_blocker([run("completed", "workflow_dispatch", 2)], BUILD))
        self.assertIsNone(recovery_blocker([run("completed", "schedule", 1)], BUILD))


def slot(key="dated-soap:fair city:rte-one:2026-12-15T20:00:00.000Z", **changes):
    return {"key":key, "title":"Fair City", "start":"2026-12-15T20:00:00Z",
            "end":"2026-12-15T20:30:00Z", "source":"verified",
            "verifiedAt":"2026-12-15T01:00:00Z", "expiresAt":"2026-12-16T13:00:00Z",
            "stages":["magazine","timeline"], "manualOnly":False, **changes}


def exact_report(rows=(), changes=(), events=(), day=DAY, count=53):
    return {"days":[{"day":day,"timelineCount":count,"watchSlots":list(rows),
                     "explicitChanges":list(changes),"eventReviews":list(events)}], "failures":[]}


class TestExactWatch(unittest.TestCase):
    def test_restored_darts_primary_still_carries_exact_late_join(self):
        # V384 recovery: Main Event alone was selected while Darts was deferred.
        def transmission(channel, start):
            return dict(id=channel, channel=channel, title="Live World Darts Championship", date=DAY,
                        start=DAY+"T"+start+":00Z", end=DAY+"T23:00:00Z", endConfidence="confirmed",
                        market="IE", status="confirmed", category="Sport", source="sky-epg-authorised",
                        sportKind="live-labelled-event", competition="World Darts Championship",
                        programmeId="sky:one-session", verifiedAt=DAY+"T01:00:00Z", maxAgeHours=24)
        main = transmission("sky-sports-darts", "19:00")
        join = transmission("sky-sports-main-event", "19:30")
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            for name in ("public-defaults.json", "editorial.json"):
                shutil.copy(Path(__file__).resolve().parents[1]/"site"/"data"/name, directory)
            def project(rows):
                data = dict(schemaVersion=1, market="IE", timezone="Europe/Dublin", range=[DAY,DAY],
                            attemptedAt=BUILD.isoformat(), listings=rows,
                            sources=[dict(id=main["source"], status="ok", count=len(rows))])
                (directory/"schedule.json").write_text(json.dumps(data))
                return gate(directory, BUILD)
            prior = project([join])
            restored = project([main, join])
            self.assertEqual(prior["days"][0]["watchSlots"][0]["start"], join["start"])
            self.assertEqual([s["start"] for s in restored["days"][0]["watchSlots"]], [main["start"]])
            def losses(current):
                return exact_findings(prior, current, BUILD, "ledger")[0]
            self.assertFalse(losses(restored))
            self.assertTrue(losses(project([main])))
            self.assertTrue(losses(project([main, {**join, "stale": True}])))
            self.assertTrue(losses(project([main, {**join, "start": DAY+"T19:35:00Z"}])))
            self.assertTrue(losses(project([main, {**join, "channel": "sky-sports-mix", "id": "mix"}])))

    def test_two_missing_picks_are_detected_below_old_count_threshold(self):
        old = [slot(),slot("dated-tv:the one show:bbc-one:2026-12-15T19:00:00.000Z",
                           title="The One Show",start="2026-12-15T19:00:00Z")]
        before, after = exact_report(old), exact_report(count=51)
        self.assertFalse(projection_reasons(before,after,BUILD))
        recover, operator, notes = exact_findings(before,after,BUILD,"since publication")
        self.assertEqual(len(recover),2)
        self.assertFalse(operator or notes)
        self.assertTrue(any("Fair City" in r for r in recover))
        self.assertTrue(any("The One Show" in r for r in recover))

    def test_exact_key_and_stage_not_merely_series_or_count(self):
        old = slot()
        replacement = slot(old["key"]+":different",start="2026-12-15T21:00:00Z")
        partial = slot(stages=["timeline"])
        self.assertEqual(len(exact_findings(exact_report([old]),exact_report([replacement]),BUILD,"prior")[0]),1)
        self.assertIn("magazine",exact_findings(exact_report([old]),exact_report([partial]),BUILD,"prior")[0][0])
        self.assertFalse(any(exact_findings(exact_report([old]),exact_report([old]),BUILD,"prior")))

    def test_cancellation_requires_exact_identity_and_current_source(self):
        old = slot()
        change = {"key":old["key"],"status":"cancelled","source":"verified","verifiedAt":"2026-12-15T01:15:00Z"}
        recover, operator, notes = exact_findings(exact_report([old]),exact_report(changes=[change]),BUILD,"prior")
        self.assertFalse(recover or operator)
        self.assertIn("explicitly cancelled",notes[0])
        for bad in [{"key":"other"},{"source":"unrelated"},{"verifiedAt":"2026-12-14T01:00:00Z"}]:
            self.assertTrue(exact_findings(exact_report([old]),exact_report(changes=[{**change,**bad}]),BUILD,"prior")[0])

    def test_ongoing_retained_but_elapsed_and_outside_overlap_not_required(self):
        old = slot()
        self.assertTrue(exact_findings(exact_report([old]),exact_report(),stamp_for_test("2026-12-15T20:10:00Z"),"prior")[0])
        self.assertFalse(any(exact_findings(exact_report([old]),exact_report(),stamp_for_test("2026-12-15T20:31:00Z"),"prior")))
        self.assertFalse(any(exact_findings(exact_report([old]),exact_report(day="2026-12-16"),BUILD,"prior")))

    def test_manual_platform_loss_is_not_automatic_refresh(self):
        old = slot("wwe-event",title="WWE Raw",manualOnly=True)
        recover, operator, notes = exact_findings(exact_report([old]),exact_report(),BUILD,"prior")
        self.assertFalse(recover or notes)
        self.assertIn("WWE Raw",operator[0])

    def test_imminent_expiry_within_viewing_window(self):
        now=stamp_for_test("2026-12-15T19:00:00Z")
        old=slot(expiresAt="2026-12-15T20:10:00Z")
        self.assertTrue(expiry_findings(exact_report([old]),now)[0])
        self.assertFalse(expiry_findings(exact_report([slot(expiresAt="2026-12-15T21:00:00Z")]),now)[0])
        self.assertTrue(expiry_findings(exact_report([{**old,"manualOnly":True}]),now)[1])
        self.assertFalse(expiry_findings(exact_report([old]),BUILD)[0])

    def test_manual_event_review_early_and_near_airing(self):
        event={"title":"WWE Raw","start":"2026-12-15T20:00:00Z","verifiedAt":"2026-12-14T01:00:00Z",
               "expiresBeforeAiring":True,"unresolved":True,"due":True,"requiresPersonal":True}
        self.assertTrue(expiry_findings(exact_report(events=[event]),BUILD)[2])
        self.assertTrue(expiry_findings(exact_report(events=[event]),stamp_for_test("2026-12-15T19:00:00Z"))[1])
        self.assertFalse(expiry_findings(exact_report(events=[{**event,"requiresPersonal":False}]),stamp_for_test("2026-12-15T19:00:00Z"))[1])

    def test_manifest_binds_actual_schedule_bytes_and_timestamp(self):
        with tempfile.TemporaryDirectory() as work:
            folder=Path(work)
            data={"attemptedAt":BUILD.isoformat()}
            payload=json.dumps(data).encode()
            (folder/"schedule.json").write_bytes(payload)
            manifest=folder/"build-provenance.json"
            doc={"sourceCommit":"a"*40,"workflowRunId":"123","sourceCheckedAt":BUILD.isoformat(),
                 "scheduleSha256":hashlib.sha256(payload).hexdigest()}
            manifest.write_text(json.dumps(doc))
            self.assertEqual(snapshot_identity(folder,manifest),(doc,data))
            (folder/"schedule.json").write_bytes(payload+b" ")
            with self.assertRaises(ValueError):
                snapshot_identity(folder,manifest)


def stamp_for_test(value):
    return datetime.fromisoformat(value.replace("Z","+00:00"))

class RefreshTimingTests(unittest.TestCase):
    def test_december_26_incomplete_day_does_not_block_unrelated_catchup(self):
        from scripts.operational_watch import coverage_backlog, preventive_due
        start = stamp_for_test("2026-12-26T05:47:04Z")
        now = stamp_for_test("2026-12-26T08:35:24Z")
        sky = {"id": "sky-epg-authorised",
               "errors": ["DeferredError", "IncompleteDay", "ScheduleGapError"]}
        checks = {}
        for offset, deferred in enumerate((0, 25, 0, 0, 11, 52, 68)):
            day = (start.date() + timedelta(days=offset)).isoformat()
            checks[day] = {str(i): {"status": "deferred" if i < deferred else "complete"}
                           for i in range(68)}
        checks["2026-12-31"]["67"]["status"] = "failed"
        data = {"attemptedAt": start.isoformat(), "channelChecks": checks,
                "sources": [sky, {"id": "bbc-rms-authorised", "errors": ["DeferredError"]}]}
        self.assertTrue(coverage_backlog(data, now))
        self.assertIsNone(recovery_blocker([], now))
        self.assertFalse(age_reasons(data, now))
        for error in ("HTTP 403", "HTTP 429", "HTTP 503", "TimeoutError", "unknown"):
            with self.subTest(error=error):
                sky["errors"].append(error)
                self.assertFalse(coverage_backlog(data, now))
                self.assertFalse(preventive_due(data, now))
                sky["errors"].pop()

    def test_missed_hourly_runs_with_no_backlog(self):
        from scripts.operational_watch import coverage_backlog, preventive_due
        start = stamp_for_test("2026-12-26T05:47:04Z")
        data = {"attemptedAt": start.isoformat(), "sources": [
            {"id": "sky-epg-authorised", "errors": []},
            {"id": "bbc-rms-authorised", "errors": []}]}
        due = start + timedelta(hours=2)
        self.assertFalse(coverage_backlog(data, due))
        self.assertFalse(preventive_due(data, due - timedelta(seconds=1)))
        self.assertTrue(preventive_due(data, due))
        self.assertFalse(preventive_due(data, start + timedelta(hours=5)))
        data["sources"].pop()
        self.assertFalse(preventive_due(data, due))
        self.assertTrue(preventive_due(data, start + timedelta(hours=3)))

    def test_december_21_delayed_schedule(self):
        from scripts.operational_watch import preventive_due
        data = {"attemptedAt": "2026-12-21T10:41:00Z"}
        start = datetime.fromisoformat(data["attemptedAt"].replace("Z", "+00:00"))
        for minutes, early, expired in [(179, False, False), (180, True, False),
                                        (299, True, False), (300, False, True),
                                        (450, False, True)]:
            now = start + timedelta(minutes=minutes)
            self.assertEqual(preventive_due(data, now), early)
            self.assertEqual(bool(age_reasons(data, now)), expired)

    def test_december_21_budget_backlog_is_distinct_from_provider_failure(self):
        from scripts.operational_watch import coverage_backlog
        start = datetime(2026, 12, 21, 15, 50, 9, tzinfo=UTC)
        now = start + timedelta(minutes=15)
        def services(n):
            return {str(i): {"status": "deferred" if i < n else "complete"} for i in range(68)}
        checks = {f"2026-12-{day}": services(n)
                  for day, n in enumerate((0, 0, 25, 53, 51, 49, 16), 21)}
        sky = {"id":"sky-epg-authorised", "errors":["DeferredError", "ScheduleGapError"]}
        data = {"attemptedAt":start.isoformat(), "channelChecks":checks,
                "sources":[sky, {"id":"bbc-rms-authorised", "errors":[]}]}
        self.assertTrue(coverage_backlog(data, now))
        self.assertFalse(coverage_backlog(data, now - timedelta(seconds=1)))
        for error in ("HTTP 429", "HTTP 403", "HTTP 503", "URLError", "TimeoutError"):
            sky["errors"] = ["DeferredError", error]
            self.assertFalse(coverage_backlog(data, now))
        sky["errors"] = ["DeferredError"]
        checks.update({f"2026-12-{d}": services(0) for d in range(21, 28)})
        checks["2026-12-20"] = services(68)
        checks["2026-12-24"] = services(67)
        checks["2026-12-24"]["67"] = {"status":"failed"}
        self.assertFalse(coverage_backlog(data, now))
        checks["2026-12-24"]["67"] = {"status":"deferred"}
        self.assertTrue(coverage_backlog(data, now))

    def test_december_23_distributed_backlog_after_missed_hour(self):
        from scripts.operational_watch import coverage_backlog
        start = stamp_for_test("2026-12-23T13:16:48Z")
        now = start + timedelta(minutes=75)
        def services(n):
            return {str(i): {"status": "deferred" if i < n else "complete"} for i in range(68)}
        checks = {f"2026-12-{day}": services(n)
                  for day, n in enumerate((0, 0, 0, 0, 6, 5, 7), 23)}
        sky = {"id": "sky-epg-authorised", "errors": ["DeferredError", "ScheduleGapError"]}
        data = {"attemptedAt": start.isoformat(), "channelChecks": checks,
                "sources": [sky, {"id": "bbc-rms-authorised", "errors": []}]}
        self.assertTrue(coverage_backlog(data, now))
        self.assertFalse(coverage_backlog(data, now - timedelta(seconds=1)))
        for error in ("HTTP 429", "HTTP 403", "TimeoutError"):
            sky["errors"] = [error]
            self.assertFalse(coverage_backlog(data, now))
        sky["errors"] = ["DeferredError"]
        checks["2026-12-29"] = services(5)
        self.assertFalse(coverage_backlog(data, now))
        checks["2026-12-29"] = services(18)
        checks["2026-12-27"] = checks["2026-12-28"] = services(0)
        self.assertFalse(coverage_backlog(data, now))
        checks["2026-12-28"] = {str(i): {"status": "failed"} for i in range(68)}
        self.assertFalse(coverage_backlog(data, now))

    def test_december_22_staggered_checks_do_not_force_or_duplicate_refreshes(self):
        from scripts.operational_watch import preventive_due
        workflows = Path(__file__).resolve().parents[1] / ".github/workflows"
        health = (workflows / "health.yml").read_text()
        self.assertIn('cron: "7,22,37,52 * * * *"', health)
        self.assertIn('--ref main -f preventive=true', health)
        self.assertIn("github.event_name == 'workflow_dispatch' && !inputs.preventive",
                      (workflows / "refresh.yml").read_text())
        data = {"attemptedAt": "2026-12-22T06:50:25Z"}
        for time in ("09:52:00", "10:22:00", "11:27:28"):
            now = stamp_for_test(f"2026-12-22T{time}Z")
            self.assertTrue(preventive_due(data, now))
            self.assertFalse(age_reasons(data, now))
            self.assertIsNone(recovery_blocker([], now))
            self.assertTrue(recovery_blocker([{"status": "in_progress"}], now))
        run = dict(status="completed", event="workflow_dispatch", created_at="2026-12-22T11:27:29Z")
        self.assertTrue(recovery_blocker([run], stamp_for_test("2026-12-22T11:37:00Z")))


class December28RecoveryTests(unittest.TestCase):
    def test_recent_publication_with_older_service_checks(self):
        from scripts.operational_watch import preventive_due
        start = stamp_for_test("2026-12-28T08:04:58Z")
        now = start + timedelta(minutes=75)
        checks = {str(i): dict(status="complete", checkedAt="2026-12-28T08:00:40Z")
                  for i in range(68)}
        sky = {"id": "sky-epg-authorised", "errors": ["ScheduleGapError"]}
        data = {"attemptedAt": start.isoformat(), "channelChecks": {"2026-12-28": checks},
                "sources": [sky, {"id": "bbc-rms-authorised", "errors": []}]}
        self.assertTrue(age_reasons(data, stamp_for_test("2026-12-28T15:00:00Z")))
        self.assertFalse(preventive_due(data, now))
        for i in range(17):
            checks[str(i)]["checkedAt"] = (now - timedelta(hours=6)).isoformat()
        self.assertFalse(preventive_due(data, now - timedelta(seconds=1)))
        self.assertTrue(preventive_due(data, now))
        for state in ("failed", "deferred"):
            checks["0"]["status"] = state
            self.assertFalse(preventive_due(data, now))
        checks["0"]["status"] = "complete"
        for error in ("HTTP 403", "HTTP 429", "TimeoutError"):
            sky["errors"] = [error]
            self.assertFalse(preventive_due(data, now))

    def test_post_publish_check_cannot_dispatch_a_refresh(self):
        path = Path(__file__).resolve().parents[1] / ".github/workflows"
        health = (path / "health.yml").read_text()
        self.assertIn('cron: "29,44 * * * *"', health)
        self.assertIn('workflows: ["Refresh and deploy Irish guide"]', health)
        self.assertIn('branches: [main]', health)
        self.assertIn("github.event.workflow_run.conclusion == 'success'", health)
        branch = health.index('if [ "$GITHUB_EVENT_NAME" = workflow_run ]; then')
        finish = health.index("exit 0", branch)
        self.assertIn('python scripts/operational_watch.py "${args[@]}" |', health[branch:finish])
        self.assertLess(finish, health.index("gh workflow run"))

    def test_december_28_concentrated_near_term_deferrals(self):
        from scripts.operational_watch import coverage_backlog
        start = stamp_for_test("2026-12-28T15:09:05Z")
        now = start + timedelta(minutes=15)
        days = [(start.date() + timedelta(days=i)).isoformat() for i in range(7)]
        week = {day: {str(i): {"status": "complete"} for i in range(68)} for day in days}
        sky = {"id": "sky-epg-authorised", "errors": ["DeferredError", "ScheduleGapError"]}
        data = {"attemptedAt": start.isoformat(), "channelChecks": week,
                "sources": [sky, {"id": "bbc-rms-authorised", "errors": []}]}
        for day in days[:3]:
            for i in range(14):
                week[day][str(i)]["status"] = "deferred"
            week[day]["14"]["status"] = "failed"
            self.assertFalse(coverage_backlog(data, now - timedelta(seconds=1)))
            self.assertEqual(coverage_backlog(data, now), day in days[:2])
            sky["errors"].append("HTTP 429")
            self.assertFalse(coverage_backlog(data, now))
            sky["errors"].pop()
            week[day]["0"]["status"] = "failed"
            self.assertFalse(coverage_backlog(data, now))
            for i in range(15):
                week[day][str(i)]["status"] = "complete"
