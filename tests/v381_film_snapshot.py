"""Real V380 snapshot: reproduce duplicate film, compare every original row, check all seven personal editions."""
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
from playwright.sync_api import sync_playwright
from local_preview import serve
import v370_benchmark as benchmark

ROOT = Path(__file__).resolve().parents[1]
BASE = "358efb3f3a9cd3fc8b6b661362fb00555d821792"
CLOCK = "2026-12-17T12:54:28.300Z"
DAY = "2026-12-17"

def visit(browser, site, ids, width, candidate=False, winner=None):
    with serve(site) as url:
        ctx = browser.new_context(viewport={"width":width,"height":844}, is_mobile=width<600,
                                  has_touch=width<600, service_workers="block")
        ctx.route("**/*", lambda route: route.continue_()
                  if urlparse(route.request.url).netloc == urlparse(url).netloc else route.abort())
        page = ctx.new_page()
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.clock.set_fixed_time(datetime.fromisoformat(CLOCK))
        page.goto(url)
        page.locator("#timeline details[data-item]").first.wait_for()
        timeline = page.locator("#timeline details[data-item]").evaluate_all("els=>els.map(e=>e.dataset.item)")
        current = set(timeline) & ids
        visible = page.locator("#timeline details[data-item]:visible, .magazine [data-open]:visible, #cover-slot [data-open]:visible, #tonight-slot [data-open]:visible").evaluate_all("els=>els.map(e=>e.dataset.item||e.dataset.open)")
        if candidate:
            assert current == {winner}, (width, current, winner)
            assert set(visible) & ids == {winner}, (width, set(visible)&ids)
            assert timeline.count(winner) == 1
        else:
            assert current == ids, ("V380 incident not reproduced", width, current, ids)
        page.locator('#primary [data-view="All Listings"]').click()
        page.locator("#guide-body details[data-item]").first.wait_for()
        all_ids = page.locator("#guide-body details[data-item]").evaluate_all("els=>els.map(e=>e.dataset.item)")
        assert ids <= set(all_ids), ("original screenings lost", width, ids-set(all_ids))
        assert not errors, errors
        ctx.close()
        return all_ids

def main(site):
    schedule = site / "data/schedule.json"
    payload = schedule.read_bytes()
    manifest = json.loads((site / "build-provenance.json").read_text())
    assert manifest["sourceCommit"] == BASE, manifest
    assert hashlib.sha256(payload).hexdigest() == manifest["scheduleSha256"]
    data = json.loads(payload)
    rows = [r for r in data["listings"] if r["date"]==DAY and r["category"]=="Films"
            and r["title"].lower().startswith("the departed")]
    assert len(rows)==2, rows
    ids={r["id"] for r in rows}
    print("V380 actual screenings: "+json.dumps([{k:r.get(k) for k in ("id","title","channel","start","end","programmeId","releaseYear","imdbId")} for r in rows]),flush=True)
    with tempfile.TemporaryDirectory() as work:
        candidate=Path(work)/"candidate"
        shutil.copytree(site,candidate)
        for name in ("app.js","logic.js","index.html","sw.js"):
            shutil.copyfile(ROOT/"site"/name,candidate/name)
        assert (candidate/"data/schedule.json").read_bytes()==payload
        report=json.loads(subprocess.check_output(["node",str(ROOT/"scripts/editorial_gate.mjs"),str(candidate/"data"),
            CLOCK,str(ROOT/"guide/editorial_broadcasts.json"),str(ROOT/"guide/launch_announcements.json")],text=True))
        assert not report["failures"], report["failures"]
        groups=report["days"][0]["filmChoices"]
        group,=[g for g in groups if {g["preferred"],*g["suppressed"]}==ids]
        winner=group["preferred"]
        print("Preferred screening: "+json.dumps(next(r for r in rows if r["id"]==winner),ensure_ascii=False),flush=True)
        with sync_playwright() as runtime:
            browser=runtime.chromium.launch(executable_path=os.environ.get("CHROMIUM_BIN","/usr/bin/google-chrome"),args=["--no-sandbox"])
            for width in (1280,390):
                original=visit(browser,site,ids,width)
                projected=visit(browser,candidate,ids,width,True,winner)
                assert original==projected, ("All Listings changed",width,len(original),len(projected))
                print(f"PASS: {width}px actual V380 duplicate reproduced; V381 one screening in personal panels, both in unchanged All Listings ({len(original)} rows).",flush=True)
            benchmark.REPEATS=3
            for width in (1280,390):
                timings=benchmark.compare(browser,{"v380":site,"v381":candidate},width,datetime.fromisoformat(CLOCK),True)
                print(f"V381 paired local load timing {width}px (3 samples, worker enabled; not WAN): "+json.dumps(timings),flush=True)
            browser.close()
        out=Path(work)/"report.json"
        out.write_text(json.dumps(report))
        subprocess.run([sys.executable,str(ROOT/"tests/production_editorial_gate.py"),str(candidate),str(out)],check=True)
    print("PASS: real seven-day V380 snapshot with unchanged source rows and consistent preferred film identity.",flush=True)

if __name__=="__main__":
    main(Path(sys.argv[1]))
