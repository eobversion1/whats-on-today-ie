"""Browser smoke test against an existing local server with a real snapshot."""

import os
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from local_preview import live_preview

from playwright.sync_api import expect, sync_playwright




def verify():
    with live_preview() as url, sync_playwright() as runtime:
        browser = runtime.chromium.launch(executable_path=os.environ.get("CHROMIUM_BIN", "/usr/bin/chromium"))
        desktop = browser.new_context(viewport={"width": 1440, "height": 1000}, accept_downloads=True)
        page = desktop.new_page()
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.goto(url)
        expect(page.get_by_role("heading", name="Today’s Personal Viewing Guide")).to_be_visible()
        expect(page.get_by_role("heading", name="Daily Schedule")).to_be_visible()


        page.get_by_role("button", name="Tomorrow", exact=True).click()
        expect(page.locator(".date-cell[aria-pressed=true]")).to_contain_text((datetime.now(ZoneInfo("Europe/Dublin")) + timedelta(days=1)).strftime("%a"))
        page.get_by_role("button", name="7 days", exact=True).click()
        expect(page.locator(".planner-day")).to_have_count(7)
        page.get_by_role("button", name="14 days", exact=True).click()
        expect(page.locator(".planner-day")).to_have_count(14)
        page.get_by_role("button", name="Today", exact=True).click()
        page.get_by_role("button", name="Previous day").click()
        page.get_by_role("button", name="Next day").click()
        expect(page.locator(".date-cell[aria-pressed=true]")).to_contain_text("Today")

        if screenshot := os.environ.get("GUIDE_SCREENSHOT"):
            page.screenshot(path=screenshot)
        page.get_by_role("button", name="All Listings", exact=True).click()
        title = page.locator(".listing .row-main strong").first.inner_text()
        search = page.get_by_role("searchbox", name="Search listings")
        search.fill(title)
        row = page.locator(".listing").filter(has_text=title).first
        expect(row).to_be_visible()
        row.locator("summary").click()
        expect(row.get_by_role("link").first).to_be_visible()
        row.get_by_role("button", name="Save to watchlist", exact=False).click()
        page.get_by_role("button", name="Watchlist", exact=True).click()
        expect(page.get_by_role("heading", name="Your Watchlist")).to_be_visible()
        expect(page.locator(".listing").filter(has_text=title)).to_be_visible()

        page.get_by_role("button", name="Settings", exact=True).click()
        page.locator("#theme").select_option("light")
        expect(page.locator("html")).to_have_attribute("data-theme", "light")
        page.reload()
        expect(page.locator("html")).to_have_attribute("data-theme", "light")
        with page.expect_download() as downloaded:
            page.get_by_role("button", name="Export preferences").click()
        assert downloaded.value.suggested_filename == "whats-on-today-preferences.json"
        page.locator("#theme").select_option("dark")
        page.locator("#import").set_input_files(downloaded.value.path())
        expect(page.locator("html")).to_have_attribute("data-theme", "light")
        page.get_by_role("button", name="Films", exact=True).click()
        expect(page.get_by_role("heading", name="Films on TV")).to_be_visible()
        page.get_by_role("button", name="Streaming", exact=True).click()
        expect(page.get_by_role("heading", name="New on Streaming Today")).to_be_visible()
        expect(page.locator(".streaming-section")).to_be_visible()
        page.get_by_role("button", name="Source health", exact=True).click()
        expect(page.get_by_text("Counts are evidence found",exact=False)).to_be_attached()
        expect(page.locator(".health-summary").get_by_text("Last successful check", exact=True)).to_be_visible()
        assert not errors, errors
        print("Desktop navigation, 7/14-day range, search, details, watchlist, import/export and coverage passed.")

        mobile = browser.new_context(viewport={"width": 393, "height": 852}, device_scale_factor=2,
                                     is_mobile=True, has_touch=True, user_agent="Android mobile browser smoke test")
        mobile_page = mobile.new_page()
        mobile_page.goto(url)
        mobile_page.get_by_role("button",name="All Listings",exact=True).click()
        expect(mobile_page.locator(".listing").first).to_be_visible()
        assert mobile_page.evaluate("document.documentElement.scrollWidth === window.innerWidth")
        assert mobile_page.locator(".date-cell").first.bounding_box()["height"] >= 44
        if screenshot := os.environ.get("GUIDE_MOBILE_SCREENSHOT"):
            mobile_page.screenshot(path=screenshot)
        mobile_page.evaluate("navigator.serviceWorker.ready")
        mobile_page.reload()
        expect(mobile_page.locator(".listing").first).to_be_visible()
        mobile.set_offline(True)
        mobile_page.reload()
        expect(mobile_page.get_by_text("Offline · showing", exact=False)).to_be_visible()
        expect(mobile_page.locator(".listing").first).to_be_visible()
        browser.close()
        print("393 px touch viewport, date touch targets, no document overflow and offline snapshot passed.")


if __name__ == "__main__":
    verify()
