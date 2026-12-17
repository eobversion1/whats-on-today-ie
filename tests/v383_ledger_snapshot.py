"""Exercise durable-state bootstrap and cache loss against the real V382 artifact.

The later check is simulated with actual recorded provider identities, not an
assertion about future network availability. No production state is modified.
"""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.editorial_ledger import baseline, digest, merge, read_ledger
from scripts.operational_watch import exact_findings, gate, snapshot_identity, stamp
from guide import editorial_renewal as renewal
from guide.sources import verified_entries

BASE="fc6c4ab0d08e28b56a756245e0a950199fdcc44c"


def main(site):
    identity,data=snapshot_identity(site/"data",site/"build-provenance.json")
    assert identity["sourceCommit"]==BASE and str(identity["workflowRunId"])=="50065724614",identity
    clock=stamp(data["attemptedAt"])
    report=gate(site/"data",clock,ROOT/"guide")
    assert not report["failures"],report["failures"]
    with tempfile.TemporaryDirectory() as work:
        folder=Path(work)
        seed=folder/"seed.json"
        subprocess.run([sys.executable,str(ROOT/"scripts/editorial_ledger.py"),"seed",str(site),str(seed)],check=True)
        initial=json.loads(seed.read_text())
        assert len(initial["slots"])>=30 and len(initial["events"])>=5
        assert not initial["bindings"], "bootstrap must never reconstruct expired bindings"
        # Capture a binding only in the historical replay while both sources
        # are fresh, using the actual Sunday slot's recorded corroboration.
        manual,=[r for r in verified_entries(ROOT/"guide/editorial_broadcasts.json")
                 if r["title"]=="Fair City" and r["start"].startswith("2026-12-20")]
        actual,=[r for r in data["listings"] if r["id"]==manual["id"]]
        proofs=[]
        for c in actual.get("corroboration",[]):
            if c.get("source")!=renewal.SKY or not c.get("id") or not c.get("programmeId"): continue
            proof={**{k:manual[k] for k in ("title","category","channel","date","status","market","access","outlet","platform")},
                   **{k:c[k] for k in ("source","id","url","start","end","verifiedAt","programmeId","providerNewFlag","providerNewLabel") if k in c},
                   "publicationEligible":True,"maxAgeHours":36}
            if proof.get("start") and proof.get("end") and proof.get("verifiedAt"): proofs.append(proof)
        manual={**manual,"maxAgeHours":36}
        bindings=renewal.capture_bindings([manual,*proofs],{},clock)
        assert manual["id"] in bindings,(manual,proofs)
        ledger=merge(initial,report,bindings,clock)
        backup=folder/"editorial-ledger.json"
        backup.write_text(json.dumps(ledger))
        manifest=folder/"build-provenance.json"
        manifest.write_text(json.dumps({**identity,"editorialLedgerSha256":digest(backup)}))
        # Restore into a completely new location without any source cache.
        restored_path=folder/"empty-cache"/"restored-editorial-ledger.json"
        subprocess.run([sys.executable,str(ROOT/"scripts/editorial_ledger.py"),"restore",str(backup),str(manifest),str(restored_path)],check=True)
        restored=json.loads(restored_path.read_text())
        assert restored==ledger
        later=stamp("2026-12-18T23:35:00Z")
        p={**proofs[0],"verifiedAt":"2026-12-18T23:30:00Z","maxAgeHours":12}
        assert renewal.renew_rows([manual,p],{},later)[0]==manual
        kept=renewal.capture_bindings([manual,p],restored["bindings"],later)
        renewed=renewal.renew_rows([manual,p],kept,later)[0]
        assert renewed["verifiedAt"]==p["verifiedAt"] and renewed["originalEvidenceVerifiedAt"]==manual["verifiedAt"]
        assert renewal.renew_rows([manual,{**p,"id":"0"*20}],kept,later)[0]==manual
        print("PASS: actual Sunday Fair City identity survives total cache loss through checksum-bound ledger; simulated fresh check renews only unchanged exact transmission.",flush=True)
        # Repeated successful but incomplete snapshots cannot erase an obligation.
        target=next(k for k in ledger["slots"] if k.startswith("dated-soap:fair city:rte-one:2026-12-20"))
        old=ledger["slots"][target]
        absent={"snapshot":later.isoformat(),"days":[{"day":"2026-12-20","watchSlots":[],"eventReviews":[]}],"failures":[]}
        next_ledger=merge(restored,absent,{},later)
        subsequent=stamp("2026-12-19T13:00:00Z")
        later_report={**absent,"snapshot":subsequent.isoformat()}
        next_ledger=merge(next_ledger,later_report,{},subsequent)
        assert next_ledger["slots"][target]==old
        assert any(target in r for r in exact_findings(baseline(next_ledger,subsequent),later_report,subsequent,"ledger")[0])
        assert len(next_ledger["events"])>=len(initial["events"])
        print("PASS: exact omitted programme and outstanding event reviews persist through successive incomplete releases.",flush=True)
        # Verify the candidate reader assets are byte-identical.
        for name in ("app.js","logic.js","index.html","style.css","sw.js"):
            assert (site/name).read_bytes()==(ROOT/"site"/name).read_bytes(),name
        print("PASS: V383 reader assets are byte-identical to V382.",flush=True)


if __name__=="__main__":
    main(Path(sys.argv[1]))
