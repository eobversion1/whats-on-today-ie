"""Inspect actual V383 collision and overlapping intervals without changing facts."""
import json
from pathlib import Path
import sys
from collections import defaultdict
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.operational_watch import snapshot_identity,stamp
from guide.quality import fresh,remaining,slot_reason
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
if __name__=="__main__":
    report(Path(sys.argv[1]))
