"""Frozen Monday acceptance gate. Only synthetic listings and local assets."""
from datetime import datetime, timedelta, UTC
import json

from guide.model import listing
from guide.refresh import published_snapshot
from scripts.publication_policy import check_public

NOW = datetime(2026, 12, 14, 16, tzinfo=UTC)
DAY = NOW.date().isoformat()
URL = "https://example.test/guide"
PREFS = {"favouriteTV": ["Monday Entertainment", "Irish Premiere"], "radio": True}


def fixture():
    rows = {}

    def add(name, title, category, channel, time, duration=30, **fields):
        instant = datetime.fromisoformat(f"{DAY}T{time}:00Z")
        if name == "tomorrow":
            instant += timedelta(days=1)
        if duration:
            fields.update(end=(instant + timedelta(minutes=duration)).isoformat(), endConfidence="confirmed")
        source, url = "verified", URL
        if channel == "sky-sports-darts":
            source, url = "sky-epg-authorised", "https://awk.epgsky.com/hawk/linear/schedule/20261214/3835"
        rows[name] = listing(title, category, source, url, start=instant.isoformat(),
                             channel=channel, verifiedAt=NOW.isoformat(), **fields)

    # Reused programme IDs must not conflate distinct bulletin slots.
    for name, title, channel, time in [
        ("one", "RTÉ News: One O'Clock", "rte-one", "13:00"),
        ("six", "RTÉ News: Six One", "rte-one", "18:01"),
        ("nine", "RTÉ News: Nine O’Clock", "rte-one", "21:00"),
        ("bbc1", "BBC News at One including BBC Newsline", "bbc-one-ni", "13:00"),
        ("bbc6", "BBC News", "bbc-one-ni", "18:00"),
        ("bbc10", "BBC News and Weather", "bbc-one", "22:00"),
        ("itv1", "ITV Lunchtime News", "itv1", "13:30"),
        ("itv6", "ITV Evening News", "itv1", "18:30"),
        ("itv10", "ITV News at Ten", "itv1", "22:00"),
        ("four", "Channel 4 News", "channel-4", "19:00"),
        ("five", "5 News with Dan Walker", "5", "17:00"),
        ("virgin", "News at 5.30", "vm-one", "17:30"),
        ("nuacht", "Nuacht TG4", "tg4", "19:00"),
    ]:
        add(name, title, "TV", channel, time, programmeId="series:" + channel)
    add("rolling", "BBC News", "TV", "bbc-one-ni", "02:00")
    add("overnight-news", "Nuacht TG4", "TV", "tg4", "02:00")
    add("simulcast", "Six One News", "News", "rte-news", "18:01")
    add("east", "EastEnders", "TV", "bbc-one", "19:30", originalDate=DAY)
    add("emmerdale", "Emmerdale", "Soaps", "itv1", "20:00", broadcast="New", originalDate=DAY)
    add("emmerdale-repeat", "Emmerdale", "TV", "itv1", "15:00", providerNewFlag=False)
    add("corrie", "Coronation Street", "Soaps", "itv1", "20:30", broadcast="New", originalDate=DAY)
    add("fair", "Fair City", "Soaps", "rte-one", "20:00", broadcast="New")
    add("other", "EastEnders", "Soaps", "rte-one", "19:30", broadcast="New")
    add("repeat", "Coronation Street", "Soaps", "itv1", "21:30", providerNewFlag=False)
    add("omnibus", "Fair City Omnibus", "Soaps", "rte-one", "14:00", broadcast="Repeat")
    for name, title, time in [
        ("afternoon", "Live World Championship Darts", "12:30"),
        ("evening", "Live PDC World Darts Championship", "19:00"),
        ("replay", "World Darts Championship", "08:00"),
        ("highlights", "Live World Darts Championship Hlts", "16:00"),
        ("archive", "Live World Darts Championship Archive", "17:00"),
    ]:
        duration = 180 if name in {"afternoon", "evening", "replay"} else 30
        add(name, title, "Sport", "sky-sports-darts", time, duration, programmeId="sky:championship",
            broadcast="Full-length replay" if name == "replay" else None)
    for name, title, time, minutes in [
        ("raw", "WWE Raw – Perth", "11:00", None),
        ("aew", "AEW Dynamite", "01:00", 120),
        ("tomorrow", "WWE Raw: John Cena Classic", "01:00", None),
    ]:
        add(name, title, "Sport", None, time, minutes, market="IE", competition=title[:3],
            platform="Netflix" if title.startswith("WWE") else "MyAEW", eventId=name,
            broadcast="Live", timeKind="Coverage starts", rightsUrl=URL)
    add("show", "Monday Entertainment", "TV", "rte2", "21:00", broadcast="New")
    add("radio", "Marty in the Morning", "Radio", "rte-lyric", "07:00", 180)
    add("night", "Through the Night", "Radio", "bbc-radio-3", "00:30", 330)
    add("film", "Scannán: Once Upon a Time in Hollywood", "Films", "tg4", "21:30", 160)
    add("arthur", "Arthur Christmas", "Films", "channel-4", "16:30", 90)
    add("arthur-specialist", "Arthur Christmas", "Films", "film4", "18:00", 90)
    add("chicken", "Chicken Run", "Films", "film4", "18:30", 90)
    add("sherlock", "The Adventures of Sherlock Holmes", "TV", "vm-four", "18:00", 60)
    add("ghost", "Ghostbusters (1984)", "Films", "film4", "20:30", 110)
    for name, label in [("release", "Premiere"), ("library", "Catalogue")]:
        rows[name] = listing("Irish Premiere", "Streaming", "verified", URL, day=DAY, market="IE",
                             platform="Netflix", rightsUrl=URL, mediaType="tv", broadcast=label,
                             episodeId=name, verifiedAt=NOW.isoformat())
    # Reproduce the actual V350 conflict: verified new episodes matched
    # by same-slot Sky rows with false provider flags.
    for name in ("emmerdale", "corrie"):
        r = rows[name]
        rows[name + "-sky"] = listing(r["title"], "Soaps", "sky-epg-authorised",
            "https://awk.epgsky.com/hawk/linear/schedule/20261214/6504",
            channel="itv1", start=r["start"], end=r["end"], endConfidence="confirmed",
            verifiedAt=NOW.isoformat(), providerNewFlag=False, providerNewLabel=False,
            publicationEligible=True)
    units = {source: dict(source=source, day=None, attemptedAt=NOW.isoformat(), succeededAt=NOW.isoformat(),
                          rows=[r for r in rows.values() if r["source"] == source])
             for source in {r["source"] for r in rows.values()}}
    data = published_snapshot(units, NOW, NOW.date(), NOW.date() + timedelta(days=1))
    data["distribution"] = "public"
    check_public(data)
    return rows, data


# Run only in the browser fixture. Probe the actual release module with the
# source catalogue so failures identify the first missing stage, without
# exposing a diagnostic interface or user data in the shipped app.
TRACE = """async ({data, prefs, day}) => {
  const url = new URL(document.querySelector('script[type=module]').src);
  url.pathname = url.pathname.replace(/app[.]js$/, 'logic.js');
  const g = await import(url);
  const read = async name => (await fetch('./data/'+name+'.json')).json();
  const profile = await read('public-defaults');
  const catalogue = Object.fromEntries(Object.entries(await read('editorial')).map(([k,v])=>[g.normalize(k),v]));
  const p = g.makePreferences(prefs), now = new Date();
  const rows = data.listings.map(g.canonicalEditorialItem).map(i=>({...i,
    following:g.followMatch(i,profile,p), editorial:g.editorialMatch(i,profile,p,catalogue)}));
  const curated = g.curatedBroadcasts(rows.filter(i=>!g.editorialReplay(i)),p,now);
  const edition = g.editorialEdition(rows.filter(i=>i.category!=='Streaming'),day,now,p,true);
  const ids = list => list.filter(Boolean).map(i=>i.id);
  return {categories:Object.fromEntries(rows.map(i=>[i.id,i.category])),
    curated:ids(curated), relevant:ids(curated.filter(i=>g.personalRelevant(i,p))),
    edition:ids([edition.lead,...edition.sections.flatMap(s=>s.items),...g.overnightWrestling(rows,day,now,p)])};
}"""


def check_weekday(browser, url, dist):
    rows, data = fixture()
    (dist / "data/schedule.json").write_text(json.dumps(data))
    published = {i["id"]: i for i in data["listings"]}
    groups = {
        ("News", "Regular news bulletins"): "one six nine five",
        ("Soaps", "Television highlights"): "east emmerdale corrie fair",
        ("Sport", "PDC World Darts Championship"): "afternoon evening",
        ("Sport", "WWE & AEW"): "raw aew tomorrow",
        ("Films", "Films worth watching"): "film chicken",
        ("TV", None): "show",
        ("Radio", None): "radio night",
    }
    for width in (1280, 390):
        ctx = browser.new_context(viewport={"width": width, "height": 844}, is_mobile=width < 600,
                                  has_touch=width < 600, timezone_id="America/Chicago", service_workers="block")
        page = ctx.new_page()
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.clock.set_fixed_time(NOW)
        page.add_init_script(f"localStorage.setItem('wot-ie-preferences-v1',{json.dumps(json.dumps(PREFS))})")
        page.goto(url)
        page.locator("#timeline").wait_for(timeout=5000)
        trace = page.evaluate(TRACE, dict(data=data, prefs=PREFS, day=DAY))
        for (category, section), names in groups.items():
            for name in names.split():
                assert name in rows, f"source missing: {name}"
                uid = rows[name]["id"]
                assert uid in published, f"source reconciliation lost {name}"
                assert trace["categories"][uid] == category, f"classification: {name}"
                if category == "Sport":
                    assert published[uid]["sportKind"] in {"live-labelled-event", "live-event"}, f"sport classification: {name}"
                assert uid in trace["curated"], f"reader reconciliation: {name}"
                assert uid in trace["relevant"], f"personal filtering: {name}"
                assert uid in trace["edition"], f"edition selection: {name}"
                card = page.locator(f'.magazine [data-open="{uid}"], #cover-slot [data-open="{uid}"]')
                if section:
                    card = page.locator(".magazine .edition-section").filter(has_text=section).locator(f'[data-open="{uid}"]')
                assert card.first.is_visible(), f"magazine rendering: {name} in {section}"
                row = page.locator(f'#timeline #item-{uid}')
                if name == "tomorrow":
                    assert not row.count() and card.first.get_attribute("data-open-date") == "2026-12-15"
                    continue
                assert row.count() == 1 and row.is_visible(), f"timeline rendering: {name}"
                if name in {"raw", "aew", "afternoon", "one", "radio"}:
                    for element in (card.first, row):
                        assert "elapsed-pick" in element.get_attribute("class"), f"elapsed rendering: {name}"
                    assert ("Start passed" if name == "raw" else "Finished") in card.first.inner_text()
                    if name == "raw":
                        assert "Scheduled live" in row.locator(".row-outlet").inner_text()
                        assert "Start passed · end unknown" in row.inner_text()
                        assert "On now" not in row.inner_text()
        assert not page.get_by_role("heading", name="Soaps you follow", exact=True).count()
        for name in ("arthur", "chicken", "ghost"):
            assert page.locator('#timeline #item-' + rows[name]["id"]).is_visible(), f"detailed film: {name}"
        for name in "rolling overnight-news simulcast other repeat emmerdale-repeat omnibus archive highlights replay library bbc1 bbc6 bbc10 itv1 itv6 itv10 four virgin nuacht sherlock arthur-specialist".split():
            uid = rows[name]["id"]
            assert uid in published, f"negative control missing: {name}"
            assert not page.locator(f'[data-open="{uid}"], #item-{uid}').count(), f"unexpected recommendation: {name}"
        assert page.locator('#streaming-releases #item-' + rows["release"]["id"]).is_visible()
        picks = page.locator(".tonight-item").evaluate_all("els=>els.map(e=>e.dataset.open)")
        for name in ("film", "show", "five"):
            assert rows[name]["id"] in picks, f"headline missing: {name}"
        for name in ("arthur", "chicken", "ghost", "evening", "raw", "east", "emmerdale", "corrie", "fair", "bbc1", "bbc6", "bbc10", "itv1", "itv6", "itv10", "four", "virgin", "nuacht"):
            assert rows[name]["id"] not in picks, f"unexpected headline: {name}"
        for selector in ("#cover-slot", "#now-next", ".tonight-overview"):
            assert not page.locator(selector + f' [data-open="{rows["chicken"]["id"]}"]').count(), f"secondary film promoted: {selector}"
        assert page.locator(".tonight-panel").count() == 2
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        page.locator('[data-view="All Listings"]').first.click()
        for name in "bbc1 bbc6 bbc10 itv1 itv6 itv10 four virgin nuacht sherlock chicken replay highlights archive repeat emmerdale-repeat omnibus arthur arthur-specialist".split():
            assert page.locator('#item-' + rows[name]["id"]).count() == 1, f"All Listings missing: {name}"
        page.locator('[data-view="For You"]').first.click()
        page.locator('[data-date="tomorrow"]').first.click()
        assert page.locator('#timeline #item-' + rows["tomorrow"]["id"]).is_visible()
        assert not errors, errors
        ctx.close()
        print(f"PASS: {width}px quiet Monday source, selection, magazine, timeline and overnight continuity.")
