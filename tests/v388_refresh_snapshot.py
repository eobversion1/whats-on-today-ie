"""Reproduce the V387 conflicts on its actual 21 December Pages publication."""
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile

from playwright.sync_api import sync_playwright
from local_preview import serve
from production_editorial_gate import check

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from guide.quality import schedule_audit
from guide.reconciliation import reviewed_transmissions
from scripts.operational_watch import snapshot_identity, stamp, gate
from scripts.publication_policy import check_public


def listings(browser, site, width, now):
    with serve(site) as url:
        context = browser.new_context(viewport={"width": width, "height": 844},
                                      is_mobile=width < 600, has_touch=width < 600,
                                      service_workers="block")
        page = context.new_page()
        page.clock.set_fixed_time(now)
        page.goto(url)
        page.locator("#timeline").wait_for()
        page.locator('#primary [data-view="All Listings"]').click()
        result = {}
        for day in ("2026-12-21", "2026-12-24", "2026-12-25", "2026-12-27"):
            page.locator(f'.date-cell[data-date="{day}"]').click()
            items = page.locator("#guide-body details[data-item]")
            items.first.wait_for()
            result[day] = items.evaluate_all("els => els.map(e=>e.dataset.item)")
        context.close()
        return result


def replay(site, out):
    manifest, data = snapshot_identity(site / "data", site / "build-provenance.json")
    run = str(manifest["workflowRunId"])
    if run == "50782551370":
        now = stamp("2026-12-21T15:46:46Z")
        expected = {"d2f200dc8ef3e7088b05", "9ca9c219db86c955815c", "12163840a151123b14c2",
                    "fe9a294ef8e0d58fd82e", "c7477d5301a467da1d10"}
    else:
        assert run == "50839296384"
        now = stamp("2026-12-21T15:58:12Z")
        expected = {"04c5c967d81de9ec47c1"}
    original = data["listings"]
    rows = reviewed_transmissions(original, now)
    candidate = {**data, "listings": rows}
    before, after = [schedule_audit(d, now) for d in (data, candidate)]
    print(run, before, "after review", after, flush=True)
    assert before["startConflicts"] == len(expected) and after["startConflicts"] == 0
    assert after["overlappingStarts"] == 0
    ids = {r["id"] for r in rows}
    removed = {r["id"] for r in original} - ids
    assert removed == expected
    assert len(rows) == len(original) - len(expected)
    retained = {r["id"] for r in rows if any(c.get("id") in removed for c in r.get("corroboration", []))}
    assert len(retained) == len(expected)
    check_public(candidate)
    shutil.copytree(site, out)
    (out / "data/schedule.json").write_text(json.dumps(candidate))
    baseline = gate(site / "data", now, ROOT / "guide")
    current = gate(out / "data", now, ROOT / "guide")
    assert not current["failures"], current["failures"]
    assert len(current["days"]) == len(baseline["days"]) == 7
    for a, b in zip(baseline["days"], current["days"]):
        for key in ("required", "overview", "timelineCount"):
            assert a[key] == b[key], (key, a["day"])
    check(out, current)
    with sync_playwright() as runtime:
        browser = runtime.chromium.launch(executable_path=os.environ["CHROMIUM_BIN"], args=["--no-sandbox"])
        for width in (1280, 390):
            old = listings(browser, site, width, now)
            new = listings(browser, out, width, now)
            for day in old:
                assert sorted(new[day]) == sorted(i for i in old[day] if i not in removed), (width, day)
            assert retained <= {i for items in new.values() for i in items}
            print(f"PASS: All Listings at {width}px retained every distinct transmission.", flush=True)
        browser.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as work:
        replay(Path(sys.argv[1]), Path(work) / "candidate")
