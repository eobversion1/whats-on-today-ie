"""Durable, public-safe editorial continuity state; never a source of new listings.

Only compact identities from validated public projections and the exact V379
binding schema are retained. The published provenance binds the ledger bytes
to the accepted schedule. Missing rows remain obligations, not fresh evidence.
"""
import argparse
import hashlib
import json
from datetime import timedelta
from pathlib import Path
import re
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.operational_watch import active, gate, snapshot_identity, stamp
from scripts.publication_policy import ALLOWED, _check_private_fields
from guide import editorial_renewal as renewal

SLOT_FIELDS={"key","title","start","end","source","channel","platform","verifiedAt","expiresAt","stages","manualOnly"}
EVENT_FIELDS={"key","title","start","verifiedAt","liveKey","requiresPersonal","stale","due","expiresBeforeAiring","resolved","unresolved"}
PROOF_FIELDS={"id","programmeId","start","end","channel","category","providerNewFlag","providerNewLabel","originalDate","broadcast","episodeId","season","episodeNumber","seriesId","seasonId"}
MANUAL_FIELDS={"id","sourceUrl","checkedAt","slot","end"}
BIND_FIELDS={"manual","boundAt","provider","providerCheckedAt"}
SCHEMA=1
KEEP=timedelta(days=7)
BOOTSTRAP="fc6c4ab0d08e28b56a756245e0a950199fdcc44c"


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def binding_valid(k,b,now):
    try:
        m,p=b["manual"],b["provider"]
        if set(b)!=BIND_FIELDS or set(m)!=MANUAL_FIELDS or set(p)!=PROOF_FIELDS or m["id"]!=k:
            return False
        if not re.fullmatch(r"[0-9a-f]{20}",p["id"]) or not p["programmeId"].startswith("sky:"):
            return False
        cat,title,channel,start=m["slot"]
        if renewal.ORIGINALS.get((cat,title))!=channel or p["channel"]!=channel or p["category"]!=cat:
            return False
        if stamp(start)!=stamp(p["start"]) or stamp(m["end"])!=stamp(p["end"]):
            return False
        if not renewal.source_url(m["sourceUrl"]):
            return False
        checked,bound,provider=map(stamp,(m["checkedAt"],b["boundAt"],b["providerCheckedAt"]))
        return checked<=bound<=now and bound-checked<=timedelta(hours=36) and provider<=bound and bound-provider<=timedelta(hours=48)
    except (KeyError,TypeError,ValueError,AttributeError,OverflowError):
        return False


def validated(ledger,now):
    _check_private_fields(ledger)
    if set(ledger)!={"schema","snapshot","bindings","slots","events","changes"} or ledger["schema"]!=SCHEMA:
        raise ValueError("invalid ledger schema")
    clock=stamp(ledger["snapshot"])
    if clock>now+timedelta(minutes=5):
        raise ValueError("ledger clock is in the future")
    if len(ledger["bindings"])>200 or len(ledger["slots"])>600 or len(ledger["events"])>200 or len(ledger["changes"])>600:
        raise ValueError("ledger exceeds bounded identity budget")
    for k,b in ledger["bindings"].items():
        if not binding_valid(k,b,clock):
            raise ValueError("invalid original transmission binding")
    for key,entry in ledger["slots"].items():
        if set(entry)!={"slot","firstSeen","lastSeen"} or set(entry["slot"])!=SLOT_FIELDS or entry["slot"]["key"]!=key:
            raise ValueError("invalid ledger slot")
        r=entry["slot"]
        if r["source"] not in ALLOWED or not set(r["stages"])<= {"magazine","timeline"} or not r["stages"]:
            raise ValueError("invalid public slot provenance")
        if not stamp(entry["firstSeen"])<=stamp(entry["lastSeen"])<=clock or stamp(r["verifiedAt"])>clock+timedelta(seconds=5):
            raise ValueError("invalid slot history")
        stamp(r["start"]); stamp(r["expiresAt"])
        if r["end"]: stamp(r["end"])
    for key,entry in ledger["events"].items():
        if set(entry)!={"event","firstSeen","lastSeen"} or set(entry["event"])!=EVENT_FIELDS or entry["event"]["key"]!=key:
            raise ValueError("invalid event obligation")
        if not stamp(entry["firstSeen"])<=stamp(entry["lastSeen"])<=clock or stamp(entry["event"]["verifiedAt"])>clock:
            raise ValueError("invalid event history")
        stamp(entry["event"]["start"])
    for key,r in ledger["changes"].items():
        if set(r)!={"key","status","source","verifiedAt","recordedAt"} or r["key"]!=key or r["status"] not in {"cancelled","rescheduled"} or r["source"] not in ALLOWED:
            raise ValueError("invalid explicit change record")
        if not stamp(r["verifiedAt"])<=stamp(r["recordedAt"])<=clock:
            raise ValueError("invalid change history")
    return ledger


def read_ledger(path,manifest,now):
    doc=json.loads(manifest.read_text())
    if not re.fullmatch(r"[a-f0-9]{40}",doc.get("sourceCommit") or "") or not re.fullmatch(r"[0-9]+",str(doc.get("workflowRunId") or "")):
        raise ValueError("invalid ledger build identity")
    if digest(path)!=doc.get("editorialLedgerSha256"):
        raise ValueError("ledger does not match deployed provenance")
    ledger=validated(json.loads(path.read_text()),now)
    if stamp(ledger["snapshot"])!=stamp(doc["sourceCheckedAt"]):
        raise ValueError("ledger snapshot does not match deployed provenance")
    return ledger


def empty(clock):
    return {"schema":SCHEMA,"snapshot":clock,"bindings":{},"slots":{},"events":{},"changes":{}}


def merge(previous,report,bindings,now):
    clock=report["snapshot"]
    when=stamp(clock)
    if previous and stamp(previous["snapshot"])>when:
        raise ValueError("refusing to roll ledger backwards")
    ledger=empty(clock)
    prior=previous or empty(clock)
    cutoff=when-KEEP
    # Keep seven days of historical observations and active unresolved facts.
    ledger["slots"]={k:e for k,e in prior["slots"].items() if stamp(e["slot"]["start"])>=cutoff}
    ledger["events"]={k:e for k,e in prior["events"].items() if stamp(e["event"]["start"])>=cutoff}
    ledger["changes"]={k:r for k,r in prior["changes"].items() if stamp(r["recordedAt"])>=cutoff}
    for day in report["days"]:
        for r in day.get("watchSlots",[]):
            old=ledger["slots"].get(r["key"])
            # Retain previously observed stages until an explicit change or end.
            # A missing magazine selection must not erase the expectation.
            if old:
                r={**r,"stages":sorted(set(r["stages"])|set(old["slot"]["stages"]))}
            ledger["slots"][r["key"]]={"slot":r,"firstSeen":old["firstSeen"] if old else clock,"lastSeen":clock}
            changed=ledger["changes"].get(r["key"])
            if changed and stamp(r["verifiedAt"])>stamp(changed["verifiedAt"]):
                ledger["changes"].pop(r["key"])
        for r in day.get("explicitChanges",[]):
            old=ledger["slots"].get(r["key"])
            if old and r["source"] in (old["slot"]["source"],"verified") and stamp(r["verifiedAt"])>=stamp(old["slot"]["verifiedAt"]):
                ledger["changes"][r["key"]]={**r,"recordedAt":clock}
        for e in day.get("eventReviews",[]):
            old=ledger["events"].get(e["key"])
            if not old or stamp(e["verifiedAt"])>=stamp(old["event"]["verifiedAt"]):
                ledger["events"][e["key"]]={"event":e,"firstSeen":old["firstSeen"] if old else clock,"lastSeen":clock}
    # Old binding identities remain archival while the airing is relevant;
    # V379 itself still requires the current independent row and fresh exact proof.
    ledger["bindings"]={k:b for k,b in prior["bindings"].items()
                        if stamp(b["manual"]["slot"][3])>=cutoff}
    for k,b in bindings.items():
        if not binding_valid(k,b,when):
            raise ValueError("publisher produced invalid binding")
        ledger["bindings"][k]=b
    return validated(ledger,now)


def baseline(ledger,now):
    days={}
    for k,e in ledger["slots"].items():
        r=e["slot"]
        if not active(r,now) or k in ledger["changes"]:
            continue
        from zoneinfo import ZoneInfo
        day=stamp(r["start"]).astimezone(ZoneInfo("Europe/Dublin")).date().isoformat()
        days.setdefault(day,{"day":day,"watchSlots":[]})["watchSlots"].append(r)
    return {"days":list(days.values())}


def protected_channels(ledger, now):
    """Reserve due checks even if an earlier late join has left the cache."""
    return {(r["channel"], day["day"])
            for day in baseline(ledger, now)["days"] for r in day["watchSlots"]
            if r["source"] == renewal.SKY and r["channel"] and not r["manualOnly"]
            and r["key"].startswith(("darts:", "redzone:"))}


def missing_event_notes(ledger,report,now):
    current={e["key"] for d in report["days"] for e in d.get("eventReviews",[])}
    notes=[]
    for k,entry in ledger["events"].items():
        e=entry["event"]
        if k not in current and stamp(e["start"])+timedelta(hours=3)>now:
            notes.append(f'durable event review missing from current catalogue: {e["title"]} {e["start"]}; last independent evidence {e["verifiedAt"]}')
    return notes


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest="action",required=True)
    restore=sub.add_parser("restore")
    restore.add_argument("ledger",type=Path);restore.add_argument("manifest",type=Path);restore.add_argument("output",type=Path)
    seed=sub.add_parser("seed")
    seed.add_argument("site",type=Path);seed.add_argument("output",type=Path)
    build=sub.add_parser("build")
    build.add_argument("schedule",type=Path);build.add_argument("report",type=Path);build.add_argument("units",type=Path)
    build.add_argument("prior",type=Path);build.add_argument("dist",type=Path)
    args=parser.parse_args()
    from datetime import UTC, datetime
    now=datetime.now(UTC)
    if args.action=="restore":
        ledger=read_ledger(args.ledger,args.manifest,now)
        args.output.parent.mkdir(parents=True,exist_ok=True)
        args.output.write_text(json.dumps(ledger,separators=(",",":"))+"\n")
        print(f'Restored durable editorial ledger: {len(ledger["bindings"])} bindings, {len(ledger["slots"])} protected slots, {len(ledger["events"])} event obligations.')
    elif args.action=="seed":
        manifest,data=snapshot_identity(args.site/"data",args.site/"build-provenance.json")
        if manifest["sourceCommit"]!=BOOTSTRAP:
            raise ValueError("initial seed allowed only from accepted V382 baseline")
        report=gate(args.site/"data",stamp(data["attemptedAt"]),ROOT/"guide")
        if report["failures"]: raise ValueError("initial accepted baseline failed editorial gate")
        ledger=merge(None,report,{},now)
        args.output.parent.mkdir(parents=True,exist_ok=True)
        args.output.write_text(json.dumps(ledger,separators=(",",":"))+"\n")
        print("Seeded ledger from checksum-verified V382 production snapshot (no reconstructed bindings).")
    else:
        report=json.loads(args.report.read_text())
        data=json.loads(args.schedule.read_text())
        if report["failures"] or stamp(report["snapshot"])!=stamp(data["attemptedAt"]):
            raise ValueError("ledger requires accepted matching snapshot")
        previous=validated(json.loads(args.prior.read_text()),now)
        units=json.loads(args.units.read_text())
        bindings=units.get("verified:editorial",{}).get("evidenceBindings",{})
        ledger=merge(previous,report,bindings,now)
        path=args.dist/"editorial-ledger.json"
        path.write_text(json.dumps(ledger,separators=(",",":"))+"\n")
        manifest=args.dist/"build-provenance.json"
        doc=json.loads(manifest.read_text())
        if doc["scheduleSha256"]!=digest(args.schedule) or stamp(doc["sourceCheckedAt"])!=stamp(ledger["snapshot"]):
            raise ValueError("ledger/build provenance mismatch")
        doc["editorialLedgerSha256"]=digest(path)
        manifest.write_text(json.dumps(doc,indent=2)+"\n")
        print(f'Ledger built: {len(ledger["bindings"])} bindings, {len(ledger["slots"])} protected slots, {len(ledger["events"])} event obligations; historical facts are not renewed.')


if __name__=="__main__":
    main()
