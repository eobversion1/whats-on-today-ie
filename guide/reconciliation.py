"""Conservative cross-feed matches. No new listings or network calls."""
import json
import re
from collections import defaultdict
from datetime import timedelta
from pathlib import Path
from urllib.parse import urlsplit

from .config import DUBLIN, key
from .model import utc
from .quality import fresh


def evidence(row):
    # Keep both the searchable source title and the old watchlist key.
    return {k: row[k] for k in ("source", "url", "id", "title", "start", "end", "endConfidence",
                                "verifiedAt", "market", "access", "broadcast", "maxAgeHours", "episodeId", "programmeId", "skyEventId",
                                "season", "episodeNumber")
            if k in row}


def numbered_transmission(sky, tv, slug, numbers):
    """Match a named episode or an explicitly new Sky One transmission.

    The caller checks both boundaries and the TVmaze episode URL and ID.
    No season conversions, shortened subjects or inferred premiere flags.
    """
    if (not numbers or sky.get("providerNewFlag") is not True or not sky.get("seriesId") or not sky.get("skyEventId")
            or tv.get("originalDate") != sky["date"] or tv.get("broadcast") != "New"
            or tv.get("category") != "TV" or sky.get("category") != "TV"
            or any(type(sky.get(k)) is not int or sky[k] <= 0 or type(tv.get(k)) is not int
                   or sky[k] != tv[k] for k in ("season", "episodeNumber"))):
        return False
    series = key(tv["title"])
    # TVmaze elides possessive apostrophes in its URL slugs.
    if not series or key(slug[:numbers.start()]) != key(re.sub("['’]", "", tv["title"])):
        return False
    subject = key(slug[numbers.end():])
    if not subject:
        return False
    if sky["market"] == tv["market"]:
        head, sep, tail = re.sub(r"^New:\s*", "", sky["title"], flags=re.I).partition(":")
        return bool(sep and key(head) == series and key(tail) == subject and len(subject) >= 5
                    and not subject.startswith("episode ") and not tail.endswith(("...", "…")))
    # An IE/GB simulcast corroborates episode identity only. Keep the IE
    # access, source title and transmission. Never move the earlier airing.
    return (sky["channel"] == "sky-one" and sky.get("skyServiceId") == "3082"
            and sky.get("scheduleRegion") == sky["market"] == "IE"
            and tv["market"] == "GB" and tv["source"] == "tvmaze-gb"
            and sky.get("providerNewLabel") is True
            and sky["title"].startswith("New: ") and key(sky["title"][5:]) == series)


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
                and sky["channel"] in {"channel-4", "bbc-four", "sky-arts", "sky-one"} and (sky.get("episodeNumber") or theatre))
            or sky["category"] not in {"TV", "News"} or tv["category"] not in {"TV", "News"}
            or any(sky.get(k) and tv.get(k) and sky[k] != tv[k]
                   for k in ("episodeId", "episodeNumber", "eventId", "releaseYear"))):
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
    if channel == "sky-one" and sky["market"] != tv["market"]:
        return numbered_transmission(sky, tv, slug, numbers)
    if sky.get("season") and tv.get("season") and sky["season"] != tv["season"]:
        # ITV's series number and TVmaze's calendar year are separate schemes.
        prefix = "tonight-" + sky["date"] + "-"
        subject = key(slug[len(prefix):])
        return (channel == "itv1" and series == "tonight" and sky["market"] == tv["market"] == "GB"
                and tv.get("originalDate") == sky["date"] and tv["season"] == int(sky["date"][:4])
                and not tv.get("episodeNumber") and sky.get("seriesId") and sky.get("episodeNumber")
                and slug.startswith(prefix) and len(subject.split()) >= 4 and title == subject + " tonight")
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
    if numbered_transmission(sky, tv, slug, numbers):
        return True
    # A seasonal episode can have a more specific broadcaster title than
    # the series name. Require both providers' explicit S/E, the exact
    # series slug, a specific Christmas-special slug and the same market.
    subject = key(slug[numbers.end():])
    if (sky["market"] == tv["market"] and sky.get("seriesId")
            and all(type(row.get(field)) is int and row[field] > 0
                    for row in (sky, tv) for field in ("season", "episodeNumber"))
            and sky["season"] == tv["season"] and sky["episodeNumber"] == tv["episodeNumber"]
            and title == series + " christmas special" and key(slug[:numbers.start()]) == series
            and (subject == "christmas special" or subject.startswith("christmas special "))):
        return True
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


def amended_films(rows, now):
    """Two overlapping service days can carry different revisions of one film."""
    groups = defaultdict(list)
    for row in rows:
        identity = tuple(row.get(k) for k in ("skyServiceId", "skyEventId", "programmeId", "channel",
                                               "market", "scheduleRegion", "title", "date"))
        if row.get("source") == "sky-epg-authorised" and row.get("category") == "Films" and all(identity):
            groups[identity].append(row)
    changes, removed = {}, set()
    for pair in groups.values():
        if len(pair) != 2 or any(r["status"] != "confirmed" or not r.get("verifiedAt") or not fresh(r, now)
                                 or r.get("endConfidence") != "confirmed" or not r.get("end") or not r.get("start")
                                 or r.get("alternatives") or r.get("corroboration") for r in pair):
            continue
        old, new = sorted(pair, key=lambda r: utc(r["verifiedAt"]))
        day = utc(new["start"]).astimezone(DUBLIN).date()
        pages = {f"https://awk.epgsky.com/hawk/linear/schedule/{day + timedelta(days=n):%Y%m%d}/{new['skyServiceId']}"
                 for n in (0, 1)}
        shift = utc(new["start"]) - utc(old["start"])
        if ({r.get("url") for r in pair} != pages or utc(old["verifiedAt"]) == utc(new["verifiedAt"])
                or any(old.get(k) != new.get(k) for k in ("episodeId", "season", "episodeNumber", "releaseYear",
                                                          "seriesId", "broadcast", "eventId"))
                or not timedelta(0) < abs(shift) <= timedelta(hours=1)
                or shift != utc(new["end"]) - utc(old["end"])
                or max(utc(r["start"]) for r in pair) >= min(utc(r["end"]) for r in pair)):
            continue
        changes[new["id"]] = {**new, "corroboration": [evidence(old)], "originalStart": old["start"],
                              "changeNote": "Overlapping listings for the same film event. Using the newer schedule."}
        removed.add(old["id"])
    return [changes.get(r["id"], r) for r in rows if r["id"] not in removed]


def amended_overnight_sport(rows, now):
    """Resolve an exact non-live Sky event revision only with next-day continuity.

    This is not a sporting-session deduplicator. Require two fresh revisions of
    the same service/event/programme from consecutive schedule pages and a
    separate confirmed successor on the next-day page. Keep all other rows.
    """
    groups = defaultdict(list)
    by_channel = defaultdict(list)
    for row in rows:
        for offer in (row, *row.get("alternatives", [])):
            if (offer.get("channel") and offer.get("start") and offer.get("end")
                    and offer.get("status", "confirmed") == "confirmed"
                    and offer.get("endConfidence") == "confirmed" and fresh(offer, now)):
                by_channel[offer["channel"]].append(offer)
        identity = tuple(row.get(k) for k in ("skyServiceId", "skyEventId", "programmeId",
                                              "channel", "market", "scheduleRegion", "title", "date"))
        if row.get("source") == "sky-epg-authorised" and row.get("category") == "Sport" and all(identity):
            groups[identity].append(row)
    changes, removed = {}, set()
    for pair in groups.values():
        if len(pair) != 2 or any(
                r.get("status") != "confirmed" or not r.get("verifiedAt") or not fresh(r, now)
                or r.get("endConfidence") != "confirmed" or not r.get("start") or not r.get("end")
                or r.get("sportKind") != "other" or r.get("eventId") or r.get("fixtureStart")
                or r.get("alternatives") or r.get("corroboration") or r.get("teams")
                or r.get("competition") or r.get("rightsUrl") or r.get("creditsVerifiedAt")
                or r.get("broadcast") in {"Live", "New"} or r.get("providerNewFlag") is True
                or r.get("providerNewLabel") is True for r in pair):
            continue
        if any(pair[0].get(k) != pair[1].get(k) for k in
               ("episodeId", "season", "episodeNumber", "seriesId", "releaseYear",
                "broadcast", "access", "providerNewFlag", "providerNewLabel", "timeKind")):
            continue
        day = utc(pair[0]["start"]).astimezone(DUBLIN).date()
        next_day = day + timedelta(days=1)
        prefix = "https://awk.epgsky.com/hawk/linear/schedule/"
        old_page = f"{prefix}{day:%Y%m%d}/{pair[0]['skyServiceId']}"
        next_page = f"{prefix}{next_day:%Y%m%d}/{pair[0]['skyServiceId']}"
        if {r.get("url") for r in pair} != {old_page, next_page}:
            continue
        old, selected = sorted(pair, key=lambda r: r["url"] != old_page)
        start, end = utc(selected["start"]), utc(selected["end"])
        old_start, old_end = utc(old["start"]), utc(old["end"])
        shift = start - old_start
        if (utc(selected["verifiedAt"]) < utc(old["verifiedAt"])
                or not timedelta(0) < abs(shift) <= timedelta(minutes=30)
                or shift != end - old_end or max(start, old_start) >= min(end, old_end)
                or old_end.astimezone(DUBLIN).date() != next_day
                or end.astimezone(DUBLIN).date() != next_day):
            continue
        others = [r for r in by_channel[selected["channel"]]
                  if r.get("id") not in {old["id"], selected["id"]}]
        successors = [r for r in others if r.get("source") == selected["source"]
                      and r.get("url") == next_page and r.get("skyServiceId") == selected["skyServiceId"]
                      and r.get("market") == selected["market"] and r.get("scheduleRegion") == selected["scheduleRegion"]
                      and r.get("skyEventId") and r["skyEventId"] != selected["skyEventId"]
                      and r.get("programmeId") and r["programmeId"] != selected["programmeId"]
                      and r.get("verifiedAt") == selected["verifiedAt"] and utc(r["start"]) == end]
        if len(successors) != 1 or any(utc(r["start"]) < end and utc(r["end"]) > start for r in others):
            continue
        changes[selected["id"]] = {**selected, "corroboration": [evidence(old)], "originalStart": old["start"],
                                   "changeNote": "Overnight event schedule revised; next-day schedule confirms continuity."}
        removed.add(old["id"])
    return [changes.get(r["id"], r) for r in rows if r["id"] not in removed]


def recurring_edition(sky, tv, group, regional, now):
    """Match a dated subject or a named simulcast, never numbering alone."""
    if (not now or sky.get("source") != "sky-epg-authorised" or tv.get("source") != "tvmaze-gb"
            or tv.get("market") != "GB" or tv.get("originalDate") != sky.get("date")
            or tv.get("broadcast") != "New" or tv.get("endConfidence") != "estimated"
            or sky.get("endConfidence") != "confirmed" or not sky.get("skyEventId")
            or not sky.get("programmeId") or not sky.get("end") or utc(sky["end"]) <= now
            or sky["end"] != tv.get("end") or sky.get("broadcast") or sky.get("episodeId")
            or any(r.get("category") != "TV" or r.get("date") != sky["date"]
                   or not fresh(r, now) or r.get("creditsVerifiedAt") or r.get("eventId")
                   for r in group)):
        return False
    url = re.fullmatch(r"https://www[.]tvmaze[.]com/episodes/([0-9]+)/([a-z0-9-]+)", tv.get("url", ""))
    if not url or tv.get("episodeId") != "tvmaze:" + url[1]:
        return False
    slug, day = url[2], sky["date"]
    if (sky["channel"] == "channel-4" and sky.get("skyServiceId") == "1250"
            and sky.get("market") == sky.get("scheduleRegion") == "IE"
            and sky["title"] == "Countdown: Champion of Champions"
            and tv["title"] == "Countdown: Championship of Champions"
            and not sky.get("season") and not sky.get("episodeNumber")
            and type(tv.get("episodeNumber")) is int and tv["episodeNumber"] > 0
            and slug == f"countdown-championship-of-champions-{day}-episode-{tv['episodeNumber']}"):
        # Require a second regional observation of the exact Sky programme.
        if len(regional) != 1:
            return False
        peer = regional[0]
        return (peer.get("source") == sky["source"] and peer.get("skyServiceId") == "1246"
                and peer.get("scheduleRegion") == "NI" and peer.get("status") == "confirmed"
                and fresh(peer, now) and not peer.get("broadcast")
                and all(peer.get(k) == sky.get(k) for k in ("programmeId", "title", "end",
                         "endConfidence", "date", "providerNewFlag", "providerNewLabel")))
    # Only a complete and distinctive subject in the dated episode slug
    # and Sky title can override a numbering difference. Retain both schemes.
    if (sky.get("market") != "GB" or sky.get("scheduleRegion") != "GB-LONDON"
            or not sky.get("seriesId") or tv.get("season") != int(day[:4])):
        return False
    strands = {("bbc-one", "3000", "Songs of Praise"): ("songs-of-praise", "Songs of Praise: ", ""),
               ("itv1", "6504", "True Crime Presents"): ("true-crime-presents", "New: ", " True Crime Presents")}
    rule = strands.get((sky["channel"], sky.get("skyServiceId"), tv["title"]))
    if not rule:
        return False
    series, prefix, suffix = rule
    stem = f"{series}-{day}-"
    subject = key(slug[len(stem):])
    title = sky["title"]
    return (slug.startswith(stem) and len(subject.split()) >= 3 and not subject.startswith("episode ")
            and title.startswith(prefix) and title.endswith(suffix)
            and not title.endswith(("...", "…")) and key(title.removeprefix(prefix).removesuffix(suffix)) == subject)


def reconcile_tv(rows, now=None):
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
        if recurring_edition(sky, tv, group, slots.get(("channel-4-ni", sky["start"]), []), now):
            # Preserve the outlet, timing, access, repeat flags and primary
            # identity. A supporting record is not proof of first run.
            merged[sky["id"]] = {**sky, "corroboration": [evidence(tv)]}
            removed.add(tv["id"])
            continue
        if (not same_programme(sky, tv) or sky.get("creditsVerifiedAt")
                or tv.get("creditsVerifiedAt") and tv["market"] != sky["market"]
                or any(key(r.get("broadcast") or "") in {"repeat", "replay", "rerun"} for r in group)):
            continue
        item = {**sky, "episodeId": tv["episodeId"], "corroboration": [evidence(tv)]}
        if sky.get("season") and tv.get("season") and sky["season"] != tv["season"]:
            item["changeNote"] = "Series number from the channel schedule. TVmaze groups this edition by year."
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


# Banijay identifies these two 1 January extras as iPlayer exclusives.
# Match before title grouping, including rows restored from provider caches.
# BBC One's 21:05 transmission is Uncloaked, not either special.
_IPLAYER_EXTRAS = {
    "tvmaze:3859503": "https://www.tvmaze.com/episodes/3859503/the-traitors-s05-special-traitor-or-faithful-claudia-decides",
    "tvmaze:3859504": "https://www.tvmaze.com/episodes/3859504/the-traitors-s05-special-the-traitors-the-recruitment-tapes",
}


def misassigned_iplayer_extra(row):
    return (row.get("source") == "tvmaze-gb" and row.get("market") == "GB"
            and row.get("channel") == "bbc-one" and row.get("category") == "TV"
            and row.get("start") == "2027-01-01T21:05:00Z"
            and row.get("title") == "The Traitors" and row.get("season") == 5
            and row.get("status") == "confirmed" and row.get("endConfidence") == "estimated"
            and row.get("episodeId") in _IPLAYER_EXTRAS
            and row.get("url") == _IPLAYER_EXTRAS[row["episodeId"]])


def reviewed_transmissions(rows, now):
    """Corroborate only exact independently checked pairs of current inputs.

    This is dated identity evidence, not a timetable override or a new source
    freshness claim. Keep the primary broadcast's provenance and classification.
    Provider changes, missing inputs, new contenders, conflicting fresh facts
    or explicit repeats leave the source records untouched.
    """
    facts = json.loads(Path(__file__).with_name("reconciliation_reviews.json").read_text(encoding="utf-8"))
    slots = defaultdict(list)
    for row in rows:
        if row.get("channel") and row.get("start"):
            slots[(row["channel"], row["start"])].append(row)
    changes, removed = {}, set()
    for fact in facts:
        primary, secondary = fact["primary"], fact["secondary"]
        if (fact["kind"] not in {"same-transmission", "disputed-tg4-slot"} or utc(fact["checked"]) > now
                or utc(primary["end"]) <= now or not fact["url"].startswith("https://")):
            continue
        group = slots[(primary["channel"], primary["start"])]
        if primary["start"] != secondary["start"]:
            # A BBC schedule revision needs both reviewed boundaries and a
            # single observation at each exact start. For the post-fireworks
            # segment only, the provider omits the season. Both full event
            # fingerprints are still checked against the live inputs below.
            other = slots[(secondary["channel"], secondary["start"])]
            same_number = all(primary.get(k) and primary[k] == secondary[k]
                              for k in ("season", "episodeNumber"))
            after_fireworks = (
                primary["channel"] == "bbc-one" and primary["market"] == "GB"
                and primary["title"] == secondary["title"] == "The Big NYE Party with Steps & Blue"
                and primary["start"] == "2027-01-01T00:10:00Z"
                and secondary["start"] == "2027-01-01T00:15:00Z"
                and primary["end"] == secondary["end"] == "2027-01-01T00:45:00Z"
                and primary["episodeNumber"] == secondary["episodeNumber"] == 2
                and primary["season"] is None and secondary["season"] == 1
                and secondary["source"] == "tvmaze-gb"
                and fact["url"] == "https://www.tvguidetonight.com/channel/bbc-one-london?date=2026-12-31")
            if (len(group) != 1 or len(other) != 1 or primary["channel"] != secondary["channel"]
                    or primary["market"] != secondary["market"] or secondary["endConfidence"] != "estimated"
                    or fact.get("confirmedStart") != primary["start"] or fact.get("confirmedEnd") != primary["end"]
                    or not (same_number or after_fireworks)):
                continue
            group = group + other
        if len(group) != 2 or any(
                r.get("status") != "confirmed" or not fresh(r, now)
                or r.get("alternatives") or r.get("corroboration")
                or r.get("creditsVerifiedAt")
                or key(r.get("broadcast") or "") in {"repeat", "replay", "rerun"}
                for r in group):
            continue
        sky, tv = sorted(group, key=lambda r: r["source"] != "sky-epg-authorised")
        if (sky["source"] != "sky-epg-authorised" or tv["source"] not in {"tvmaze-ie", "tvmaze-gb"}
                or any(r.get(k) != v for r, expected in ((sky, primary), (tv, secondary))
                       for k, v in expected.items())
                or sky["endConfidence"] != "confirmed" or tv["episodeId"] is None):
            continue
        # A reviewed broadcast can outlast (or end before) an estimated
        # runtime. Both exact fingerprints must match, and the dated review
        # must independently confirm the provider finish. Retain the estimate.
        if sky["end"] != tv["end"] and not (
                tv.get("endConfidence") == "estimated" and tv.get("end")
                and fact.get("confirmedEnd") == sky["end"]):
            continue
        if fact["kind"] == "disputed-tg4-slot":
            # These are different shows. The dated Saorview listing and
            # Irish guide independently agree with the exact Sky slot.
            # Keep the rejected observation in the review, never as an alias.
            if (sky["channel"] == tv["channel"] == "tg4" and sky["market"] == tv["market"] == "IE"
                    and sky["title"] == "Comhrá" and tv["title"] == "7 Lá"
                    and sky["start"] == tv["start"] == "2026-12-22T20:00:00Z"
                    and sky["end"] == tv["end"] == "2026-12-22T20:30:00Z"
                    and tv["source"] == "tvmaze-ie" and tv["endConfidence"] == "estimated"
                    and fact["url"] == "https://saorview.ie/en/television/201/"
                    and fact.get("secondUrl") == "https://whatsontvnow.ie/tg4/2026-12-22"):
                changes[sky["id"]] = {**sky, "changeNote":
                    "Saorview and the Irish TV guide list Comhrá at 20:00. TVmaze lists 7 Lá in this slot."}
                removed.add(tv["id"])
            elif (sky["channel"] == tv["channel"] == "tg4" and sky["market"] == tv["market"] == "IE"
                    and sky["title"] == "Cluichí na Bliana 2026" and tv["title"] == "Lí Ban"
                    and sky["start"] == tv["start"] == "2026-12-29T16:25:00Z"
                    and sky["end"] == "2026-12-29T17:22:00Z" and tv["end"] == "2026-12-29T16:36:00Z"
                    and sky.get("sportKind") == "other" and tv["source"] == "tvmaze-ie"
                    and fact["url"] == "https://www.tg4.ie/en/sport-schedule"
                    and fact.get("secondUrl") == "https://whatsontvnow.ie/programme/cluichi-na-bliana-2026"):
                changes[sky["id"]] = {**sky, "changeNote":
                    "TG4 and the Irish guide list Cluichí na Bliana at 16:25. TVmaze lists Lí Ban."}
                removed.add(tv["id"])
            continue
        # Both sources remain visible through corroboration, without replacing
        # market, schedule, episode numbering, new/repeat flags or access.
        item = {**sky, "corroboration": [evidence(tv)],
                "changeNote": "Independently reviewed exact transmission identity; provider metadata retained."}
        if sky["market"] == tv["market"]:
            item["episodeId"] = tv["episodeId"]
        changes[sky["id"]] = item
        removed.add(tv["id"])
    return [changes.get(r["id"], r) for r in rows if r["id"] not in removed]


def reviewed_radio_revision(rows, now):
    """Retain the newer exact overnight revision when independently corroborated.

    Differing event IDs are not ordinarily sufficient to establish identity.
    This narrow dated exception cannot apply to another edition or station,
    a changed pair, a reversed check sequence or a missing current input.
    """
    facts = json.loads(Path(__file__).with_name("reconciliation_reviews.json").read_text(encoding="utf-8"))
    by_id = {r["id"]: r for r in rows}
    changes, removed = {}, set()
    for fact in facts:
        if fact["kind"] != "overnight-radio-revision" or utc(fact["checked"]) > now:
            continue
        selected = by_id.get(fact["primary"]["id"])
        old = by_id.get(fact["secondary"]["id"])
        if not selected or not old or utc(selected["end"]) <= now:
            continue
        if any(r.get("category") != "Radio" or r.get("source") != "sky-epg-authorised"
               or r.get("status") != "confirmed" or not fresh(r, now)
               or r.get("alternatives") or r.get("corroboration") or r.get("creditsVerifiedAt")
               or any(r.get(k) != v for k, v in expected.items())
               for r, expected in ((selected, fact["primary"]), (old, fact["secondary"]))):
            continue
        if (utc(selected["verifiedAt"]) <= utc(old["verifiedAt"]) or selected["end"] != old["end"]
                or selected["channel"] != old["channel"] or selected["title"] != old["title"]
                or not timedelta(0) < utc(selected["start"]) - utc(old["start"]) <= timedelta(minutes=30)
                or any(r.get("channel") == selected["channel"] and r.get("start") and r.get("end")
                       and r["id"] not in (selected["id"], old["id"])
                       and r.get("status") == "confirmed" and fresh(r, now)
                       and utc(r["start"]) < utc(selected["end"]) and utc(r["end"]) > utc(selected["start"])
                       for r in rows)):
            continue
        changes[selected["id"]] = {**selected, "corroboration": [evidence(old)],
            "originalStart": old["start"], "changeNote": "Independently reviewed overnight schedule revision; later provider check retained."}
        removed.add(old["id"])
    return [changes.get(r["id"], r) for r in rows if r["id"] not in removed]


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


# Reviewed against ITV's dated linear guide and the two Virgin Media Four
# title spellings in Pages 53155047493. Work on published copies so that
# restored provider units retain their original title, category and clock.
_BROLLY_PROGRAMMES = {
    "sky:71bb207e-2776-43ab-8a0c-704cd9ff99af",
    "sky:a9252fc5-f8c0-4496-8b12-6900c36238c5",
}


def _documentary_title(row, now):
    if (row.get("title") != "Sports Stories: Joe Brolly"
            or row.get("source") != "sky-epg-authorised" or row.get("channel") != "vm-four"
            or row.get("scheduleRegion") != "IE" or row.get("skyServiceId") != "1316"
            or row.get("seriesId") != "sky:5a6506af-f3b3-42a5-a71b-49a6f07941bc"
            or row.get("programmeId") not in _BROLLY_PROGRAMMES
            or row.get("status") != "confirmed" or not fresh(row, now)
            or row.get("category") not in {"TV", "Sport"}
            or row.get("sportKind") not in (None, "documentary")
            or row.get("coverageType") not in (None, "unclassified")
            or row.get("teams") or row.get("competition") or row.get("fixtureStart")):
        return row
    corrected = dict(row, title="Sport Stories: Joe Brolly", sourceTitle=row["title"], category="TV")
    corrected.pop("sportKind", None)
    corrected.pop("coverageType", None)
    return corrected


def _conflicting_itv_release(row, slots):
    # A TVmaze early release is not a second ITV1 airing. Require a conflicting
    # confirmed linear programme at that instant, or this exact dated correction:
    # https://www.itv.com/watch/tv-guide/2027-01-01 (In for a Penny until 07:10).
    if (row.get("source") != "tvmaze-gb" or row.get("market") != "GB"
            or row.get("channel") != "itv1" or row.get("category") != "Soaps"
            or row.get("title") not in {"Emmerdale", "Coronation Street"}
            or row.get("broadcast") != "New" or row.get("status") != "confirmed"
            or row.get("endConfidence") != "estimated" or not row.get("start")
            or row.get("originalDate") != row.get("date") or row.get("corroboration")
            or row.get("alternatives") or not row.get("episodeId")):
        return False
    start = utc(row["start"]).astimezone(DUBLIN)
    if (start.hour, start.minute, start.second) != (7, 0, 0):
        return False
    covering = [s for s in slots.get(row["date"], []) if s["start"] <= row["start"] < s["end"]]
    if covering:
        return len(covering) == 1 and covering[0]["category"] in {"TV", "Films", "News"} and (
            key(row["title"]) not in key(covering[0]["title"]))
    return (row["title"] == "Emmerdale" and row["start"] == "2027-01-01T07:00:00Z"
            and row["episodeId"] == "tvmaze:3878002"
            and row.get("url") == "https://www.tvmaze.com/episodes/3878002/emmerdale-56x01-friday-1st-january")


def reviewed_linear_listings(rows, now):
    slots = defaultdict(list)
    for row in rows:
        if (row.get("channel") == "itv1" and row.get("source") == "sky-epg-authorised"
                and row.get("scheduleRegion") == "GB-LONDON" and row.get("skyServiceId") == "6504"
                and row.get("endConfidence") == "confirmed" and row.get("status") == "confirmed"
                and row.get("start") and row.get("end") and fresh(row, now)):
            slots[row["date"]].append(row)
    return [_documentary_title(r, now) for r in rows if not _conflicting_itv_release(r, slots)]
