"""Operator-only source review. No programme names, IDs, URLs or raw provider data."""
from collections import Counter, defaultdict
from guide.config import DUBLIN
from guide.model import iso, utc
from guide.quality import fresh, remaining, slot_reason, SLOT_REASONS


def review(document, now):
    """Use the exact same slot population as the publication quality audit."""
    slots = defaultdict(list)
    for row in document["listings"]:
        if (row.get("status") == "confirmed" and fresh(row, now)
                and remaining(row, now) and row.get("channel") and row.get("start")):
            slots[(row["channel"], iso(utc(row["start"])))].append(row)
    collisions = Counter()
    for (channel, start), rows in slots.items():
        if len(rows) < 2:
            continue
        day = utc(start).astimezone(DUBLIN).date().isoformat()
        providers = tuple(sorted({r.get("source") or "unknown" for r in rows}))
        collisions[(day, channel, slot_reason(rows), providers)] += 1
    today = now.astimezone(DUBLIN).date().isoformat()
    gaps = sorted((day, channel, check["status"])
                  for day, checks in document.get("channelChecks", {}).items()
                  if day >= today for channel, check in checks.items()
                  if check["status"] != "complete")
    return collisions, gaps


def report(document, now):
    collisions, gaps = review(document, now)
    print("\n### Source review (operator diagnostics; not a merge decision)")
    print(f"{sum(collisions.values())} remaining simultaneous-start review signals.")
    for (day, channel, reason, providers), count in sorted(collisions.items()):
        print(f"- {day} / {channel} / {SLOT_REASONS[reason]} / {' + '.join(providers)}: {count}")
    print(f"{len(gaps)} incomplete current or future service-day checks.")
    older = Counter((row.get("date"), row.get("channel")) for row in document["listings"]
                    if remaining(row, now) and not fresh(row, now))
    for day, channel, status in gaps:
        check = document["channelChecks"][day][channel]
        reason = check.get("failureKind", status)
        last = check.get("checkedAt") or "none"
        print(f"- {day} / {channel}: {status} ({reason}), last check with data {last}, "
              f"{older[day, channel]} older remaining listings on this channel and date.")
    print("Source labels are provenance, not proof of independent corroboration.")

def dependencies(document, now):
    """Count observed fresh future coverage by channel and source.

    Count distinct transmission slots, not rows, and do not treat corroboration
    links or discovery candidates as independent schedule coverage.
    """
    sources = defaultdict(set)
    unique = defaultdict(set)
    for row in document["listings"]:
        if row.get("status") != "confirmed" or row.get("publicationEligible") is False:
            continue
        for offer in (row, *row.get("alternatives", [])):
            if (not offer.get("channel") or not offer.get("start")
                    or offer.get("status", "confirmed") != "confirmed" or not fresh(offer, now)
                    or utc(offer.get("end") or offer["start"]) <= now):
                continue
            provider = offer.get("source")
            if not provider:
                continue
            slot = (offer["channel"], iso(utc(offer["start"])))
            sources[slot].add(provider)
    by_channel = defaultdict(set)
    for (channel, start), providers in sources.items():
        by_channel[channel].update(providers)
        if len(providers) == 1:
            unique[next(iter(providers))].add((channel, start))
    return dict(by_channel), {provider: len(slots) for provider, slots in unique.items()}


def dependency_report(document, now):
    channels, unique = dependencies(document, now)
    grouped = defaultdict(list)
    for channel, providers in channels.items():
        if len(providers) == 1:
            grouped[next(iter(providers))].append(channel)
    print("\n### Observed source dependencies (fresh upcoming channel offers)")
    for provider, outlets in sorted(grouped.items()):
        print(f"- {provider}: {len(outlets)} single-source channels: {', '.join(sorted(outlets))}")
    for provider, count in sorted(unique.items()):
        print(f"- {provider}: {count} slots with no other visible fresh source offer")
    print(f"{sum(len(v) > 1 for v in channels.values())} channels have multiple observed source labels; this does not establish interchangeable feeds or complete coverage.")
