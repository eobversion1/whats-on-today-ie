"""Replay a checksum-verified V366 release without fetching providers.

This infrastructure-only candidate must keep the deployed reader and editorial
configuration byte-identical. The original snapshot is immutable test evidence,
not a new publication or a claim that the forward feeds are now healthy.
"""
from datetime import datetime, timedelta
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from guide import public_epg as epg
from guide.config import DUBLIN
from guide.model import utc
from guide import sky_epg, bbc_rms

BASE = "b6f536715e2bce2d6e7fceae8efbb0c1b07e40cd"
DIGEST = "2f5b8dea36431769a009947418b0a542a6be849c7d8c512710d2267a3947ccd5"
ASSETS = ("app.js", "logic.js", "index.html", "sw.js", "style.css",
          "data/public-defaults.json", "data/editorial.json", "data/channels.json")


def planner_replay(data, clock):
    today = clock.astimezone(DUBLIN).date()
    jobs = list(epg.planned_jobs(None, today, 7, ("sky", "bbc", "film")))
    previous = {}
    # Use published check metadata solely to replay planning, not as a real
    # reusable provider unit or a way of manufacturing successful evidence.
    by_slot = {}
    for row in data["listings"]:
        by_slot.setdefault((row.get("channel"), row.get("date")), []).append(row)
    for job in jobs:
        parts = job.name.split(":")
        channel = (sky_epg.SEEDS[parts[1]][parts[2]][0] if parts[0] == "sky" else
                   bbc_rms.SERVICES.get(parts[1]) if parts[0] == "bbc" else None)
        check = data["channelChecks"].get(job.day, {}).get(channel)
        if not check:
            continue
        old = {}
        if check.get("checkedAt"):
            old["succeededAt"] = check["checkedAt"]
            old["rows"] = by_slot.get((channel, job.day), [])
        if check["status"] != "complete":
            old["error"] = "DeferredError" if check["status"] == "deferred" else "PreviousFailure"
        previous[job.name] = old

    baseline = epg.priority_plan(jobs, today, previous)
    candidate = epg.fair_forward_plan(baseline, previous, clock, today)
    assert sorted(j.name for j in baseline) == sorted(j.name for j in candidate)
    def due(job):
        old = previous.get(job.name, {})
        stamp = old.get("succeededAt")
        return not (stamp and not old.get("error") and
                    timedelta(0) <= clock-utc(stamp) < timedelta(hours=job.ttl))
    # Approximation: reserve three directory requests, assume each due job
    # costs one request. It is not a forecast of provider availability.
    available = 97
    def allocate(plan):
        chosen = [job for job in plan if due(job)][:available]
        return {day: sum(job.day == day for job in chosen)
                for day in sorted(data["channelChecks"]) if day >= today.isoformat()}
    old, new = allocate(baseline), allocate(candidate)
    for day in (today, today+timedelta(days=1)):
        assert old.get(day.isoformat(), 0) == new.get(day.isoformat(), 0)
    print("Published-snapshot planning rehearsal; projected due jobs only:",
          json.dumps({"baseline": old, "candidate": new}), flush=True)


def main(base):
    manifest = json.loads((base/"build-provenance.json").read_text())
    payload = (base/"data/schedule.json").read_bytes()
    assert manifest["sourceCommit"] == BASE
    assert hashlib.sha256(payload).hexdigest() == manifest["scheduleSha256"] == DIGEST
    for name in ASSETS:
        assert (base/name).read_bytes() == (ROOT/"site"/name).read_bytes(), name
    data = json.loads(payload)
    clock = datetime.fromisoformat(data["attemptedAt"])
    planner_replay(data, clock)
    report = json.loads(subprocess.check_output([
        "node", str(ROOT/"scripts/editorial_gate.mjs"), str(base/"data"),
        clock.isoformat(), str(ROOT/"guide/editorial_broadcasts.json")], text=True))
    assert not report["failures"], report["failures"]
    with tempfile.TemporaryDirectory() as work:
        path = Path(work)/"report.json"
        path.write_text(json.dumps(report))
        subprocess.run([sys.executable, str(ROOT/"tests/production_editorial_gate.py"),
                        str(base), str(path)], check=True)
    print(f"PASS: unchanged reader assets; {len(data['listings'])} published listings; "
          f"snapshot {data['attemptedAt']}; exact V366 production editorial projections at desktop and mobile.", flush=True)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
