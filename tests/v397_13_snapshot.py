"""Reproduce the two 1 January errors on the actual Pages archive."""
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
from guide.reconciliation import reviewed_linear_listings
from scripts.operational_watch import gate, snapshot_identity, stamp
from scripts.publication_policy import check_public

EARLY, EVENING = "1bee15202c35de612d29", "74258283e9e2530b3330"
FIRST, SECOND = "164eceecd3eb3ca9f796", "c5fa4a74cabc56fe53d6"
MONDAY = ("afe52a8bdc613fa0acd1", "88fa0d7910678c221ed6")


def inspect(page, url, report, width, corrected):
    page.goto(url)
    page.locator("#timeline").wait_for()
    failures = []
    check_day(page, report["days"][0], width, "January", failures)
    assert not failures, failures
    def rows(section, uid):
        return page.locator(f'{section} details[data-item="{uid}"]')
    def pair(section, ids):
        for uid, order in zip(ids, ("First of two", "Second of two")):
            row = rows(section, uid)
            assert row.count() == 1 and order in row.locator("summary").inner_text(), (section, uid)
    assert rows("#timeline", EARLY).count() == int(not corrected)
    assert rows("#timeline", FIRST).count() == int(corrected)
    assert rows("#timeline", SECOND).count() == rows("#timeline", EVENING).count() == 1
    assert page.locator(f'.magazine [data-open="{EVENING}"]').count() == 1
    magazine = page.locator('.magazine .edition-card[data-open], #cover-slot [data-open]').evaluate_all(
        "els=>els.map(e=>e.dataset.open)")
    assert magazine.count(EARLY) == int(not corrected)
    if corrected:
        pair("#timeline", (FIRST, SECOND))
        assert "Next at 20:00" in rows("#timeline", FIRST).text_content()
        assert "First at 19:00" in rows("#timeline", SECOND).text_content()
    page.locator('#primary [data-view="All Listings"]').click()
    for uid in (FIRST, SECOND, EVENING, "56a2b825bf19315fc1a5", "7b1c25c467e781361364"):
        assert rows("#guide-body", uid).count() == 1, uid
    assert rows("#guide-body", EARLY).count() == int(not corrected)
    if corrected:
        pair("#guide-body", (FIRST, SECOND))
    page.locator('.date-cell[data-date="2027-01-04"]').click()
    pair("#guide-body", MONDAY)
    page.locator('#primary [data-view="For You"]').click()
    page.locator("#timeline").wait_for()
    pair("#timeline", MONDAY)
    card = page.locator(f'.magazine [data-open="{MONDAY[0]}"]')
    assert card.count() == 1 and "Next at 09:00" in card.inner_text()
    check_day(page, report["days"][3], width, "Monday", failures)
    assert not failures, failures
    print(width, "corrected" if corrected else "original", "magazine, timeline, headlines, All Listings and Monday checked")


    return magazine


def replay(site, candidate):
    manifest, data = snapshot_identity(site/"data", site/"build-provenance.json")
    assert manifest["workflowRunId"] == "53155047493"
    clock = stamp(data["attemptedAt"])
    original = gate(site/"data", clock)
    before = {r["id"]:r for r in data["listings"]}
    data["listings"] = reviewed_linear_listings(data["listings"], clock)
    after = {r["id"]:r for r in data["listings"]}
    assert before.keys() ^ after.keys() == {EARLY}
    assert [uid for uid in after if after[uid] != before[uid]] == [FIRST]
    check_public(data)
    shutil.copytree(site, candidate)
    (candidate/"data/schedule.json").write_text(json.dumps(data))
    updated = gate(candidate/"data", clock, ROOT/"guide")
    assert not updated["failures"], updated["failures"]
    assert len(updated["days"]) == len(original["days"]) == 7
    for i, (a, b) in enumerate(zip(original["days"], updated["days"])):
        assert a["overview"] == b["overview"]
        assert [x for x in a["timelineIds"] if x != EARLY] == [x for x in b["timelineIds"] if x != FIRST]
        if i:
            assert a["timelineIds"] == b["timelineIds"]
    with sync_playwright() as runtime:
        browser = runtime.chromium.launch(executable_path=os.environ["CHROMIUM_BIN"])
        baseline = {}
        for path, report, corrected in ((site, original, False), (candidate, updated, True)):
            with serve(path) as url:
                for width in (390, 1280):
                    page = browser.new_page(viewport={"width":width,"height":844}, timezone_id="Europe/Dublin",
                                            has_touch=width < 600, service_workers="block")
                    page.clock.set_fixed_time(clock)
                    cards = inspect(page, url, report, width, corrected)
                    if corrected:
                        # Both parts belong in the timeline. Preserve the existing
                        # limited highlights, including their order, at this clock.
                        assert cards == [uid for uid in baseline[width] if uid != EARLY]
                    else:
                        baseline[width] = cards
                    page.close()
        browser.close()
    print("PASS: 53155047493 corrected first documentary and ITV1 release, seven headline sets unchanged")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as work:
        replay(Path(sys.argv[1]), Path(work)/"candidate")
