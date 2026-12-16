"""Read-only, same-snapshot Chromium benchmark for V369 and a candidate.

Usage: python tests/v370_benchmark.py BASE_PAGES_DIR [CANDIDATE_PAGES_DIR]
Both sites must contain the same checksum-verified schedule; use a local
candidate build with the reference schedule, not a different day's data.
Measures HTTP-cache cold/warm runs (service workers deliberately disabled);
this is not a WAN or offline/service-worker benchmark.
"""
from datetime import datetime
import hashlib
import json
import os
from pathlib import Path
from statistics import median
import sys
from time import perf_counter
from urllib.parse import urlparse
from local_preview import serve
from playwright.sync_api import sync_playwright

BASE = "3242c9c515c822412debe089a629266758b2936b"
REPEATS = 7

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def usable(page):
    page.locator("#guide-body[aria-busy=false] #timeline").wait_for(timeout=30000)
    page.locator("#timeline .listing").first.wait_for(timeout=30000, state="attached")
    page.evaluate("() => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)))")

def measure(browser, site, width, clock):
    samples = {key: [] for key in ("cold_ms", "warm_ms", "date_switch_ms")}
    with serve(site) as url:
        for _ in range(REPEATS):
            ctx = browser.new_context(viewport={"width": width, "height": 844},
                is_mobile=width < 600, has_touch=width < 600,
                service_workers="block", timezone_id="Europe/Dublin")
            page = ctx.new_page()
            errors = []
            page.on("pageerror", lambda error: errors.append(str(error)))
            # Do not use page.route: enabling request interception disables HTTP cache.
            page.clock.set_fixed_time(clock)
            start = perf_counter()
            page.goto(url, wait_until="commit", timeout=30000)
            usable(page)
            samples["cold_ms"].append((perf_counter()-start)*1000)
            start = perf_counter()
            page.reload(wait_until="commit", timeout=30000)
            usable(page)
            samples["warm_ms"].append((perf_counter()-start)*1000)
            days = page.locator(".date-cell:not(.selected)")
            assert days.count(), "No alternate date available"
            day = days.first.get_attribute("data-date")
            start = perf_counter()
            days.first.click(timeout=15000)
            page.locator(f'.date-cell[data-date="{day}"][aria-pressed=true]').wait_for()
            usable(page)
            samples["date_switch_ms"].append((perf_counter()-start)*1000)
            assert not errors, errors
            ctx.close()
    return {key: {"median": round(median(values), 1),
                   "samples": [round(x, 1) for x in values]}
            for key, values in samples.items()}

def main():
    base = Path(sys.argv[1])
    payload = base / "data/schedule.json"
    provenance = json.loads((base / "build-provenance.json").read_text())
    sha = digest(payload)
    assert provenance["sourceCommit"] == BASE, "Wrong baseline commit"
    assert provenance["scheduleSha256"] == sha, "Baseline snapshot checksum mismatch"
    data = json.loads(payload.read_text())
    clock = datetime.fromisoformat(data["attemptedAt"].replace("Z", "+00:00"))
    sites = {"v369": base}
    if len(sys.argv) > 2:
        candidate = Path(sys.argv[2])
        assert digest(candidate / "data/schedule.json") == sha, "Unequal schedule payloads"
        sites["candidate"] = candidate
    report = {"baseline": BASE, "snapshot": data["attemptedAt"],
              "schedule_sha256": sha, "schedule_bytes": payload.stat().st_size,
              "listing_count": len(data["listings"]), "samples_per_metric": REPEATS,
              "scope": "loopback HTTP cache; no service worker; no WAN throttling",
              "results": {}}
    with sync_playwright() as runtime:
        browser = runtime.chromium.launch(executable_path=os.environ.get(
            "CHROMIUM_BIN", "/usr/bin/google-chrome"), args=["--no-sandbox"])
        for width in (1280, 390):
            report["results"][str(width)] = {label: measure(browser, site, width, clock)
                                              for label, site in sites.items()}
        browser.close()
    print(json.dumps(report, indent=2))

if __name__ == "__main__":
    main()
