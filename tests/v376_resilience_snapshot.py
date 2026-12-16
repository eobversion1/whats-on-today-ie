"""V376 real snapshot: source dependencies and evidence-preserving alternate recovery."""
import hashlib
import json
import subprocess
import sys
import tempfile
from datetime import datetime, UTC
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from guide.model import reconciled, local_date
from guide.quality import fresh, schedule_audit
from scripts.source_review import dependencies, dependency_report
from scripts.publication_policy import check_public


def main(site):
    manifest = json.loads((site / "build-provenance.json").read_text())
    payload = (site / "data/schedule.json").read_bytes()
    assert manifest["sourceCommit"] == "41be77501b65fd4b5642351dc5d7db66c1957801"
    assert hashlib.sha256(payload).hexdigest() == manifest["scheduleSha256"]
    now = datetime(2026, 12, 16, 23, 11, 46, tzinfo=UTC)
    document = json.loads(payload)
    check_public(document)
    before = json.dumps(document, sort_keys=True)
    channels, unique = dependencies(document, now)
    assert channels and unique
    dependency_report(document, now)
    assert json.dumps(document, sort_keys=True) == before
    checked = 0
    cross_source = 0
    for row in document["listings"]:
        if (row.get("status") != "confirmed" or not fresh(row, now)
                or row.get("category") not in {"TV","News","Soaps"}
                or not row.get("episodeId") or not row.get("start")):
            continue
        for alt in row.get("alternatives", []):
            if (not fresh(alt, now) or not alt.get("start") or alt.get("channel") == row.get("channel")
                    or local_date(alt["start"]) != row["date"] or alt["start"] < row["start"]):
                continue
            primary = {k:v for k,v in row.items() if k not in {"alternatives", "corroboration"}}
            alternate = {**primary, **alt, "id":primary["id"]+"-alternate", "alternatives":[]}
            if len(reconciled([primary, alternate])) != 1:
                continue
            failed = {**primary, "stale":True}
            result = reconciled([failed, alternate])
            assert len(result) == 2, (primary["channel"], alternate["channel"])
            rescued = next(r for r in result if r["id"] == alternate["id"])
            assert fresh(rescued, now) and rescued["verifiedAt"] == alternate["verifiedAt"]
            assert rescued["source"] == alt["source"] and rescued["channel"] == alt["channel"]
            assert next(r for r in result if r["id"] == failed["id"]) == failed
            assert len(reconciled([primary, alternate])) == 1
            checked += 1
            cross_source += primary["source"] != alternate["source"]
    assert checked > 0, "No actual eligible alternate to exercise"
    print(f"PASS: simulated outage and recovery for {checked} actual alternate offers ({cross_source} cross-source).")
    # Healthy production bytes and reader are unchanged; exercise existing
    # seven-date editorial contract and both rendered widths again.
    raw = subprocess.check_output(["node", str(ROOT / "scripts/editorial_gate.mjs"), str(site / "data"),
        now.isoformat(), str(ROOT / "guide/editorial_broadcasts.json"), str(ROOT / "guide/launch_announcements.json")], text=True)
    result = json.loads(raw)
    assert not result["failures"], result["failures"]
    assert schedule_audit(document, now)["overlappingStarts"] == 0
    for filename in ("app.js", "logic.js", "sw.js", "style.css", "index.html"):
        assert (site / filename).read_bytes() == (ROOT / "site" / filename).read_bytes(), filename
    with tempfile.TemporaryDirectory() as work:
        report = Path(work) / "report.json"
        report.write_text(raw)
        subprocess.run([sys.executable, str(ROOT / "tests/production_editorial_gate.py"), str(site), str(report)], check=True)
    print("PASS: exact V375 public snapshot and unchanged reader; seven-day browser acceptance.")

if __name__ == "__main__":
    main(Path(sys.argv[1]))
