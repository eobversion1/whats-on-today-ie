"""Renew exact dated editorial originals from approved, current schedule evidence.

An unchanged provider transmission can renew its *schedule* check, not the
date on which its original episode was independently established. The binding
is captured while both sources are current and remains specific to one airing.
"""
from datetime import timedelta
import logging
import os
import re

from .config import DUBLIN, key
from .model import iso, source_url, utc
from .quality import fresh

LOG = logging.getLogger("guide")
ORIGINALS = {
    ("TV", "the one show"): "bbc-one",
    ("Soaps", "fair city"): "rte-one",
    ("Soaps", "ros na run"): "tg4",
    ("Soaps", "eastenders"): "bbc-one",
    ("Soaps", "emmerdale"): "itv1",
    ("Soaps", "coronation street"): "itv1",
}
SKY = "sky-epg-authorised"
EPISODES = {"tvmaze-ie", "tvmaze-gb"}
REPEAT = re.compile(r"\b(?:repeat|repeated|replay|rerun|omnibus|encore)\b")


def slot(row):
    """Match the exact civil date, original outlet, title and UTC start."""
    try:
        title = re.sub(r"^(?:new |live )+", "", key(row["title"]))
        if title == "one show":
            title = "the one show"
        category = row["category"]
        if ORIGINALS.get((category, title)) != row.get("channel"):
            return None
        start = utc(row["start"])
        if start.astimezone(DUBLIN).date().isoformat() != row["date"]:
            return None
        return (category, title, row["channel"], iso(start))
    except (KeyError, TypeError, ValueError, OverflowError):
        return None


def original(row):
    return (row.get("source") == "verified" and row.get("status") == "confirmed"
            and row.get("publicationEligible") is not False and slot(row) is not None
            and row.get("broadcast") == "New" and row.get("originalDate") == row.get("date")
            and row.get("providerNewFlag") is not False and source_url(row.get("url"))
            and row.get("verifiedAt") and row.get("id"))


def within_week(row, now):
    today = now.astimezone(DUBLIN).date()
    return today.isoformat() <= row.get("date", "") < (today + timedelta(days=7)).isoformat()


def deadline(row, now, hours=4):
    return max(now, min(utc(row["start"]), now + timedelta(hours=hours)))


def proof_signature(row):
    # The authorised Sky row ID incorporates service/event identity and the
    # exact UTC transmission. Require a second content ID as well. A reused
    # series title, a moved slot, or a new repeat/episode flag is not continuity.
    if (row.get("source") != SKY or row.get("status") != "confirmed"
            or row.get("publicationEligible") is not True
            or not re.fullmatch(r"[0-9a-f]{20}", row.get("id") or "")
            or not isinstance(row.get("programmeId"), str)
            or not row["programmeId"].startswith("sky:") or not row.get("end")
            or slot(row) is None):
        return None
    return {field: row.get(field) for field in (
        "id", "programmeId", "start", "end", "channel", "category",
        "providerNewFlag", "providerNewLabel", "originalDate", "broadcast",
        "episodeId", "season", "episodeNumber", "seriesId", "seasonId")}


def manual_identity(row):
    return {"id": row["id"], "sourceUrl": row["url"],
            "checkedAt": row["verifiedAt"], "slot": list(slot(row)),
            "end": row.get("end")}


def exact_end(a, b):
    try:
        return bool(a.get("end") and b.get("end") and utc(a["end"]) == utc(b["end"]))
    except (TypeError, ValueError, OverflowError):
        return False


def network_candidates(rows, now):
    result = {}
    for row in rows:
        k = slot(row)
        if (k and row.get("source") in EPISODES | {SKY}
                and row.get("status") == "confirmed" and fresh(row, now)
                and source_url(row.get("url"))):
            result.setdefault(k, []).append(row)
    return result


def same_sky(rows, original_row):
    sky = [r for r in rows if r.get("source") == SKY]
    if not sky or any(not exact_end(r, original_row) for r in sky):
        return None
    signatures = [proof_signature(r) for r in sky]
    if not signatures[0] or any(s != signatures[0] for s in signatures):
        return None
    return max(sky, key=lambda r: utc(r["verifiedAt"]))


def changed_fields(binding, proof):
    """Compare only complete, unambiguous observations of a bound airing."""
    previous = binding.get("provider")
    current = proof_signature(proof) if proof else None
    if not isinstance(previous, dict) or not current or previous.keys() != current.keys():
        return ()
    return tuple(k for k, value in current.items() if previous[k] != value)


def capture_bindings(rows, old, now):
    """Keep immutable exact-airing bindings; never bootstrap from expired facts."""
    old = old if isinstance(old, dict) else {}
    network = network_candidates(rows, now)
    bindings = {}
    for row in rows:
        if not original(row) or not within_week(row, now):
            continue
        identity = manual_identity(row)
        existing = old.get(row["id"])
        if isinstance(existing, dict) and existing.get("manual") == identity:
            try:
                bound = utc(existing["boundAt"])
                checked = utc(identity["checkedAt"])
                if checked <= bound <= now and bound - checked <= timedelta(hours=36):
                    # Check before renew_rows skips a still-fresh original.
                    # Never silently replace the independently reviewed identity.
                    key = slot(row)
                    proof = same_sky(network.get(key, []), row)
                    changed = changed_fields(existing, proof)
                    if changed and utc(row["start"]) > now:
                        message = (f"Review {key[1]} on {key[2]} at {key[3]}: "
                                   f"provider changed {', '.join(changed)}. "
                                   "Recheck the dated original before renewal.")
                        LOG.warning("%s", message)
                        if os.environ.get("GITHUB_ACTIONS") == "true":
                            print("::warning title=Editorial evidence changed::" + message)
                    bindings[row["id"]] = existing
                    continue
            except (KeyError, TypeError, ValueError, OverflowError):
                pass
        if not fresh(row, now):
            continue
        proof = same_sky(network.get(slot(row), []), row)
        if proof:
            bindings[row["id"]] = {"manual": identity, "boundAt": iso(now),
                                    "provider": proof_signature(proof),
                                    "providerCheckedAt": proof["verifiedAt"]}
    return bindings


def positive(row):
    if (row.get("providerNewFlag") is False
            or REPEAT.search(key(row.get("broadcast") or ""))
            or REPEAT.search(key(row.get("title") or ""))
            or row.get("originalDate") not in (None, row.get("date"))):
        return False
    if row["source"] in EPISODES:
        return (row.get("broadcast") == "New" and row.get("originalDate") == row["date"]
                and isinstance(row.get("episodeId"), str)
                and row["episodeId"].startswith("tvmaze:"))
    return row.get("providerNewFlag") is True or row.get("providerNewLabel") is True


def renew_rows(rows, bindings, now):
    """Renew only from current exact evidence, preserving independent provenance."""
    candidates = network_candidates(rows, now)
    result = []
    renewed = 0
    for row in rows:
        if not original(row) or not within_week(row, now) or fresh(row, deadline(row, now, 8)):
            result.append(row)
            continue
        # Use a better exact check while there is still time to retry. An
        # optional renewal must cover the entire lookahead. Otherwise keep
        # the still-valid original and the usual four-hour hard requirement.
        optional = fresh(row, deadline(row, now))
        target = deadline(row, now, 8 if optional else 4)
        current_rows = candidates.get(slot(row), [])
        available = [r for r in current_rows
                     if exact_end(r, row) and fresh(r, target)]
        # A fresh independent dated episode outranks a secondary repeat flag.
        independent = [r for r in available if r["source"] in EPISODES and positive(r)]
        sky = same_sky(current_rows, row)
        if sky and not fresh(sky, target):
            sky = None
        proof = None
        method = None
        if independent and len({r["episodeId"] for r in independent}) == 1:
            proof = max(independent, key=lambda r: utc(r["verifiedAt"]))
            method = "fresh dated first-run evidence"
        elif not independent and sky and positive(sky):
            proof, method = sky, "fresh dated first-run evidence"
        elif not independent and sky:
            binding = bindings.get(row["id"]) if isinstance(bindings, dict) else None
            if (isinstance(binding, dict) and binding.get("manual") == manual_identity(row)
                    and binding.get("provider") == proof_signature(sky)):
                try:
                    bound = utc(binding["boundAt"])
                    prior = utc(binding["providerCheckedAt"])
                    manual = utc(row["verifiedAt"])
                    current = utc(sky["verifiedAt"])
                    if manual <= bound <= now and bound - manual <= timedelta(hours=36) and prior <= bound and current >= prior:
                        proof, method = sky, "unchanged independently verified transmission"
                except (KeyError, TypeError, ValueError, OverflowError):
                    pass
        if not proof or utc(proof["verifiedAt"]) <= utc(row["verifiedAt"]):
            result.append(row)
            if not optional:
                LOG.warning("Editorial evidence needs recheck: %s %s", row["title"], row["start"])
            continue
        # The independent original-episode fact and current schedule check
        # have separate provenance. No source timestamp is set to the runner
        # clock and no provider freshness window is extended.
        independent_fact = method == "fresh dated first-run evidence"
        updated = {**row, "verifiedAt": proof["verifiedAt"],
                   "retrievedAt": proof.get("retrievedAt") or proof["verifiedAt"],
                   "maxAgeHours": min(36, proof.get("maxAgeHours", 36)),
                   "stale": False,
                   "originalEvidenceVerifiedAt": proof["verifiedAt"] if independent_fact else row["verifiedAt"],
                   "originalEvidenceUrl": proof["url"] if independent_fact else row["url"],
                   "scheduleEvidenceUrl": proof["url"],
                   "changeNote": (row.get("changeNote") or "") + "; automatic schedule check: " + method + ".",
                   }
        result.append(updated)
        renewed += 1
        LOG.info("Editorial evidence renewed: %s %s (%s; checked %s)", row["title"], row["start"], method, proof["verifiedAt"])
    if renewed:
        LOG.info("Renewed %s exact editorial transmissions", renewed)
    return result


def enriched_units(units, now):
    """Only real successful check times may supply current evidence."""
    rows = []
    for unit in units.values():
        if unit.get("error") or not unit.get("succeededAt"):
            continue
        source = unit.get("source")
        if source not in EPISODES | {SKY, "verified"}:
            continue
        for row in unit.get("rows", []):
            if row.get("source") != source or slot(row) is None:
                continue
            stamp = row.get("verifiedAt") if source == "verified" else row.get("verifiedAt") or unit["succeededAt"]
            enriched = {**row, "verifiedAt": stamp, "retrievedAt": unit["succeededAt"],
                        "maxAgeHours": 36 if source == "verified" else unit.get("maxAgeHours", 36)}
            rows.append({**enriched, "stale": not fresh(enriched, now)})
    return rows
