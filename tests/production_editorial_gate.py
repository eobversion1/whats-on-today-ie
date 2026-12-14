"""Check the real refreshed snapshot in seven rendered daily editions, locally."""
from datetime import datetime
import json
import os
from pathlib import Path
import sys
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright
from local_preview import serve


def check(site, report):
    clock = datetime.fromisoformat(report["clock"])
    failures = []
    with serve(site) as url, sync_playwright() as runtime:
        browser = runtime.chromium.launch(executable_path=os.environ.get("CHROMIUM_BIN", "/usr/bin/google-chrome"),
                                          args=["--no-sandbox"])
        for width in (1280, 390):
            context = browser.new_context(viewport={"width": width, "height": 844},
                                          is_mobile=width < 600, has_touch=width < 600,
                                          service_workers="block")
            context.route("**/*", lambda route: route.continue_()
                          if urlparse(route.request.url).netloc == urlparse(url).netloc else route.abort())
            page = context.new_page()
            errors = []
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.clock.set_fixed_time(clock)
            page.goto(url, timeout=30000)
            page.locator("#timeline").wait_for(timeout=30000)
            for day in report["days"]:
                date = day["day"]
                page.locator(f'.date-cell[data-date="{date}"]').click(timeout=15000)
                page.locator("#timeline").wait_for(timeout=15000)
                for selector, attr, stage in [
                    ("#timeline .listing details[data-item]", "data-item", "timeline"),
                    (".magazine .edition-card[data-open], #cover-slot [data-open]", "data-open", "magazine"),
                ]:
                    ids = page.locator(selector).evaluate_all("(els,attr)=>els.map(e=>e.getAttribute(attr))", attr)
                    keys = day["stageKeys"][stage]
                    seen = {key for uid in ids for key in keys.get(uid, [])}
                    for missing in set(day["required"]) - seen:
                        failures.append(f"{width}px {date} {stage} missing {missing}")
                panel = page.locator("#tonight-slot .tonight-panel").filter(has=page.get_by_role("heading", name="What to watch", exact=True))
                actual = panel.locator(".tonight-item").evaluate_all("els=>els.map(e=>e.dataset.open)")
                expected = [i["id"] for i in day["overview"]]
                if actual != expected:
                    failures.append(f"{width}px {date} headline projection differs: {actual} vs {expected}")
            if errors:
                failures.extend(f"{width}px browser error: {e}" for e in errors)
            print(f"Checked seven refreshed dates at {width}px against independent magazine and timeline projections.", flush=True)
            context.close()
        browser.close()
    if failures:
        raise AssertionError("\n".join(failures))
    print("PASS: real refreshed seven-day For You editions and headlines at 1280px and 390px.")


if __name__ == "__main__":
    check(Path(sys.argv[1]), json.loads(Path(sys.argv[2]).read_text()))
