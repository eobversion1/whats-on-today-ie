"""Check the real 29 December edition and both delayed ITV4 airings."""
import os
from pathlib import Path
import sys

from playwright.sync_api import sync_playwright
from v389_snapshot import visit
from production_editorial_gate import check
from guide.model import utc
from scripts.operational_watch import snapshot_identity, gate
from scripts.publication_policy import check_public

ROOT = Path(__file__).resolve().parents[1]
CLOCK = utc("2026-12-29T13:00:00Z")


def replay(site):
    pub, data = snapshot_identity(site / "data", site / "build-provenance.json")
    assert pub["workflowRunId"] == "52521525052"
    assert pub["scheduleSha256"] == "27ad5096a4544e586880e376a8368220c992492767a6e9172aad029f3a91e087"
    check_public(data)
    report = gate(site / "data", CLOCK, ROOT / "guide")
    assert not report["failures"], report["failures"]
    days = {d["day"]: d for d in report["days"]}
    assert len(days) == 7
    for day, show in [("2027-01-01", "AEW Dynamite"), ("2027-01-03", "AEW Collision"),
                      ("2027-01-04", "WWE Raw")]:
        assert any(note.startswith(show) for note in days[day]["reviewNotes"]), day
    delayed = {"2026-12-31": "748e229a4d76e168afea", "2027-01-02": "2ff00de0fc380e68f60f"}
    check(site, report)
    with sync_playwright() as runtime:
        browser = runtime.chromium.launch(executable_path=os.environ["CHROMIUM_BIN"], args=["--no-sandbox"])
        for width in (390, 1280):
            rendered = visit(browser, site, days, width, CLOCK)
            for day, edition in rendered.items():
                if day in delayed:
                    assert delayed[day] in edition["all"], (width, day)
                for section in ("magazine", "timeline", "overview"):
                    assert set(delayed.values()).isdisjoint(edition[section]), (width, day, section)
                print("Verified", width, day, len(edition["timeline"]), len(edition["all"]), flush=True)
        browser.close()


if __name__ == "__main__":
    replay(Path(sys.argv[1]))
