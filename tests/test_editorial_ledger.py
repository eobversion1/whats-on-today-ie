"""Durable editorial ledger: cache independence, exact identity, bounded history."""
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from guide import editorial_renewal as renewal
from scripts.editorial_ledger import baseline, binding_valid, empty, merge, read_ledger, validated
from scripts.operational_watch import exact_findings
from test_editorial_renewal import MANUAL, SKY, NOW, LATER, at

KEY="dated-soap:fair city:rte-one:2026-12-20T20:00:00.000Z"
ROW={"key":KEY,"title":"Fair City","start":MANUAL["start"],"end":MANUAL["end"],
     "source":"verified","channel":"rte-one","platform":None,"verifiedAt":MANUAL["verifiedAt"],
     "expiresAt":"2026-12-18T23:19:44Z","stages":["magazine","timeline"],"manualOnly":False}

def report(clock, rows=(), changes=(), events=()):
    return {"snapshot":clock.isoformat(),"days":[{"day":"2026-12-20","watchSlots":list(rows),
            "explicitChanges":list(changes),"eventReviews":list(events)}],"failures":[]}

class TestLedger(unittest.TestCase):
    def setUp(self):
        self.bindings=renewal.capture_bindings([MANUAL,SKY],{},NOW)
        self.assertTrue(self.bindings)
        self.first=merge(None,report(NOW,[ROW]),self.bindings,NOW)

    def test_complete_cache_loss_preserves_binding_without_refreshing_timestamp(self):
        with tempfile.TemporaryDirectory() as work:
            folder=Path(work)
            file=folder/"editorial-ledger.json"
            file.write_text(json.dumps(self.first))
            manifest=folder/"manifest.json"
            manifest.write_text(json.dumps({"sourceCommit":"a"*40,"workflowRunId":"123",
                "sourceCheckedAt":self.first["snapshot"],"editorialLedgerSha256":hashlib.sha256(file.read_bytes()).hexdigest()}))
            restored=read_ledger(file,manifest,LATER)
            self.assertEqual(restored,self.first)
            new={**SKY,"verifiedAt":"2026-12-18T23:30:00Z"}
            self.assertEqual(renewal.renew_rows([MANUAL,new],{},LATER)[0],MANUAL)
            kept=renewal.capture_bindings([MANUAL,new],restored["bindings"],LATER)
            result=renewal.renew_rows([MANUAL,new],kept,LATER)[0]
            self.assertEqual(result["verifiedAt"],new["verifiedAt"])
            self.assertEqual(result["originalEvidenceVerifiedAt"],MANUAL["verifiedAt"])
            for changed in ({**new,"programmeId":"sky:other"},{**new,"stale":True}):
                self.assertEqual(renewal.renew_rows([MANUAL,changed],kept,LATER)[0],MANUAL)
            file.write_text(file.read_text()+" ")
            with self.assertRaises(ValueError):
                read_ledger(file,manifest,LATER)

    def test_successive_missing_publications_never_normalise_loss(self):
        second=merge(self.first,report(LATER),{},LATER)
        third_clock=at("2026-12-19T13:00:00Z")
        third=merge(second,report(third_clock),{},third_clock)
        self.assertEqual(third["slots"][KEY],self.first["slots"][KEY])
        self.assertEqual(third["bindings"],self.bindings)
        recover,operator,notes=exact_findings(baseline(third,third_clock),report(third_clock),third_clock,"ledger")
        self.assertEqual(len(recover),1)
        self.assertIn("Fair City",recover[0])
        self.assertFalse(operator or notes)

    def test_stage_regression_retains_both_obligations(self):
        next_report=report(LATER,[{**ROW,"stages":["timeline"]}])
        current=merge(self.first,next_report,{},LATER)
        self.assertEqual(current["slots"][KEY]["slot"]["stages"],["magazine","timeline"])
        recover,_,_=exact_findings(baseline(current,LATER),next_report,LATER,"ledger")
        self.assertIn("magazine",recover[0])

    def test_explicit_change_history_is_not_a_silent_disappearance(self):
        change={"key":KEY,"status":"cancelled","source":"verified","verifiedAt":"2026-12-18T23:30:00Z"}
        next_state=merge(self.first,report(LATER,changes=[change]),{},LATER)
        self.assertIn(KEY,next_state["changes"])
        self.assertFalse(baseline(next_state,LATER)["days"])
        later_clock=at("2026-12-19T13:00:00Z")
        reinstated=merge(next_state,report(later_clock,[{**ROW,"verifiedAt":later_clock.isoformat()}]),{},later_clock)
        self.assertNotIn(KEY,reinstated["changes"])
        self.assertTrue(baseline(reinstated,later_clock)["days"])

    def test_archival_retention_and_bad_identity(self):
        future=at("2026-12-29T13:00:00Z")
        aged=merge(self.first,report(future),{},future)
        self.assertFalse(aged["slots"] or aged["bindings"])
        with self.assertRaises(ValueError):
            merge(self.first,report(at("2026-12-16T00:00:00Z")),{},NOW)
        bad=json.loads(json.dumps(self.first))
        bad["bindings"][MANUAL["id"]]["provider"]["channel"]="rte2"
        with self.assertRaises(ValueError):
            validated(bad,NOW)

if __name__=="__main__":
    unittest.main()
