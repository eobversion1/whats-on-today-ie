"""Reject unusable releases and report source health to the operator."""
import json
import os
import subprocess
import tempfile
import sys
from datetime import UTC, datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from guide.quality import validate

if __package__:
    from .publication_policy import check_public
    from .source_review import report as source_review, dependency_report
else:
    from publication_policy import check_public
    from source_review import report as source_review, dependency_report


def check(path):
    data = json.loads(path.read_text())
    rows = data["listings"]
    if data.get("distribution") == "public":
        check_public(data)
    now = datetime.now(UTC)
    result = validate(data, now)
    print(f'Quality: {data.get("quality", result)["status"]}; {result["freshNetworkRows"]} fresh network-backed rows; {result["staleRows"]} older rows.')
    print("Schedule audit at validation", result["audit"])
    for warning in data.get("quality", result)["warnings"]:
        print(f'- {warning}')
    print(f'{len(rows)} dated listings. Snapshot generated {data["attemptedAt"]}.')
    for source in data["sources"]:
        print(f'- {source["name"]} — {source["status"]}, {source["count"]} rows')
    source_review(data, now)
    dependency_report(data, now)


def editorial_gate(path):
    root = Path(__file__).resolve().parents[1]
    now = datetime.now(UTC).isoformat()
    command = ["node", str(root / "scripts/editorial_gate.mjs"), str(path.resolve().parent), now]
    if "--editorial-source-contract" in sys.argv[2:]:
        command.extend(str(root / "guide" / name) for name in
                       ("editorial_broadcasts.json", "launch_announcements.json"))
    raw = subprocess.check_output(command, text=True)
    report = json.loads(raw)
    print("\n### Seven-day production editorial acceptance")
    print(f'Commit: {os.environ.get("GITHUB_SHA", "local")}; snapshot: {report["snapshot"]}; evaluation clock: {report["clock"]}.', flush=True)
    for day in report["days"]:
        print(f'\n- {day["day"]}: {day["coverage"]} {day["editionCount"]} editorial cards; {day["timelineCount"]} personal timeline listings ({day["eligibleCount"]} before curation).')
        print("  - Protected opportunities: " + (", ".join(day["required"]) or "none identified in source rows"))
        print("  - Overview: " + ("; ".join(f'{r["at"]} {r["title"]}' for r in day["overview"]) or "no viewing picks"))
        print("  - Other acclaimed prime-time films: " + ("; ".join(f'{r["at"]} {r["title"]}' for r in day["contenders"]) or "none"))
        for note in day.get("reviewNotes", []):
            print(f'  - Review {day["day"]} · {note}')
            if os.environ.get("GITHUB_ACTIONS") == "true":
                safe = note.replace("%", "%25").replace("\n", "%0A").replace("\r", "%0D")
                print(f'::warning title=Coverage review {day["day"]}::{safe}')
        for label in day["expired"]:
            print(f"  - Historical dated evidence expired for {label}; current transmission must have independent or continuity evidence.")
        for label in day.get("renewalGaps", []):
            print(f"  - DATED EDITORIAL RENEWAL REQUIRED: {label}. No adequate current proof through the next refresh window.")
        for event in day.get("eventReviews", []):
            if event["expiresBeforeAiring"] or event["unresolved"]:
                print(f'  - EVENT EVIDENCE REVIEW REQUIRED: {event["title"]} {event["start"]}; evidence checked {event["verifiedAt"]}; ' +
                      ("no current proof through the next refresh window." if event["unresolved"] else
                       "recheck before transmission; current evidence expires before airing."))
                if os.environ.get("GITHUB_ACTIONS") == "true":
                    print(f'::warning title=Editorial evidence review::{event["title"]} {event["start"]} needs a dated source recheck before airing.')
        for soap in day["soapCoverage"]:
            if not soap["eligible"]:
                print(f'  - {soap["name"]}: no eligible episode confirmed ({soap["evidence"]} matching source rows); review dated coverage, not assumed cancellation.')
        evidence = day["soapSource"]
        if not any(k.startswith("soap:") for k in day["required"]):
            print("  - Soap coverage advisory: no eligible original-outlet episode found; no transmission inferred.")
        # Deduplicate evidence in the summary, including rejected rows.
        labels = sorted({f'{r["title"]} [{r["channel"]}] {r["reason"]}' for r in evidence})
        if labels:
            print("  - Soap source evidence: " + "; ".join(labels))
    if report["failures"]:
        raise SystemExit("Editorial release gate failed:\n" + "\n".join(report["failures"]))
    if "--editorial-browser" in sys.argv[2:]:
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "editorial-report.json"
            out.write_text(raw)
            subprocess.run([sys.executable, str(root / "tests/production_editorial_gate.py"),
                            str(path.resolve().parent.parent), str(out)], check=True)
    report_path = os.environ.get("GUIDE_ACCEPTED_EDITORIAL_REPORT")
    if report_path:
        Path(report_path).write_text(raw)
    print("PASS: protected editorial selections and headline rules across seven refreshed dates.")


if __name__ == "__main__":
    path = Path(sys.argv[1])
    check(path)
    editorial_gate(path)
