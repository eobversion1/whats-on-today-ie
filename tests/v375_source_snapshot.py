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

    # A release must demonstrate the narrow correction on the same real data,
    # not merely make the aggregate warning disappear.
    from guide.reconciliation import amended_overnight_sport
    from scripts.publication_policy import check_public
    import shutil
    import tempfile
    import subprocess
    corrected = amended_overnight_sport(rows, now)
    before_by_id = {r["id"]: r for r in rows}
    after_by_id = {r["id"]: r for r in corrected}
    removed = [r for uid, r in before_by_id.items() if uid not in after_by_id]
    changed = [r for uid, r in after_by_id.items() if r != before_by_id[uid]]
    print("REVISION EVIDENCE", json.dumps([{**evidence(r), "verifiedAt": r.get("verifiedAt")}
          for r in rows if r.get("channel") == "tnt-sports-4" and r.get("skyEventId") in {"Efc8-401", "Efc8-405"}]))
    assert len(removed) == len(changed) == 1, (removed, changed)
    assert removed[0]["skyEventId"] == changed[0]["skyEventId"] == "Efc8-401"
    assert removed[0]["start"] == "2026-12-20T23:15:00Z"
    assert changed[0]["start"] == "2026-12-20T23:00:00Z" and changed[0]["end"] == "2026-12-21T00:00:00Z"
    assert changed[0]["corroboration"][0]["id"] == removed[0]["id"]
    assert changed[0]["verifiedAt"] == before_by_id[changed[0]["id"]]["verifiedAt"]
    assert not any(r.get("sportKind") != "other" for r in removed + changed)
    candidate = {**document, "listings": corrected}
    after = schedule_audit(candidate, now)
    assert after == {**audit, "overlappingStarts": 0}, (audit, after)
    candidate["quality"] = {**document["quality"], "audit": after}
    check_public(candidate)
    clock = now.isoformat()
    def projection(path):
        return json.loads(subprocess.check_output(["node", str(ROOT / "scripts/editorial_gate.mjs"),
            str(path / "data"), clock, str(ROOT / "guide/editorial_broadcasts.json"),
            str(ROOT / "guide/launch_announcements.json")], text=True))
    baseline = projection(site)
    with tempfile.TemporaryDirectory() as work:
        preview = Path(work) / "site"
        shutil.copytree(site, preview)
        (preview / "data/schedule.json").write_text(json.dumps(candidate))
        result = projection(preview)
        assert not result["failures"], result["failures"]
        for left, right in zip(baseline["days"], result["days"], strict=True):
            for field in ("required", "overview", "stageKeys", "editionCount", "timelineCount"):
                assert left[field] == right[field], (left["day"], field)
        report = Path(work) / "report.json"
        report.write_text(json.dumps(result))
        subprocess.run([sys.executable, str(ROOT / "tests/production_editorial_gate.py"),
                        str(preview), str(report)], check=True)
    print("PASS: exact V374 snapshot; two overlap signals removed, all other audit values and seven-day editorial projections preserved.")

if __name__ == "__main__":
    main(Path(sys.argv[1]))
