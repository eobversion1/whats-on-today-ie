"""Reject unusable releases and report source health to the operator."""
import json
import sys
from datetime import UTC, datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from guide.quality import validate

if __package__:
    from .publication_policy import check_public
else:
    from publication_policy import check_public


def check(path):
    data = json.loads(path.read_text())
    rows = data["listings"]
    if data.get("distribution") == "public":
        check_public(data)
    result = validate(data, datetime.now(UTC))
    print(f'Quality: {data.get("quality", result)["status"]}; {result["freshNetworkRows"]} fresh network-backed rows; {result["staleRows"]} older rows.')
    print("Schedule audit at validation", result["audit"])
    for warning in data.get("quality", result)["warnings"]:
        print(f'- {warning}')
    print(f'{len(rows)} dated listings. Snapshot generated {data["attemptedAt"]}.')
    for source in data["sources"]:
        print(f'- {source["name"]} — {source["status"]}, {source["count"]} rows')


if __name__ == "__main__":
    check(Path(sys.argv[1]))
