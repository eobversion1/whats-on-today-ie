"""V375 pre-change review of a verified public production snapshot."""
import hashlib
import json
import sys
from collections import defaultdict
from datetime import datetime, UTC
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from guide.quality import fresh, remaining, slot_reason, schedule_audit
from guide.model import iso, utc

def main(site):
    manifest = json.loads((site / "build-provenance.json").read_text())
    payload = (site / "data/schedule.json").read_bytes()
    assert manifest["sourceCommit"] == "700d4cb5b66466ff063f215743514eae6481faea"
    assert hashlib.sha256(payload).hexdigest() == manifest["scheduleSha256"]
    now = datetime(2026, 12, 16, 22, 59, 5, tzinfo=UTC)
    document = json.loads(payload)
    rows = document["listings"]
    fields = ("source", "title", "category", "market", "start", "end", "endConfidence",
              "season", "episodeNumber", "episodeId", "seriesId", "programmeId", "skyEventId",
              "skyServiceId", "scheduleRegion", "broadcast", "providerNewFlag", "originalDate",
              "sportKind", "competition", "eventId", "teams", "url")
    def evidence(row):
        return {k: row[k] for k in fields if k in row}
    slots = defaultdict(list)
    intervals = defaultdict(dict)
    for row in rows:
        if row.get("status") != "confirmed" or not fresh(row, now):
            continue
        if row.get("channel") and row.get("start") and remaining(row, now):
            slots[(row["channel"], iso(utc(row["start"])))].append(row)
        for offer in (row, *row.get("alternatives", [])):
            if (not offer.get("channel") or not offer.get("start") or not fresh(offer, now)
                    or offer.get("status", "confirmed") != "confirmed"
                    or offer.get("endConfidence") != "confirmed" or not offer.get("end")):
                continue
            start, end = utc(offer["start"]), utc(offer["end"])
            if end > now:
                key = (start, end)
                intervals[offer["channel"]].setdefault(key, []).append(offer)
    conflicts = 0
    for (channel, start), pair in sorted(slots.items()):
        if len(pair) > 1:
            conflicts += 1
            print("PAIR", channel, start, slot_reason(pair), json.dumps([evidence(r) for r in pair], ensure_ascii=True))
    overlaps = 0
    for channel, ranges in sorted(intervals.items()):
        by_start = {}
        for (start, end), offers in ranges.items():
            if start not in by_start or end > by_start[start][0]:
                by_start[start] = end, offers
        active = None
        for start, (end, offers) in sorted(by_start.items()):
            if active and start < active[0]:
                overlaps += 1
                print("OVERLAP", channel, json.dumps([evidence(r) for r in active[1]+offers], ensure_ascii=True))
            if not active or end > active[0]:
                active = end, offers
    audit = schedule_audit(document, now)
    assert conflicts == audit["startConflicts"] and overlaps == audit["overlappingStarts"]
    print("AUDIT", json.dumps(audit))
    for row in rows:
        if row.get("date") in {"2026-12-19", "2026-12-20"} and "darts" in row.get("title", "").lower() and row.get("sportKind") == "live-event":
            print("DARTS", row.get("channel"), json.dumps(evidence(row), ensure_ascii=True))
            for alt in row.get("alternatives", []):
                print("DARTS ALT", alt.get("channel"), json.dumps(evidence(alt), ensure_ascii=True))

if __name__ == "__main__":
    main(Path(sys.argv[1]))
