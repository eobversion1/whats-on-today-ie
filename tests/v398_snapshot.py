"""Reproduce the six source collisions on the verified January 1 Pages build."""
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile

from playwright.sync_api import sync_playwright
from local_preview import serve
from production_editorial_gate import check_day

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from guide.quality import schedule_audit
from guide.reconciliation import reconcile_tv
from scripts.operational_watch import gate, snapshot_identity, stamp
from scripts.publication_policy import check_public


def replay(site, out):
    manifest, data = snapshot_identity(site/"data", site/"build-provenance.json")
    assert manifest["workflowRunId"] == "53211034149"
    now = stamp(data["attemptedAt"])
    before = gate(site/"data", now)
    prior = {r["id"]: r for r in data["listings"]}
    data["listings"] = reconcile_tv(data["listings"], now)
    new = {r["id"]: r for r in data["listings"]}
    removed = prior.keys() - new.keys()
    expected = {"3860779", "3872393", "3876669", "3876670", "3876671", "3876589"}
    assert len(removed) == 6 and {prior[i]["episodeId"] for i in removed} == {"tvmaze:" + i for i in expected}
    changed = [r for i, r in new.items() if prior[i] != r]
    assert len(changed) == 6 and {r["corroboration"][0]["id"] for r in changed} == removed
    for r in changed:
        assert {k:v for k,v in r.items() if k != "corroboration"} == prior[r["id"]]
    assert data["quality"]["audit"]["startConflicts"] == 14
    data["quality"]["audit"] = schedule_audit(data, now)
    assert data["quality"]["audit"]["startConflicts"] == 8
    check_public(data)
    shutil.copytree(site, out)
    (out/"data/schedule.json").write_text(json.dumps(data))
    after = gate(out/"data", now, ROOT/"guide")
    assert not after["failures"], after["failures"]
    assert len(before["days"]) == len(after["days"]) == 7
    for old, day in zip(before["days"], after["days"]):
        assert old["overview"] == day["overview"]
        assert old["timelineIds"] == day["timelineIds"], day["day"]
    print("14 to 8. Six verified pairs. Seven days of personal selections unchanged.", flush=True)
    with sync_playwright() as runtime, serve(out) as url:
        browser = runtime.chromium.launch(executable_path=os.environ["CHROMIUM_BIN"])
        for width in (390, 1280):
            page = browser.new_page(viewport={"width": width, "height": 844}, timezone_id="Europe/Dublin", service_workers="block", has_touch=width < 600)
            page.clock.set_fixed_time(now)
            page.goto(url)
            failures = []
            for day in after["days"]:
                date = day["day"]
                page.locator(f'.date-cell[data-date="{date}"]').click()
                page.locator("#timeline").wait_for()
                check_day(page, day, width, "replay", failures)
                page.locator('#primary [data-view="All Listings"]').click()
                for r in changed:
                    if r["date"] == date:
                        for uid, n in [(r["id"], 1), (r["corroboration"][0]["id"], 0)]:
                            assert page.locator(f'#guide-body details[data-item="{uid}"]').count() == n, (uid, width)
                page.locator('#primary [data-view="For You"]').click()
            assert not failures, failures
            page.close()
            print(width, "seven dates, magazine, overview, timeline and all six All Listings corrections passed")
        browser.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as work:
        replay(Path(sys.argv[1]).resolve(), Path(work)/"candidate")
