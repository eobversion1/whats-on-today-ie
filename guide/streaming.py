"""TVmaze release discovery. Candidate records are NOT Irish viewing listings."""
from datetime import date
import re
from urllib.parse import urlsplit

from .config import key
from .model import source_url

DISCOVERY_SOURCES = frozenset({"tvmaze-web-global", "tvmaze-web-gb"})
# Only platforms relevant to the guide. Add a name after establishing relevance;
# this allowlist alone never establishes Irish rights.
PLATFORMS = {key(name): name for name in (
    "Netflix", "Disney+", "Prime Video", "Apple TV", "HBO Max", "NOW",
    "Paramount+", "MUBI", "RTÉ Player", "Virgin Media Play", "TG4 Player", "Shudder",
)}
PLATFORMS.update({key("Amazon Prime Video"): "Prime Video", key("Apple TV+"): "Apple TV",
                  key("Max"): "HBO Max", key("NOW TV"): "NOW"})


def tvmaze_link(value):
    if not isinstance(value, str):
        return None
    if value.startswith("http://www.tvmaze.com/"):
        value = value.replace("http://", "https://", 1)
    if not source_url(value):
        return None
    try:
        parsed = urlsplit(value)
        if parsed.hostname not in {"www.tvmaze.com", "tvmaze.com"} or parsed.port not in {None, 443}:
            return None
    except ValueError:
        return None
    return value


def positive_id(value):
    return isinstance(value, int) and not isinstance(value, bool) and value > 0


def promotional(episode):
    return any(re.search(r"\b(trailer|sneak peek|preview|teaser|promotional clip)\b", key(str(episode.get(k) or "")))
               for k in ("name", "type"))


def discover(payload, *, day, market=None):
    """Return minimal, non-publishable episode candidates for a dated web feed.

    market=None is the global-only feed; GB is the UK-only feed. Neither
    establishes Irish release rights. Never use airstamp as a release time.
    """
    if market not in (None, "GB"):
        raise ValueError("Discovery market must be global or GB")
    day = date.fromisoformat(day).isoformat()
    if not isinstance(payload, list):
        raise ValueError("TVmaze discovery must be a schedule array")
    result = {}
    for episode in payload:
        if not isinstance(episode, dict) or promotional(episode):
            continue
        embedded = episode.get("_embedded")
        show = episode.get("show") or (embedded.get("show") if isinstance(embedded, dict) else None) or {}
        if not isinstance(show, dict):
            continue
        outlet = show.get("webChannel") or {}
        if not isinstance(outlet, dict) or not outlet.get("name") or not isinstance(outlet["name"], str):
            continue
        country = outlet.get("country")
        # Missing country is NOT the same as an explicitly global channel.
        if "country" not in outlet or (market is None and country is not None):
            continue
        if market == "GB" and (not isinstance(country, dict) or country.get("code") != "GB"):
            continue
        platform = PLATFORMS.get(key(outlet["name"]))
        title = show.get("name")
        url = tvmaze_link(episode.get("url"))
        if (not platform or not isinstance(title, str) or not title.strip() or not url
                or episode.get("airdate") != day or not positive_id(episode.get("id"))
                or not positive_id(show.get("id"))):
            continue
        episode_id = f"tvmaze:{episode['id']}"
        season, number = episode.get("season"), episode.get("number")
        result[(episode_id, platform)] = {
            "source": "tvmaze-web-global" if market is None else "tvmaze-web-gb",
            "date": day, "title": " ".join(title.split()), "platform": platform,
            "seriesId": f"tvmaze:show:{show['id']}", "episodeId": episode_id,
            "season": season if positive_id(season) else None,
            "episodeNumber": number if positive_id(number) else None,
            "url": url, "availability": "unverified", "discoveryMarket": market or "global",
        }
    return sorted(result.values(), key=lambda row: (row["platform"], row["title"], row["episodeId"]))


def confirmed_release(row):
    """Use the same positive release evidence for counts and both queues."""
    try:
        if date.fromisoformat(row["date"]).isoformat() != row["date"]:
            return False
    except (KeyError, ValueError, TypeError):
        return False
    label = key(row.get("broadcast") or "")
    description = key(" ".join(row.get(k) or "" for k in ("broadcast", "releaseFormat", "access")))
    return (row.get("category") == "Streaming" and row.get("market") == "IE"
            and row.get("status") == "confirmed" and not row.get("stale")
            and row.get("publicationEligible") is not False and isinstance(row.get("platform"), str) and bool(row["platform"].strip())
            and (row.get("source") == "tvmaze-web-ie" or
                 (row.get("source") == "verified" and source_url(row.get("rightsUrl"))))
            and bool(re.search(r"\b(new|premiere|first run|first airing|first broadcast)\b", label))
            and not re.search(r"\b(repeat|replay|rerun|catalogue|catalog|teaser|sneak peek|rental|rent|purchase|buy|trailer|"
                              r"preview|leaving|coming soon|pre order|tvod|pay per view|ppv|promo|promotional|announcement|"
                              r"announced|uk only|gb only|global only|to own|for sale)\b", description))


def candidate_report(units, start, end, confirmed=()):
    """Produce a local review queue. Never copy this file into the site."""
    groups = {}
    # Exclude an episode already confirmed by a separate Irish record. The queue
    # cannot promote a candidate: only an existing Irish listing can clear it.
    checked = {(row.get("episodeId"), row.get("date"), PLATFORMS.get(key(row.get("platform") or "")))
               for row in confirmed if confirmed_release(row) and row.get("episodeId")}
    for unit in units.values():
        if unit.get("source") not in DISCOVERY_SOURCES or not unit.get("succeededAt"):
            continue
        for row in unit.get("rows", []):
            if not start.isoformat() <= row["date"] <= end.isoformat():
                continue
            if (row["episodeId"], row["date"], row["platform"]) in checked:
                continue
            group_key = (row["date"], row["platform"], row["seriesId"], row.get("season"))
            group = groups.setdefault(group_key, {"date": row["date"], "platform": row["platform"],
                "title": row["title"], "seriesId": row["seriesId"], "irishAvailability": "unverified",
                "episodes": {}})
            episode = group["episodes"].setdefault(row["episodeId"], {k: row[k] for k in
                ("episodeId", "season", "episodeNumber", "url")})
            evidence = {"source": row["source"], "market": row["discoveryMarket"],
                        "checkedAt": unit["succeededAt"], "stale": bool(unit.get("error"))}
            if evidence not in episode.setdefault("discoveryEvidence", []):
                episode["discoveryEvidence"].append(evidence)
    result = []
    for group in groups.values():
        group["episodes"] = sorted(group["episodes"].values(), key=lambda e: (
            e["season"] or 0, e["episodeNumber"] or 0, e["episodeId"]))
        group["episodeCount"] = len(group["episodes"])
        result.append(group)
    return sorted(result, key=lambda group: (group["date"], group["platform"], group["title"]))


def coverage_by_platform(units, start, end, confirmed, services):
    """Public aggregate counts only; no unverified titles, URLs or identifiers."""
    result = {}
    for row in confirmed:
        if not confirmed_release(row):
            continue
        platform = PLATFORMS.get(key(row.get("platform") or ""))
        if platform not in services or not start.isoformat() <= row["date"] <= end.isoformat():
            continue
        cell = result.setdefault(row["date"], {}).setdefault(platform, {"confirmed": 0, "unverifiedEpisodes": 0})
        cell["confirmed"] += 1
    for group in candidate_report(units, start, end, confirmed):
        platform = group["platform"]
        if platform not in services:
            continue
        cell = result.setdefault(group["date"], {}).setdefault(platform, {"confirmed": 0, "unverifiedEpisodes": 0})
        cell["unverifiedEpisodes"] += group["episodeCount"]
    return result


def film_candidate_report(units, start, end, confirmed=()):
    """Local review only. A regional digital date does not establish a subscription premiere."""
    verified = {(row.get("tmdbId"), row.get("date"), PLATFORMS.get(key(row.get("platform") or "")))
                for row in confirmed if confirmed_release(row) and row.get("source") == "verified"
                and row.get("mediaType") == "movie" and PLATFORMS.get(key(row["platform"]))
                and positive_id(row.get("tmdbId"))}
    result = {}
    for unit in units.values():
        if unit.get("source") != "film-calendar-discovery" or not unit.get("succeededAt"):
            continue
        for row in unit.get("rows", []):
            if (row.get("source") != "film-calendar" or row.get("publicationEligible") is not False
                    or row.get("calendarRegion") != "IE" or not positive_id(row.get("tmdbId"))
                    or row.get("releaseType") not in ("digital", "both")
                    or row.get("calendarStatus") == "CANCELLED"
                    or not start.isoformat() <= row.get("date", "") <= end.isoformat()):
                continue
            platform = PLATFORMS.get(key(row.get("platform") or ""))
            identity = (row["tmdbId"], row["date"], platform)
            if identity in verified:
                continue
            record = {"tmdbId": row["tmdbId"], "date": row["date"], "title": row["title"],
                      "platform": platform, "url": row["url"], "irishAvailability": "unverified",
                      "calendarStatus": row.get("calendarStatus"), "checkedAt": unit["succeededAt"],
                      "stale": bool(unit.get("error"))}
            old = result.get(identity)
            if old is None or (not record["stale"], record["checkedAt"]) > (not old["stale"], old["checkedAt"]):
                result[identity] = record
    return sorted(result.values(), key=lambda row: (row["date"], row["platform"] or "", row["title"]))


def film_candidate_counts(units, start, end, confirmed=()):
    """Publish counts only. Unverified identities remain in the local queue."""
    counts = {}
    for row in film_candidate_report(units, start, end, confirmed):
        cell = counts.setdefault(row["date"], {"awaitingConfirmation": 0, "unknownPlatform": 0, "olderEvidence": 0})
        cell["awaitingConfirmation"] += 1
        cell["unknownPlatform"] += int(not row["platform"])
        cell["olderEvidence"] += int(row["stale"])
    return counts
