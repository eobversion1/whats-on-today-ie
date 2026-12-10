"""Acceptance checks for the individually sourced December 2026 pilot dates."""
import os
from playwright.sync_api import expect, sync_playwright

url = os.environ.get("GUIDE_TEST_URL", "http://127.0.0.1:3000/")

with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=os.environ.get("CHROMIUM_BIN", "/usr/bin/chromium"))
    for width in (360, 393, 768):
        context = browser.new_context(viewport={"width": width, "height": 852}, has_touch=True, is_mobile=True)
        page = context.new_page()
        page.goto(url + "?view=news&date=2026-12-11")
        for title in ("RTÉ News: One O'Clock", "RTÉ News: Six One", "RTÉ News: Nine O'Clock", "5 News at 5", "ITV News at Ten"):
            expect(page.locator(".listing summary").filter(has_text=title).first).to_be_visible()
        page.get_by_role("button", name="Soaps", exact=True).click()
        for channel in ("UTV", "Virgin Media One"):
            expect(page.locator(".listing").filter(has_text="Emmerdale").filter(has_text=channel).first).to_be_visible()
        page.get_by_role("button", name="Radio", exact=True).click()
        for title in ("Cinematic Soundtracks", "Music Alive"):
            expect(page.locator(".listing").filter(has_text=title).first).to_be_visible()
        page.goto(url + "?view=sport&date=2026-12-15")
        row = page.locator(".listing").filter(has_text="Pittsburgh Steelers at Jacksonville")
        row.locator("summary").click()
        for text in ("Sky Sports NFL", "Sky Sports Main Event", "01:10", "01:15", "Sky Ireland Sports subscription"):
            expect(row).to_contain_text(text)
        assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
        context.close()
    browser.close()
    print("360, 393 and 768 px: news, Irish/UK soaps, radio, exact sports channels, kickoff and horizontal fit passed.")
