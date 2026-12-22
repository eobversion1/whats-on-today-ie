"""Compare live source-backed rows with their rendered listings on small screens."""
from datetime import datetime
import os
from zoneinfo import ZoneInfo
from playwright.sync_api import expect, sync_playwright
from local_preview import live_preview

zone = ZoneInfo("Europe/Dublin")
today = datetime.now(zone).date().isoformat()
with live_preview() as url, sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=os.environ.get("CHROMIUM_BIN", "/usr/bin/chromium"))
    for width in (360, 393, 768):
        context = browser.new_context(viewport={"width": width, "height": 852}, has_touch=True, is_mobile=True)
        page = context.new_page()
        schedule = context.request.get(url.rstrip("/") + "/data/schedule.json").json()
        current = [item for item in schedule["listings"] if item["date"] >= today]
        for category in ("News", "Soaps", "Radio", "Sport"):
            rows = [item for item in current if item["category"] == category and item["status"] == "confirmed"]
            if not rows:
                print(f"{category}: coverage gap in this snapshot.")
                continue
            sample = next((r for r in rows if r.get("fixtureStart") or r.get("alternatives")), rows[0])
            page.goto(f"{url.rstrip('/')}/?view={category.lower()}&date={sample['date']}")
            # V388 run 51045727780 starts with a 12:45 TVmaze estimate.
            # The News tab prefers the confirmed 13:30 Channel 5 bulletin.
            # Check the preferred source link and the raw row in All Listings.
            original = {"Coronation Street": "itv1", "EastEnders": "bbc-one", "Fair City": "rte-one"}
            outlet = original.get(sample["title"]) if category == "Soaps" else None
            alternate = outlet and sample["channel"] != outlet
            estimate = (category == "News" and sample["title"] == "5 News at Lunchtime"
                        and sample["channel"] == "5" and sample["source"] == "tvmaze-gb")
            if alternate or estimate:
                preferred = next((r for r in rows if r["date"] == sample["date"] and
                                  r["title"] == sample["title"] and r["channel"] == (outlet or "5")
                                  and not r.get("stale") and (alternate or
                                      r["source"] == "sky-epg-authorised" and r.get("endConfidence") == "confirmed")), None)
                if alternate or preferred:
                    expect(page.locator("#guide-body")).to_have_attribute("aria-busy", "false")
                    expect(page.locator("#item-" + sample["id"])).to_have_count(0)
                    if preferred:
                        chosen = page.locator("#item-" + preferred["id"])
                        expect(chosen).to_contain_text(preferred["outlet"])
                        start = datetime.fromisoformat(preferred["start"]).astimezone(zone)
                        expect(chosen.locator("summary")).to_contain_text(start.strftime("%H:%M"))
                        if estimate:
                            chosen.locator("summary").click()
                            expect(chosen.locator(".details-actions a").first).to_have_attribute("href", preferred["url"])
                    page.get_by_role("button", name="All Listings", exact=True).click()
            row = page.locator("#item-" + sample["id"]).first
            expect(row.locator("summary")).to_contain_text(sample["title"])
            row.locator("summary").click()
            if sample["source"].startswith("tvmaze-"):
                # The reader deliberately excludes outbound TVmaze links.
                expect(row.locator(".row-detail")).to_be_visible()
                expect(row.locator('a[href*="tvmaze.com"]')).to_have_count(0)
            else:
                expect(row.locator(".details-actions a").first).to_have_attribute("href", sample["url"])
            for label in [sample.get("outlet"), *sample.get("irishOptions", []),
                          *(a["outlet"] for a in sample.get("alternatives", []))]:
                if label:
                    expect(row).to_contain_text(label)
            if sample.get("fixtureStart"):
                kickoff = datetime.fromisoformat(sample["fixtureStart"]).astimezone(zone)
                expect(row).to_contain_text(kickoff.strftime("%H:%M"))
            assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
        context.close()
    browser.close()
    print("Source-backed category records and responsive layouts checked at 360, 393 and 768 pixels.")
