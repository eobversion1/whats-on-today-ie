"""V385: actual V384 seven-day preference projection and rendered comparison."""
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
BASE = "ed0ddd0deacd020eb9ffde0ae53f18da44278332"
RUN = "50074725096"

def visit(browser, site, dates, width, clock, exclusions=None):
    result = {}
    with serve(site) as url:
        ctx = browser.new_context(viewport={"width":width,"height":844}, is_mobile=width<600,
                                  has_touch=width<600, service_workers="block")
        ctx.route("**/*", lambda route: route.continue_()
                  if urlparse(route.request.url).netloc == urlparse(url).netloc else route.abort())
        page = ctx.new_page()
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.clock.set_fixed_time(datetime.fromisoformat(clock.replace("Z","+00:00")))
        page.goto(url, timeout=30000)
        for day in dates:
            page.locator('#primary [data-view="For You"]').click()
            page.locator(f'.date-cell[data-date="{day}"]').click(timeout=15000)
            page.locator("#timeline").wait_for(timeout=15000)
            if exclusions is not None:
                rows = exclusions.get(day,{})
                personal = set(page.locator("#timeline details[data-item]:visible, .magazine [data-open]:visible, #cover-slot [data-open]:visible, #tonight-slot [data-open]:visible").evaluate_all("els=>els.map(e=>e.dataset.item||e.dataset.open)"))
                headlines = set(page.locator("#cover-slot [data-open]:visible, #tonight-slot [data-open]:visible").evaluate_all("els=>els.map(e=>e.dataset.open)"))
                assert not personal.intersection(rows.get("D",[])), (width,day,"excluded film visible")
                assert not headlines.intersection(rows.get("C",[])), (width,day,"conditional film headline")
            page.locator('#primary [data-view="All Listings"]').click()
            page.locator("#guide-body details[data-item]").first.wait_for(timeout=15000)
            result[day] = page.locator("#guide-body details[data-item]").evaluate_all("els=>els.map(e=>e.dataset.item)")
        assert not errors, errors
        ctx.close()
    return result

def main(site):
    payload = (site/"data/schedule.json").read_bytes()
    manifest = json.loads((site/"build-provenance.json").read_text())
    assert manifest["sourceCommit"] == BASE, manifest
    assert str(manifest["workflowRunId"]) == RUN, manifest
    assert hashlib.sha256(payload).hexdigest() == manifest["scheduleSha256"]
    data = json.loads(payload)
    clock = data["attemptedAt"]
    with tempfile.TemporaryDirectory() as work:
        candidate = Path(work)/"candidate"
        shutil.copytree(site,candidate)
        for name in ("app.js","logic.js","index.html","sw.js"):
            shutil.copyfile(ROOT/"site"/name,candidate/name)
        assert (candidate/"data/schedule.json").read_bytes() == payload
        projection = json.loads(subprocess.check_output(["node",str(ROOT/"tests/v385_film_projection.mjs"),str(site),str(candidate),clock],text=True))
        print("V385 real V384 matched film rows by rating: "+json.dumps(projection["counts"]),flush=True)
        print("Nonfilm editorial results unchanged: "+str(projection["nonfilm"]),flush=True)
        print("Film preference projection: "+json.dumps(projection["matched"],ensure_ascii=False),flush=True)
        print("Unresolved surveyed-title rows without consistent year (no guess): "+json.dumps(projection["ambiguous"],ensure_ascii=False),flush=True)
        report = json.loads(subprocess.check_output(["node",str(ROOT/"scripts/editorial_gate.mjs"),str(candidate/"data"),clock,
            str(ROOT/"guide/editorial_broadcasts.json"),str(ROOT/"guide/launch_announcements.json")],text=True))
        assert not report["failures"], report["failures"]
        dates = [d["day"] for d in report["days"]]
        with sync_playwright() as runtime:
            browser = runtime.chromium.launch(executable_path=os.environ.get("CHROMIUM_BIN","/usr/bin/google-chrome"),args=["--no-sandbox"])
            for width in (1280,390):
                original = visit(browser,site,dates,width,clock)
                projected = visit(browser,candidate,dates,width,clock,projection["byDay"])
                assert original == projected, (width,"All Listings altered")
                print(f"PASS: {width}px seven-day original All Listings IDs unchanged; matched D excluded and C absent from headlines.",flush=True)
            benchmark.REPEATS=3
            for width in (1280,390):
                timings=benchmark.compare(browser,{"v384":site,"v385":candidate},width,datetime.fromisoformat(clock.replace("Z","+00:00")),True)
                print(f"V385 paired local reader load {width}px (3 samples; not WAN): "+json.dumps(timings),flush=True)
            browser.close()
        out=Path(work)/"report.json"
        out.write_text(json.dumps(report))
        subprocess.run([sys.executable,str(ROOT/"tests/production_editorial_gate.py"),str(candidate),str(out)],check=True)
    print("PASS: actual V384 snapshot compared with V385 preferences and unchanged source schedule.",flush=True)

if __name__=="__main__":
    main(Path(sys.argv[1]))
