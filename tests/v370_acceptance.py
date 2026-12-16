"""Read-only V370 acceptance on a verified publication and dated corrections.

python tests/v370_acceptance.py PAGES
python tests/v370_acceptance.py --fresh DIST EXPECTED_SHA256
Requires an actual publication on 16 December. No assertion renews evidence.
"""
from collections import Counter
from datetime import timedelta
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from playwright.sync_api import sync_playwright
from v370_benchmark import BASE, fixed_clock
from local_preview import serve

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from guide import quality, sources, sport
from guide.model import reconciled, utc
from guide.reconciliation import reconcile_tv
from scripts.publication_policy import check_public
from dated_priorities import audit


def replay(data, now):
    """Use only the exact separately checked slots, never advance source clocks."""
    rows = reconcile_tv(data["listings"])
    for filename in ("editorial_broadcasts", "launch_announcements"):
        for r in sources.verified_entries(ROOT / f"guide/{filename}.json"):
            if not r.get("verifiedAt", "").startswith("2026-12-16T12:"):
                continue
            assert quality.fresh(r, now)
            item = sport.classify(dict(r, stale=False, retrievedAt=r["verifiedAt"], maxAgeHours=36))
            if r.get("eventId"):
                idx = next((n for n,i in enumerate(rows) if i.get("eventId")==r["eventId"]), None)
                if idx is not None:
                    rows[idx] = item
                else:
                    rows.append(item)
                continue
            slot = [i for i in rows if (i["channel"], i["title"], i["start"]) ==
                    (r["channel"], r["title"], r["start"])]
            assert len(slot) == 1 and slot[0]["end"] == r["end"], (r["title"], r["start"], slot)
            merged, = reconciled([item, slot[0]])
            assert merged["broadcast"] == "New" and merged.get("providerNewFlag") is not False
            rows[rows.index(slot[0])] = merged
    result = dict(data, listings=sorted(rows, key=lambda i:(i["date"], i["start"] or "")))
    check_public(result)
    return result


def read_week(browser, url, width, now, rows):
    ctx = browser.new_context(viewport={"width":width, "height":844}, is_mobile=width<600,
                              has_touch=width<600, service_workers="block", timezone_id="Europe/Dublin")
    p = ctx.new_page()
    errors = []
    p.on("pageerror", lambda e:errors.append(str(e)))
    fixed_clock(p, now)
    response = p.goto(url, timeout=60000)
    assert response.ok
    p.locator("#timeline .listing").first.wait_for(timeout=60000)
    result = {}
    for n in range(7):
        day = (now.date()+timedelta(days=n)).isoformat()
        p.locator(f'.date-cell[data-date="{day}"]').evaluate("e=>e.click()")
        views = p.evaluate("""() => {
          const ids=(selector,attr='open')=>Array.from(document.querySelectorAll(selector),e=>e.dataset[attr]);
          return {lead:ids('#cover-slot [data-open]'), headline:ids('#tonight-slot .tonight-item'),
            magazine:ids('.magazine .edition-card[data-open],#cover-slot [data-open]'),
            timeline:ids('#timeline .listing details[data-item]','item'),
            overflow:document.documentElement.scrollWidth>innerWidth+1};
        }""")
        assert not views.pop("overflow") and views["magazine"] and views["timeline"], (width, day)
        result[day] = views
    p.locator('#primary [data-view="All Listings"]').evaluate("e=>e.click()")
    for day, views in result.items():
        p.locator(f'.date-cell[data-date="{day}"]').evaluate("e=>e.click()")
        ids = p.eval_on_selector_all(".listing details[data-item]", "els=>els.map(e=>e.dataset.item)")
        expected = [r["id"] for r in rows if r["date"]==day and r["category"]!="Streaming"]
        assert Counter(ids)==Counter(expected), (width, day, len(ids), len(expected))
        assert p.evaluate("document.documentElement.scrollWidth<=innerWidth+1")
        views["all"] = ids
        first = p.locator(".listing details").first
        first.locator("summary").evaluate("e=>e.click()")
        first.locator("a").first.wait_for(state="attached")
        assert first.locator("a").first.get_attribute("href") == next(i["url"] for i in rows if i["id"]==ids[0])
    assert not errors, errors
    ctx.close()
    return result


def compare(old, new, before, after):
    changes = {}
    for day in new:
        for stage, ids in new[day].items():
            prev = old[day][stage]
            common = set(prev)&set(ids)
            added = [after[i]["title"] for i in ids if i not in common]
            lost = [before[i]["title"] for i in prev if i not in common]
            if added or lost or prev != ids:
                changes[day+" "+stage] = dict(added=added, removed=lost,
                    order=[i for i in prev if i in common]==[i for i in ids if i in common])
    return changes


def main(base):
    manifest = json.loads((base/"build-provenance.json").read_text())
    payload = (base/"data/schedule.json").read_bytes()
    assert manifest["sourceCommit"] == BASE
    assert hashlib.sha256(payload).hexdigest()==manifest["scheduleSha256"]
    data = json.loads(payload)
    now = max(utc(data["attemptedAt"]), utc("2026-12-16T12:36:06Z"))
    assert now.date().isoformat()=="2026-12-16"
    candidate = replay(data, now)
    before, after = ({r["id"]:r for r in x["listings"]} for x in (data,candidate))
    print("Publication", manifest["workflowRunId"], "replayed at", now, flush=True)
    for x in (data,candidate):
        print(len(x["listings"]),quality.schedule_audit(x,now),flush=True)
    with tempfile.TemporaryDirectory() as work, sync_playwright() as pw:
        site=Path(work)/"site"
        shutil.copytree(ROOT/"site",site)
        (site/"data/schedule.json").write_text(json.dumps(candidate))
        report=json.loads(subprocess.check_output(["node",str(ROOT/"scripts/editorial_gate.mjs"),str(site/"data"),
            now.isoformat(),str(ROOT/"guide/editorial_broadcasts.json"),str(ROOT/"guide/launch_announcements.json")],text=True))
        assert not report["failures"], report["failures"]
        browser=pw.chromium.launch(executable_path=os.environ.get("CHROMIUM_BIN","/usr/bin/google-chrome"))
        with serve(base) as old_url, serve(site) as new_url:
            for width in (1280,390):
                old=read_week(browser,old_url,width,now,before.values())
                new=read_week(browser,new_url,width,now,after.values())
                print(width, {d:[len(v) for v in x.values()] for d,x in new.items()},flush=True)
                changes=compare(old,new,before,after)
                print(json.dumps(changes,ensure_ascii=False),flush=True)
                for key, delta in changes.items():
                    if key.endswith(("timeline", "magazine")):
                        assert not delta["removed"], (key, delta)
                    if key.endswith(("timeline", "all", "headline")):
                        assert delta["order"], (key, delta)
                assert set(audit(after.values(),new,now)) <= set(audit(before.values(),old,now))
                for label, rows, views in (("published",before,old), ("replay",after,new)):
                    print(label, audit(rows.values(),views,now),flush=True)
                if os.getenv("WEEK_RESULTS"):
                    Path(os.environ["WEEK_RESULTS"]+str(width)+".json").write_text(json.dumps([old,new]))
        browser.close()


def fresh_week(site, digest):
    payload = (site/"data/schedule.json").read_bytes()
    assert hashlib.sha256(payload).hexdigest()==digest
    data = json.loads(payload)
    check_public(data)
    now = utc(data["attemptedAt"])
    assert now.date().isoformat()=="2026-12-16"
    rows = data["listings"]
    failures = {}
    with sync_playwright() as pw, serve(site) as url:
        browser = pw.chromium.launch(executable_path=os.environ.get("CHROMIUM_BIN","/usr/bin/google-chrome"))
        for width in (1280,390):
            views = read_week(browser,url,width,now,rows)
            print(width, {d:[len(v) for v in x.values()] for d,x in views.items()}, flush=True)
            assert all(len(v["lead"])==1 and v["headline"] for v in views.values())
            failures[width] = audit(rows,views,now)
            print(width, failures[width], flush=True)
            if os.getenv("WEEK_RESULTS"):
                Path(os.environ["WEEK_RESULTS"]+str(width)+".json").write_text(json.dumps(views))
        browser.close()
    assert not any(failures.values()), failures


if __name__=="__main__":
    if sys.argv[1]=="--fresh":
        fresh_week(Path(sys.argv[2]), sys.argv[3])
    else:
        main(Path(sys.argv[1]))
