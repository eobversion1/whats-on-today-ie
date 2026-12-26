"""Check the real refreshed snapshot in seven rendered daily editions, locally."""
from datetime import datetime
import json
import os
from pathlib import Path
import sys
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright
from local_preview import serve


def check_day(page, day, width, phase, failures):
    date = day["day"]
    for selector, attr, stage in [
        ("#timeline .listing details[data-item]:visible", "data-item", "timeline"),
        (".magazine .edition-card[data-open]:visible, #cover-slot [data-open]:visible",
         "data-open", "magazine"),
    ]:
        ids = page.locator(selector).evaluate_all("(els,attr)=>els.map(e=>e.getAttribute(attr))", attr)
        if stage == "timeline" and "timelineIds" in day and sorted(ids) != sorted(day["timelineIds"]):
            failures.append(f"{width}px {phase} {date} visible timeline differs from projected listings")
        if stage == "magazine":
            for uid in day.get("overnightIds", []):
                if uid not in ids:
                    failures.append(f"{width}px {phase} {date} missing overnight stream {uid}")
        for card in day.get("simulcasts", []):
            uid = card["id"]
            offers = card["alternatives"]
            if ids.count(uid) != 1 or any(a["id"] in ids for a in offers):
                failures.append(f"{width}px {phase} {date} {stage} missing or duplicate simulcast {uid}")
            if stage == "timeline":
                # Some source policies permit a channel name but no outbound link.
                options = page.locator(f'#timeline details[data-item="{uid}"] .alternatives li')
                labels = [text.split("·")[1].strip() for text in options.all_text_contents() if "·" in text]
                if sorted(labels) != sorted(a["outlet"] for a in offers):
                    failures.append(f"{width}px {phase} {date} missing alternative channels for {uid}")
        keys = day["stageKeys"][stage]
        seen = {key for uid in ids for key in keys.get(uid, [])}
        for missing in sorted(set(day["required"]) - seen):
            failures.append(f"{width}px {phase} {date} {stage} missing visible {missing}")
    panel = page.locator("#tonight-slot .tonight-panel").filter(
        has=page.get_by_role("heading", name="What to watch", exact=True))
    actual = panel.locator(".tonight-item").evaluate_all("els=>els.map(e=>e.dataset.open)")
    for choice in day.get("filmChoices", []):
        timeline = page.locator("#timeline .listing details[data-item]:visible").evaluate_all("els=>els.map(e=>e.dataset.item)")
        if timeline.count(choice["preferred"]) != 1:
            failures.append(f"{width}px {phase} {date} preferred film missing or repeated: {choice['title']}")
        rendered = page.locator("#timeline details[data-item]:visible, .magazine [data-open]:visible, #cover-slot [data-open]:visible, #tonight-slot [data-open]:visible").evaluate_all("els=>els.map(e=>e.dataset.item||e.dataset.open)")
        if set(choice["suppressed"]) & set(rendered):
            failures.append(f"{width}px {phase} {date} duplicate personal film: {choice['title']}")
    expected = [i["id"] for i in day["overview"]]
    if actual != expected:
        failures.append(f"{width}px {phase} {date} headline projection differs: {actual} vs {expected}")


def check(site, report):
    clock = datetime.fromisoformat(report["clock"])
    failures = []
    with serve(site) as url, sync_playwright() as runtime:
        browser = runtime.chromium.launch(executable_path=os.environ.get("CHROMIUM_BIN", "/usr/bin/google-chrome"),
                                          args=["--no-sandbox"])
        for width in (1280, 390):
            for mode in ("block", "allow"):
                context = browser.new_context(viewport={"width": width, "height": 844},
                                              is_mobile=width < 600, has_touch=width < 600,
                                              service_workers=mode)
                context.route("**/*", lambda route: route.continue_()
                              if urlparse(route.request.url).netloc == urlparse(url).netloc else route.abort())
                page = context.new_page()
                errors = []
                page.on("pageerror", lambda error: errors.append(str(error)))
                page.clock.set_fixed_time(clock)
                page.goto(url, timeout=30000)
                page.locator("#timeline").wait_for(timeout=30000)
                today = report["days"][0]
                check_day(page, today, width, mode + " initial", failures)
                if mode == "allow":
                    # Exercise a service-worker-controlled returning reader.
                    page.wait_for_function("() => !!navigator.serviceWorker.controller", timeout=30000)
                    page.reload(timeout=30000)
                    page.locator("#timeline").wait_for(timeout=30000)
                    page.wait_for_function("() => !!navigator.serviceWorker.controller", timeout=30000)
                    check_day(page, today, width, "warm reload", failures)
                for day in report["days"]:
                    date = day["day"]
                    page.locator(f'.date-cell[data-date="{date}"]').click(timeout=15000)
                    page.locator("#timeline").wait_for(timeout=15000)
                    check_day(page, day, width, mode + " navigation", failures)
                if errors:
                    failures.extend(f"{width}px {mode} browser error: {e}" for e in errors)
                print(f"Checked visible protected picks for seven dates at {width}px ({mode}).", flush=True)
                context.close()
        browser.close()
    if failures:
        raise AssertionError("\n".join(failures))
    print("PASS: visible seven-day For You editions and headlines on cold and returning desktop/mobile readers.")


if __name__ == "__main__":
    check(Path(sys.argv[1]), json.loads(Path(sys.argv[2]).read_text()))
