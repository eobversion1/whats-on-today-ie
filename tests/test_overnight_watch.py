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
