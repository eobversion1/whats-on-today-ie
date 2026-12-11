import json
import re
import unicodedata
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "site" / "data"
DUBLIN = ZoneInfo("Europe/Dublin")


def key(value):
    ascii_value = unicodedata.normalize("NFKD", value.replace("’", "'")).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", " ", ascii_value.lower()).strip()


def config(name):
    return json.loads((DATA / f"{name}.json").read_text(encoding="utf-8"))


CHANNELS = config("channels")
CHANNEL_IDS = {key(alias): identifier for identifier, (name, _, _, aliases) in CHANNELS.items()
               for alias in (name, *aliases)}
PROFILE = config("public-defaults")
EDITORIAL = {key(title): entry for title, entry in config("editorial").items()}
FOLLOW_CATEGORIES = {
    key(alias): category
    for category, groups in PROFILE["follow"].items()
    if category in ("Soaps", "News", "Comedy", "TV")
    for group in groups
    for alias in group
}

SPORT_COMPETITIONS = {
    "nba": "NBA",
    "nfl": "NFL",
    "united rugby championship": "United Rugby Championship",
    "european rugby champions cup": "European Champions Cup",
    "european rugby challenge cup": "European Challenge Cup",
    "six nations championship": "Six Nations",
    "english premier league": "Premier League",
    "uefa champions league": "Champions League",
    "formula 1": "Formula 1",
    "motogp": "MotoGP",
    "world rally championship": "World Rally Championship",
}


def category_for(title, default="TV"):
    normalized = key(title)
    # A provider's New:/Live: label is not part of a programme's identity.
    follow_title = re.sub(r"^(?:(?:new|live) )+", "", normalized)
    if follow_title in FOLLOW_CATEGORIES:
        normalized = follow_title
    if normalized in FOLLOW_CATEGORIES:
        return "TV" if FOLLOW_CATEGORIES[normalized] == "Comedy" else FOLLOW_CATEGORIES[normalized]
    if normalized in EDITORIAL:
        return EDITORIAL[normalized]["category"]
    if re.search(r"\b(rugby|wwe|aew|all elite wrestling|wrestlepalooza|smackdown|wrestlemania|royal rumble|summerslam|nfl|nba|snooker|motogp|formula 1|football|darts|boxing|gaa)\b", normalized):
        return "Sport"
    return default
