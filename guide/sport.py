"""Conservative sports classification using the listing's own evidence only.

No network calls, entitlement changes, inferred kickoff times or event-ID merging.
"""
import re
from .config import key
from .reconciliation import evidence

# Exact aliases, scoped to a competition: bare city/nickname matches outside
# the relevant sport can turn ordinary programme names into false fixtures.
NFL = '''Arizona Cardinals|Atlanta Falcons|Baltimore Ravens|Buffalo Bills|Carolina Panthers|Chicago Bears|Cincinnati Bengals|Cleveland Browns|Dallas Cowboys|Denver Broncos|Detroit Lions|Green Bay Packers|Houston Texans|Indianapolis Colts|Jacksonville Jaguars|Kansas City Chiefs|Las Vegas Raiders|Los Angeles Chargers|Los Angeles Rams|Miami Dolphins|Minnesota Vikings|New England Patriots|New Orleans Saints|New York Giants|New York Jets|Philadelphia Eagles|Pittsburgh Steelers|San Francisco 49ers|Seattle Seahawks|Tampa Bay Buccaneers|Tennessee Titans|Washington Commanders'''.split('|')
NBA = '''Atlanta Hawks|Boston Celtics|Brooklyn Nets|Charlotte Hornets|Chicago Bulls|Cleveland Cavaliers|Dallas Mavericks|Denver Nuggets|Detroit Pistons|Golden State Warriors|Houston Rockets|Indiana Pacers|Los Angeles Clippers|Los Angeles Lakers|Memphis Grizzlies|Miami Heat|Milwaukee Bucks|Minnesota Timberwolves|New Orleans Pelicans|New York Knicks|Oklahoma City Thunder|Orlando Magic|Philadelphia 76ers|Phoenix Suns|Portland Trail Blazers|Sacramento Kings|San Antonio Spurs|Toronto Raptors|Utah Jazz|Washington Wizards'''.split('|')
RUGBY = {
    'Munster': ('Munster Rugby',), 'Leinster': ('Leinster Rugby',),
    'Ulster': ('Ulster Rugby',), 'Connacht': ('Connacht Rugby',),
    'Ireland': ('Ireland Rugby', 'Ireland Rugby Union'),
    'Glasgow Warriors': ('Glasgow',), 'Benetton': ('Benetton Rugby',),
    'Pau': ('Section Paloise',), 'Bristol Bears': ('Bristol',),
    'Sale Sharks': ('Sale',), 'Exeter Chiefs': ('Exeter',),
    'Aviron Bayonnais': ('Bayonne',), 'Scarlets': (), 'Ospreys': (),
    'Edinburgh': ('Edinburgh Rugby',), 'Cardiff': ('Cardiff Rugby',),
    'Montpellier Hérault Rugby': ('Montpellier',), 'Racing 92': (), 'Gloucester Rugby': ('Gloucester',),
    'Saracens': (), 'Stade Rochelais': ('La Rochelle',), 'Bath Rugby': ('Bath',),
    'Union Bordeaux Bègles': ('Bordeaux Begles',),
    'Stormers': ('DHL Stormers',), 'Bulls': ('Vodacom Bulls',),
    'Sharks': ('Hollywoodbets Sharks',), 'Lions': (), 'Dragons': ('Dragons RFC',),
    'Zebre': ('Zebre Parma',), 'France': (), 'England': (), 'Scotland': (),
    'Wales': (), 'Italy': (), 'New Zealand': ('All Blacks',), 'South Africa': ('Springboks',),
    'Australia': ('Wallabies',), 'Argentina': ('Pumas',),
}

def _teams(names):
    return {name: (name.rsplit(' ', 1)[-1],) for name in names}

NBA_TEAMS = _teams(NBA)
NBA_TEAMS['Portland Trail Blazers'] = ('Trail Blazers', 'Blazers')
NBA_TEAMS['Los Angeles Lakers'] = ('LA Lakers', 'Lakers')
NBA_TEAMS['Los Angeles Clippers'] = ('LA Clippers', 'Clippers')
NFL_TEAMS = _teams(NFL)
NFL_TEAMS['Los Angeles Chargers'] = ('LA Chargers', 'Chargers')
NFL_TEAMS['Los Angeles Rams'] = ('LA Rams', 'Rams')
NFL_TEAMS['San Francisco 49ers'] = ('49ers', 'SF 49ers', 'Niners')

COMPETITIONS = {
    'NFL': ('NFL', 'RedZone', 'Red Zone'), 'NBA': ('NBA',),
    'European Champions Cup': ('Investec Champions Cup', 'European Champions Cup', 'Champions Cup', 'EPCR Champions Cup'),
    'European Challenge Cup': ('EPCR Challenge Cup', 'European Challenge Cup', 'Challenge Cup'),
    'United Rugby Championship': ('United Rugby Championship', 'URC'),
    'Six Nations': ('Six Nations', 'Six Nations Championship'),
    'WWE': ('WWE', 'Wrestlepalooza', 'SmackDown', 'WrestleMania', 'Royal Rumble', 'SummerSlam', 'NXT TLC'), 'AEW': ('AEW', 'All Elite Wrestling'), 'Formula 1': ('Formula 1', 'F1'),
    'MotoGP': ('MotoGP',), 'Premier League': ('Premier League',),
    'Europa League': ('UEFA Europa League', 'Europa League', 'UEL'),
    'Conference League': ('UEFA Conference League', 'Conference League', 'UCoL'),
    'Champions League': ('UEFA Champions League', 'Champions League', 'UCL'),
    'La Liga': ('LaLiga', 'La Liga'), 'SPFL': ('SPFL',), 'NHL': ('NHL',),
    'World Darts Championship': ('World Darts Championship', 'PDC World Darts Championship', 'WDC'),
    'Snooker': ('Snooker',), 'Cricket': ('Cricket', 'ILT20'),
}
RUGBY_COMPETITIONS = {'European Champions Cup', 'European Challenge Cup', 'United Rugby Championship', 'Six Nations'}


def _phrase(text, phrase):
    return bool(re.search(r'(?<!\w)' + re.escape(key(phrase)) + r'(?!\w)', text))


def _aliases(competition):
    return NFL_TEAMS if competition == 'NFL' else NBA_TEAMS if competition == 'NBA' else RUGBY if competition in RUGBY_COMPETITIONS else {}


def _canonical_competition(title, existing):
    if existing:
        return next((name for name, aliases in COMPETITIONS.items()
                     if key(existing) in {key(a) for a in (name, *aliases)}), existing)
    found = [name for name, aliases in COMPETITIONS.items() if any(_phrase(title, a) for a in aliases)]
    # Multi-competition programmes must not acquire one arbitrarily.
    return found[0] if len(found) == 1 else None


def _match_teams(title, competition, synopsis):
    aliases = _aliases(competition)
    if not aliases:
        return []
    # Only use a description to recover an explicitly truncated title, and only
    # the leading continuation, never incidental mentions later in the text.
    if title.rstrip().endswith(('...', '…')):
        match = re.match(r'^\s*(?:\.\.\.|…)\s*([^.!?]+)', synopsis or '')
        if match:
            title = title.rstrip(' .…') + ' ' + match[1]
    text = key(title.replace('@', ' at '))
    if competition:
        for prefix in sorted(COMPETITIONS.get(competition, (competition,)), key=len, reverse=True):
            text = re.sub(r'\b' + re.escape(key(prefix)) + r'\b', ' ', text, count=1).strip()
    text = re.sub(r'^live\s+', '', text)
    text = re.sub(r'\b(?:hlighlights?|highlights?|replay|repeat)\b$', '', text).strip()
    lookup = {key(a): name for name, values in aliases.items() for a in (name, *values)}
    sides = re.split(r'\s+(?:v|vs|versus|at)\s+', text)
    if len(sides) != 2:
        return []
    pair = [lookup.get(side.strip()) for side in sides]
    return pair if all(pair) and pair[0] != pair[1] else []


def _urc_title(item, title):
    """Recognise two explicit coverage formats before discarding provider prose."""
    synopsis = item.get("synopsis") or ""
    if title in {"Live United Rugby...", "Live United Rugby…"}:
        match = re.match(r"^\s*(?:\.\.\.|…)Championship: ([^.!?]{1,90})\.", synopsis)
    elif title == "Rugbaí Beo" and item.get("channel") == "tg4" and item.get("scheduleRegion") == "IE":
        match = re.fullmatch(r"Craoladh beo [^.!?]+\. \(Live coverage of ([^.!?]{1,90}) in the United Rugby Championship\.\)", synopsis)
    else:
        return title
    if not match or not re.fullmatch(r"[\w ’'-]+ v [\w ’'-]+", match[1]):
        return title
    clubs = {key(alias): club for club, names in RUGBY.items() for alias in (club, *names)}
    sides = [clubs.get(key(side).removeprefix("the ")) for side in match[1].split(" v ")]
    if len(sides) != 2 or not all(sides) or sides[0] == sides[1]:
        return title
    return "Live United Rugby Championship: " + " v ".join(sides)


def classify(item):
    """Return a copy enriched with descriptive fields; never change rights/status."""
    if item.get('category') != 'Sport':
        return item
    result = dict(item)
    title = item.get('title', '')
    if item.get("source") == "sky-epg" and not item.get("teams") and not item.get("competition"):
        title = result["title"] = _urc_title(item, title)
    text = key(title)
    broadcast = key(item.get('broadcast') or '')
    live = text.startswith('live ') or broadcast in {'live', 'live sport'}
    competition = _canonical_competition(text, item.get('competition'))
    # An NFL-specific outlet is context for an explicit pairing, not proof of
    # a live match. Negative coverage evidence below still takes precedence.
    if not competition and item.get('channel') == 'sky-sports-nfl':
        if _match_teams(title, 'NFL', item.get('synopsis', '')):
            competition = 'NFL'
    if competition and not item.get('competition'):
        result['competition'] = competition
    # Classify negative evidence before live: live highlights are not live games.
    if broadcast in {'highlights', 'live highlights'} or re.search(r'\b(?:highlights?|hlighlights?|hlts|netbusters|reload)\b|\burc in 60\b', text):
        kind = 'highlights'
    elif re.search(r'\b(?:preview|countdown)\b', text):
        kind = 'preview'
    elif broadcast in {'repeat', 'replay', 'delayed coverage'} or re.search(r'\b(?:replay|repeat|re run|darts gold)\b', text):
        kind = 'replay'
    elif re.search(r'\b(?:documentary|behind the scenes|stories|the franchise|49 hours|game of throws|the luke littler effect|journey|beacon of hope|date with destiny)\b', text):
        kind = 'documentary'
    elif re.search(r'\b(?:magazine|analysis|fantasy|talk|news|good morning football|gameday|on the fly|unbuttoned|interview|specials)\b', text):
        kind = 'studio'
    elif item.get('timeKind') in {'Fixture start', 'Race start'}:
        kind = 'fixture'
    else:
        # Unrecognised match titles may be events but are not enough to assert
        # live sport. Named competition + explicit live + a structured pairing,
        # or a recognised event-session title, is a provider-label classification.
        pair_marker = bool(re.search(r'\s(?:v\.?|vs\.?|versus|@)\s', title, re.I))
        known_pair = _match_teams(title, competition, item.get('synopsis', ''))
        pair_marker = pair_marker or bool(known_pair)
        confirmed = (item.get('source') == 'verified' and item.get('status') == 'confirmed'
                     and live and item.get('timeKind') == 'Coverage starts'
                     and (pair_marker or len(item.get('teams') or []) >= 2 or item.get('fixtureStart')
                          or (competition in {'WWE','AEW'} and item.get('eventId'))))
        named_session = bool(re.match(r'live\s+(?:world darts championship|snooker|formula 1|f1|motogp|wwe|aew)\b', text))
        # A separately corroborated championship session may be timed by the
        # organiser rather than the broadcaster. Never describe that instant
        # as the start of TV coverage.
        verified_darts_session = (
            competition == 'World Darts Championship' and live
            and item.get('source') == 'verified' and item.get('status') == 'confirmed'
            and item.get('timeKind') == 'Event start' and item.get('market') == 'IE'
            and item.get('channel') and item.get('start') and item.get('fixtureStart') == item.get('start')
            and item.get('fixtureUrl') and item.get('fixtureVerifiedAt') and item.get('rightsUrl'))
        redzone_session = (competition == 'NFL' and live
                           and item.get('channel') in {'sky-sports-mix', 'sky-sports-nfl', 'sky-sports-main-event'}
                           and bool(re.search(r'\bred\s*zone\b', text)))
        if confirmed or verified_darts_session:
            kind = 'live-event'
        elif live and (pair_marker or named_session or redzone_session):
            kind = 'live-labelled-event'
        elif pair_marker or competition or re.search(r'\bworld cup\b', text):
            kind = 'event-unverified'
        else:
            kind = 'other'
    result['sportKind'] = kind
    if kind in {'live-event', 'live-labelled-event', 'fixture', 'event-unverified', 'highlights', 'replay'} and not item.get('teams'):
        pair = _match_teams(title, competition, item.get('synopsis', ''))
        if pair:
            result['teams'] = pair
    # Alias fields are derived only from explicit participants and the recognised
    # competition. A studio preview's prose cannot make a team a participant.
    aliases = _aliases(competition)
    team_lookup = {key(a): (name, *values) for name, values in aliases.items() for a in (name, *values)}
    terms = [a for name in (result.get('teams') or []) if isinstance(name, str) for a in team_lookup.get(key(name), (name,))]
    if competition in COMPETITIONS:
        terms.extend((competition, *COMPETITIONS[competition]))
    if competition in RUGBY_COMPETITIONS:
        terms.extend(('Rugby', 'Rugby Union'))
    if terms:
        result['sportAliases'] = list(dict.fromkeys(terms))
    return result


def reconcile_rugby(rows):
    """Match one verified broadcast to one Irish EPG transmission.

    Keep the editorial record's own timestamps. An EPG check can corroborate
    coverage but cannot renew the fixture or subscription evidence.
    """
    pairs = {}
    canonical = {key(alias): club for club, aliases in RUGBY.items() for alias in (club, *aliases)}
    for row in rows:
        teams = row.get("teams") or []
        if (row.get("category") != "Sport" or row.get("competition") not in RUGBY_COMPETITIONS
                or row.get("status") != "confirmed" or row.get("market") != "IE"
                or row.get("stale") or row.get("publicationEligible") is False
                or not row.get("channel") or not row.get("start") or len(teams) != 2
                or not all(isinstance(team, str) and team for team in teams)
                or row.get("alternatives")):
            continue
        sides = tuple(canonical.get(key(team), team) for team in teams)
        slot = (row["channel"], row["start"], row["competition"], sides)
        pairs.setdefault(slot, []).append(row)
    merged, removed = {}, set()
    for group in pairs.values():
        if len(group) != 2:
            continue
        manual, provider = sorted(group, key=lambda row: row["source"] != "verified")
        if (manual["source"] != "verified" or manual.get("sportKind") != "live-event"
                or not manual.get("fixtureStart") or not manual.get("rightsUrl")
                # A verified Irish broadcast can match without an organiser
                # reference only with identical confirmed coverage boundaries.
                # This never adds independent evidence for the kickoff.
                or not (manual.get("fixtureUrl") and manual.get("fixtureVerifiedAt")
                        or manual.get("endConfidence") == provider.get("endConfidence") == "confirmed"
                        and manual.get("end") == provider.get("end") and manual.get("end")
                        and manual["start"] <= manual["fixtureStart"] < manual["end"])
                or provider["source"] != "sky-epg-authorised" or provider.get("scheduleRegion") != "IE"
                or provider.get("sportKind") != "live-labelled-event" or provider.get("corroboration")
                or any(manual.get(k) and provider.get(k) and manual[k] != provider[k]
                       for k in ("end", "fixtureStart", "eventId"))):
            continue
        merged[manual["id"]] = {**manual, "corroboration": [*manual.get("corroboration", []), evidence(provider)]}
        removed.add(provider["id"])
    return [merged.get(row["id"], row) for row in rows if row["id"] not in removed]
