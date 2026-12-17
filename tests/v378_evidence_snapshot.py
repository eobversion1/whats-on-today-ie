"""Reproduce the V377 evidence cliff and rehearse independently rechecked slots."""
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

BASE = "c36c4530b1a4d4ddcec5df15ed381b98591496d1"
BEFORE = "2026-12-17T11:10:10.316Z"
AFTER = "2026-12-17T11:20:00Z"
STAMP = "2026-12-17T11:19:44Z"
REQUIRED = {
    "dated-tv:the one show:bbc-one:2026-12-17T19:00:00.000Z",
    "dated-soap:fair city:rte-one:2026-12-17T20:00:00.000Z",
}

def gate(site, clock, catalogue):
    return json.loads(subprocess.check_output([
        "node", str(ROOT / "scripts/editorial_gate.mjs"), str(site / "data"),
        clock, str(catalogue), str(ROOT / "guide/launch_announcements.json")
    ], text=True))

def main(site, original_catalogue):
    schedule = site / "data/schedule.json"
    payload = schedule.read_bytes()
    manifest = json.loads((site / "build-provenance.json").read_text())
    assert manifest["sourceCommit"] == BASE, manifest
    assert hashlib.sha256(payload).hexdigest() == manifest["scheduleSha256"]
    baseline = gate(site, BEFORE, original_catalogue)
    for expected in REQUIRED:
        assert any("dated original needs source recheck before expiry" in failure and expected in failure
                   for failure in baseline["failures"]), baseline["failures"]
    print("PASS: actual V377 missing-slot publication now rejected for both dated originals.", flush=True)

    catalogue = ROOT / "guide/editorial_broadcasts.json"
    corrections = [r for r in verified_entries(catalogue) if r.get("verifiedAt") == STAMP
                   and r["title"] in ("Fair City", "The One Show")]
    assert len(corrections) == 5, corrections
    data = json.loads(payload)
    for row in corrections:
        old = [i for i in data["listings"] if i.get("start") and
               i.get("channel") == row["channel"] and key(i["title"]) == key(row["title"])
               and utc(i["start"]) == utc(row["start"])]
        fresh = {**row, "retrievedAt": STAMP, "maxAgeHours": 36, "stale": False}
        # Only the independently rechecked date, channel and programme identity
        # are replayed. Keep all unrelated snapshot rows byte-equivalent.
        merged = reconciled([fresh] + old)
        assert any(r["id"] == fresh["id"] and r["source"] == "verified"
                   and r["broadcast"] == "New" and r.get("providerNewFlag") is not False
                   for r in merged), (row, merged)
        data["listings"] = [i for i in data["listings"] if i not in old] + merged

    with tempfile.TemporaryDirectory() as work:
        candidate = Path(work) / "site"
        shutil.copytree(site, candidate)
        (candidate / "data/schedule.json").write_text(json.dumps(data))
        report = gate(candidate, AFTER, catalogue)
        assert not report["failures"], report["failures"]
        assert REQUIRED <= set(report["days"][0]["required"])
        report_path = Path(work) / "editorial-report.json"
        report_path.write_text(json.dumps(report))
        subprocess.run([sys.executable, str(ROOT / "tests/production_editorial_gate.py"),
                        str(candidate), str(report_path)], check=True)
    print("PASS: five source-rechecked slots; real snapshot replay passes seven-date cold and returning-reader checks. Not a live deployment.", flush=True)

if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
