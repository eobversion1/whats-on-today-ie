"""Replay the two 29 December publications without changing a listing."""
from datetime import timedelta
import os
from pathlib import Path
import shutil
import sys
from playwright.sync_api import sync_playwright
from v389_snapshot import visit
from production_editorial_gate import check
from scripts.operational_watch import coverage_backlog, forward_losses, gate, snapshot_identity, stamp
from scripts.publication_policy import check_public

ROOT = Path(__file__).resolve().parents[1]
NETWORK = "c731e510df13d2306b27"
REGIONAL = "e63124a304154b01cbb8"
CALLAN = "b9986e6c43b208d69041"
LATE = "04d69830511d5ced4819"
HEAT = "24dae6c49afdc5fdf643"


def replay(before, after):
    def original(site, run):
        manifest, data = snapshot_identity(site / "data", site / "build-provenance.json")
        assert str(manifest["workflowRunId"]) == run
        check_public(data)
        clock = stamp(data["attemptedAt"])
        return data, clock, gate(site / "data", clock)

    _, _, prior = original(before, "52589463835")
    data, clock, baseline = original(after, "52625871097")
    assert coverage_backlog(data, clock + timedelta(minutes=15))
    assert not coverage_backlog(data, clock + timedelta(minutes=14, seconds=59))
    assert len(list(forward_losses(prior, baseline, clock))) == 2
    assert REGIONAL in prior["days"][3]["timelineIds"]
    assert NETWORK not in baseline["days"][3]["timelineIds"]
    for name in ("app.js", "sw.js", "logic.js", "index.html", "data/editorial.json"):
        shutil.copyfile(ROOT / "site" / name, after / name)
    candidate = gate(after / "data", clock, ROOT / "guide")
    assert not candidate["failures"], candidate["failures"]
    days = {d["day"]: d for d in candidate["days"]}
    assert len(days) == 7
    for old in baseline["days"]:
        new = days[old["day"]]
        assert set(old["timelineIds"]) <= set(new["timelineIds"])
    assert NETWORK in days["2027-01-01"]["timelineIds"]
    assert len(list(forward_losses(prior, candidate, clock))) == 2
    check(after, candidate)
    with sync_playwright() as runtime:
        browser = runtime.chromium.launch(executable_path=os.environ["CHROMIUM_BIN"], args=["--no-sandbox"])
        for width in (390, 1280):
            rendered = visit(browser, after, days, width, clock)
            eve, new = rendered["2026-12-31"], rendered["2027-01-01"]
            for stage in ("magazine", "timeline"):
                assert {CALLAN, LATE} <= set(eve[stage]), (width, stage)
                assert NETWORK in new[stage] and REGIONAL not in new[stage], (width, stage)
            assert {HEAT, LATE} <= set(eve["overview"])
            assert NETWORK in new["overview"] and NETWORK in new["all"]
            for date, result in rendered.items():
                print(width, date, "timeline", len(result["timeline"]), "all", len(result["all"]), flush=True)
        browser.close()


if __name__ == "__main__":
    replay(*map(Path, sys.argv[1:]))
