"""Replay V388 Pages runs 50994075771 and 51045727780, without a network refresh.

Usage: CHROMIUM_BIN=/usr/bin/chromium python tests/v389_snapshot.py PAGES_DIR OUTPUT_DIR
"""
import json
import os
from pathlib import Path
import shutil
import sys

from playwright.sync_api import sync_playwright
from local_preview import serve
from production_editorial_gate import check

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from guide.model import reconciled, utc
from guide.quality import schedule_audit
from guide.reconciliation import reviewed_transmissions
from guide.sources import verified_entries
from scripts.editorial_ledger import read_ledger
from scripts.operational_watch import gate, snapshot_identity
from scripts.publication_policy import check_public

CLOCK = utc("2026-12-22T11:33:00Z")
EXPECTED = {"50994075771": (5, "White Christmas"), "51045727780": (7, "Some Like It Hot")}


def candidate(site, output):
    manifest = site / "build-provenance.json"
    identity, data = snapshot_identity(site / "data", manifest)
    assert identity["sourceCommit"] == "ae8dbd592e8520e00ef885ddcf32ebd740a76029"
    read_ledger(site / "editorial-ledger.json", manifest, CLOCK)
    conflicts, cover = EXPECTED[identity["workflowRunId"]]
    rows = reviewed_transmissions(data["listings"], CLOCK)
    assert len(rows) == len(data["listings"]) - conflicts
    # Feed only the independently checked originals through the normal slot
    # merger. Leave timestamps and failed/deferred states of all feeds intact.
    soaps = [r for r in verified_entries(ROOT / "guide/editorial_broadcasts.json")
             if r["category"] == "Soaps" and "2026-12-26" <= r["date"] <= "2026-12-28"]
    assert len(soaps) == 6
    for soap in soaps:
        index, = [n for n, r in enumerate(rows) if r.get("channel") == soap["channel"]
                  and r.get("start") == soap["start"] and r["title"] == soap["title"]]
        old = rows[index]
        assert old["end"] == soap["end"] and old["providerNewFlag"] is False
        fresh = dict(soap, retrievedAt=soap["verifiedAt"], maxAgeHours=36, stale=False)
        rows[index], = reconciled([old, fresh])
        assert rows[index]["corroboration"][0]["id"] == old["id"]
    event, = [r for r in verified_entries(ROOT / "guide/launch_announcements.json")
              if r.get("eventId") == "aew:dynamite-2026-12-23"]
    index, = [n for n, r in enumerate(rows) if r["id"] == event["id"]]
    assert event["start"] == rows[index]["start"]
    rows[index] = {**rows[index], **event, "retrievedAt": event["verifiedAt"]}
    before = schedule_audit(data, CLOCK)
    updated = {**data, "listings": rows}
    after = schedule_audit(updated, CLOCK)
    assert before["startConflicts"] == conflicts
    assert after == {**before, "startConflicts": 0,
                     "startConflictReasons": dict.fromkeys(before["startConflictReasons"], 0)}
    aliases = {c["id"]: r["id"] for r in rows for c in r.get("corroboration", []) if c.get("id")}
    assert {r["id"] for r in data["listings"]} <= {r["id"] for r in rows} | aliases.keys()
    check_public(updated)
    shutil.copytree(ROOT / "site", output, dirs_exist_ok=True)
    (output / "data/schedule.json").write_text(json.dumps(updated, ensure_ascii=False))
    result = gate(output / "data", CLOCK, ROOT / "guide")
    assert not result["failures"], result["failures"]
    assert result["days"][0]["eligibleCount"] == 45
    assert result["days"][0]["timelineCount"] == 35
    print(identity["workflowRunId"], before, "=>", after, flush=True)
    return result, aliases, cover


def visit(browser, site, days, width, clock):
    with serve(site) as url:
        ctx = browser.new_context(viewport={"width": width, "height": 844}, is_mobile=width < 600,
                                  has_touch=width < 600, service_workers="block", timezone_id="Europe/Dublin")
        page = ctx.new_page()
        page.clock.set_fixed_time(clock)
        page.goto(url)
        page.locator("#timeline").wait_for()
        result = {}
        for day in days:
            page.locator(f'.date-cell[data-date="{day}"]').click()
            def ids(selector):
                return page.locator(selector).evaluate_all("els=>els.map(e=>e.dataset.item||e.dataset.open)")
            result[day] = dict(timeline=ids("#timeline details[data-item]:visible"),
                               magazine=ids(".magazine [data-open]:visible, #cover-slot [data-open]:visible"),
                               overview=ids("#tonight-slot .tonight-item:visible"),
                               lead=page.locator("#cover-slot").inner_text())
            if day == "2026-12-22":
                result[day]["raw"] = page.locator("#timeline .listing").filter(has_text="WWE Raw").inner_text()
        page.locator('#primary [data-view="All Listings"]').click()
        for day in days:
            page.locator(f'.date-cell[data-date="{day}"]').click()
            result[day]["all"] = ids("#guide-body details[data-item]:visible")
        ctx.close()
        return result


def compare(site, output):
    report, aliases, cover = candidate(site, output)
    days = [d["day"] for d in report["days"]]
    assert len(days) == 7
    check(output, report)
    with sync_playwright() as runtime:
        browser = runtime.chromium.launch(executable_path=os.environ["CHROMIUM_BIN"], args=["--no-sandbox"])
        for width in (1280, 390):
            before = visit(browser, site, days, width, CLOCK)
            after = visit(browser, output, days, width, CLOCK)
            for day, added in zip(days, [0, 0, 0, 0, 1, 3, 2]):
                a, b = before[day], after[day]
                print(width, day, len(a["timeline"]), len(b["timeline"]), len(b["all"]), flush=True)
                for section in ("timeline", "magazine", "overview", "all"):
                    expected = {aliases.get(i, i) for i in a[section]}
                    assert expected <= set(b[section]), (day, section, expected - set(b[section]))
                    if section in ("all", "overview"):
                        assert expected == set(b[section])
                assert len(b["timeline"]) == len(a["timeline"]) + added
            assert len(before[days[0]]["timeline"]) == 35
            assert "3h passed" in before[days[0]]["raw"]
            assert "Start passed · end unknown" in after[days[0]]["raw"]
            assert "Netflix · Scheduled live" in after[days[0]]["raw"]
            assert "wonderful life" in before[days[3]]["lead"].lower()
            assert cover.lower() in after[days[3]]["lead"].lower()
        browser.close()


if __name__ == "__main__":
    compare(Path(sys.argv[1]), Path(sys.argv[2]))
