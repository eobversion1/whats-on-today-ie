"""V366 premerge acceptance on a checksum-verified published V365 artifact.

Only the independently sourced exact-slot corrections are replayed. This is
a release test, not a publisher or a simulated claim of current freshness.
"""
from collections import Counter
from datetime import datetime
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from guide.model import reconciled
from guide.sources import verified_entries
from local_preview import serve
from playwright.sync_api import sync_playwright

CLOCK = "2026-12-15T22:10:00+00:00"
STAMP = "2026-12-15T22:08:00Z"
BASE = "6bb3c451af1e39a2515965ded17e2ce83af31dde"
DIGEST = "469e6bf8227f83ccfd9084c4726036c3aedc55a716c5906a681603b36485b438"
CATALOGUE = ROOT / "guide/editorial_broadcasts.json"
PROJECTIONS = {
    "magazine": (".magazine .edition-card[data-open], #cover-slot [data-open]", "data-open"),
    "timeline": ("#timeline .listing details[data-item]", "data-item"),
    "headline": ("#tonight-slot .tonight-panel:first-child .tonight-item", "data-open"),
    "lead": ("#cover-slot [data-open]", "data-open"),
}

def browser_read(browser, site, days, width, report=None, corrections=None, raw=None):
    results = {}
    with serve(site) as url:
        context = browser.new_context(viewport={"width": width, "height": 844},
                                      is_mobile=width < 600, has_touch=width < 600,
                                      service_workers="block", timezone_id="Europe/Dublin")
        context.route("**/*", lambda route: route.continue_()
                      if urlparse(route.request.url).netloc == urlparse(url).netloc else route.abort())
        page = context.new_page()
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.clock.set_fixed_time(datetime.fromisoformat(CLOCK))
        page.goto(url, timeout=30000)
        page.locator("#timeline").wait_for(timeout=30000)
        for day in days:
            date = day["day"]
            page.locator(f'.date-cell[data-date="{date}"]').click(timeout=15000)
            page.locator("#timeline").wait_for(timeout=15000)
            sets = {name: page.locator(sel).evaluate_all(
                "(els,attr)=>els.map(e=>e.getAttribute(attr))", attr)
                for name, (sel, attr) in PROJECTIONS.items()}
            sets["magazine_sections"] = page.locator(".magazine .edition-card[data-open], #cover-slot [data-open]").evaluate_all(
                "els=>els.map(e=>[e.dataset.open,e.closest('section')?.querySelector('h2')?.textContent?.trim()||'Essential pick'])")
            results[date] = sets
            if report:
                for stage in ("magazine", "timeline"):
                    seen = {key for uid in sets[stage] for key in day["stageKeys"][stage].get(uid, [])}
                    assert not (set(day["required"]) - seen), (width, date, stage, set(day["required"]) - seen)
                assert sets["headline"] == [i["id"] for i in day["overview"]], (width, date, "headline")
                for row in corrections:
                    if row["date"] != date:
                        continue
                    assert row["id"] in sets["magazine"] and row["id"] in sets["timeline"], (width, row["title"], date)
                    assert row["id"] not in sets["headline"] + sets["lead"], (width, row["title"], "routine headline")
                invalid = {r["id"] for r in raw if r["title"] in ("Fair City", "The One Show")
                           and r["id"] not in {x["id"] for x in corrections}}
                assert not invalid.intersection(sets["magazine"] + sets["timeline"]), (width, date, "ineligible episode")
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth+1"), (width, date, "overflow")
        if report:
            page.goto(url + "/?view=all-listings&date=2026-12-16", timeout=30000)
            page.locator("#guide-body[aria-busy=false]").wait_for(timeout=30000)
            for row in raw:
                if row["title"] in ("Fair City", "The One Show") and row["date"] == "2026-12-16" and row["id"] not in {x["id"] for x in corrections}:
                    assert page.locator(f'#item-{row["id"]}').count(), (width, "missing original schedule row", row["id"])
        assert not errors, errors
        context.close()
    return results

def main(base):
    manifest = json.loads((base / "build-provenance.json").read_text())
    payload = (base / "data/schedule.json").read_bytes()
    assert manifest["sourceCommit"] == BASE
    assert hashlib.sha256(payload).hexdigest() == manifest["scheduleSha256"] == DIGEST
    data = json.loads(payload)
    original = list(data["listings"])
    corrections = []
    for row in verified_entries(CATALOGUE):
        if row.get("verifiedAt") != STAMP or row["title"] not in ("Fair City", "The One Show"):
            continue
        matching = [i for i in data["listings"] if
                    (i["title"], i["channel"], i["start"]) == (row["title"], row["channel"], row["start"])]
        assert len(matching) == 1, (row, len(matching))
        merged, = reconciled([{**row, "retrievedAt": STAMP, "maxAgeHours": 36, "stale": False}, matching[0]])
        assert merged["source"] == "verified" and merged["broadcast"] == "New" and merged.get("providerNewFlag") is not False
        data["listings"][data["listings"].index(matching[0])] = merged
        corrections.append(merged)
    assert len(corrections) == 8
    # This is a local rehearsal with separately checked evidence, not a
    # refreshed publication. Preserve the recorded schedule snapshot timestamp.
    with tempfile.TemporaryDirectory() as work:
        candidate = Path(work) / "site"
        shutil.copytree(ROOT / "site", candidate)
        (candidate / "data/schedule.json").write_text(json.dumps(data))
        report = json.loads(subprocess.check_output([
            "node", str(ROOT / "scripts/editorial_gate.mjs"), str(candidate / "data"),
            CLOCK, str(CATALOGUE)], text=True))
        assert not report["failures"], report["failures"]
        target_ids = {i["id"] for i in original + corrections if i["title"] in ("Fair City", "The One Show")}
        with sync_playwright() as runtime:
            browser = runtime.chromium.launch(executable_path=os.environ.get("CHROMIUM_BIN", "/usr/bin/google-chrome"),
                                              args=["--no-sandbox"])
            for width in (1280, 390):
                old = browser_read(browser, base, report["days"], width)
                new = browser_read(browser, candidate, report["days"], width, report, corrections, data["listings"])
                for day in old:
                    for stage in PROJECTIONS:
                        old_ids = [i for i in old[day][stage] if i not in target_ids]
                        new_ids = [i for i in new[day][stage] if i not in target_ids]
                        if stage == "magazine":
                            # New regular TV legitimately reflows the mixed section. Preserve
                            # all unrelated unique picks and their order within each section;
                            # only the duplicate TV card may disappear when it remains a discovery.
                            assert set(old_ids) == set(new_ids), (width, day, stage, set(old_ids)^set(new_ids))
                            assert not (Counter(new_ids) - Counter(old_ids)), (width, day, "new duplicate cards")
                            old_sections = [(i, s) for i, s in old[day]["magazine_sections"] if i not in target_ids]
                            new_sections = [(i, s) for i, s in new[day]["magazine_sections"] if i not in target_ids]
                            for pair in set(old_sections) - set(new_sections):
                                assert pair[1] == "Television highlights" and any(
                                    i == pair[0] and s == "Discover something different" for i,s in new_sections
                                ), (width, day, "unrelated section removal", pair)
                            assert not (set(new_sections)-set(old_sections)), (width, day, "unrelated section addition")
                            for section in {s for _,s in old_sections}:
                                current = [i for i,s in new_sections if s==section]
                                assert [i for i,s in old_sections if s==section and i in current] == current, (width, day, section, "unrelated order")
                        else:
                            assert old_ids == new_ids, (width, day, stage, "unrelated editorial change", old_ids, new_ids)
                print(f"PASS: {width}px, seven dates, eight verified episode slots, unchanged unrelated picks and within-section order, no new duplicates, original rows retained.", flush=True)
            browser.close()
    print(f"PASS: candidate {os.environ.get('GITHUB_SHA', 'local')}; V365 reference run {manifest['workflowRunId']}; "
          f"snapshot {data['attemptedAt']}; evaluation {CLOCK}; {len(original)} published listings. "
          "This is premerge evidence, not live deployment confirmation.", flush=True)

if __name__ == "__main__":
    main(Path(sys.argv[1]))
