"""Synthetic editorial edition and optional local offline-browser checks.

No network feeds or real owner preferences. --publication-only verifies both
builders without requiring Chromium. Otherwise run the portable HTML in a
permitted local browser environment (Playwright + Chromium).
"""
from datetime import datetime, UTC, timedelta
from pathlib import Path
from local_preview import serve
from tempfile import TemporaryDirectory
from unittest.mock import patch
import json
import os
import re
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from guide.model import listing
from guide.sources import verified_entries
from quiet_weekday import check_weekday
from guide.refresh import published_snapshot
from scripts import build as builder


def check_recovery(browser, url, dist, data, expect):
    """Use a real worker and local responses only. No provider traffic."""
    from copy import deepcopy
    path = dist/"data/schedule.json"
    # Historical worker timestamps work regardless of the CI runner's date.
    first = json.loads(json.dumps(data).replace("2026-12-", "2020-12-"))
    title = 'Original <test-tag> " & text'
    record = next(i for i in first["listings"] if i["title"] == "Synthetic Television")
    record["title"] = title
    # SimpleHTTPRequestHandler compares If-Modified-Since at whole-second
    # precision. Fast runners can write all four responses in the same second.
    # Give each HTTP representation a distinct date, independent of the order
    # of the simulated editorial timestamps inside it.
    def publish(payload, revision):
        path.write_text(json.dumps(payload))
        modified = 1700000000 + revision
        os.utime(path, (modified, modified))

    first["channelChecks"]["2020-12-11"].update({
        f"waiting-{i}": {"status": "deferred", "rows": 0} for i in range(4)})
    publish(first, 1)
    ctx = browser.new_context(viewport={"width":390,"height":844},is_mobile=True,has_touch=True)
    page = ctx.new_page()
    errors = []
    page.on("pageerror",lambda e: errors.append(str(e)))
    page.clock.set_fixed_time(datetime(2020,12,11,18,3,tzinfo=UTC))
    page.add_init_script("""if(!localStorage.getItem('wot-ie-preferences-v1'))
        localStorage.setItem('wot-ie-preferences-v1',JSON.stringify({theme:'light',saved:['old-key']}));""")
    page.goto(url)
    page.wait_for_function("""async()=>!!navigator.serviceWorker.controller &&
        !!(await caches.match(new URL('./data/schedule.json',location.href)))""",timeout=12000)
    expect(page.locator(".date-coverage")).to_contain_text("Listings still updating")
    page.locator('[data-coverage-day="2020-12-11"]').click()
    expect(page.locator("#dated-channels[open]")).to_contain_text("2 of 7 known service checks current")
    expect(page.locator("#dated-channels summary")).to_be_focused()
    page.get_by_role("button",name="All Listings",exact=True).click()
    row = page.locator(".listing").filter(has_text=title)
    expect(row).to_be_visible()
    assert not page.locator("test-tag").count()
    assert not page.evaluate("""() => [...document.querySelectorAll('button')].some(b=>
        !b.textContent.trim() && !b.getAttribute('aria-label'))""")
    page.keyboard.press("/")
    expect(page.locator("#query")).to_be_focused()
    row.locator("summary").focus()
    page.keyboard.press("Enter")
    expect(row.locator("details")).to_have_attribute("open","")
    row.locator("[data-save]").focus()
    page.keyboard.press("Space")
    expect(row.locator("[data-save]")).to_have_attribute("aria-pressed","true")
    ctx.set_offline(True)
    page.reload()
    expect(row).to_be_visible()
    expect(page.locator(".data-alert")).to_contain_text("Offline")
    expect(page.locator("html")).to_have_attribute("data-theme","light")
    expect(row.locator("[data-save]")).to_have_attribute("aria-pressed","true")
    updated = deepcopy(first)
    updated["attemptedAt"] = "2020-12-11T18:02:00Z"
    next(i for i in updated["listings"] if i["id"] == record["id"])["title"] = "Recovered programme"
    publish(updated, 2)
    ctx.set_offline(False)
    recovered = page.locator(".listing").filter(has_text="Recovered programme")
    expect(recovered).to_be_visible()
    expect(recovered.locator("[data-save]")).to_have_attribute("aria-pressed","true")
    for revision, rejected in enumerate((first,dict(updated,attemptedAt="2020-12-11T18:03:00Z",listings=[{}])), start=3):
        publish(rejected, revision)
        page.reload()
        expect(recovered).to_be_visible()
    ctx.set_offline(True)
    page.reload()
    expect(recovered).to_be_visible()
    assert not errors,errors
    ctx.close()
    print("PASS: 390px keyboard, labels, literal text, first-visit offline, newer recovery and invalid/older rollback prevention.")


def check_seasonal(browser, url, dist, data, expect):
    """Following a title must not take away the seasonal overview slot."""
    frozen = json.loads(json.dumps(data).replace("2026-12-", "2020-12-"))
    film = next(i for i in frozen["listings"] if i["title"] == "Synthetic Favourite Film")
    film.update(title="White Christmas", programmeId="synthetic-classic")
    later = dict(film, id="second", start="2020-12-12T20:00:00Z", end="2020-12-12T22:00:00Z",
                 date="2020-12-12")
    frozen["listings"] = [film, later]
    (dist / "data/schedule.json").write_text(json.dumps(frozen))
    ctx = browser.new_context(viewport={"width": 320, "height": 800}, is_mobile=True, has_touch=True,
                              timezone_id="America/Chicago", reduced_motion="reduce")
    page = ctx.new_page()
    page.clock.set_fixed_time(datetime(2020, 12, 11, 18, 3, tzinfo=UTC))
    page.goto(url)
    pick = page.locator(".tonight-item.seasonal-classic")
    expect(pick).to_contain_text("White Christmas")
    pick.press("Enter")
    row = page.locator(".listing:has(details[open])")
    expect(row.locator("summary")).to_be_focused()
    row.locator("[data-context-follow=favouriteFilms]").click()
    expect(pick).to_have_count(1)
    page.reload()
    expect(pick).to_contain_text("21:00")
    expect(page.locator(".edition-lead")).to_contain_text("White Christmas")
    assert page.evaluate("""() => ['.week','.tabs','.date-strip','body'].every(s=>{
        const el=document.querySelector(s); return el.scrollWidth <= el.clientWidth+1;
    })""")
    ctx.close()
    print("PASS: following a seasonal film retains the daily pick after reload at 320px.")


def check_christmas_soaps(browser, url, dist):
    """V388 run 50842312095 had Sky rows with both new flags false and no dated originals."""
    now = datetime(2026, 12, 22, 12, tzinfo=UTC)
    originals = [
        (24, "19:30", "20:00", "bbc-one", "EastEnders", 205),
        (24, "20:30", "21:00", "itv1", "Emmerdale", 250),
        (24, "21:00", "21:35", "itv1", "Coronation Street", 248),
        (24, "21:00", "21:30", "rte-one", "Fair City", 176),
        (25, "19:10", "19:40", "itv1", "Emmerdale", 251),
        (25, "19:40", "20:10", "itv1", "Coronation Street", 249),
        (25, "19:40", "20:10", "bbc-one", "EastEnders", 206),
        (25, "20:35", "21:30", "rte-one", "Fair City", 177),
        (25, "22:10", "22:50", "bbc-one", "EastEnders", 207),
        (26, "19:30", "20:00", "bbc-one", "EastEnders", 208),
        (27, "20:00", "20:30", "itv1", "Emmerdale", 252),
        (27, "20:30", "21:00", "itv1", "Coronation Street", 250),
        (27, "20:30", "21:00", "rte-one", "Fair City", 179),
        (28, "20:00", "20:30", "itv1", "Emmerdale", 253),
        (28, "20:30", "21:00", "itv1", "Coronation Street", 251),
    ]
    other = [
        (24, "20:30", "21:00", "utv", "Emmerdale", 250),
        (25, "07:00", "07:25", "rte-one", "Fair City", 176),
        (25, "16:00", "16:30", "vm-one", "Coronation Street", 248),
        (25, "20:05", "20:35", "rte-one", "EastEnders", 206),
        (28, "14:40", "15:10", "rte-one", "Fair City", 179),
        (28, "15:10", "15:45", "rte-one", "EastEnders", 208),
    ]
    sky = "sky-epg-authorised"
    services = {"bbc-one": 3000, "itv1": 6504, "rte-one": 2816, "utv": 6510, "vm-one": 3881}
    rows = [listing(title, "Soaps", sky,
                    f"https://awk.epgsky.com/hawk/linear/schedule/202612{day}/{services[channel]}",
                    channel=channel, start=f"2026-12-{day}T{start}:00Z", end=f"2026-12-{day}T{end}:00Z",
                    season=2026, episodeNumber=episode, providerNewFlag=False, providerNewLabel=False,
                    endConfidence="confirmed", publicationEligible=True)
            for day, start, end, channel, title, episode in originals + other]
    slots = {(r["channel"], r["start"]) for r in rows}
    evidence = [r for r in verified_entries(ROOT / "guide/editorial_broadcasts.json")
                if r["category"] == "Soaps" and (r["channel"], r["start"]) in slots]
    # Replay the original Saorview evidence at the V389 fixture clock.
    # The 23 December recheck did not yet exist. Exercise that separately
    # against the real deferred service in v390_snapshot.py.
    fair, = [r for r in evidence if r["channel"] == "rte-one" and r["start"] == "2026-12-25T20:35:00Z"]
    assert fair["end"] == "2026-12-25T21:30:00Z" and fair["title"] == "Fair City"
    fair.update(url="https://saorview.ie/en/television/1/#25-12-2026",
                verifiedAt="2026-12-21T18:57:59Z",
                changeNote="Saorview lists a distinct Christmas Day episode at 20:35, matching episode 177 in the RTÉ One schedule.")
    units = {source: dict(source=source, day=None, attemptedAt=now.isoformat(),
                          succeededAt=now.isoformat(), rows=items)
             for source, items in [(sky, rows), ("verified", evidence)]}
    data = published_snapshot(units, now, now.date(), now.date() + timedelta(days=6))
    data["distribution"] = "public"
    published = {(r["channel"], r["start"]): r for r in data["listings"]}
    assert published.keys() == slots and len(data["listings"]) == len(rows)
    expected = {f"2026-12-{day}": [] for day in range(24, 29)}
    for index, row in enumerate(rows):
        item = published[row["channel"], row["start"]]
        assert all(item[k] == row[k] for k in ("title", "end", "episodeNumber")), item
        if index >= len(originals):
            assert item["id"] == row["id"] and item["providerNewFlag"] is False
            continue
        assert item.get("broadcast") == "New" and item["originalDate"] == item["date"], item
        assert any(c.get("id") == row["id"] and c["providerNewFlag"] is False for c in item["corroboration"])
        expected[item["date"]].append(item["id"])
    (dist / "data/schedule.json").write_text(json.dumps(data))
    for width in (1280, 390):
        ctx = browser.new_context(viewport={"width": width, "height": 844}, is_mobile=width < 600,
                                  has_touch=width < 600, service_workers="block", timezone_id="Europe/Dublin")
        page = ctx.new_page()
        page.clock.set_fixed_time(now)
        page.goto(url)
        for day, ids in expected.items():
            page.locator(f'.date-cell[data-date="{day}"]').click()
            for selector in (".magazine .edition-card[data-open]:visible", "#timeline details[data-item]:visible"):
                actual = page.locator(selector).evaluate_all("els=>els.map(e=>e.dataset.open||e.dataset.item)")
                assert sorted(actual) == sorted(ids), (width, day, selector, actual, ids)
        page.locator('#primary [data-view="All Listings"]').click()
        for day in expected:
            page.locator(f'.date-cell[data-date="{day}"]').click()
            items = page.locator("#guide-body details[data-item]:visible")
            actual = items.evaluate_all("els=>els.map(e=>e.dataset.item)")
            assert sorted(actual) == sorted(r["id"] for r in published.values() if r["date"] == day)
        ctx.close()
        print(f"PASS: {width}px Christmas originals in both For You views, all transmissions in All Listings.")


def main():
    now = datetime(2026, 12, 11, 18, tzinfo=UTC)
    day = now.date()
    stamp = now.isoformat()
    source = "https://example.test/synthetic-editorial"
    def timed(title, category, channel, hour, **extra):
        start = now.replace(hour=hour) if hour < 24 else now.replace(hour=hour-24) + timedelta(days=1)
        return listing(title, category, "verified", source, channel=channel,
                       start=start.isoformat(), end=(start+timedelta(hours=1)).isoformat(),
                       endConfidence="confirmed", verifiedAt=stamp, **extra)
    def stream(ep):
        return listing("Synthetic Series", "Streaming", "verified", source, day=day.isoformat(),
                       platform="Netflix", market="IE", rightsUrl=source, access="subscription", broadcast="Premiere",
                       seriesId="synthetic-series", episodeId=f"synthetic-episode-{ep}",
                       season=1, episodeNumber=ep, mediaType="tv", verifiedAt=stamp)
    rows = [timed("Synthetic Live Match", "Sport", "premier-sports-1", 20,
                  market="IE", broadcast="Live", timeKind="Coverage starts", teams=["Synthetic Team","Synthetic Opponent"], significance=3),
            timed("Synthetic Favourite Film", "Films", "film4", 21),
            timed("Synthetic Unranked Film", "Films", "film4", 23),
            timed("Shaun the Sheep Movie", "Films", "sky-cinema-animation", 19),
            timed("The Phoenician Scheme", "Films", "sky-cinema-comedy", 20),
            timed("A Boy Called Christmas", "Films", "sky-cinema-christmas", 21),
            timed("The Steel Key", "Films", "talking-pictures", 22),
            timed("Nativity!", "Films", "rte-one", 20),
            timed("Chicken Run", "Films", "sky-cinema-animation", 19),
            timed("The Adventures of Sherlock Holmes", "TV", "vm-four", 19),
            timed("Synthetic Television", "TV", "rte-one", 19, hosts=["Presenter One", "Presenter Two"],
                  guests=["Invited Artist"], musicalGuests=["Test Ensemble"]),
            timed("Shetland", "TV", "bbc-one-ni", 21, programmeId="sky:synthetic"),
            timed("Shetland", "TV", "bbc-one", 21, season=11, episodeNumber=6, episodeId="tvmaze:synthetic"),
            listing("Synthetic Christmas takeover", "Radio", "verified", source, channel="rte-gold",
                    day=day.isoformat(), status="announced", significance=4, verifiedAt=stamp,
                    hosts=["Synthetic Presenter"], theme="Christmas music selection"),
            timed("Synthetic Concert", "Radio", "rte-gold", 22, genres=["Classical music"]),
            timed("Fair City", "Soaps", "rte-one", 20),
            timed("New: Coronation Street", "TV", "vm-one", 20),
            timed("Coronation Street", "Soaps", "itv1", 20),
            timed("RTÉ News: Six One", "News", "rte-news", 18),
            timed("RTÉ News: Six One and Weather", "News", "rte-one", 18),
            timed("NFL Synthetic Highlights", "Sport", "sky-sports-nfl", 21, competition="NFL", broadcast="Highlights"),
            timed("AEW Synthetic Delayed", "Sport", "itv4", 22, competition="AEW", broadcast="Delayed coverage", originalDate="2026-12-09"),
            timed("Synthetic Overnight Sport", "Sport", "premier-sports-1", 25,
                  market="IE", broadcast="Live", timeKind="Coverage starts", teams=["Synthetic Team","Synthetic Opponent"], significance=3),
            timed("Synthetic Old Film", "Films", "film4", 10),
            listing("WWE Synthetic SmackDown", "Sport", "verified", source,
                    platform="Netflix", market="IE", access="subscription", rightsUrl=source,
                    start=now.replace(hour=1).isoformat(), competition="WWE",
                    eventId="wwe:synthetic-completed", broadcast="Live", timeKind="Coverage starts",
                    verifiedAt=stamp, completionUrl=source, completionVerifiedAt=stamp),
            listing("Open duration", "TV", "verified", source, channel="rte2",
                    start=now.replace(hour=15, minute=1).isoformat(), verifiedAt=stamp),
            stream(1),stream(2)]
    data = published_snapshot({"test":{"source":"verified","day":None,"rows":rows,
                                      "attemptedAt":stamp,"succeededAt":stamp}},now,day,day+timedelta(days=1))
    data["distribution"]="public"
    data["channelChecks"] = {day.isoformat(): {
        "rte-one": {"status":"complete","rows":24,"checkedAt":stamp,"maxAgeHours":12},
        "film4": {"status":"complete","rows":24,"checkedAt":stamp,"maxAgeHours":12},
        "bbc-four": {"status":"failed","rows":0,"failureKind":"incomplete day"},
    }}
    prefs = {"favouriteFilms":["Synthetic Favourite Film","Synthetic Old Film"],
             "favouriteTV":["Synthetic Television","Synthetic Series","Open duration"],
             "priorityFollows":["Synthetic Team"],"radio":True,
             "priorityRadioStations":["rte-gold"],"genres":["Classical music"]}
    with TemporaryDirectory() as temp:
        temp=Path(temp)
        site,dist,edition=temp/"site",temp/"dist",temp/"edition"
        shutil.copytree(ROOT/"site",site,ignore=shutil.ignore_patterns("schedule.json","private-profile.json"))
        (site/"data/schedule.json").write_text(json.dumps(data))
        with patch.multiple(builder,ROOT=temp,SITE=site,DIST=dist):
            builder.build(None,public=True)
        subprocess.run(["node",str(ROOT/"scripts/github_edition.mjs"),str(dist),str(edition),
                        "ireland-guide-1-1.html","example/synthetic-guide"],check=True)
        portable=edition/"ireland-guide-1-1.html"
        text=portable.read_text()
        assert "function magazine(" in text and "function weekPlanner(" in text
        assert "Synthetic Favourite Film" in text and "Editorial selection" in text
        assert "./logic.js" not in text
        assert 'href="https://www.tvmaze.com/"' not in text
        assert "Episode data: TVmaze" not in text
        assert "Episode data from TVmaze under" in text
        notes = (edition/"notes.md").read_text()
        editorial, diagnostics = notes.split("**Coverage**",1)
        assert "Channel coverage is partial" not in editorial
        assert "2 of 3 known service checks current (1 failed)" in diagnostics
        assert "Limited schedule information for this date." in editorial
        print("PASS: synthetic editorial edition built as public Pages and portable HTML.",flush=True)
        if "--publication-only" in sys.argv:
            return
        from playwright.sync_api import sync_playwright, expect
        with serve(edition) as preview, sync_playwright() as runtime:
            browser=runtime.chromium.launch(executable_path=os.environ.get("CHROMIUM_BIN"),args=["--no-sandbox"])
            for width in (1280,393):
                ctx=browser.new_context(viewport={"width":width,"height":900},is_mobile=width<600,has_touch=width<600)
                page=ctx.new_page()
                errors=[]
                page.on("pageerror",lambda error:errors.append(str(error)))
                page.clock.install(time=now)
                page.add_init_script(f"localStorage.setItem('wot-ie-preferences-v1',{json.dumps(json.dumps(prefs))})")
                page.goto(preview + "/" + portable.name,timeout=10000)
                ctx.set_offline(True)
                expect(page.locator('a[href*="tvmaze.com"]')).to_have_count(0)
                notice = page.locator(".announcement-card").filter(has_text="Synthetic Christmas takeover")
                expect(notice).to_have_count(1)
                assert notice.inner_text().strip().splitlines() == [
                    "Synthetic Christmas takeover", "RTÉ Gold · Time to be confirmed", "Programme details"]
                expect(notice).to_have_accessible_name(re.compile("Programme details"))
                expect(page.locator(".footer")).not_to_contain_text("TVmaze")
                expect(page.locator(".footer")).not_to_contain_text("CC BY-SA 4.0")
                page.locator(".footer [data-view=\"Source health\"]").click()
                expect(page.locator("#guide-body")).to_contain_text("Episode data from TVmaze under")
                health = page.locator(".health-row").filter(has_text="Channels on this date")
                health.locator("summary").click()
                expect(health).to_contain_text("2 of 3 known service checks current (1 failed)")
                page.locator('[data-view="For You"]').first.click()
                expect(page.locator(".date-coverage")).to_have_count(0)
                expect(page.get_by_role("button",name="Check coverage",exact=True)).to_have_count(0)
                expect(page.locator("#guide-body")).not_to_contain_text("Channel coverage is partial")
                expect(page.locator(".edition-lead")).to_contain_text("Synthetic Live Match",timeout=5000)
                excluded_titles=["Shaun the Sheep Movie","The Phoenician Scheme","A Boy Called Christmas","The Steel Key","Nativity!","The Adventures of Sherlock Holmes"]
                for title in excluded_titles:
                    expect(page.locator("#guide-body")).not_to_contain_text(title)
                page.get_by_role("button",name="All Listings",exact=True).click()
                for title in excluded_titles:
                    expect(page.locator(".listing").filter(has_text=title)).to_be_visible()
                page.locator('[data-view="For You"]').first.click()
                expect(page.get_by_role("heading",name="Soaps you follow",exact=True)).to_have_count(0)
                expect(page.locator(".magazine")).to_contain_text("Chicken Run")
                expect(page.locator("#timeline")).to_contain_text("Chicken Run")
                expect(page.locator(".tonight-overview")).not_to_contain_text("Chicken Run")
                assert not page.locator(".edition-discoveries").filter(has_text="Chicken Run").count()
                expect(page.locator(".edition-grid").filter(has_text="Synthetic Favourite Film")).to_be_visible()
                compact = page.locator(".edition-compact").filter(has_text="Synthetic Favourite Film")
                expect(compact).to_have_count(1)
                expect(compact.locator(".edition-reason")).to_have_count(0)
                expect(compact.locator(".edition-action")).to_be_visible()
                expect(page.locator(".edition-lead")).to_have_count(1)
                expect(page.locator(".edition-lead .cover-label")).to_contain_text("essential pick", ignore_case=True)
                expect(page.locator(".edition-lead .edition-reason")).to_be_visible()
                assert compact.bounding_box()["height"] < page.locator(".edition-lead").bounding_box()["height"]
                expect(page.locator("#streaming-releases .listing").filter(has_text="Synthetic Series")).to_have_count(1)
                expect(page.locator("#streaming-releases summary")).to_contain_text("2 episodes released")
                expect(page.locator(".magazine")).not_to_contain_text("Synthetic Series")
                for card in page.locator(".tonight-item, .edition-card, .listing summary").all_inner_texts():
                    assert not any(term in card.lower() for term in ("subscription","provider-dependent","verified","membership","add-on")),card
                expect(page.locator(".tonight-item").filter(has_text="Synthetic Concert")).to_contain_text("22:00–23:00")
                expect(page.locator(".edition-grid").filter(has_text="Synthetic Concert")).to_have_count(0)
                expect(page.locator(".magazine")).not_to_contain_text("Synthetic Overnight Sport")
                expect(page.locator(".tonight-overview")).to_contain_text("Today at a glance")
                expect(page.locator(".tonight-overview")).to_have_css("border-top-left-radius", "4px")
                expect(page.locator(".tonight-overview")).to_have_css("border-top-style", "solid")
                expect(page.locator(".tonight-overview")).to_have_css("border-top-width", "2px")
                expect(page.locator(".tonight-panel")).to_have_count(2)
                expect(page.locator(".tonight-panel").nth(0)).to_contain_text("What to watch")
                expect(page.locator(".tonight-panel").nth(1)).to_contain_text("What to listen to")
                # Verify actual rendered positions, not just CSS declarations.
                for check_width in ([width,360] if width<600 else [width]):
                    page.set_viewport_size({"width":check_width,"height":900})
                    boxes=[page.locator(".tonight-panel").nth(i).bounding_box() for i in range(2)]
                    outer=page.locator(".tonight-overview").bounding_box()
                    assert all(boxes) and outer
                    left,right=boxes
                    assert abs(left["y"]-right["y"])<2, boxes
                    assert left["x"]+left["width"]<=right["x"]+1, boxes
                    assert right["x"]+right["width"]<=outer["x"]+outer["width"], boxes
                    assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
                page.set_viewport_size({"width":width,"height":900})
                expect(page.locator(".tonight-overview")).to_contain_text("Synthetic Overnight Sport")
                expect(page.locator(".tonight-overview")).to_contain_text("01:00")
                expect(page.get_by_role("heading",name="Radio station links")).to_have_count(0)
                expect(page.locator(".edition-card.elapsed-pick").filter(has_text="Synthetic Old Film")).to_contain_text("Finished")
                expect(page.locator(".listing.elapsed-pick").filter(has_text="Synthetic Old Film")).to_contain_text("Finished")
                completed = page.locator(".edition-card.elapsed-pick").filter(has_text="WWE Synthetic SmackDown")
                expect(completed).to_contain_text("Finished")
                expect(page.locator(".listing.elapsed-pick").filter(has_text="WWE Synthetic SmackDown")).to_contain_text("Finished")
                expect(page.locator(".tonight-overview")).not_to_contain_text("WWE Synthetic SmackDown")
                expect(page.locator(".schedule-now")).to_have_count(1)
                expect(page.locator(".guide-shortcuts")).to_have_count(1)
                expect(page.locator(".magazine .edition-schedule-link")).to_have_count(0)
                expect(page.locator(".guide-shortcuts a[href=\"#timeline\"]")).to_be_visible()
                expect(page.locator(".guide-shortcuts a[href=\"#streaming-releases\"]")).to_be_visible()
                expect(page.locator(".guide-shortcuts [data-jump-now]")).to_be_visible()
                # An automatic connectivity refresh replaces the body. The
                # same control, not a duplicate programme in another section,
                # must retain keyboard focus on both desktop and mobile.
                for control in (page.locator(".magazine .edition-card[data-open]").first,
                                page.locator("#category"),
                                page.locator(".listing").filter(has_text="Open duration").locator("[data-save]"),
                                page.locator('.guide-shortcuts a[href="#timeline"]')):
                    control.focus()
                    expect(control).to_be_focused()
                    previous=control.element_handle()
                    page.evaluate("window.dispatchEvent(new Event('offline'))")
                    assert not previous.evaluate("e=>e.isConnected")
                    expect(control).to_be_focused()
                page.locator("#query").focus()
                open_row=page.locator(".listing").filter(has_text="Open duration")
                expect(open_row).not_to_have_class(re.compile("elapsed-pick"))
                open_row.locator("[data-save]").click()
                page.locator("#watchlist-shortcut").click()
                watch_row=page.locator(".listing").filter(has_text="Open duration")
                expect(watch_row).not_to_have_class(re.compile("elapsed-pick"))
                watch_row.locator("summary").focus()
                page.clock.fast_forward(60000)
                expect(watch_row).to_have_class(re.compile("elapsed-pick"))
                expect(watch_row).to_contain_text("Start passed")
                expect(watch_row.locator("summary")).to_be_focused()
                page.get_by_role("button",name="For You",exact=True).click()
                expect(open_row).to_have_class(re.compile("elapsed-pick"))
                expect(open_row).to_contain_text("Start passed")
                expect(open_row).not_to_contain_text("Finished")
                expect(page.locator(".schedule-now")).to_contain_text("18:01")
                expect(completed).to_contain_text("Finished")
                pick = page.locator(".edition-card").filter(has_text="Synthetic Favourite Film")
                pick.focus()
                pick.press("Enter")
                expect(page.locator(".listing details[open]").filter(has_text="Synthetic Favourite Film")).to_be_visible()
                page.get_by_role("button",name="Films",exact=True).click()
                unfav=page.locator(".listing").filter(has_text="Synthetic Unranked Film")
                expect(unfav).to_be_visible()
                unfav.locator("summary").click()
                follow=unfav.locator("[data-context-follow=favouriteFilms]")
                expect(follow).to_have_attribute("aria-pressed","false")
                follow.click()
                expect(follow).to_have_attribute("aria-pressed","true")
                follow.click()
                expect(follow).to_have_attribute("aria-pressed","false")
                page.get_by_role("button",name="Radio",exact=True).click()
                expect(page.get_by_role("heading",name="Radio station links")).to_have_count(0)
                expect(page.locator(".listing").filter(has_text="Synthetic Concert")).to_be_visible()
                # Exercise every primary category tab, date and range controls,
                # category filtering, search, reset and the radio and streaming views.
                for tab, expected in [("Sport","Synthetic Live Match"),("Films","Synthetic Favourite Film"),
                                      ("Soaps","Fair City"),("TV","Synthetic Television"),
                                      ("Streaming","Synthetic Series"),("Radio","Synthetic Concert"),
                                      ("All Listings","Synthetic Live Match")]:
                    page.get_by_role("button",name=tab,exact=True).click()
                    expect(page.locator(".listing").filter(has_text=expected).first).to_be_visible()
                page.get_by_role("button",name="TV",exact=True).click()
                expect(page.locator(".listing").filter(has_text="Shetland")).to_have_count(1)
                expect(page.locator(".listing").filter(has_text="Shetland")).to_contain_text("BBC One NI")
                page.locator("#query").fill("Shetland")
                expect(page.locator(".listing").filter(has_text="Shetland")).to_have_count(1)
                expect(page.locator(".date-coverage")).to_have_count(0)
                page.get_by_role("button",name="News",exact=True).click()
                expect(page.locator(".listing").filter(has_text="Six One")).to_have_count(1)
                expect(page.locator(".listing").filter(has_text="Six One")).to_contain_text("RTÉ One")
                page.get_by_role("button",name="Soaps",exact=True).click()
                expect(page.locator(".listing").filter(has_text="Coronation Street")).to_have_count(1)
                expect(page.locator(".listing").filter(has_text="Coronation Street")).to_contain_text("ITV1")
                page.locator("#query").fill("Coronation Street")
                expect(page.locator(".listing").filter(has_text="Coronation Street")).to_have_count(1)
                page.get_by_role("button",name="All Listings",exact=True).click()
                expect(page.locator(".listing").filter(has_text="Coronation Street")).to_have_count(2)
                page.locator("#search-shortcut").click()
                expect(page.get_by_role("heading",name="Search the guide")).to_be_visible()
                expect(page.locator("#date-label")).to_contain_text("All available dates")
                expect(page.locator("#query")).to_be_focused()
                page.locator("#query").fill("Synthetic Series")
                expect(page.locator(".listing").filter(has_text="Synthetic Series")).to_have_count(1)
                page.locator("#query").fill("Synthetic Overnight Sport")
                expect(page.locator(".listing").filter(has_text="Synthetic Overnight Sport")).to_be_visible()
                expect(page.locator(".day-heading")).to_be_visible()
                page.locator("#query").fill("nonexistent synthetic title")
                expect(page.get_by_role("heading",name="No matches")).to_be_visible()
                assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
                page.get_by_role("button",name="Sport",exact=True).click()
                expect(page.locator(".listing").filter(has_text="NFL Synthetic Highlights")).to_be_visible()
                expect(page.locator(".listing").filter(has_text="AEW Synthetic Delayed")).to_be_visible()
                page.get_by_role("button",name="For You",exact=True).click()
                page.locator("#category").select_option("Sport")
                expect(page.locator(".listing").filter(has_text="Synthetic Live Match")).to_be_visible()
                expect(page.locator(".listing").filter(has_text="NFL Synthetic Highlights")).to_have_count(0)
                expect(page.locator(".listing").filter(has_text="AEW Synthetic Delayed")).to_have_count(0)
                page.locator("#category").select_option("Radio")
                expect(page.locator(".listing").filter(has_text="Synthetic Concert")).to_be_visible()
                expect(page.locator(".listing").filter(has_text="Synthetic Favourite Film")).to_have_count(0)
                page.locator("#category").select_option("Streaming")
                expect(page.locator(".listing").filter(has_text="Synthetic Series")).to_be_visible()
                page.get_by_role("button",name="Clear filters").click()
                page.locator("#query").fill("Invited Artist")
                credit = page.locator(".listing").filter(has_text="Synthetic Television")
                expect(credit).to_be_visible()
                credit.locator("summary").click()
                expect(credit).to_contain_text("Presenter One, Presenter Two")
                expect(credit).to_contain_text("Test Ensemble")
                page.locator("#query").fill("Synthetic Favourite Film")
                expect(page.locator(".listing").filter(has_text="Synthetic Favourite Film")).to_be_visible()
                expect(page.locator(".listing").filter(has_text="Fair City")).to_have_count(0)
                page.get_by_role("button",name="Clear filters").click()
                page.get_by_role("button",name="Tomorrow",exact=True).click()
                expect(page.locator(".listing").filter(has_text="Synthetic Overnight Sport")).to_be_visible()
                expect(page.locator(".date-coverage")).to_contain_text("Limited schedule information for this date.")
                expect(page.locator("#streaming-releases")).to_have_count(0)
                expect(page.locator(".guide-shortcuts a[href='#streaming-releases']")).to_have_count(0)
                page.get_by_role("button",name="Today",exact=True).last.click()
                page.get_by_role("button",name="7 days",exact=True).click()
                expect(page.get_by_role("heading",name="Plan your viewing week")).to_be_visible()
                expect(page.locator(".planner-day").first.locator(".date-coverage")).to_have_count(0)
                expect(page.locator(".planner-day").filter(has_text="Synthetic Overnight Sport")).to_be_visible()
                expect(page.locator(".planner-day").filter(has_text="Synthetic Overnight Sport").locator(".date-coverage")).to_contain_text("Limited schedule information for this date.")
                page.get_by_role("button",name="14 days",exact=True).click()
                expect(page.get_by_role("button",name="14 days",exact=True)).to_have_attribute("aria-pressed","true")
                page.get_by_role("button",name="For You",exact=True).click()
                expect(page.locator(".week-planner")).to_have_count(0)
                expect(page.locator(".listing").filter(has_text="Synthetic Overnight Sport")).to_have_count(0)
                page.get_by_role("button",name="Now & later").click()
                expect(page.locator(".listing").filter(has_text="Synthetic Old Film")).to_have_count(0)
                page.locator("button[data-next-week]").first.click()
                expect(page.get_by_role("heading",name="Plan your viewing week")).to_be_visible()
                expect(page.locator(".planner-day")).to_have_count(7)
                expect(page.locator(".planner-day").first).to_contain_text("Monday 14 December 2026")
                expect(page.locator(".planner-day").first).to_contain_text("Limited schedule information for this date.")
                page.locator(".planner-day").first.get_by_role("button",name="Open day").click()
                expect(page.locator(".week-planner")).to_have_count(0)
                assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
                page.get_by_role("button",name="Today",exact=True).last.click()
                page.clock.fast_forward(5*3600*1000 + 40*60000)
                expect(page.locator(".now-item").last).to_contain_text("Synthetic Overnight Sport")
                expect(page.locator(".now-item").last).to_contain_text("01:00")
                expect(page.locator(".listing").filter(has_text="Synthetic Overnight Sport")).to_have_count(0)
                page.clock.fast_forward(90*60000)
                expect(page.locator(".now-item").first).to_contain_text("Synthetic Overnight Sport")
                expect(page.locator(".listing").filter(has_text="Synthetic Overnight Sport")).to_be_visible()
                assert not errors,errors
                print(f"PASS: {width}px magazine, grouping, overnight picks, details navigation, full category browsing, radio references, no overflow.")
                ctx.close()
            with serve(dist) as local:
                check_recovery(browser,local,dist,data,expect)
                check_seasonal(browser,local,dist,data,expect)
                check_weekday(browser,local,dist)
                check_christmas_soaps(browser,local,dist)
            browser.close()


if __name__=="__main__":
    main()
