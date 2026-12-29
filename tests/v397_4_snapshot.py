"""Replay the accepted 29 December Pages artifact without contacting providers."""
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
from scripts.operational_watch import snapshot_identity, gate
from scripts.publication_policy import check_public

ROOT = Path(__file__).resolve().parents[1]
CLOCK = utc("2026-12-29T12:30:00Z")


def replay(site, output):
    pub, data = snapshot_identity(site / "data", site / "build-provenance.json")
    assert pub["workflowRunId"] == "52504798684"
    assert pub["scheduleSha256"] == "3c028d028a633671c4d030a113421005d51278d053cf2b985e0d303eb1080d71"
    assert schedule_audit(data, CLOCK)["startConflicts"] == 1
    rows = reviewed_transmissions(data["listings"], CLOCK)
    assert len(rows) == len(data["listings"]) - 1
    facts = [r for r in verified_entries(ROOT / "guide/editorial_broadcasts.json")
             if r["date"] in ("2027-01-03", "2027-01-04") and r["verifiedAt"] == "2026-12-29T12:28:22Z"]
    assert len(facts) == 7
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
    shutil.copytree(site, output)
    (output / "data/schedule.json").write_text(json.dumps(candidate, ensure_ascii=False))
    report = gate(output / "data", CLOCK, ROOT / "guide")
    assert not report["failures"], report["failures"]
    days = [d["day"] for d in report["days"]]
    assert len(days) == 7
    aliases = {c["id"]: r["id"] for r in rows for c in r.get("corroboration", []) if c.get("id")}
    assert aliases["dc2d6c0cbe97928c55b9"] == "9c40a72236725063c04b"
    check(output, report)
    with sync_playwright() as runtime:
        browser = runtime.chromium.launch(executable_path=os.environ["CHROMIUM_BIN"], args=["--no-sandbox"])
        for width in (390, 1280):
            before = visit(browser, site, days, width, CLOCK)
            after = visit(browser, output, days, width, CLOCK)
            for day in days:
                added = {r["id"] for r in facts if r["date"] == day}
                for section in ("timeline", "magazine", "overview", "all"):
                    got = set(after[day][section])
                    expected = {aliases.get(i, i) for i in before[day][section]}
                    if section in ("timeline", "magazine"):
                        assert not expected & added
                        expected |= added
                    if section == "all":
                        assert added <= got
                    assert got == expected, (day, section, expected - got, got - expected)
                print("Verified", width, day, len(after[day]["timeline"]), len(after[day]["all"]), flush=True)
        browser.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as work:
        replay(Path(sys.argv[1]), Path(work) / "candidate")
