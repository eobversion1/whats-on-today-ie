"""Replay the accepted 30 December Pages artifact without contacting providers."""
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile

from playwright.sync_api import sync_playwright
from v389_snapshot import visit
from production_editorial_gate import check
from guide.model import reconciled, utc
from guide.sources import verified_entries
from guide.reconciliation import reviewed_transmissions
from guide.quality import schedule_audit
from guide.editorial_renewal import capture_bindings
from scripts.operational_watch import snapshot_identity, gate, coverage_backlog
from datetime import timedelta
from scripts.publication_policy import check_public

ROOT = Path(__file__).resolve().parents[1]
CLOCK = utc("2026-12-30T11:55:14Z")


def replay(site, output):
    pub, data = snapshot_identity(site / "data", site / "build-provenance.json")
    assert pub["workflowRunId"] == "52735734388"
    assert pub["scheduleSha256"] == "da396d6b9cf7db9052c1347c46f7ab4f6be6ee2a1ec4f57c5073fc9df2c8650a"
    start = utc(data["attemptedAt"])
    assert not coverage_backlog(data, start + timedelta(minutes=14, seconds=59))
    assert coverage_backlog(data, start + timedelta(minutes=15))
    assert schedule_audit(data, CLOCK)["startConflicts"] == 12
    rows = reviewed_transmissions(data["listings"], CLOCK)
    assert len(rows) == len(data["listings"]) - 12
    facts = [r for r in verified_entries(ROOT / "guide/editorial_broadcasts.json")
             if r["date"] == "2027-01-05" and utc(r["verifiedAt"]) == CLOCK]
    assert len(facts) == 6
    for fact in facts:
        idx, = [i for i, x in enumerate(rows) if x["channel"] == fact["channel"] and x["start"] == fact["start"]]
        old = rows[idx]
        assert old["title"] == fact["title"] and old["providerNewFlag"] is False and old["end"] == fact["end"]
        fresh = dict(fact, retrievedAt=fact["verifiedAt"], maxAgeHours=36, stale=False)
        assert fact["id"] in capture_bindings([old, fresh], {}, CLOCK)
        rows[idx], = reconciled([old, fresh])
        assert rows[idx]["corroboration"][0]["id"] == old["id"]
    candidate = dict(data, listings=rows)
    assert schedule_audit(candidate, CLOCK)["startConflicts"] == 0
    check_public(candidate)
    shutil.copytree(ROOT / "site", output)
    (output / "data/schedule.json").write_text(json.dumps(candidate, ensure_ascii=False))
    report = gate(output / "data", CLOCK, ROOT / "guide")
    assert not report["failures"], report["failures"]
    days = [d["day"] for d in report["days"]]
    assert len(days) == 7
    aliases = {c["id"]: r["id"] for r in rows for c in r.get("corroboration", []) if c.get("id")}
    callan, late = "b9986e6c43b208d69041", "04d69830511d5ced4819"
    white, heat = "b032036881befe1ad7b4", "24dae6c49afdc5fdf643"
    assert not any("repeat flag" in note for note in report["days"][-1]["reviewNotes"])
    check(output, report)
    with sync_playwright() as runtime:
        browser = runtime.chromium.launch(executable_path=os.environ["CHROMIUM_BIN"], args=["--no-sandbox"])
        for width in (390, 1280):
            before = visit(browser, site, days, width, CLOCK)
            after = visit(browser, output, days, width, CLOCK)
            eve = "2026-12-31"
            old = set(before[eve]["overview"])
            assert {white, heat, late} <= old and callan not in old
            assert {white, heat} <= set(after["2027-01-01"]["overview"])
            assert {callan, late} <= set(after[eve]["magazine"])
            for day in days:
                added = {r["id"] for r in facts if r["date"] == day}
                for section in ("timeline", "magazine", "overview", "all"):
                    got = set(after[day][section])
                    expected = {aliases.get(i, i) for i in before[day][section]}
                    if section in ("timeline", "magazine"):
                        assert not expected & added
                        expected |= added
                    if day == eve and section == "overview":
                        expected = (expected - {white}) | {callan}
                    if section == "all":
                        assert added <= got
                    assert got == expected, (day, section, expected - got, got - expected)
                print("Verified", width, day, len(after[day]["timeline"]), len(after[day]["all"]), flush=True)
        browser.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as work:
        replay(Path(sys.argv[1]), Path(work) / "candidate")
