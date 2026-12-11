"""Synthetic browser + privacy checks for private preference import/edit/export.

Run explicitly: python tests/preferences_browser_smoke.py
Requires Playwright and local Chromium for browser checks. Pass --publication-only
to check public output exclusion without launching a browser. No real private data used.
"""
from datetime import datetime, UTC, timedelta
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
from unittest.mock import patch
import json
import os
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from guide.config import DUBLIN
from guide.model import listing
from guide.refresh import published_snapshot
from scripts import build as builder


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *_):
        pass


def main():
    now = datetime.now(UTC)
    day = now.astimezone(DUBLIN).date()
    start = now + timedelta(minutes=2)
    if start.astimezone(DUBLIN).date() != day:
        start = now - timedelta(minutes=1)
    finish = start + timedelta(hours=1)
    timing = dict(start=start.isoformat(), end=finish.isoformat(), endConfidence="confirmed")
    stamp = now.isoformat()
    source = "https://example.test/synthetic-preferences"
    records = [listing("Synthetic Film", "Films", "tvmaze-gb", source, channel="film4", **timing),
               listing("Synthetic Radio Concert", "Radio", "tvmaze-gb", source, channel="rte-gold", genres=["Classical music"], **timing)]
    data = published_snapshot({"test": {"source": "tvmaze-gb", "day": day.isoformat(), "rows": records,
                                          "attemptedAt": stamp, "succeededAt": stamp}}, now, day, day + timedelta(days=1))
    data["distribution"] = "public"
    initial = {"theme": "light", "subscriptions": ["Netflix"], "saved": [records[0]["id"]], "availableChannels": ["film4"], "hidden": ["synthetic-hidden"]}
    taste = {"favouriteFilms": ["Synthetic Film"], "priorityFollows": ["Synthetic Primary"], "extraFollows": ["Synthetic Secondary"],
             "priorityRadioStations": ["rte-gold"], "genres": ["Classical music"], "radio": True}
    private_marker = "SYNTHETIC_PRIVATE_NEVER_PUBLISH"
    with TemporaryDirectory() as temp:
        temp = Path(temp)
        site, dist, edition = temp / "site", temp / "dist", temp / "edition"
        shutil.copytree(ROOT / "site", site, ignore=shutil.ignore_patterns("schedule.json", "private-profile.json"))
        (site / "data/schedule.json").write_text(json.dumps(data))
        (site / "data/private-profile.json").write_text(json.dumps({"favouriteFilms": [private_marker]}))
        with patch.multiple(builder, ROOT=temp, SITE=site, DIST=dist):
            builder.build(None, public=True)
        subprocess.run(["node", str(ROOT / "scripts/github_edition.mjs"), str(dist), str(edition),
                        "ireland-guide-1-1.html", "example/synthetic-guide"], check=True)
        assert not (dist / "data/private-profile.json").exists()
        for path in [*dist.rglob("*.json"), *dist.rglob("*.js"), *dist.rglob("*.html"), *edition.glob("*")]:
            assert private_marker not in path.read_text(), path
        print("PASS: private profile marker absent from public Pages and portable edition.", flush=True)
        if "--publication-only" in sys.argv:
            return
        from playwright.sync_api import expect, sync_playwright
        server = ThreadingHTTPServer(("127.0.0.1", 0), partial(QuietHandler, directory=str(dist)))
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        base = f"http://127.0.0.1:{server.server_port}"
        try:
            with sync_playwright() as runtime:
                browser = runtime.chromium.launch(executable_path=os.environ.get("CHROMIUM_BIN"), args=["--no-sandbox"])
                for width in (1280, 393):
                    ctx = browser.new_context(viewport={"width": width, "height": 900}, accept_downloads=True, is_mobile=width<600, has_touch=width<600)
                    page = ctx.new_page()
                    errors, requests = [], []
                    page.on("pageerror", lambda e: errors.append(str(e)))
                    page.on("request", lambda r: requests.append((r.method, r.url)))
                    page.add_init_script(f"if (!localStorage.getItem('wot-ie-preferences-v1')) localStorage.setItem('wot-ie-preferences-v1', {json.dumps(json.dumps(initial))})")
                    page.goto(base + "/?view=settings")
                    expect(page.get_by_role("heading", name="Preference backup")).to_be_visible()
                    def getprefs():
                        return page.evaluate("JSON.parse(localStorage.getItem('wot-ie-preferences-v1'))")
                    def upload(selector, obj):
                        page.locator(selector).set_input_files({"name": "synthetic.json", "mimeType": "application/json", "buffer": json.dumps(obj).encode()})
                    upload("#import-taste", taste)
                    page.wait_for_function("JSON.parse(localStorage.getItem('wot-ie-preferences-v1')).radio === true")
                    for key in ("subscriptions", "saved", "availableChannels", "theme", "hidden"):
                        assert getprefs()[key] == initial[key], (key, getprefs())
                    page.locator("summary").filter(has_text="Favourite actors").click()
                    page.locator("#taste-actors").fill("Synthetic Actor")
                    page.locator('form[data-taste-list="actors"] button').click()
                    expect(page.get_by_role("button", name="Remove Synthetic Actor", exact=True)).to_be_visible()
                    page.locator("#taste-actors").fill("synthetic actor")
                    page.locator('form[data-taste-list="actors"] button').click()
                    assert getprefs()["actors"] == ["Synthetic Actor"]
                    page.get_by_role("button", name="Remove Synthetic Actor", exact=True).click()
                    assert getprefs()["actors"] == []
                    page.locator("summary").filter(has_text="Favourite directors").click()
                    page.locator("#taste-directors").fill("Synthetic Director")
                    page.locator('form[data-taste-list="directors"] button').click()
                    assert getprefs()["directors"] == ["Synthetic Director"]
                    page.locator("summary").filter(has_text="Preferred genres").click()
                    page.locator("#taste-genres").fill("Synthetic Genre")
                    page.locator('form[data-taste-list="genres"] button').click()
                    assert "Synthetic Genre" in getprefs()["genres"]
                    page.reload()
                    expect(page.get_by_role("heading", name="Preference backup")).to_be_visible()
                    assert getprefs()["directors"] == ["Synthetic Director"]
                    page.locator("summary").filter(has_text="Priority radio stations").click()
                    expect(page.locator('input[data-pref="priorityRadioStations"][value="rte-gold"]')).to_be_checked()
                    page.locator('input[data-pref="priorityRadioStations"][value="bbc-radio-3-unwind"]').check()
                    assert "bbc-radio-3-unwind" in getprefs()["priorityRadioStations"]
                    prior = getprefs()
                    upload("#import-taste", {"actors": 123})
                    expect(page.locator("#announcement")).to_contain_text("Could not import")
                    assert getprefs() == prior
                    with page.expect_download() as downloaded:
                        page.get_by_role("button", name="Export preferences").click()
                    assert json.loads(Path(downloaded.value.path()).read_text()) == prior
                    page.get_by_role("button", name="For You", exact=True).click()
                    expect(page.locator(".listing").filter(has_text="Synthetic Film").first).to_be_visible()
                    expect(page.locator(".listing").filter(has_text="Synthetic Radio Concert").first).to_be_visible()
                    page.get_by_role("button", name="Settings", exact=True).click()
                    page.locator('input[data-pref="toggle"][value="radio"]').uncheck()
                    page.get_by_role("button", name="For You", exact=True).click()
                    expect(page.locator(".highlight-card").filter(has_text="Synthetic Radio Concert")).to_have_count(0)
                    expect(page.locator(".listing").filter(has_text="Synthetic Radio Concert")).to_have_count(0)
                    assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
                    assert not errors, errors
                    assert all(method == "GET" and url.startswith(base) for method, url in requests), requests
                    assert not any("private-profile.json" in url or "Synthetic%20Actor" in url for _, url in requests)
                    ctx.close()
                    print(f"PASS: {width}px browser taste import, edit/remove, duplicate protection, persistence, invalid import, export, radio toggle, recommendations, no overflow or profile network requests.")
                browser.close()
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=2)


if __name__ == "__main__":
    main()
