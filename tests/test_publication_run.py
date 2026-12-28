"""December 28: a queued schedule followed a preventive deployment by 91s."""
import hashlib
import json
import os
from datetime import datetime, timedelta
from unittest import TestCase
from unittest.mock import patch

from scripts import publication_run as publication


class PublicationTests(TestCase):
    def setUp(self):
        self.run_info = dict(id=52363238460, run_attempt=1, head_sha="b"*40,
                             updated_at="2026-12-28T19:00:31Z", conclusion="success")
        self.now = datetime.fromisoformat("2026-12-28T19:01:00Z")
        self.days = {(self.now.date()+timedelta(days=i)).isoformat():
                     {"channel": {"status": "complete"}} for i in range(7)}
        self.files = {"editorial-ledger.json": b"accepted"}
        self.snapshot("2026-12-28T18:57:42Z")
        env = patch.dict(os.environ, GITHUB_SHA=self.run_info["head_sha"])
        env.start()
        self.addCleanup(env.stop)
        fetch = patch.object(publication, "fetch", side_effect=lambda name, n: self.files[name])
        fetch.start()
        self.addCleanup(fetch.stop)

    def snapshot(self, stamp):
        self.files["data/schedule.json"] = json.dumps(dict(attemptedAt=stamp, channelChecks=self.days)).encode()
        digest = lambda name: hashlib.sha256(self.files[name]).hexdigest()
        self.files["build-provenance.json"] = json.dumps(dict(
            sourceCommit=self.run_info["head_sha"], workflowRunId=str(self.run_info["id"]),
            workflowRunAttempt="1", sourceCheckedAt=stamp, scheduleSha256=digest("data/schedule.json"),
            editorialLedgerSha256=digest("editorial-ledger.json"))).encode()

    def test_skip_only_recent_matching_complete_publication(self):
        self.assertTrue(publication.duplicate(self.run_info, self.now))
        self.assertFalse(publication.duplicate(self.run_info, datetime.fromisoformat("2026-12-28T19:12:42Z")))
        for key, value in (("id", 1), ("run_attempt", 2), ("head_sha", "c"*40)):
            self.assertFalse(publication.duplicate({**self.run_info, key: value}, self.now))
        self.days["2027-01-03"]["channel"]["status"] = "deferred"
        self.snapshot("2026-12-28T18:57:42Z")
        self.assertFalse(publication.duplicate(self.run_info, self.now))
        self.days["2027-01-03"]["channel"]["status"] = "failed"
        self.snapshot("2026-12-28T18:57:42Z")
        self.assertTrue(publication.duplicate(self.run_info, self.now))
        self.days["2026-12-29"]["channel"]["status"] = "failed"
        self.snapshot("2026-12-28T18:57:42Z")
        self.assertFalse(publication.duplicate(self.run_info, self.now))

    def test_skipped_run_is_never_an_accepted_restore_point(self):
        results = [{"workflow_runs": [self.run_info, dict(self.run_info, id=52363359103)]},
                   {"jobs": [{"name": "pages", "conclusion": "skipped"}]},
                   {"jobs": [{"name": "pages", "conclusion": "success"}]}]
        with patch.object(publication, "api", side_effect=results):
            self.assertEqual(publication.prior_publication(52363359104), self.run_info)

    @patch("scripts.publication_run.time.sleep")
    def test_late_propagation_and_persistent_mismatch(self, sleep):
        expected = {name: hashlib.sha256(self.files[name]).hexdigest() for name in
                    ("build-provenance.json", "data/schedule.json", "editorial-ledger.json")}
        def delayed(name, attempt):
            if attempt <= 6 or (attempt == 7 and name == "editorial-ledger.json"):
                return b"earlier publication"
            return self.files[name]
        with patch.object(publication, 'fetch', side_effect=delayed):
            publication.verify(expected)
        self.assertGreater(sum(c.args[0] for c in sleep.call_args_list), 60)
        for name in expected:
            with self.assertRaises(SystemExit):
                publication.verify({**expected, name: "0"*64}, delays=(0, 0))
