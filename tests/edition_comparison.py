"""Optional Chromium comparison on the same permitted snapshot in two checkouts.

Run from the checkout being measured. No provider traffic or private profile.
"""
import argparse
from datetime import datetime
import json
import os
from pathlib import Path
from statistics import median
from time import perf_counter

from playwright.sync_api import sync_playwright
from local_preview import serve


def measure(browser, url, clock, profile):
    ctx = browser.new_context(viewport={"width": 1440, "height": 1000},
                              timezone_id="America/Chicago", reduced_motion="reduce")
    page = ctx.new_page()
    page.clock.set_fixed_time(clock)
    if profile:
        page.add_init_script("localStorage.setItem('wot-ie-preferences-v1',JSON.stringify(" +
                             json.dumps(profile) + "))")

    def visit():
        page.goto(url)
        page.wait_for_function('document.querySelector("#guide-body").ariaBusy==="false"')

    def click(selector):
        page.eval_on_selector(selector, "e=>{e.click();return document.body.offsetHeight}")

    times = {}

    def time_action(label, action):
        start = perf_counter()
        action()
        times[label] = round((perf_counter() - start) * 1000)

    time_action("open", visit)
    print("Watch and listen", page.locator(".tonight-item strong").all_text_contents())
    if not profile:
        page.wait_for_function("!!navigator.serviceWorker.controller")
        time_action("return", visit)
        time_action("tomorrow", lambda: click("[data-date=tomorrow]"))
        click("[data-date=today]")
        time_action("films", lambda: click("#primary [data-view=Films]"))
        click('#primary [data-view="For You"]')
        time_action("planner", lambda: click('[data-range="7"]'))
        click("#search-shortcut")
        time_action("search", lambda: page.eval_on_selector("#query", """e=>{
            e.value="wonderful";e.dispatchEvent(new Event('input',{bubbles:true}));
            return document.body.offsetHeight}"""))
        if page.locator(".listing [data-save]").count():
            time_action("save", lambda: click(".listing [data-save]"))
        if page.locator(".listing summary").count():
            click(".listing summary")
            follow = ".listing [data-context-follow=favouriteFilms]"
            if page.locator(follow).count():
                time_action("follow", lambda: click(follow))
                time_action("reopen", lambda: click('#primary [data-view="For You"]'))
        heap = ctx.new_cdp_session(page).send("Runtime.getHeapUsage")
        times["heapMB"] = round(heap["usedSize"] / 1e6)
        ctx.set_offline(True)
        time_action("offline", visit)
    ctx.close()
    return times


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("site", type=Path)
    parser.add_argument("--at", default="2026-12-13T01:35:00+00:00", type=datetime.fromisoformat)
    args = parser.parse_args()
    if not args.at.tzinfo:
        parser.error("Use an offset-aware clock")
    with serve(args.site) as url, sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.environ.get("CHROMIUM_BIN", "/usr/bin/chromium"),
                                     args=["--enable-precise-memory-info"])
        runs = [measure(browser, url, args.at, {}) for _ in range(3)]
        print("Median (ms except heapMB)", {k: median(r[k] for r in runs) for k in runs[0]})
        for prefs in [
            {"priorityFollows": ["Ulster", "Pittsburgh Steelers", "San Francisco 49ers",
                                 "Boston Celtics", "Chicago Bulls", "Philadelphia Eagles", "Connacht"], "genres": []},
            {"accessOnly": True},
            {"accessOnly": True, "availableChannels": ["sky-cinema-christmas"]},
            {"favouriteFilms": ["It's a Wonderful Life"], "actors": ["James Stewart"], "theme": "light"},
        ]:
            measure(browser, url, args.at, prefs)
        browser.close()
