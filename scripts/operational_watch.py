"""V382 exact protected-programme health and bounded recovery policy.

Compare the default editorial projection at its own publication clock and at
the current clock, for the same Irish civil date. No programme is fabricated,
made fresh, or selected by this monitor. Only public schedule assets are read.
"""
import argparse
import hashlib
import json
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path
import subprocess
import sys
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
DUBLIN = ZoneInfo("Europe/Dublin")
MAX_SNAPSHOT_AGE = timedelta(hours=5)
MISSED_REFRESH_AGE = timedelta(hours=2)
PREVENTIVE_AGE = timedelta(hours=3)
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


def preventive_due(snapshot, now):
    """Use an earlier due-only opportunity when both EPG feeds are safe to retry."""
    age = now - stamp(snapshot["attemptedAt"])
    # A recent publication can carry older service checks. Once an hourly
    # slot is missed, recover a due batch without waiting for snapshot age
    # alone. Never count failures or deferrals as completed observations.
    if timedelta(minutes=75) <= age < MISSED_REFRESH_AGE and safe_epg_checks(snapshot):
        today = now.astimezone(DUBLIN).date().isoformat()
        checks = snapshot.get("channelChecks", {}).get(today, {})
        due = sum(unit.get("status") == "complete" and bool(unit.get("checkedAt"))
                  and now - stamp(unit["checkedAt"]) >= timedelta(hours=6)
                  for unit in checks.values())
        return bool(checks) and due * 4 >= len(checks)
    if MISSED_REFRESH_AGE <= age < PREVENTIVE_AGE:
        return safe_epg_checks(snapshot)
    return PREVENTIVE_AGE <= age < MAX_SNAPSHOT_AGE


def safe_epg_checks(snapshot):
    epg = {"sky-epg-authorised", "bbc-rms-authorised"}
    # IncompleteDay records a verified gap in one day, not a provider pause.
    # The affected check stays incomplete and never counts as a deferral.
    safe = {"DeferredError", "ScheduleGapError", "ScheduleOverlapError",
            "ScheduleIdentityError", "IncompleteDay"}
    feeds = {f["id"]: f for f in snapshot.get("sources", []) if f.get("id") in epg}
    return set(feeds) == epg and all(set(f.get("errors", [])) <= safe for f in feeds.values())


def original_check_due(snapshot, now):
    """Catch a missed hourly slot before the four-hour editorial gate trips."""
    from guide.editorial_renewal import deadline, fresh, original
    age = now - stamp(snapshot["attemptedAt"])
    if not timedelta(minutes=75) <= age < PREVENTIVE_AGE or not safe_epg_checks(snapshot):
        return False
    today = now.astimezone(DUBLIN).date().isoformat()
    checks = snapshot.get("channelChecks", {}).get(today, {})
    for row in snapshot.get("listings", []):
        if row.get("date") != today or not original(row):
            continue
        check = checks.get(row["channel"], {})
        if (check.get("status") == "complete" and check.get("checkedAt")
                and now - stamp(check["checkedAt"]) >= timedelta(hours=4)
                and fresh(row, deadline(row, now)) and not fresh(row, deadline(row, now, 6))):
            return True
    return False


def coverage_backlog(snapshot, now):
    """Recover large backlogs promptly and smaller multi-day gaps after a missed hourly slot.

    A rate limit, access denial or transport failure is not budget pressure.
    Ignore yesterday's retained diagnostics and never retry on failures alone.
    """
    age = now - stamp(snapshot["attemptedAt"])
    if not timedelta(minutes=15) <= age < PREVENTIVE_AGE:
        return False
    if not safe_epg_checks(snapshot):
        return False
    today = now.astimezone(DUBLIN).date()
    checks = snapshot.get("channelChecks", {})
    week = [checks.get((today + timedelta(days=n)).isoformat(), {}) for n in range(7)]
    if not all(week):
        return False
    counts = [sum(unit.get("status") == "deferred" for unit in day.values()) for day in week]
    size = max(map(len, week))
    # A busy same-day recheck can exhaust the budget partway through
    # tomorrow. Recover a fifth of a day concentrated on either near date
    # after the same 15-minute grace, even if later dates are complete.
    # Two adjacent forward days can both lose their main networks long
    # before the full-week threshold. Keep the single distant-day guard.
    # Four medium queues on 30 December (41 checks) survived both
    # pairwise thresholds. Catch a distributed half-day in the same grace
    # window, provided at least three dates have material deferrals.
    if size and sum(counts[2:]) * 2 >= size and sum(n >= 5 for n in counts[2:]) >= 3:
        return True
    if size and min(counts[2:4]) * 5 >= size:
        return True
    if sum(counts) >= size or max(counts[:2]) * 5 >= size:
        return True
    # Give the normal hourly run a 15-minute grace period. A quarter
    # service-day across multiple dates merits one due-only catch-up.
    # The existing active-run guard and two-hour cooldown still apply.
    return (age >= timedelta(minutes=75) and sum(counts) * 4 >= size
            and sum(n >= 5 for n in counts) >= 2)


def projection_reasons(baseline, current, now):
    day = now.astimezone(DUBLIN).date().isoformat()
    before = next((d for d in baseline["days"] if d["day"] == day), None)
    after = next((d for d in current["days"] if d["day"] == day), None)
    if before is None or after is None:
        return ["current Irish day not covered by both editorial projections"]
    reasons = []
    # Keep the pre-curation loss alarm even when radio selection masks a
    # feed outage. Also compare the actual default timeline, including elapsed rows.
    for field, label in (("eligibleCount", "eligibility"), ("timelineCount", "timeline")):
        if field == "eligibleCount" and (field not in before or field not in after):
            continue  # Historical reports only had timelineCount.
        old, new = before[field], after[field]
        print(f"{day} For You {label}: publication projection {old}; current projection {new}", flush=True)
        if old >= 8 and old - new >= 5 and new <= old * 0.75:
            reasons.append(f"For You {label} fell from {old} to {new} on {day}")
        elif old >= 3 and new == 0:
            reasons.append(f"For You {label} lost all {old} listings on {day}")
    if current.get("failures"):
        reasons.append("current editorial acceptance has " + str(len(current["failures"])) + " failure(s)")
    return reasons


def forward_losses(previous, current, now):
    """Compare like Irish dates, never array offsets or elapsed days."""
    today = now.astimezone(DUBLIN).date().isoformat()
    prior = {d["day"]: d for d in previous["days"]}
    for day in current["days"]:
        date = day["day"]
        if date <= today or date not in prior:
            continue
        changes = []
        for field, label in (("timelineCount", "timeline"), ("editionCount", "cards")):
            old, new = prior[date].get(field), day.get(field)
            if old is not None and new is not None and old - new >= 5 and new * 5 <= old * 4:
                changes.append(f"{label} {old} to {new}")
        if changes:
            yield f"{date} For You fell since previous verified release: " + ", ".join(changes)


def recovery_blocker(runs, now):
    if any(r.get("status") in ACTIVE for r in runs):
        return "active refresh already exists"
    if any(r.get("event") == "workflow_dispatch"
           and timedelta(0) <= now - stamp(r["created_at"]) < RECOVERY_COOLDOWN
           for r in runs):
        return "manual or watchdog refresh attempted within two hours"
    return None


def gate(directory, clock, catalogue=None):
    command = ["node", str(ROOT / "scripts/editorial_gate.mjs"), str(directory), clock.isoformat()]
    if catalogue:
        command.extend(str(catalogue / name) for name in
                       ("editorial_broadcasts.json", "launch_announcements.json"))
    return json.loads(subprocess.check_output(command, text=True, timeout=60))


def snapshot_identity(directory, manifest):
    """Reject mixed or unauthenticated build identity before comparing rows."""
    doc = json.loads(manifest.read_text())
    payload = (directory / "schedule.json").read_bytes()
    if not re.fullmatch(r"[a-f0-9]{40}", doc.get("sourceCommit") or ""):
        raise ValueError("invalid deployed source commit")
    if not re.fullmatch(r"[0-9]+", str(doc.get("workflowRunId") or "")):
        raise ValueError("invalid deployed run identity")
    if hashlib.sha256(payload).hexdigest() != doc.get("scheduleSha256"):
        raise ValueError("public schedule hash does not match deployed provenance")
    data = json.loads(payload)
    if stamp(doc["sourceCheckedAt"]) != stamp(data["attemptedAt"]):
        raise ValueError("public schedule time does not match deployed provenance")
    return doc, data


def active(slot, now):
    start = stamp(slot["start"])
    end = stamp(slot["end"]) if slot.get("end") else start + timedelta(hours=3)
    return end > now


def near(slot, now):
    return active(slot, now) and stamp(slot["start"]) <= now + timedelta(hours=4)


def changed_originals(data, ledger, current, now):
    """A complete feed with a changed identity needs independent review."""
    from guide import editorial_renewal as renewal
    gaps = {key for day in current["days"] for key in day.get("renewalGaps", [])}
    if not gaps:
        return set()
    network = renewal.network_candidates(data["listings"], now)
    review = set()
    for binding in ledger["bindings"].values():
        manual = binding["manual"]
        slot = tuple(manual["slot"])
        kind, title, channel, start = slot
        prefix = "dated-tv" if kind == "TV" else "dated-soap"
        instant = stamp(start).isoformat(timespec="milliseconds").replace("+00:00", "Z")
        key = f"{prefix}:{title}:{channel}:{instant}"
        if key in gaps:
            proof = renewal.same_sky(network.get(slot, []), manual)
            if renewal.changed_fields(binding, proof):
                review.add(key)
    return review


def exact_findings(before, after, now, label, changed=()):
    """Compare actual exact transmission keys and each personal stage.

    An absent, expired, repeat-classified or moved row is not cancellation.
    Only fresh explicit change evidence for the same key can explain loss.
    """
    recover, operator, notes = [], [], []
    days = {d["day"]: d for d in after["days"]}
    for day in before["days"]:
        current = days.get(day["day"])
        if current is None:
            continue  # never compare a date outside the common rolling horizon
        visible = {r["key"]: r for r in current.get("watchSlots", [])}
        for old in day.get("watchSlots", []):
            if not active(old, now):
                continue
            new = visible.get(old["key"])
            missing = set(old["stages"]) - set(new["stages"] if new else [])
            if missing and old["key"].startswith("darts:"):
                missing.difference_update(
                    join["stage"] for join in current.get("dartsJoins", [])
                    if all(join[field] == old.get(field) for field in ("key", "channel", "source", "end")))
            if not missing:
                continue
            explained = next((r for r in current.get("explicitChanges", [])
                              if r["key"] == old["key"] and r["source"] in (old["source"], "verified")
                              and stamp(r["verifiedAt"]) >= stamp(old["verifiedAt"])), None)
            text = f'{old["title"]} {old["start"]} [{old["key"]}]'
            if explained:
                notes.append(f"{label}: {text} explicitly {explained['status']}; source review recorded")
                continue
            state = current.get("watchSourceChecks", {}).get(old.get("channel"), "unverified")
            detail = "platform evidence" if old.get("platform") else f"channel check {state}"
            message = f"{label}: protected transmission missing from {', '.join(sorted(missing))}: {text}; {detail}"
            if state == "complete" and old["key"] in changed:
                operator.append(message + "; provider identity changed, recheck dated evidence")
            else:
                (operator if old.get("manualOnly") else recover).append(message)
    return recover, operator, notes


def expiry_findings(report, now):
    recover, operator, notes = [], [], []
    for day in report["days"]:
        for row in day.get("watchSlots", []):
            if not near(row, now):
                continue
            end = stamp(row["end"]) if row.get("end") else stamp(row["start"]) + timedelta(hours=3)
            expiry = stamp(row["expiresAt"])
            if expiry <= min(end, now + timedelta(minutes=75)):
                message = f'protected evidence expires imminently: {row["title"]} {row["start"]} at {row["expiresAt"]}'
                (operator if row.get("manualOnly") else recover).append(message)
        for note in day.get("reviewNotes", []):
            notes.append(f'{day["day"]} · {note}')
        for key in day.get("renewalGaps", []):
            notes.append(f'{day["day"]}: dated original source renewal required: {key}')
        for event in day.get("eventReviews", []):
            if not (event["expiresBeforeAiring"] or event.get("unresolved")):
                continue
            message = f'event source recheck required: {event["title"]} {event["start"]}; last independent evidence {event["verifiedAt"]}'
            # A platform-exclusive listing cannot be made fresh by forcing
            # the ordinary approved EPG jobs. Warn early, escalate near airing.
            if event["requiresPersonal"] and event["due"] and event.get("unresolved") and stamp(event["start"]) <= now + timedelta(hours=4):
                operator.append(message)
            else:
                notes.append(message)
    return recover, operator, notes


def assess(directory, now, catalogue=None, previous=None, manifest=None, previous_manifest=None, ledger_path=None):
    if manifest:
        identity, data = snapshot_identity(directory, manifest)
    else:
        data = json.loads((directory / "schedule.json").read_text())
    recover = age_reasons(data, now)
    operator, notes = [], []
    published = stamp(data["attemptedAt"])
    if published > now + timedelta(minutes=5):
        return recover, operator, notes
    baseline = gate(directory, published)
    current = gate(directory, now, catalogue)
    ledger = None
    changed = set()
    if manifest and identity.get("editorialLedgerSha256") and ledger_path:
        from scripts.editorial_ledger import read_ledger, baseline as ledger_baseline, missing_event_notes
        ledger = read_ledger(ledger_path, manifest, now)
        changed = changed_originals(data, ledger, current, now)
    # The former broad count alarm is retained. Classify exact gate failures
    # rather than forcing a network refresh for manual-only platform evidence.
    recover.extend(projection_reasons(baseline, {**current, "failures": []}, now))
    manual_keys = [e["liveKey"] or e["key"] for d in current["days"]
                   for e in d.get("eventReviews", []) if e["requiresPersonal"]]
    for failure in current.get("failures", []):
        target = operator if any(k in failure for k in manual_keys) else recover
        target.append("editorial acceptance: " + failure)
    for result in (exact_findings(baseline, current, now, "since publication", changed), expiry_findings(current, now)):
        for target, values in zip((recover, operator, notes), result):
            target.extend(values)
    if previous:
        try:
            if previous_manifest:
                _, old_data = snapshot_identity(previous, previous_manifest)
            else:
                old_data = json.loads((previous / "schedule.json").read_text())
            old_clock = stamp(old_data["attemptedAt"])
            if old_clock >= published:
                raise ValueError("comparison build is not older than live snapshot")
            prior = gate(previous, old_clock)
            # Counts alone cannot distinguish schedule changes from omissions.
            # Warn without blocking publication or bypassing provider guards.
            notes.extend(forward_losses(prior, current, now))
            for target, values in zip((recover, operator, notes),
                                      exact_findings(prior, current, now, "since previous verified release", changed)):
                target.extend(values)
        except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as error:
            notes.append(f"cross-release comparison unavailable: {error}")
    else:
        notes.append("cross-release comparison unavailable: no retained previous verified artifact")
    if manifest and identity.get("editorialLedgerSha256"):
        if ledger is None:
            operator.append("accepted durable editorial ledger unavailable")
        else:
            for target, values in zip((recover, operator, notes),
                                      exact_findings(ledger_baseline(ledger, now), current, now, "durable evidence ledger", changed)):
                target.extend(values)
            notes.extend(missing_event_notes(ledger, current, now))
    if catalogue is None:
        notes.append("independent deployed evidence catalogue unavailable")
    return tuple(list(dict.fromkeys(items)) for items in (recover, operator, notes))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dir", type=Path)
    parser.add_argument("--runs", type=Path)
    parser.add_argument("--catalogue", type=Path)
    parser.add_argument("--manifest", type=Path)
    parser.add_argument("--previous", type=Path)
    parser.add_argument("--previous-manifest", type=Path)
    parser.add_argument("--preventive", action="store_true",
                        help="Return 3 for a healthy snapshot due for preventive refresh")
    parser.add_argument("--identity-only", action="store_true")
    parser.add_argument("--ledger", type=Path)
    args = parser.parse_args()
    now = datetime.now(timezone.utc)
    if args.runs:
        runs = json.loads(args.runs.read_text())["workflow_runs"]
        blocker = recovery_blocker(runs, now)
        print(blocker or "dispatch")
        return 0
    if not args.dir:
        parser.error("--dir or --runs is required")
    if args.identity_only:
        identity, _ = snapshot_identity(args.dir, args.manifest)
        print(identity["sourceCommit"], identity["workflowRunId"])
        return 0
    try:
        recover, operator, notes = assess(args.dir, now, args.catalogue, args.previous,
                                          args.manifest, args.previous_manifest, args.ledger)
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as error:
        recover, operator, notes = [f"public health check could not validate the schedule: {error}"], [], []
    for note in notes:
        print("REVIEW: " + note, flush=True)
    for reason in operator:
        print("OPERATOR REQUIRED: " + reason, flush=True)
    for reason in recover:
        print("DEGRADED: " + reason, flush=True)
    if not recover and not operator:
        if args.preventive:
            snapshot = json.loads((args.dir / "schedule.json").read_text())
            if original_check_due(snapshot, now):
                print("REVIEW: dated original due for preventive schedule check", flush=True)
                return 3
            if coverage_backlog(snapshot, now):
                print("REVIEW: deferred channel checks meet catch-up threshold", flush=True)
                return 3
            if preventive_due(snapshot, now):
                print("HEALTHY: preventive refresh due before the five-hour limit", flush=True)
                return 3
        print("HEALTHY: current protected programme projections" +
              ("; review advisories remain" if notes else ""), flush=True)
    return 1 if recover else 2 if operator else 0


if __name__ == "__main__":
    sys.exit(main())
