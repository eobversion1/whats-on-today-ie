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
    for day, channel, status in gaps:
        print(f"- {day} / {channel}: {status}; retain existing freshness and eligibility rules.")
    print("Source labels are provenance, not proof of independent corroboration.")
