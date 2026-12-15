"""V365 public-snapshot health and bounded recovery policy.

Compare the default editorial projection at its own publication clock and at
the current clock, for the same Irish civil date. No programme is fabricated,
made fresh, or selected by this monitor. Only public schedule assets are read.
"""
import argparse
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
import subprocess
import sys
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
DUBLIN = ZoneInfo("Europe/Dublin")
MAX_SNAPSHOT_AGE = timedelta(hours=5)
RECOVERY_COOLDOWN = timedelta(hours=2)
ACTIVE = {"queued", "in_progress", "requested", "waiting", "pending"}


def stamp(value):
    dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if dt.tzinfo is None:
        raise ValueError("timestamp needs timezone")
    return dt


def age_reasons(snapshot, now):
    age = now - stamp(snapshot["attemptedAt"])
    if age < -timedelta(minutes=5):
        return ["snapshot timestamp is in the future"]
    if age >= MAX_SNAPSHOT_AGE:
        return [f"public snapshot is {age.total_seconds()/3600:.1f} hours old (limit 5h)"]
    return []


def projection_reasons(baseline, current, now):
    day = now.astimezone(DUBLIN).date().isoformat()
    before = next((d for d in baseline["days"] if d["day"] == day), None)
    after = next((d for d in current["days"] if d["day"] == day), None)
    if before is None or after is None:
        return ["current Irish day not covered by both editorial projections"]
    reasons = []
    # The timeline deliberately retains elapsed eligible broadcasts. Compare
    # like-for-like counts, not a declining count of upcoming-only programmes.
    old, new = before["timelineCount"], after["timelineCount"]
    if old >= 8 and old - new >= 5 and new <= old * 0.75:
        reasons.append(f"For You eligibility fell from {old} to {new} on {day}")
    elif old >= 3 and new == 0:
        reasons.append(f"For You lost all {old} eligible listings on {day}")
    if current.get("failures"):
        reasons.append("current editorial acceptance has " + str(len(current["failures"])) + " failure(s)")
    print(f"{day}: publication projection {old}; current projection {new}", flush=True)
    return reasons


def recovery_blocker(runs, now):
    if any(r.get("status") in ACTIVE for r in runs):
        return "active refresh already exists"
    if any(r.get("event") == "workflow_dispatch"
           and timedelta(0) <= now - stamp(r["created_at"]) < RECOVERY_COOLDOWN
           for r in runs):
        return "manual or watchdog refresh attempted within two hours"
    return None


def gate(directory, clock):
    # Reuse the production editorial acceptance engine rather than inventing
    # new ranking logic. Omit dated external contracts here: the live snapshot
    # may predate the current repository's evidence catalogue.
    raw = subprocess.check_output(
        ["node", str(ROOT / "scripts/editorial_gate.mjs"), str(directory),
         clock.isoformat()], text=True, timeout=60)
    return json.loads(raw)


def assess(directory, now):
    data = json.loads((directory / "schedule.json").read_text())
    reasons = age_reasons(data, now)
    published = stamp(data["attemptedAt"])
    if published > now + timedelta(minutes=5):
        return reasons
    baseline = gate(directory, published)
    current = gate(directory, now)
    return reasons + projection_reasons(baseline, current, now)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dir", type=Path)
    parser.add_argument("--runs", type=Path)
    args = parser.parse_args()
    now = datetime.now(timezone.utc)
    if args.runs:
        runs = json.loads(args.runs.read_text())["workflow_runs"]
        blocker = recovery_blocker(runs, now)
        print(blocker or "dispatch")
        return 0
    if not args.dir:
        parser.error("--dir or --runs is required")
    try:
        reasons = assess(args.dir, now)
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as error:
        reasons = [f"public health check could not validate the schedule: {error}"]
    for reason in reasons:
        print("DEGRADED: " + reason, flush=True)
    if not reasons:
        print("HEALTHY: current public schedule and editorial eligibility", flush=True)
    return int(bool(reasons))


if __name__ == "__main__":
    sys.exit(main())
