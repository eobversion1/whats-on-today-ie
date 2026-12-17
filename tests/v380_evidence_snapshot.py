"""Rehearse V380 on the checksum-verified V379 production snapshot.

This is a candidate projection using newly sourced facts, not a live refresh.
The future expiry clock is deliberately simulated, never a new evidence stamp.
"""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from guide.config import key
from guide.model import reconciled, utc
from guide.sources import verified_entries
from guide import sport

BASE = "d8f03f2656f6f6991cf40ae23a6810a33dee9d7e"
CLOCK = "2026-12-17T12:45:00Z"
STAMP = "2026-12-17T12:44:22Z"
REQUIRED = {
    "2026-12-22": {"dated-soap:fair city:rte-one:2026-12-22T20:00:00.000Z"},
    "2026-12-23": {"dated-soap:eastenders:bbc-one:2026-12-23T19:30:00.000Z",
                    "dated-soap:emmerdale:itv1:2026-12-23T19:30:00.000Z",
                    "dated-soap:coronation street:itv1:2026-12-23T20:00:00.000Z"},
}
CATALOGUES = [ROOT / "guide/editorial_broadcasts.json", ROOT / "guide/launch_announcements.json"]

def gate(site, clock):
    return json.loads(subprocess.check_output([
        "node", str(ROOT / "scripts/editorial_gate.mjs"), str(site / "data"), clock,
        *map(str, CATALOGUES)], text=True))

def main(site):
    payload = (site / "data/schedule.json").read_bytes()
    manifest = json.loads((site / "build-provenance.json").read_text())
    assert manifest["sourceCommit"] == BASE, manifest
    assert hashlib.sha256(payload).hexdigest() == manifest["scheduleSha256"]
    data = json.loads(payload)
    baseline = gate(site, CLOCK)
    for day, expected in REQUIRED.items():
        for k in expected:
            assert any(k in failure for failure in baseline["failures"]), baseline["failures"]
    print("PASS: actual V379 snapshot fails the four new independently dated episode requirements.", flush=True)
    corrections = [r for p in CATALOGUES for r in verified_entries(p) if r.get("verifiedAt") == STAMP]
    assert len(corrections) == 8, corrections
    for row in corrections:
        old = [i for i in data["listings"] if
               (row.get("eventId") and i.get("eventId") == row["eventId"] and i.get("platform") == row.get("platform"))
               or (row.get("channel") and i.get("channel") == row["channel"] and i.get("start")
                   and utc(i["start"]) == utc(row["start"]) and key(i["title"]) == key(row["title"]))]
        fresh = {**row, "retrievedAt": STAMP, "maxAgeHours": 36, "stale": False}
        # Replace the dated manual entry, not unrelated provider rows.
        peers = [r for r in old if r["source"] != "verified"]
        merged = [sport.classify(i) for i in reconciled([fresh] + peers)]
        data["listings"] = [i for i in data["listings"] if i not in old] + merged
    with tempfile.TemporaryDirectory() as work:
        candidate = Path(work) / "site"
        shutil.copytree(site, candidate)
        # Use the candidate reader assets for the narrowly scoped magazine fix.
        for name in ("app.js", "logic.js", "index.html", "sw.js"):
            shutil.copyfile(ROOT / "site" / name, candidate / name)
        (candidate / "data/schedule.json").write_text(json.dumps(data))
        report = gate(candidate, CLOCK)
        assert not report["failures"], report["failures"]
        for day in report["days"]:
            assert REQUIRED.get(day["day"], set()) <= set(day["required"]), day
        by_day = {d["day"]:d for d in report["days"]}
        for date,title in [("2026-12-19","WWE SmackDown"),("2026-12-19","RTÉ Sport Awards 2026"),
                           ("2026-12-20","AEW Worlds End"),("2026-12-22","WWE Raw")]:
            review, = [e for e in by_day[date]["eventReviews"] if e["title"] == title]
            assert review["requiresPersonal"] and review["expiresBeforeAiring"], review
            assert (review["liveKey"] or review["key"]) in by_day[date]["required"], review
        collision, = [e for e in by_day["2026-12-19"]["eventReviews"] if e["title"] == "AEW Collision"]
        assert not collision["requiresPersonal"] and collision["expiresBeforeAiring"], collision
        path = Path(work) / "report.json"
        path.write_text(json.dumps(report))
        subprocess.run([sys.executable, str(ROOT / "tests/production_editorial_gate.py"),
                        str(candidate), str(path)], check=True)
    print("PASS: four restored original episodes, awards and three rechecked live events, seven days desktop/mobile; expiry obligations retained. Future source renewal not simulated as fact.", flush=True)

if __name__ == "__main__":
    main(Path(sys.argv[1]))
