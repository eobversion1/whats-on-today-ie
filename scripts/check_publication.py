"""Reject unusable releases and report source health to the operator."""
import json
import sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo


def check(path):
    data = json.loads(path.read_text())
    today = datetime.now(ZoneInfo("Europe/Dublin")).date().isoformat()
    rows = data["listings"]
    if data["market"] != "IE" or data["timezone"] != "Europe/Dublin" or data["schemaVersion"] != 1:
        raise ValueError("Unexpected schedule format")
    if len({item["id"] for item in rows}) != len(rows):
        raise ValueError("Listing identifiers must be unique")
    if not any(item["date"] >= today for item in rows):
        raise ValueError("No current or upcoming rows. Retain the previous deployment.")
    if not any(item["source"] != "verified" and item["date"] >= today for item in rows):
        raise ValueError("Only manual announcements remain. Retain the last network-backed release.")
    print(f'{len(rows)} dated listings. Snapshot generated {data["attemptedAt"]}.')
    for source in data["sources"]:
        print(f'- {source["name"]} — {source["status"]}, {source["count"]} rows')


if __name__ == "__main__":
    check(Path(sys.argv[1]))
