"""Reproduce the 23 December 11:37 publication without refreshing any feed."""
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile

from playwright.sync_api import sync_playwright
from v389_snapshot import visit
from production_editorial_gate import check
from guide.model import utc
from guide.quality import schedule_audit
from guide.reconciliation import reviewed_transmissions
from guide.sources import verified_entries
from scripts.operational_watch import gate, snapshot_identity
from scripts.publication_policy import check_public

ROOT = Path(__file__).resolve().parents[1]
CLOCK = utc("2026-12-23T13:10:00Z")
DAY = "2026-12-25"


def candidate(site, output):
    identity, data = snapshot_identity(site / "data", site / "build-provenance.json")
    assert str(identity["workflowRunId"]) == "51322573776"
    assert identity["scheduleSha256"] == "dae9b08498a4cd1535d7c774e73ddbe4585b93f25d9ca337cbb009879622a396"
    assert data["channelChecks"][DAY]["rte-one"]["status"] == "deferred"
    before = schedule_audit(data, CLOCK)
    rows = reviewed_transmissions(data["listings"], CLOCK)
    fact, = [r for r in verified_entries(ROOT / "guide/editorial_broadcasts.json")
             if r["title"] == "Fair City" and r["start"] == DAY + "T20:35:00Z"]
    idx, = [i for i, row in enumerate(rows) if row["id"] == fact["id"]]
    old = rows[idx]
    assert old["stale"] and old["end"] == fact["end"] and utc(fact["verifiedAt"]) <= CLOCK
    rows[idx] = {**old, **fact, "stale": False, "retrievedAt": fact["verifiedAt"]}
    candidate = {**data, "listings": rows}
    after = schedule_audit(candidate, CLOCK)
    assert before["startConflicts"] == 9
    assert after == {**before, "startConflicts": 0,
                     "startConflictReasons": dict.fromkeys(before["startConflictReasons"], 0)}
    aliases = {c["id"]: r["id"] for r in rows for c in r.get("corroboration", []) if c.get("id")}
    absent = {r["id"] for r in data["listings"]} - {r["id"] for r in rows}
    assert len(absent) == 9 and absent - aliases.keys() == {"d447d769e5f03dac2a66"}
    check_public(candidate)
    shutil.copytree(site, output)
    (output / "data/schedule.json").write_text(json.dumps(candidate, ensure_ascii=False))
    result = gate(output / "data", CLOCK, ROOT / "guide")
    assert not result["failures"], result["failures"]
    print("Schedule audit", before, "=>", after, flush=True)
    return result, aliases, fact["id"]


def replay(site, output):
    report, aliases, fair = candidate(site, output)
    days = [d["day"] for d in report["days"]]
    assert len(days) == 7
    check(output, report)
    with sync_playwright() as runtime:
        browser = runtime.chromium.launch(executable_path=os.environ["CHROMIUM_BIN"], args=["--no-sandbox"])
        for width in (1280, 390):
            before = visit(browser, site, days, width, CLOCK)
            after = visit(browser, output, days, width, CLOCK)
            for day in days:
                a, b = before[day], after[day]
                for section in ("magazine", "timeline", "overview", "all"):
                    expected = {aliases.get(i, i) for i in a[section]} - {"d447d769e5f03dac2a66"}
                    if day == DAY and section in ("timeline", "magazine"):
                        assert fair not in a[section] and fair in b[section]
                        expected.add(fair)
                    assert expected == set(b[section]), (width, day, section, expected ^ set(b[section]))
                assert fair not in b["overview"]
                print("PASS", width, day, len(b["timeline"]), len(b["all"]), flush=True)
        browser.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as work:
        replay(Path(sys.argv[1]), Path(work) / "candidate")
