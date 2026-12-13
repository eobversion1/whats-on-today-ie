import json
import re
from datetime import UTC, date, datetime, timedelta
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import quote, urljoin
from xml.etree import ElementTree

from .config import CHANNEL_IDS, DUBLIN, PROFILE, SPORT_COMPETITIONS, category_for, key
from .streaming import promotional
from .model import iso, listing, local_date, source_url, utc

VIRGIN_GUIDE = "https://www.virginmediatelevision.ie/access-services-tv-guide"
NBA_RIGHTS = "https://support.watch.nba.com/hc/en-us/articles/115002481154-League-Pass-Blackout-Guide"
F1_RIGHTS = "https://www.formula1.com/en/information/f1-broadcast-information.45y3LNsT1D6VoK0ZmX8ciJ"


def tvmaze(payload, *, market, day, web=False):
    if web and market != "IE":
        raise ValueError("Only Ireland-scoped web rows may become streaming listings; use streaming.discover otherwise")
    if not isinstance(payload, list):
        raise ValueError("TVmaze did not return a schedule array")
    source = "tvmaze-web-ie" if web else f"tvmaze-{market.lower()}"
    rows = []
    for episode in payload:
        series = episode.get("show") or episode.get("_embedded", {}).get("show") or {}
        outlet = series.get("webChannel" if web else "network") or {}
        if (outlet.get("country") or {}).get("code") != market or not series.get("name"):
            continue
        title = series["name"]
        source_link = episode.get("url") or series.get("url")
        if source_link and source_link.startswith("http://www.tvmaze.com/"):
            source_link = source_link.replace("http://", "https://", 1)
        if not source_url(source_link):
            continue
        genres = series.get("genres") or []
        rating = (series.get("rating") or {}).get("average")
        episode_id = f"tvmaze:{episode['id']}"
        if web:
            # TVmaze's dated, country-scoped web endpoint supplies the release day.
            if (episode.get("airdate") != day or promotional(episode) or not isinstance(outlet.get("name"), str)
                    or not outlet["name"].strip()):
                continue
            rows.append(listing(title, "Streaming", source, source_link, day=day,
                                platform=outlet["name"], market="IE", access="platform terms apply",
                                releaseFormat="Individual episode", broadcast="New", genres=genres,
                                identity=episode_id, episodeId=episode_id, externalRating=rating,
                                seriesId=f"tvmaze:show:{series['id']}" if series.get("id") else None,
                                season=episode.get("season"), episodeNumber=episode.get("number"),
                                mediaType="tv", releaseYear=series.get("premiered"),
                                imdbId=(series.get("externals") or {}).get("imdb")))
            continue
        start = episode.get("airstamp")
        channel = CHANNEL_IDS.get(key(outlet.get("name", "")))
        if not channel or not start or not episode.get("airtime"):
            continue
        end = iso(utc(start) + timedelta(minutes=episode["runtime"])) if episode.get("runtime") else None
        # The linear endpoint supplies the same structured episode number as
        # the web endpoint. Do not infer one from a title or a URL slug.
        number = episode.get("number")
        identity_fields = {"episodeNumber": number} if type(number) is int and number >= 0 else {}
        rows.append(listing(title, category_for(title), source, source_link, start=start, end=end,
                            channel=channel, episodeId=episode_id, genres=genres, externalRating=rating,
                            mediaType="tv", releaseYear=series.get("premiered"), imdbId=(series.get("externals") or {}).get("imdb"),
                            season=episode.get("season"), originalDate=episode.get("airdate"), sourceTimezone="Europe/Dublin" if market == "IE" else "Europe/London",
                            broadcast="New", endConfidence="estimated" if end else None, **identity_fields))
    return rows


class VirginSchedule(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.cards = []
        self.card = None
        self.in_title = False

    def handle_starttag(self, tag, attrs):
        attributes = dict(attrs)
        channel = attributes.get("data-channel")
        if tag == "li" and channel in {"one", "two", "three", "four"} and "show-card" in attributes.get("class", ""):
            self.card = {"channel": f"vm-{channel}", "id": attributes.get("id"), "title": "", "times": []}
        if self.card is None:
            return
        if tag == "h3" and attributes.get("class") == "show-card__title":
            self.in_title = True
        if tag == "time" and attributes.get("datetime"):
            self.card["times"].append(attributes["datetime"])

    def handle_data(self, data):
        if self.in_title:
            self.card["title"] += data

    def handle_endtag(self, tag):
        if tag == "h3":
            self.in_title = False
        if tag == "article" and self.card is not None:
            self.cards.append(self.card)
            self.card = None


def virgin(payload):
    parser = VirginSchedule()
    parser.feed(payload)
    rows = []
    for card in parser.cards:
        if len(card["times"]) != 3:
            continue
        title = card["title"].strip()
        if not title or key(title) in {"off air", "closedown"}:
            continue
        _, raw_start, raw_end = card["times"]
        start = datetime.fromisoformat(raw_start).replace(tzinfo=DUBLIN)
        end = datetime.fromisoformat(raw_end).replace(tzinfo=DUBLIN)
        if end <= start:
            end += timedelta(days=1)
        url = VIRGIN_GUIDE + ("#" + quote(card["id"]) if card["id"] else "")
        rows.append(listing(title, category_for(title), "virgin", url, start=iso(start), end=iso(end),
                            channel=card["channel"], sourceTimezone=DUBLIN.key,
                            endConfidence="confirmed"))
    if not rows or len({row["channel"] for row in rows}) < 4:
        raise ValueError("Virgin Media accessibility guide did not contain its four channel schedules")
    return rows


def sportsdb(payload, *, queried_date):
    if not isinstance(payload, dict) or "events" not in payload:
        raise ValueError("TheSportsDB returned an unexpected response")
    followed_teams = {key(team[0].removesuffix(" Rugby")) for team in PROFILE["follow"]["Teams"]}
    for event in payload["events"] or []:
        league_key = key(event.get("strLeague") or "")
        competition = SPORT_COMPETITIONS.get(league_key)
        teams = [name for name in (event.get("strHomeTeam"), event.get("strAwayTeam")) if name]
        is_rugby = key(event.get("strSport") or "") in {"rugby", "rugby union"}
        followed = any(key(team) in followed_teams for team in teams) and (is_rugby or competition in {"NBA", "NFL"})
        if not competition and not followed:
            continue
        event_id = event.get("idEvent")
        title = event.get("strEvent")
        if not event_id or not title:
            continue
        raw_start = event.get("strTimestamp")
        start = None
        if raw_start and event.get("strTime"):
            parsed = datetime.fromisoformat(raw_start)
            start = iso(parsed.replace(tzinfo=UTC) if parsed.tzinfo is None else parsed)
        original = event.get("dateEventLocal") or event.get("dateEvent") or queried_date
        status_key = key(event.get("strStatus") or "")
        status = {"match cancelled": "cancelled", "canc": "cancelled", "cancelled": "cancelled",
                  "canceled": "cancelled", "postponed": "rescheduled", "pst": "rescheduled",
                  "match postponed": "rescheduled", "tbd": "announced"}.get(status_key, "confirmed" if start else "announced")
        live_access = competition == "NBA"
        significance = 3 if any(term in key(title) for term in ("super bowl", "final", "championship")) else 0
        yield listing(title, "Sport", "sportsdb", f"https://www.thesportsdb.com/event/{event_id}",
                      start=start, day=event.get("dateEvent") or queried_date, identity=event_id, status=status,
                      eventId=f"sportsdb:{event_id}", teams=teams, competition=competition or event.get("strLeague"),
                      originalDate=original, sourceTimezone="UTC", timeKind="Fixture start",
                      platform="NBA League Pass" if live_access else None, market="IE" if live_access else "unverified",
                      access="additional subscription" if live_access else "unverified",
                      rightsUrl=NBA_RIGHTS if live_access else None, broadcast="Live sport" if live_access else None,
                      significance=significance, **({"postponed": True} if status == "rescheduled" else {}))


def f1(payload):
    races = payload["MRData"]["RaceTable"]["Races"]
    for race in races:
        day = race["date"]
        time = race.get("time")
        start = f"{day}T{time}" if time else None
        yield listing(race["raceName"], "Sport", "jolpica", "https://api.jolpi.ca/ergast/f1/" + race["season"] + "/",
                      start=start, day=day, status="confirmed" if start else "announced", competition="Formula 1",
                      eventId=f"f1:{race['season']}:{race['round']}", timeKind="Race start", sourceTimezone="UTC",
                      originalDate=day, platform="Sky Sports F1 / NOW", market="IE", access="additional subscription",
                      rightsUrl=F1_RIGHTS, broadcast="Live sport", significance=3)


def xmltv(path, *, provenance):
    if not source_url(provenance):
        raise ValueError("XMLTV requires a public https provenance URL without credentials")
    root = ElementTree.parse(path).getroot()
    mapping = {}
    for channel in root.findall("channel"):
        matched = next((CHANNEL_IDS[key(item.text)] for item in channel.findall("display-name")
                        if item.text and key(item.text) in CHANNEL_IDS), None)
        if matched:
            mapping[channel.attrib["id"]] = matched
    if not mapping:
        raise ValueError("XMLTV has no channels mapped in the Irish channel registry")
    for entry in root.findall("programme"):
        channel = mapping.get(entry.get("channel"))
        title = entry.findtext("title")
        if not (channel and title and entry.get("start")):
            continue
        start = datetime.strptime(entry.get("start"), "%Y%m%d%H%M%S %z")
        end = datetime.strptime(entry.get("stop"), "%Y%m%d%H%M%S %z") if entry.get("stop") else None
        genres = [item.text for item in entry.findall("category") if item.text]
        default = "Films" if any(key(genre) in {"movie", "film", "movies"} for genre in genres) else "TV"
        raw_id = entry.findtext("episode-num[@system='dd_progid']")
        broadcast = ("Repeat" if entry.find("previously-shown") is not None else
                     "Premiere" if entry.find("premiere") is not None else
                     "New" if entry.find("new") is not None else None)
        radio_channel = channel.startswith(("bbc-radio-", "rte-radio-")) or channel in {
            "rte-lyric", "rte-gold", "gold", "christmas-fm", "christmas-fm-classics", "christmas-fm-classical",
            "classic-fm", "talksport", "lbc", "times-radio", "rnz-concert"}
        category = "Radio" if radio_channel else category_for(title, default)
        yield listing(title, category, "xmltv", provenance, start=iso(start),
                      end=iso(end) if end else None, channel=channel, sourceTimezone=start.strftime("%z"),
                      genres=genres, episodeId=f"xmltv:{raw_id}" if raw_id else None,
                      broadcast=broadcast, endConfidence="confirmed" if end else None)


CREDIT_FIELDS = ("hosts", "guests", "musicalGuests", "performers")
EPISODE_CREDITS = json.loads(Path(__file__).with_name("episode_credits.json").read_text(encoding="utf-8"))


def credit_names(value):
    names = [value] if isinstance(value, str) else value
    if not isinstance(names, list) or not all(isinstance(s, str) and s.strip() and len(s) <= 160 for s in names):
        raise ValueError("Invalid programme credits")
    return list(dict.fromkeys(" ".join(s.split()) for s in names))


def episode_credits(row, now):
    """Match the dated TVmaze episode itself. Never transfer a lineup to another airing."""
    entry = EPISODE_CREDITS.get(row.get("episodeId"))
    if (not entry or row.get("source") not in {"tvmaze-ie", "tvmaze-gb"}
            or row.get("category") != "TV" or row.get("status") != "confirmed"
            or row.get("stale") or row.get("publicationEligible") is False
            or any(row.get(k) != entry[k] for k in ("title", "date", "url"))
            or not timedelta(0) <= now - utc(entry["checkedAt"]) <= timedelta(hours=36)):
        return row
    return {**row, "creditsVerifiedAt": entry["checkedAt"],
            **{field: credit_names(entry[field]) for field in CREDIT_FIELDS if field in entry}}


def verified_entries(path):
    payload = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(payload, list):
        raise ValueError("Verified release and correction entries must be an array")
    accepted = {"start", "end", "day", "channel", "platform", "status", "identity", "market", "access",
                "broadcast", "genres", "episodeId", "eventId", "competition", "teams", "timeKind", "stage", "round",
                "originalDate", "sourceTimezone", "rightsUrl", "watchUrl", "hosts", "guests",
                "musicalGuests", "performers", "theme", "releaseFormat", "endConfidence", "significance",
                "seriesId", "season", "episodeNumber", "mediaType", "releaseYear", "tmdbId", "imdbId", "irishOptions", "fixtureStart", "preliminaryStart", "mainCardStart", "ringWalkEstimate", "changeNote", "verifiedAt", "fixtureUrl", "fixtureVerifiedAt", "catchupUrl", "catchupUntil", "completionUrl", "completionVerifiedAt", "ongoingUrl", "ongoingVerifiedAt"}
    for entry in payload:
        extras = {name: value for name, value in entry.items() if name in accepted}
        for field in CREDIT_FIELDS:
            if field in extras:
                extras[field] = credit_names(extras[field])
        for field in ("rightsUrl", "watchUrl", "fixtureUrl", "catchupUrl", "completionUrl", "ongoingUrl"):
            if field in extras and not source_url(extras[field]):
                raise ValueError(f"{field} must be public HTTPS")
        for field in ("verifiedAt", "fixtureVerifiedAt", "fixtureStart", "catchupUntil", "completionVerifiedAt", "ongoingVerifiedAt"):
            if extras.get(field):
                extras[field] = iso(utc(extras[field]))
        if bool(extras.get("fixtureUrl")) != bool(extras.get("fixtureVerifiedAt")):
            raise ValueError("Independent fixture evidence requires URL and check timestamp")
        if extras.get("fixtureStart") and extras.get("timeKind") == "Coverage starts":
            if not extras.get("start") or utc(extras["fixtureStart"]) < utc(extras["start"]) or (
                    extras.get("end") and utc(extras["fixtureStart"]) >= utc(extras["end"])):
                raise ValueError("Fixture falls outside the stated live coverage")
        if bool(extras.get("ongoingUrl")) != bool(extras.get("ongoingVerifiedAt")) or (
                extras.get("ongoingVerifiedAt") and (not extras.get("start") or
                extras.get("status", "confirmed") != "confirmed" or entry.get("category") == "Streaming" or
                utc(extras["ongoingVerifiedAt"]) < utc(extras["start"]))):
            raise ValueError("Current live evidence requires URL and check after scheduled start")
        if bool(extras.get("completionUrl")) != bool(extras.get("completionVerifiedAt")):
            raise ValueError("Completion evidence requires URL and check timestamp")
        if extras.get("completionVerifiedAt") and (not extras.get("start") or
                extras.get("status", "confirmed") != "confirmed" or entry.get("category") == "Streaming" or
                utc(extras["completionVerifiedAt"]) <= utc(extras["start"])):
            raise ValueError("Completion check must follow a confirmed broadcast start")
        if extras.get("catchupUrl") and (not extras.get("catchupUntil") or extras.get("market") not in (None, "IE")):
            raise ValueError("Catch-up evidence requires confirmed Irish access and expiry")
        if extras.get("market") == "IE" and extras.get("platform") and not extras.get("rightsUrl"):
            raise ValueError("Verified Irish platform access requires an Irish rights source")
        yield listing(entry["title"], entry["category"], "verified", entry["url"], **extras)
