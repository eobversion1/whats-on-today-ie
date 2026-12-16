"""Release-only expectations, independently checked on 16 December 2026.

This file neither supplies listings nor extends provider freshness. A date
absent from an evidence set says nothing about transmission on that date.
"""
from guide.quality import fresh

# Exact time and outlet checks for the 16–22 December release window.
# Times are GMT (Irish civil time in December). See release report for URLs.
# Slots are individually dated even when they coincide on adjacent days.
SLOTS = [
    # BBC One London schedule and TV Radar episode index
    ("EastEnders", "bbc-one", "soap", "16/19:30 17/19:30 21/19:30 22/19:30"),
    ("The One Show", "bbc-one", "original", "16/19:00 17/19:00 18/19:00"),
    ("The Graham Norton Show", "bbc-one", "listing", "18/22:40"),
    ("The Graham Norton Show", "bbc-one", "exclude", "21/00:50"),
    # Individually confirmed BBC One, Four and Radio 3 schedules
    ("Strictly Come Dancing: The Final", "bbc-one", "listing", "19/18:30"),
    ("Charles Dickens and the Invention of Christmas", "bbc-four", "personal", "16/21:00"),
    ("Alan Yentob: A Life at the BBC", "bbc-four", "personal", "20/20:00"),
    ("Friday Night is Music Night", "bbc-radio-3", "listing", "18/19:30"),
    ("Opera on 3", "bbc-radio-3", "listen", "19/18:00"),
    # ITV guide episode identifiers and TV Radar
    ("Emmerdale", "itv1", "soap", "18/20:00 21/20:00 22/19:30"),
    ("Coronation Street", "itv1", "soap", "18/20:30 21/20:30 22/20:00"),
    # RTÉ episode guide and What's on TV Now Ireland
    ("Fair City", "rte-one", "soap", "17/20:00 18/19:30 20/20:00"),
    ("RTÉ News: One O'Clock", "rte-one", "personal", "16/13:00 17/13:00"),
    ("RTÉ News: Six One", "rte-one", "personal", "16/18:01 17/18:01"),
    ("RTÉ News: Nine O'Clock", "rte-one", "personal", "16/21:00 17/21:00"),
    # TV Radar's Channel 5 schedule. Provider timing conflicts stay visible.
    ("5 News at Lunchtime", "5", "personal", "16/12:30 17/12:30"),
    ("5 News with Dan Walker|5 News at 5", "5", "personal", "16/17:00 17/17:00"),
    ("5 News Weekend", "5", "personal", "19/18:40 20/18:20"),
    # Where's the Match order of play. A late join cannot replace a session.
    ("Live World Darts Championship", "sky-sports-darts", "live",
     "16/12:30 16/19:00 17/12:30 17/19:00 18/12:30 18/19:00 19/12:30 19/19:00 "
     "20/12:30 20/19:00 21/12:30 21/19:00 22/12:30 22/19:00"),
    # WWE previews, Netflix Ireland and MyAEW Live & Upcoming
    ("WWE NXT", "Netflix", "live", "16/01:00"),
    ("AEW Dynamite", "MyAEW", "live", "17/01:00"),
    ("WWE Worlds Collide: Doomsday", "YouTube", "exclude", "17/01:00"),
    ("WWE SmackDown", "Netflix", "live", "19/01:00"),
    ("AEW Collision", "MyAEW", "listing", "19/22:00"),
    ("AEW Worlds End", "MyAEW", "live", "20/00:00"),
    ("WWE Raw", "Netflix", "live", "22/00:00"),
    # Sky One dated provider record. Do not treat this as a second source.
    ("New: Saturday Night Live", "sky-one", "original", "21/02:30"),
]

# Independently dated kick-offs, not broadcast starts. Test the actual
# coverage window, allowing either verified outlet for the same fixture.
FIXTURES = [
    ("Ulster", "Ospreys", "18/19:45"), ("Munster", "Scarlets", "18/19:45"),
    ("Leinster", "Glasgow Warriors", "19/17:30"), ("Connacht", "Edinburgh", "19/19:45"),
    ("49ers", "Chargers", "18/01:15"), ("Seahawks", "Eagles", "19/22:00"),
    ("Bears", "Bills", "20/01:20"), ("Ravens", "Steelers", "20/18:00"),
    ("Cowboys", "Rams", "20/21:25"), ("Lions", "Vikings", "21/01:20"),
    ("Patriots", "Chiefs", "22/01:15"),
]


def instant(slot):
    return "2026-12-"+slot.replace("/", "T")+":00Z"


def audit(rows, week, now):
    findings = []
    def check(label, slot, kind, matches):
        day = instant(slot)[:10]
        if day not in week:
            return
        views = week[day]
        def issue(reason):
            findings.append(f"{day} {slot[3:]} {label}: {reason}")
        if not matches:
            return issue("missing source or changed transmission")
        if not any(i["id"] in views["all"] for i in matches):
            return issue("absent from All Listings")
        if kind == "exclude":
            if any(i["id"] in views[k] for i in matches for k in ("headline","timeline","magazine")):
                issue("repeat or delayed broadcast promoted")
            return
        current = [i for i in matches if i["status"]=="confirmed" and fresh(i, now)]
        if not current:
            return issue("stale or ineligible evidence")
        if kind == "listen":
            if not any(i["id"] in views["headline"] and i["id"] in views["timeline"] for i in current):
                issue("listening or timeline omission")
            return
        if kind == "listing":
            return
        if kind in {"soap", "original"}:
            current = [i for i in current if i.get("providerNewFlag") is not False and
                       (i.get("broadcast")=="New" and i.get("originalDate")==day or i.get("providerNewFlag") is True)]
            if not current:
                return issue("first-run evidence missing or classified as repeat")
        if kind in {"live", "fixture"}:
            current = [i for i in current if i.get("sportKind") in {"live-event","live-labelled-event"}]
            if not current:
                return issue("live coverage unverified")
        ids = {i["id"] for i in current}
        if kind=="soap" and ids.intersection(views["headline"]+views["lead"]):
            issue("ordinary soap promoted to headline")
        if not ids.intersection(views["timeline"]):
            issue("timeline omission")
        if not ids.intersection(views["magazine"]) and not (kind=="fixture" and ids.intersection(views["headline"])):
            issue("magazine omission")
        if label in ("WWE Raw", "WWE SmackDown", "WWE NXT", "AEW Dynamite", "AEW Worlds End"):
            evening = week.get(f"2026-12-{int(slot[:2])-1:02}")
            if evening and not ids.intersection(evening["headline"]+evening["magazine"]):
                issue("previous evening omission")

    for name, outlet, kind, dates in SLOTS:
        for slot in dates.split():
            check(name, slot, kind, [r for r in rows if r.get("start")==instant(slot)
                and (r.get("channel") or r.get("platform"))==outlet and r["title"] in name.split("|")])
    for first, second, slot in FIXTURES:
        check(first+" / "+second, slot, "fixture", [i for i in rows if i.get("start") and i.get("end")
            and i["start"]<=instant(slot)<i["end"] and first in i["title"] and second in i["title"]])
    # Additional NFL games are full schedule checks, outside the compact
    # personal shortlist. Sky Sports+ can have separate concurrent streams.
    for a,b,slot in [("Browns","Giants","20/18:00"), ("Broncos","Raiders","20/21:25"),
                     ("Jaguars","Texans","20/18:00")]:
        check(a+" / "+b,slot,"listing",[i for i in rows if i.get("start") and i.get("end")
              and i["start"]<=instant(slot)<i["end"] and a in i["title"] and b in i["title"]
              and i.get("sportKind") in {"live-event","live-labelled-event"}])
    check("RedZone", "20/17:30", "fixture", [i for i in rows if i.get("start")==instant("20/17:30")
          and i.get("channel") in {"sky-sports-mix","sky-sports-nfl"} and "RedZone" in i["title"]])
    return findings
