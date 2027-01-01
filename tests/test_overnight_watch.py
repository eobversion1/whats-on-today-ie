import json
from datetime import datetime, timedelta
from unittest import TestCase
from unittest.mock import Mock

from scripts.overnight_watch import watch
from scripts.operational_watch import recovery_blocker


class OvernightTests(TestCase):
    def setUp(self):
        self.run = dict(id=52432559297, run_attempt=1, head_sha="a"*40, event="schedule",
                        updated_at="2026-12-29T02:29:49Z", conclusion="success",
                        path=".github/workflows/refresh.yml", head_branch="main")
        self.doc = dict(workflowRunId=str(self.run["id"]), workflowRunAttempt="1",
                        sourceCommit=self.run["head_sha"], sourceCheckedAt="2026-12-29T02:26:04Z")
        self.now = datetime.fromisoformat(self.run["updated_at"])
        self.read = Mock(return_value=json.dumps(self.doc))

    def advance(self, seconds):
        self.assertTrue(0 < seconds <= 900)
        self.now += timedelta(seconds=seconds)

    def simulate(self, **kw):
        return watch({**self.run, **kw}, self.read, lambda: self.now, self.advance)

    def test_december_29_no_cron_before_0728(self):
        self.assertTrue(self.simulate())
        self.assertEqual(self.now.isoformat(), "2026-12-29T04:26:04+00:00")
        self.assertEqual(self.read.call_count, 9)
        self.assertTrue(recovery_blocker([dict(status="queued")], self.now))
        self.assertTrue(recovery_blocker([dict(event="workflow_dispatch", created_at="2026-12-29T03:00:00Z")], self.now))

    def test_no_chain_or_daytime_monitor(self):
        for change in (dict(event="workflow_dispatch"), dict(event="pull_request"), dict(head_branch="dev"),
                       dict(conclusion="failure"), dict(path="other.yml"),
                       dict(updated_at="2026-12-29T04:00:00Z"), dict(updated_at="2026-07-01T03:00:00Z")):
            self.assertFalse(self.simulate(**change))
        self.read.assert_not_called()

    def test_stop_on_new_publication_or_changed_attempt(self):
        for change in (dict(workflowRunId=str(self.run["id"]+1)), dict(workflowRunAttempt="2"), dict(sourceCommit="b"*40)):
            self.read.side_effect = [json.dumps(self.doc), json.dumps({**self.doc, **change})]
            self.assertFalse(self.simulate())

    def test_corrupt_manifest_and_clock_drift_cannot_trigger(self):
        self.read.return_value = "{}"
        with self.assertRaises(KeyError):
            self.simulate()
        self.assertEqual(self.read.call_count, 12)
        self.read.side_effect = [json.dumps(self.doc), json.dumps({**self.doc, "sourceCheckedAt":"2026-12-29T02:25:00Z"})]
        with self.assertRaises(ValueError):
            self.simulate()

    def test_transient_failures_do_not_move_deadline(self):
        self.read.side_effect = [OSError(), "bad json"] + [json.dumps(self.doc)] * 9
        self.assertTrue(self.simulate(event="push"))
        self.assertEqual(self.now.isoformat(), "2026-12-29T04:26:04+00:00")

    def test_previous_pages_manifest_does_not_retire_observer(self):
        old = json.dumps(dict(self.doc, workflowRunId="52432361965",
                              sourceCheckedAt="2026-12-29T02:21:58Z"))
        current = json.dumps(self.doc)
        self.read.side_effect = [old]*4 + [OSError()] + [current]*8 + [old, current]
        self.assertTrue(self.simulate())
        self.assertEqual(self.now.isoformat(), "2026-12-29T04:26:34+00:00")
        self.assertEqual([c.args[1] for c in self.read.call_args_list], list(range(15)))

    def test_previous_attempt_can_catch_up(self):
        current = json.dumps(dict(self.doc, workflowRunAttempt="2"))
        self.read.side_effect = [json.dumps(self.doc)] + [current]*9
        self.assertTrue(self.simulate(run_attempt=2))
        self.assertEqual(self.now.isoformat(), "2026-12-29T04:26:04+00:00")

    def test_persistent_older_manifest_never_authorises_followup(self):
        self.read.return_value = json.dumps(dict(self.doc, workflowRunId="52432361965"))
        self.assertFalse(self.simulate())
        self.assertEqual(self.read.call_count, 12)
        self.assertEqual(self.now.isoformat(), "2026-12-29T02:35:19+00:00")


class PreventiveTests(TestCase):
    def setUp(self):
        self.run = dict(id=53120707615, run_attempt=1, head_sha="41001c6c94a088dd1893087099b6d99cb49e224d",
                        status="completed", event="workflow_dispatch", head_branch="main",
                        conclusion="success", path=".github/workflows/refresh.yml",
                        created_at="2027-01-01T09:41:00Z", updated_at="2027-01-01T09:45:06Z")
        self.doc = dict(workflowRunId=str(self.run["id"]), workflowRunAttempt="1",
                        sourceCommit=self.run["head_sha"], sourceCheckedAt="2027-01-01T09:41:26Z")
        self.clock = datetime.fromisoformat(self.run["updated_at"])
        self.jobs = {"jobs": [{"name": "pages", "conclusion": "success"}]}
        self.read = Mock(return_value=json.dumps(self.doc))

    def advance(self, seconds):
        self.clock += timedelta(seconds=seconds)

    def simulate(self, *responses):
        from scripts.overnight_watch import preventive_watch
        return preventive_watch(53120707615, Mock(side_effect=responses), self.read,
                                lambda: self.clock, self.advance)

    def test_january_1_missing_cron_after_cooldown(self):
        from scripts.operational_watch import preventive_due, coverage_backlog
        data = {"attemptedAt": self.doc["sourceCheckedAt"],
                "sources": [{"id":"sky-epg-authorised", "errors":["DeferredError", "ScheduleIdentityError",
                                                                "ScheduleOverlapError", "ScheduleGapError"]},
                            {"id":"bbc-rms-authorised"}],
                "channelChecks": {f"2027-01-{i:02}": {
                    str(j): {"status": "deferred" if j < count else "complete"} for j in range(68)}
                    for i, count in enumerate([0, 0, 0, 8, 13, 14, 2], 1)}}
        last = datetime.fromisoformat("2027-01-01T09:56:42Z")
        self.assertTrue(coverage_backlog(data, last))
        self.assertTrue(recovery_blocker([self.run], last))
        self.assertFalse(watch(self.run, self.read, lambda: self.clock, self.advance))
        self.assertTrue(self.simulate(dict(self.run, status="in_progress"), self.run, self.jobs))
        self.assertEqual(self.clock.isoformat(), "2027-01-01T11:41:26+00:00")
        self.assertIsNone(recovery_blocker([self.run], self.clock))
        self.assertTrue(preventive_due(data, self.clock))
        self.assertTrue(recovery_blocker([dict(status="queued")], self.clock))
        data["sources"][0]["errors"].append("HTTP 429")
        self.assertFalse(preventive_due(data, self.clock))
        self.assertFalse(coverage_backlog(data, self.clock))

    def test_observer_requires_first_successful_matching_pages_dispatch(self):
        for change in (dict(id=1), dict(head_branch="dev"), dict(event="push"), dict(run_attempt=2),
                       dict(conclusion="failure"), dict(path="other.yml")):
            self.assertFalse(self.simulate(dict(self.run, **change), self.jobs))
        for status in ("skipped", "failure"):
            self.assertFalse(self.simulate(self.run, {"jobs":[dict(name="pages", conclusion=status)]}))
        self.assertFalse(self.simulate(*[dict(self.run, status="queued")]*21))
        self.read.assert_not_called()

    def test_preventive_timer_retires_on_supersession(self):
        self.read.side_effect = [json.dumps(self.doc), json.dumps(dict(self.doc, workflowRunId="53120707616"))]
        self.assertFalse(self.simulate(self.run, self.jobs))
        self.assertEqual(self.read.call_count, 2)

    def test_no_recursive_dispatch_or_long_health_lock(self):
        from pathlib import Path
        workflow = (Path(__file__).resolve().parents[1] / ".github/workflows/health.yml").read_text()
        decision, rest = workflow.split("\n  observe:\n")
        observer, request = rest.split("\n  recheck:\n")
        self.assertIn("  health:\n", decision.split("concurrency:")[0])
        self.assertIn('if [ "$GITHUB_EVENT_NAME" = schedule ]; then', decision)
        self.assertIn("inputs[preventive]=true", decision)
        self.assertIn(".workflow_run_id", decision)
        self.assertIn("if: github.event_name == 'schedule' && needs.health.outputs.preventive", observer)
        self.assertIn("actions: read", observer)
        self.assertNotIn("write", observer)
        self.assertIn("needs.observe.outputs.due == 'true'", request)
        self.assertIn("gh workflow run health.yml", request)
        self.assertNotIn("refresh.yml", rest)
