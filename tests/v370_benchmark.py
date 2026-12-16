"""Read-only, same-snapshot Chromium benchmark for V369 and a candidate.

Usage: python tests/v370_benchmark.py BASE_PAGES_DIR [CANDIDATE_PAGES_DIR]
Both sites must contain the same checksum-verified schedule; use a local
candidate build with the reference schedule, not a different day's data.
Measures HTTP-cache cold/warm runs (BENCH_SW=1 enables workers);
BENCH_CPU=2 enables CDP CPU slowdown. No WAN simulation.
"""
from datetime import datetime
import hashlib
import json
import os
from pathlib import Path
from statistics import median
import sys
from local_preview import serve
from playwright.sync_api import sync_playwright

BASE = "3242c9c515c822412debe089a629266758b2936b"
REPEATS = 7

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def fixed_clock(page, clock):
    # Freeze civil time only. Playwright's fake timers also wrap Intl,
    # performance and animation frames, which are part of the measurement.
    page.add_init_script("""{
      const NativeDate = Date, stamp = %d;
      globalThis.Date = new Proxy(NativeDate, {
        apply: () => new NativeDate(stamp).toString(),
        construct: (target,args) => new target(...(args.length ? args : [stamp])),
        get: (target,key) => key==="now" ? ()=>stamp : target[key]
      });
    }""" % int(clock.timestamp()*1000))


def sample(browser, url, width, clock, worker):
    ctx = browser.new_context(viewport={"width": width, "height": 844},
        is_mobile=width < 600, has_touch=width < 600,
        service_workers="allow" if worker else "block", timezone_id="Europe/Dublin")
    page = ctx.new_page()
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    fixed_clock(page, clock)
    page.add_init_script("""{
      window.painted = () => new Promise(resolve =>
        requestAnimationFrame(() => requestAnimationFrame(() => resolve(performance.now()))));
      window.usable = new Promise(resolve => {
        const observer = new MutationObserver(() => {
          if (!document.querySelector('#guide-body[aria-busy=false] #timeline .listing')) return;
          observer.disconnect();
          resolve(window.painted());
        });
        observer.observe(document, {subtree:true, childList:true, attributes:true});
      });
    }""")
    if os.getenv("BENCH_CPU"):
        ctx.new_cdp_session(page).send("Emulation.setCPUThrottlingRate", {"rate":float(os.environ["BENCH_CPU"])})
    page.goto(url, wait_until="commit", timeout=30000)
    def usable():
        page.wait_for_selector("#timeline .listing", state="attached", timeout=30000)
        return page.evaluate("window.usable")
    result = {"cold_ms": usable()}
    if worker:
        page.wait_for_function("!!navigator.serviceWorker.controller")
        page.wait_for_function("async () => !!(await caches.match(new URL('./data/schedule.json', location.href)))")
    page.reload(wait_until="commit", timeout=30000)
    result["warm_ms"] = usable()
    if worker:
        assert page.evaluate("performance.getEntriesByType('navigation')[0].workerStart>0")
    # Include synchronous click handling, layout and the next paint opportunity.
    # No driver actionability/polling delays inside the timed interval.
    for key, selector in (("date_switch_ms", ".date-cell:not(.selected)"),
                          ("section_films_ms", '#primary [data-view="Films"]'),
                          ("section_all_ms", '#primary [data-view="All Listings"]')):
        result[key] = page.evaluate("""async selector => {
          const button=document.querySelector(selector);
          const {date,view}=button.dataset;
          const start=performance.now();
          button.click();
          const elapsed=await window.painted()-start;
          if(!document.querySelector('#guide-body[aria-busy=false] .listing') ||
             (date && document.querySelector('.date-cell[aria-pressed=true]').dataset.date!==date) ||
             (view && document.querySelector('#primary [aria-current]').dataset.view!==view))
            throw Error("Wrong projection "+selector);
          return elapsed;
        }""", selector)
    assert not errors, errors
    ctx.close()
    return result


def compare(browser, sites, width, clock, worker):
    from contextlib import ExitStack
    runs = {label: [] for label in sites}
    with ExitStack() as stack:
        urls = {label: stack.enter_context(serve(site)) for label, site in sites.items()}
        for n in range(REPEATS):
            for label in (reversed(urls) if n % 2 else urls):
                runs[label].append(sample(browser, urls[label], width, clock, worker))
    results = {}
    for label, rows in runs.items():
        results[label] = {}
        for key in rows[0]:
            values = [row[key] for row in rows]
            results[label][key] = {"median":round(median(values),1), "max":round(max(values),1),
                                   "samples":[round(x,1) for x in values]}
    return results


def main():
    base = Path(sys.argv[1])
    payload = base / "data/schedule.json"
    provenance = json.loads((base / "build-provenance.json").read_text())
    sha = digest(payload)
    assert provenance["sourceCommit"] == BASE, "Wrong baseline commit"
    if str(provenance.get("workflowRunId")) == "49677517119":
        assert sha == "79ba52f5c5e3bd48d429482daf92f2855f53862559323f290778ca6993da0d6d"
    assert provenance["scheduleSha256"] == sha, "Baseline snapshot checksum mismatch"
    data = json.loads(payload.read_text())
    clock = datetime.fromisoformat(data["attemptedAt"].replace("Z", "+00:00"))
    sites = {"v369": base}
    if len(sys.argv) > 2:
        candidate = Path(sys.argv[2])
        assert digest(candidate / "data/schedule.json") == sha, "Unequal schedule payloads"
        for name in ("channels", "public-defaults", "editorial"):
            assert digest(candidate / f"data/{name}.json") == digest(base / f"data/{name}.json")
        sites["candidate"] = candidate
    worker = os.getenv("BENCH_SW") == "1"
    report = {"baseline": BASE, "snapshot": data["attemptedAt"],
              "schedule_sha256": sha, "schedule_bytes": payload.stat().st_size,
              "listing_count": len(data["listings"]), "samples_per_metric": REPEATS,
              "scope": "loopback HTTP cache, uncompressed, no WAN throttling",
              "service_worker":worker, "cpu_rate":float(os.getenv("BENCH_CPU", "1")),
              "results": {}}
    with sync_playwright() as runtime:
        browser = runtime.chromium.launch(executable_path=os.environ.get(
            "CHROMIUM_BIN", "/usr/bin/google-chrome"), args=["--no-sandbox"])
        for width in (1280, 390):
            report["results"][str(width)] = compare(browser, sites, width, clock, worker)
        browser.close()
    print(json.dumps(report, indent=2))

if __name__ == "__main__":
    main()
