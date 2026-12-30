"""Replay the three accepted 30 December snapshots with no provider calls."""
import os
from pathlib import Path
import sys

from playwright.sync_api import sync_playwright
from v389_snapshot import visit
from production_editorial_gate import check
from test_forward_coverage import outlet
from guide import public_epg as epg
from guide.model import utc
from guide.quality import remaining, fresh
from scripts.operational_watch import snapshot_identity, gate
from scripts.source_review import report


def snapshot(site, run):
    pub, data = snapshot_identity(site / "data", site / "build-provenance.json")
    assert pub["workflowRunId"] == run
    assert pub["sourceCommit"] == "bf5d7a059914ce6e745814c4d2b57ba910f57715"
    return data


def replay(noon, peak, site):
    first = snapshot(noon, "52745515252")
    busy = snapshot(peak, "52786961739")
    data = snapshot(site, "52849058605")
    start = utc(first["attemptedAt"])
    eve = "2026-12-31"
    checks = first["channelChecks"]
    observed = busy["channelChecks"][eve]
    assert sum(c["status"] == "deferred" for c in observed.values()) == 30
    plan = list(epg.planned_jobs(None, start.date(), 2, ("sky", "bbc"), start))
    units = {}
    for job in plan:
        c = checks[job.day][outlet(job)]
        if c["status"] == "complete":
            units[job.name] = dict(rows=[{}], succeededAt=c["checkedAt"])
    ordered = epg.priority_plan(plan, start.date(), units)
    earlier = list(epg.near_renewals(ordered, units, start, start.date(), 100))
    assert len(earlier) == 32 and all(j.day == eve for j in earlier)
    assert 52 + len(earlier) <= 100 and 58 - len(earlier) <= 28
    print("Observed 30 deferrals. With successful early reads, next batch falls from 58 to 26.")
    clock = utc(data["attemptedAt"])
    older = [r for r in data["listings"] if remaining(r, clock) and not fresh(r, clock)]
    assert len(older) == 38 and all(r["channel"] == "sky-sports-premier-league" for r in older)
    report(data, clock)
    audit = gate(site / "data", clock, Path(__file__).resolve().parents[1] / "guide")
    assert not audit["failures"], audit["failures"]
    days = [d["day"] for d in audit["days"]]
    assert len(days) == 7
    check(site, audit)
    with sync_playwright() as runtime:
        browser = runtime.chromium.launch(executable_path=os.environ["CHROMIUM_BIN"], args=["--no-sandbox"])
        for width in (390, 1280):
            pages = visit(browser, site, days, width, clock)
            for day, page in pages.items():
                assert page["magazine"] and page["timeline"] and page["all"], (width, day)
            specials = {"b9986e6c43b208d69041", "04d69830511d5ced4819"}
            for section in ("magazine", "timeline", "overview", "all"):
                assert specials <= set(pages[eve][section]), (section, width)
            assert "24dae6c49afdc5fdf643" in pages[eve]["overview"]  # The Big Heat
            delayed = "2ff00de0fc380e68f60f"  # ITV4 Collision
            sat = pages["2027-01-02"]
            assert delayed in sat["all"]
            assert all(delayed not in sat[k] for k in ("magazine", "timeline", "overview"))
            print("Passed 7 days including both RTÉ specials, overnight film and delayed sport at", width)
        browser.close()


if __name__ == "__main__":
    replay(*map(Path, sys.argv[1:]))
