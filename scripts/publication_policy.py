"""Shared publication boundary for the static site and the portable edition."""
import argparse
import json
import re
from datetime import date, datetime
import sys
from pathlib import Path

POLICY = json.loads(Path(__file__).with_suffix('.json').read_text(encoding='utf-8'))
ALLOWED = frozenset(POLICY['listings'])
DISCOVERY = frozenset(POLICY['discoveryDiagnostics'])


def _provider_link(item):
    """Recognise only existing authorised adapter URL shapes, not URL prefixes.

    Corroboration may contain only a URL, while full records also carry service
    metadata. Validate that metadata when present; never infer a channel.
    """
    from guide import bbc_rms, sky_services
    source = item["source"]
    url = item.get("url")
    if not isinstance(url, str):
        return False
    if source == "sky-epg-authorised":
        match = re.fullmatch(r"https://awk\.epgsky\.com/hawk/linear/schedule/([0-9]{8})/([0-9]+)", url)
        if not match:
            return False
        day, service = match.groups()
        try:
            date.fromisoformat(day)
        except ValueError:
            return False
        region = item.get("scheduleRegion")
        if region is not None and (not isinstance(region, str) or region not in sky_services.SEEDS):
            return False
        directories = (sky_services.SEEDS[region],) if region else sky_services.SEEDS.values()
        channels = {seeds[service][0] for seeds in directories if service in seeds}
        return (bool(channels) and item.get("skyServiceId", service) == service
                and (item.get("channel") is None or item["channel"] in channels))
    if source == "bbc-rms-authorised":
        match = re.fullmatch(r"https://rms\.api\.bbc\.co\.uk/v2/broadcasts/schedules/([a-z0-9_]+)/([0-9]{4}-[0-9]{2}-[0-9]{2})", url)
        if not match:
            return False
        service, day = match.groups()
        try:
            date.fromisoformat(day)
        except ValueError:
            return False
        channel = bbc_rms.SERVICES.get(service)
        return (channel is not None and item.get("bbcServiceId", service) == service
                and (item.get("channel") is None or item["channel"] == channel))
    if source == "liveradio-rte-gold":
        from guide import liveradio
        return (url == liveradio.URL and item.get("channel", "rte-gold") == "rte-gold"
                and item.get("category", "Radio") == "Radio" and item.get("market", "IE") == "IE"
                and item.get("watchUrl", liveradio.PLAYER) == liveradio.PLAYER)
    if source == "virgin-authorised":
        # The existing fallback adapter emits /access-services-tv-guide and
        # an optional quoted programme anchor. Keep the historical /tv-guide
        # path compatible, without allowing arbitrary suffixes or queries.
        return bool(re.fullmatch(
            r"https://www\.virginmediatelevision\.ie/(?:access-services-tv-guide|tv-guide)(?:#[A-Za-z0-9._~/%-]+)?", url))
    return True


def _eligible(item):
    if not isinstance(item, dict) or item.get('source') not in ALLOWED or item.get('publicationEligible') is False:
        return False
    if not _provider_link(item):
        return False
    for name in ('alternatives', 'corroboration'):
        nested = item.get(name, [])
        if not isinstance(nested, list) or not all(_eligible(child) for child in nested):
            return False
    return True


# The publication envelope is intentionally narrow. Listing metadata evolves,
# so block explicitly private payload fields throughout nested structures as well.
PUBLIC_ENVELOPE = frozenset({"schemaVersion", "market", "timezone", "attemptedAt", "lastSuccessful",
                             "range", "listings", "sources", "streamingCoverage", "distribution",
                             "channelChecks", "quality", "metadata"})
PRIVATE_FIELDS = frozenset({"privateprofile", "ownerprofile", "preferences", "watchlist", "accesstoken",
                            "refreshtoken", "apikey", "password", "privatekey", "authorization",
                            "credentials", "rawresponse", "rawproviderresponse", "candidatequeue",
                            "personalexport", "cookies"})


def _check_private_fields(value):
    if isinstance(value, dict):
        for name, child in value.items():
            if re.sub(r"[^a-z0-9]", "", name.lower()) in PRIVATE_FIELDS:
                raise ValueError("Unexpected private payload field in public edition")
            _check_private_fields(child)
    elif isinstance(value, list):
        for child in value:
            _check_private_fields(child)


def check_public(data):
    if not isinstance(data, dict) or set(data) - PUBLIC_ENVELOPE:
        raise ValueError("Unexpected public snapshot envelope")
    _check_private_fields(data)
    if data.get('distribution') != 'public':
        raise ValueError('Build public Pages from a fresh --public refresh')
    if any(item.get('source') in DISCOVERY for item in data['listings']):
        raise ValueError('Private provider input present. Discovery candidates must never enter public listings')
    if not all(_eligible(item) for item in data['listings']):
        raise ValueError('Private provider input present or missing listing provenance')
    # New slot-review diagnostics must be closed aggregate counts, not raw
    # provider identity fields. Older snapshots may omit this extension.
    audit = data.get("quality", {}).get("audit", {})
    if "startConflictReasons" in audit:
        from guide.quality import SLOT_REASONS
        reasons = audit["startConflictReasons"]
        if (not isinstance(reasons, dict) or set(reasons) != set(SLOT_REASONS)
                or any(type(n) is not int or n < 0 for n in reasons.values())
                or type(audit.get("startConflicts")) is not int
                or sum(reasons.values()) != audit["startConflicts"]):
            raise ValueError("Invalid aggregate slot conflict diagnostics")
    # Streaming discovery may cross the publication boundary only as counts.
    from guide.refresh import RELEASE_SERVICES
    coverage = data.get("streamingCoverage", {})
    if "byDate" in coverage:
        for day, platforms in coverage["byDate"].items():
            date.fromisoformat(day)
            if not isinstance(platforms, dict) or not set(platforms) <= set(RELEASE_SERVICES):
                raise ValueError("Unexpected streaming platform diagnostics")
            for counts in platforms.values():
                if (not isinstance(counts, dict) or set(counts) != {"confirmed", "unverifiedEpisodes"}
                        or any(type(n) is not int or n < 0 for n in counts.values())):
                    raise ValueError("Streaming platform diagnostics must contain counts only")
    for day, counts in coverage.get("filmCandidatesByDate", {}).items():
        date.fromisoformat(day)
        if (not isinstance(counts, dict) or set(counts) != {"awaitingConfirmation", "unknownPlatform", "olderEvidence"}
                or any(type(n) is not int or n < 0 for n in counts.values())
                or counts["unknownPlatform"] > counts["awaitingConfirmation"]
                or counts["olderEvidence"] > counts["awaitingConfirmation"]):
            raise ValueError("Film discovery diagnostics must contain aggregate counts only")
    # Even disabled providers have an entry in Source Health. Only static
    # registry information and empty diagnostics may cross that boundary.
    from guide.refresh import SOURCES
    for source in data['sources']:
        ident = source['id']
        if ident not in SOURCES:
            raise ValueError('Unknown source in public diagnostics')
        name, kind, url, note = SOURCES[ident]
        if (source.get('name'), source.get('kind'), source.get('url'), source.get('note')) != (name, kind, url, note):
            raise ValueError('Unexpected public source identity')
        fields = {'id','name','kind','url','note','count','status','lastAttempt','lastSuccess',
                  'checks','errors','range','channels','competitions'}
        if ident in DISCOVERY:
            fields.add('candidateCount')
        if set(source) != fields:
            raise ValueError('Unexpected public diagnostic fields')
        if ident not in ALLOWED | DISCOVERY:
            empty = dict(id=ident, name=name, kind=kind, url=url, note=note, count=0,
                         status='unsupported', lastAttempt=None, lastSuccess=None, checks={},
                         errors=[], range=None, channels=[], competitions=[])
            if source != empty:
                raise ValueError('Restricted source diagnostics in public edition')
        if ident in DISCOVERY:
            if (source['count'] != 0 or source['channels'] or source['competitions']
                    or type(source['candidateCount']) is not int or source['candidateCount'] < 0):
                raise ValueError('Discovery diagnostics may contain aggregates only')
            if source['status'] not in {'ok','empty','unsupported','partial','failed'}:
                raise ValueError('Invalid discovery status')
            for day, state in source['checks'].items():
                date.fromisoformat(day)
                if state not in {'ok','partial','failed'}:
                    raise ValueError('Invalid discovery check')
            for day in source['range'] or []:
                date.fromisoformat(day)
            for stamp in (source['lastSuccess'], source['lastAttempt']):
                if stamp and datetime.fromisoformat(stamp).tzinfo is None:
                    raise ValueError('Invalid discovery timestamp')
            if any(not re.fullmatch(r'HTTP [0-9]{3}|[A-Za-z]+Error|TimeoutError', error)
                   for error in source['errors']):
                raise ValueError('Unrecognised discovery error')



if __name__ == '__main__':
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('schedule', type=Path)
    args = parser.parse_args()
    check_public(json.loads(args.schedule.read_text()))
