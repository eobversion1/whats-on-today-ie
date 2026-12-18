"""Replay V384 reviewed reconciliation against the actual accepted V383 artifact."""
import json
from pathlib import Path
import sys
import tempfile
import shutil
import subprocess
from collections import defaultdict
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.operational_watch import snapshot_identity,stamp,gate
from guide.quality import fresh,remaining,slot_reason,schedule_audit
from guide.reconciliation import reviewed_transmissions,reviewed_radio_revision
from scripts.publication_policy import check_public
from guide.model import utc

def report(site):
    manifest,data=snapshot_identity(site/"data",site/"build-provenance.json")
    assert str(manifest["workflowRunId"])=="50071216667"
    now=stamp(data["attemptedAt"])
    fields=("id","title","channel","category","source","market","start","end","endConfidence","season","episodeNumber","episodeId","seriesId","programmeId","skyEventId","skyServiceId","scheduleRegion","broadcast","originalDate","providerNewFlag","providerNewLabel","url","verifiedAt","sportKind","eventId","competition","fixtureStart","corroboration","alternatives")
    compact=lambda r:{k:r[k] for k in fields if k in r and r[k] is not None}
    groups=defaultdict(list)
    intervals=defaultdict(list)
    for r in data["listings"]:
        if r.get("status")!="confirmed" or not fresh(r,now): continue
        if r.get("channel") and r.get("start") and remaining(r,now):
            groups[(r["channel"],utc(r["start"]))].append(r)
        for a in (r,*r.get("alternatives",[])):
            if a.get("channel") and a.get("start") and a.get("end") and a.get("endConfidence")=="confirmed" and fresh(a,now) and utc(a["end"])>now:
                intervals[a["channel"]].append(a)
    for k,rows in sorted(groups.items()):
        if len(rows)>1: print("COLLISION "+slot_reason(rows)+" "+json.dumps([compact(r) for r in rows],ensure_ascii=False),flush=True)
    for channel,rows in intervals.items():
        seen=[]
        for r in sorted(rows,key=lambda a:utc(a["start"])):
            start=utc(r["start"])
            seen=[a for a in seen if utc(a["end"])>start]
            for a in seen:
                if utc(a["start"])!=start:
                    print("OVERLAP "+json.dumps([compact(a),compact(r)],ensure_ascii=False),flush=True)
            seen.append(r)
    print("PASS: actual V383 collision inventory complete.",flush=True)
    # Evaluate at the time of the dated independent review, without changing
    # source check timestamps. Future or stale evidence cannot be promoted.
    now=stamp("2026-12-17T14:14:20Z")
    original=data["listings"]
    candidate=reviewed_radio_revision(reviewed_transmissions(original,now),now)
    before=schedule_audit(data,now)
    after=schedule_audit({**data,"listings":candidate},now)
    print("V384 BEFORE "+json.dumps(before),flush=True)
    print("V384 AFTER "+json.dumps(after),flush=True)
    assert before["startConflicts"]==28, before
    assert after["startConflicts"]<=8, after
    assert before["overlappingStarts"]==1 and after["overlappingStarts"]==0, after
    old_ids={r["id"] for r in original}
    new_ids={r["id"] for r in candidate}
    removed=old_ids-new_ids
    facts=json.loads((ROOT/"guide/reconciliation_reviews.json").read_text())
    # Later independent reviews cannot be projected back onto V383.
    facts=[f for f in facts if stamp(f["checked"])<=now]
    assert len(facts)==21
    assert removed=={f["secondary"]["id"] for f in facts}, removed
    for fact in facts:
        primary=next(r for r in original if r["id"]==fact["primary"]["id"])
        secondary=next(r for r in original if r["id"]==fact["secondary"]["id"])
        chosen=next(r for r in candidate if r["id"]==primary["id"])
        assert chosen["verifiedAt"]==primary["verifiedAt"]
        assert chosen["start"]==primary["start"] and chosen["end"]==primary["end"]
        assert chosen["market"]==primary["market"]
        assert chosen["corroboration"][0]["id"]==secondary["id"]
        # Never generalize the review to a different source identity.
        fn=reviewed_transmissions if fact["kind"]=="same-transmission" else reviewed_radio_revision
        for field,value in (("id","changed"),("title","Changed programme"),("season",987),("end",None),("market","XX"),("stale",True)):
            altered={**secondary,field:value}
            assert len(fn([primary,altered],now))==2,(fact["primary"]["id"],field)
        assert len(fn([primary,secondary],now.replace(year=2025)))==2
    # Both genuine conflicting programmes are still independently visible.
    assert {"3990e9e0d2cb7bda42e8","afe12d22d8b5705e29cc"}<=new_ids
    candidate_doc={**data,"listings":candidate}
    check_public(candidate_doc)
    with tempfile.TemporaryDirectory() as work:
        out=Path(work)/"candidate"
        shutil.copytree(site,out)
        (out/"data/schedule.json").write_text(json.dumps(candidate_doc))
        baseline=gate(site/"data",now)
        # Recheck source catalogues in the candidate projection; the existing
        # snapshot is historical and has older event checks than the branch.
        current=gate(out/"data",now)
        assert not current["failures"],current["failures"]
        for before_day,after_day in zip(baseline["days"],current["days"]):
            assert set(before_day["required"])<=set(after_day["required"]),(before_day["day"],before_day["required"],after_day["required"])
        result=Path(work)/"report.json"
        result.write_text(json.dumps(current))
        subprocess.run([sys.executable,str(ROOT/"tests/production_editorial_gate.py"),str(out),str(result)],check=True)
    print("PASS: V384 reviewed identities, unresolved distinct programmes, original source timestamps, and real seven-day browser acceptance.",flush=True)

if __name__=="__main__":
    report(Path(sys.argv[1]))
