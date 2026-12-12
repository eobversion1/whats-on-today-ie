"""Conservative cross-feed matches. No new listings or network calls."""
import json
import re
from collections import defaultdict
from pathlib import Path
from urllib.parse import urlsplit

from .config import DUBLIN, key
from .model import utc
from .quality import fresh


def evidence(row):
    # Keep both the searchable source title and the old watchlist key.
    return {k: row[k] for k in ("source", "url", "id", "title", "start", "end", "endConfidence",
                                "verifiedAt", "market", "access", "broadcast", "maxAgeHours", "episodeId", "programmeId", "skyEventId")
            if k in row}


def same_programme(sky, tv):
    """Only use a TVmaze episode slug to corroborate identity, never to supply copy."""
    theatre = sky.get("channel") == "sky-arts" and tv.get("title") == "National Theatre Live"
    if (sky.get("source") != "sky-epg-authorised" or not sky.get("programmeId")
            or tv.get("source") not in {"tvmaze-ie", "tvmaze-gb"}
            or sky.get("endConfidence") != "confirmed" or not sky.get("end")
            or sky["end"] != tv.get("end") or sky["channel"] != tv["channel"]
            or sky["start"] != tv.get("start") or sky["date"] != tv.get("date")
            or sky["market"] != tv["market"] and not (
                sky["market"] == "IE" and sky.get("scheduleRegion") == "IE" and tv["market"] == "GB"
                and sky["channel"] in {"channel-4", "bbc-four", "sky-arts"} and (sky.get("episodeNumber") or theatre))
            or sky["category"] not in {"TV", "News"} or tv["category"] not in {"TV", "News"}
            or any(sky.get(k) and tv.get(k) and sky[k] != tv[k]
                   for k in ("episodeId", "season", "episodeNumber", "eventId", "releaseYear"))):
        return False
    url = urlsplit(tv.get("url") or "")
    match = re.fullmatch(r"/episodes/(\d+)/([a-z0-9-]+)/?", url.path)
    if (url.hostname != "www.tvmaze.com" or not match or tv.get("episodeId") != "tvmaze:"+match[1]):
        return False
    slug = match[2]
    numbers = re.search(r"-(\d+)x(\d+)-", slug)
    if numbers and any(row.get(k) and row[k] != int(numbers[i]) for row in (tv, sky)
                       for k, i in (("season", 1), ("episodeNumber", 2))):
        return False
    title = key(re.sub(r"^New:\s*", "", sky["title"], flags=re.I))
    series = key(tv["title"])
    channel = sky["channel"]
    # Fixed outlet aliases. Never treat a generic news programme as a bulletin.
    if channel == "5" and title == "5 news with dan walker" and series == "5 news at 5":
        return (utc(sky["start"]).astimezone(DUBLIN).strftime("%H:%M") == "17:00"
                and slug.startswith("5-news-at-5-"+sky["date"]+"-"))
    if channel == "itv1" and series == "capital jingle bell ball":
        return title == "capital s jingle bell ball "+sky["date"][:4] and sky["date"] in slug
    # A named play is a stronger key than the umbrella strand alone.
    if theatre and numbers and slug.startswith("national-theatre-live-"):
        play = key(slug[numbers.end():])
        return (len(play) >= 5 and not play.startswith("episode ")
                and title.removesuffix(" new") == play + " national theatre live")
    if not numbers or not sky.get("episodeNumber") or not sky.get("season") and channel != "bbc-four":
        return False
    # This unmarked cut-off needs the full series slug and matching S/E.
    if channel == "channel-4" and title == "grand designs house of":
        return (series == "grand designs house of the year" and sky.get("seriesId") is not None
                and sky["season"] == tv.get("season") and slug.startswith("grand-designs-house-of-the-year-"))
    if (sky.get("season") and title == series) or (channel == "tg4" and (title, series) == ("7la", "7 la")):
        return True
    if channel == "5" and (title, series) == ("reuben owen life in the dales", "reuben life in the dales"):
        return True
    if channel == "bbc-four" and series == "the read":
        return title == key(slug[numbers.end():]) and "the read" in title
    # Explicit truncation needs a substantial, whole-word prefix AND agreeing
    # season and episode. An unmarked short title is not enough.
    return (sky["title"].endswith(("...", "…")) and len(title.split()) >= 3
            and series.startswith(title+" ") and sky.get("season") and sky["season"] == tv.get("season"))


def reconcile_tv(rows):
    slots = defaultdict(list)
    for row in rows:
        if row.get("start") and row.get("channel"):
            slots[(row["channel"], row["start"])].append(row)
    merged, removed = {}, set()
    for group in slots.values():
        if len(group) != 2 or any(r.get("stale") or r.get("publicationEligible") is False
                                or r["status"] != "confirmed" or r.get("alternatives")
                                or r.get("corroboration") for r in group):
            continue
        sky, tv = sorted(group, key=lambda r: r["source"] != "sky-epg-authorised")
        if (not same_programme(sky, tv) or sky.get("creditsVerifiedAt")
                or tv.get("creditsVerifiedAt") and tv["market"] != sky["market"]
                or any(key(r.get("broadcast") or "") in {"repeat", "replay", "rerun"} for r in group)):
            continue
        item = {**sky, "episodeId": tv["episodeId"], "corroboration": [evidence(tv)]}
        if tv.get("creditsVerifiedAt"):
            # This is the same episode, channel, market, date and slot only.
            for field in ("creditsVerifiedAt", "hosts", "guests", "performers", "musicalGuests"):
                if field in tv:
                    item[field] = tv[field]
        if sky["title"].endswith(("...", "…")) or (
                sky["channel"] == "channel-4" and key(tv["title"]) == "grand designs house of the year"):
            item["title"] = tv["title"]
            item["sourceTitle"] = sky["title"]
        if tv["category"] == "News":
            item["category"] = "News"
        for field in ("genres", "externalRating", "releaseYear", "imdbId", "season", "episodeNumber"):
            if tv["market"] == sky["market"] and tv.get(field) and not item.get(field):
                item[field] = tv[field]
        merged[sky["id"]] = item
        removed.add(tv["id"])
    return [merged.get(row["id"], row) for row in rows if row["id"] not in removed]


def reviewed_slots(rows, now):
    """Apply short-lived, manually checked facts only to unchanged disputed pairs."""
    reviews = json.loads(Path(__file__).with_name("schedule_reviews.json").read_text(encoding="utf-8"))
    changes, removed = {}, set()
    for fact in reviews:
        if not 0 <= (now - utc(fact["checked"])).total_seconds() <= 36 * 3600:
            continue
        slot = [r for r in rows if r.get("channel") == fact["channel"] and r.get("start") == fact["start"]]
        if len(slot) != 2 or any(r["date"] != fact["date"] or r["status"] != "confirmed" or not fresh(r, now)
                                 or r.get("alternatives")
                                 or r.get("corroboration") or key(r.get("broadcast") or "") in {"repeat", "replay", "rerun"} for r in slot):
            continue
        if "correct" in fact:
            row, other = sorted(slot, key=lambda r: r.get("episodeId") != fact["correct"])
            if (any(r["source"] != "tvmaze-gb" or r["market"] != "GB" or r["category"] != "TV" for r in slot)
                    or row.get("episodeId") != fact["correct"] or row["title"] != fact["title"]
                    or other.get("episodeId") != fact["otherEpisode"] or other["title"] != fact["otherTitle"]
                    or row.get("endConfidence") != "estimated"
                    or any(r.get("channel") == fact["channel"] and r.get("start")
                           and r["start"] < fact["newEnd"] and (r["start"] >= fact["newStart"]
                           or (r.get("end") or "") > fact["newStart"]) for r in rows)):
                continue
            # The London schedule does not establish a Northern Ireland transmission.
            changes[row["id"]] = {**row, "start": fact["newStart"], "end": fact["newEnd"],
                                  "endConfidence": "confirmed", "source": "verified", "url": fact["url"],
                                  "verifiedAt": fact["checked"], "maxAgeHours": 36,
                                  "changeNote": "BBC One London schedule differs from the original TVmaze time.",
                                  "originalStart": row["start"], "corroboration": [evidence(row)]}
            continue
        sky, other = sorted(slot, key=lambda r: r["source"] != "sky-epg-authorised")
        if (sky["source"] != "sky-epg-authorised" or sky.get("scheduleRegion") != "IE" or sky["market"] != "IE"
                or sky["title"] != fact["short"] or sky.get("programmeId") != fact["programmeId"]
                or sky.get("endConfidence") != "confirmed" or sky.get("episodeNumber") or sky.get("season")
                or sky.get("episodeId") or sky.get("eventId") or other.get("url") != fact["url"]
                or any(r.get("end") != fact["end"] for r in slot)):
            continue
        if "teams" in fact:
            if (other["source"] != "verified" or other["market"] != "IE" or sky["category"] != "Sport"
                    or other["category"] != "Sport" or not other.get("rightsUrl")
                    or other.get("competition") != "United Rugby Championship" or other.get("teams") != fact["teams"]
                    or other.get("sportKind") != "live-event" or sky.get("sportKind") != "other"
                    or sky.get("teams") or sky.get("competition") or sky.get("fixtureStart")
                    or other.get("endConfidence") != "confirmed"
                    or not fact["start"] <= (other.get("fixtureStart") or "") < fact["end"]):
                continue
            # The EPG corroborates the coverage slot only, never the kick-off or rights.
            changes[other["id"]] = {**other, "corroboration": [evidence(sky)]}
            removed.add(sky["id"])
        elif (other["source"] == "tvmaze-gb" and other["market"] == "GB" and other.get("episodeId") == fact["episodeId"]
              and other["title"] == fact["title"] and other.get("season") == 1 and not other.get("episodeNumber")
              and sky["category"] == other["category"] == "TV"):
            changes[sky["id"]] = {**sky, "sourceTitle": sky["title"], "title": other["title"],
                                  "episodeId": other["episodeId"], "corroboration": [evidence(other)]}
            removed.add(other["id"])
    result = [changes.get(r["id"], r) for r in rows if r["id"] not in removed]
    if any("originalStart" in row for row in changes.values()):
        result.sort(key=lambda r: (r["date"], r.get("start") or "", r["title"]))
    return result
