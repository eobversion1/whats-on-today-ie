"""Recheck the four dated originals against the January 1 late edition."""
from pathlib import Path
import json
import os
import shutil
import sys
import tempfile

from playwright.sync_api import sync_playwright
from v389_snapshot import visit
from production_editorial_gate import check
from guide.model import reconciled, utc
from guide.sources import verified_entries
from guide.editorial_renewal import capture_bindings, changed_fields
from scripts.operational_watch import snapshot_identity, gate
from scripts.publication_policy import check_public
from scripts.editorial_ledger import read_ledger


def replay(site, out):
    clock = utc('2027-01-01T23:24:30Z')
    pub, data = snapshot_identity(site/'data', site/'build-provenance.json')
    assert pub["workflowRunId"] == "53215021807"
    ledger = read_ledger(site/'editorial-ledger.json', site/'build-provenance.json', clock)
    facts = [dict(r, retrievedAt=r["verifiedAt"], maxAgeHours=36, stale=False)
             for r in verified_entries("guide/editorial_broadcasts.json")
             if r["title"] == "The One Show" and '2027-01-04' <= r["date"] <= '2027-01-07']
    assert len(facts) == 4
    alias = {}
    rows = data["listings"]
    for fact in facts:
        i, = [i for i, r in enumerate(rows) if r["start"] == fact["start"] and r["channel"] == fact["channel"]]
        old = rows[i]
        assert old["title"] == fact["title"] and old["end"] == fact["end"] and old["providerNewFlag"] is False
        previous = ledger["bindings"].get(fact["id"])
        if fact["date"] < "2027-01-07":
            assert set(changed_fields(previous, old)) == {"episodeNumber"}
            assert previous["provider"]["episodeNumber"] == old["episodeNumber"] + 1
        new = capture_bindings([old, fact], ledger["bindings"], clock)
        assert new[fact["id"]]["provider"]["episodeNumber"] == old["episodeNumber"]
        alias[old["id"]] = fact["id"]
        rows[i], = reconciled([old, fact])
        assert rows[i]["id"] == fact["id"]
    check_public(data)
    shutil.copytree(site, out)
    (out/'data/schedule.json').write_text(json.dumps(data))
    report = gate(out/'data', clock, Path('guide'))
    days = [d["day"] for d in report["days"]]
    assert len(days) == 7 and not report["failures"], report["failures"]
    assert not any("the one show" in k for d in report["days"] for k in d["renewalGaps"])
    print("New dated evidence restores the three renumbered editions and Thursday.", flush=True)
    with sync_playwright() as runtime:
        browser = runtime.chromium.launch(executable_path=os.environ["CHROMIUM_BIN"])
        for width in (390, 1280):
            before = visit(browser, site, days, width, clock)
            after = visit(browser, out, days, width, clock)
            for day in days:
                added = {r["id"] for r in facts if r["date"] == day}
                for section in ("magazine", "timeline", "overview", "all"):
                    got = after[day][section]
                    expected = {alias.get(i, i) for i in before[day][section]}
                    if section in ("timeline", "magazine"):
                        assert not expected & added
                        expected |= added
                    if section != "overview":
                        assert all(got.count(i) == 1 for i in added)
                    assert set(got) == expected, (width, day, section, expected-set(got), set(got)-expected)
                print("PASS", width, day, flush=True)
        browser.close()
    check(out, report)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as work:
        replay(Path(sys.argv[1]), Path(work)/"candidate")
