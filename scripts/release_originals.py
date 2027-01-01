"""Flag renumbered protected originals before a release can outlive their proof."""
from datetime import datetime, timedelta, timezone
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from guide import editorial_renewal as renewal
from guide.model import utc
from guide.sources import verified_entries
from scripts.editorial_ledger import read_ledger
from scripts.operational_watch import snapshot_identity


def pending(rows, bindings, facts, now):
    by_provider = {b["provider"]["id"]: b for b in bindings.values()}
    reviewed = {f["id"]: f for f in facts if renewal.original(f)}
    for row in rows:
        offers = [row] if row.get("source") == renewal.SKY else row.get("corroboration", [])
        for offer in offers:
            b = by_provider.get(offer.get("id"))
            if not b or offer.get("source") != renewal.SKY:
                continue
            p, m = b["provider"], b["manual"]
            if (not now < utc(p["start"]) or row.get("stale") or row.get("status") != "confirmed"
                    or list(renewal.slot(row) or ()) != m["slot"] or row.get("end") != m["end"]
                    or offer.get("programmeId") != p["programmeId"]
                    or type(row.get("episodeNumber")) is not int
                    or row["episodeNumber"] == p.get("episodeNumber")):
                continue
            # A matching title alone cannot refresh the ledger. Examine the
            # exact reviewed slot against the current clock, not the build clock.
            if utc(m["checkedAt"]) + timedelta(hours=36) > now + timedelta(hours=4):
                continue
            fact = reviewed.get(m["id"])
            if (fact and list(renewal.slot(fact)) == m["slot"] and fact.get("end") == m["end"]
                    and utc(m["checkedAt"]) < utc(fact["verifiedAt"]) <= now
                    and now - utc(fact["verifiedAt"]) <= timedelta(hours=32)):
                continue
            yield row["title"], row["start"]


def check(site, now):
    manifest = site/"build-provenance.json"
    _, data = snapshot_identity(site/"data", manifest)
    ledger = read_ledger(site/"editorial-ledger.json", manifest, now)
    facts = verified_entries("guide/editorial_broadcasts.json")
    problems = list(pending(data["listings"], ledger["bindings"], facts, now))
    for title, start in problems:
        print("Review dated episode before promotion:", title, start)
    if problems:
        raise SystemExit("Protected episode numbering changed close to evidence expiry.")
    print("Release check passed for time-sensitive original episode numbering.")


if __name__ == "__main__":
    check(Path(sys.argv[1]), datetime.now(timezone.utc))
