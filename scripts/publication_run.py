"""Select actual Pages publications, coalesce queued work and verify public files."""
import hashlib
import json
import os
import subprocess
import sys
import time
from datetime import datetime, timedelta, timezone
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo

DUBLIN = ZoneInfo("Europe/Dublin")


def api(path):
    return json.loads(subprocess.check_output(
        ["gh", "api", f"repos/{os.environ['GITHUB_REPOSITORY']}/actions/{path}"], timeout=30))


def prior_publication(before):
    # A coalesced run succeeds with skipped jobs. It has no accepted ledger
    # or Pages artifact and must never become the next restore baseline.
    runs = api("workflows/refresh.yml/runs?branch=main&status=success&per_page=20")
    for run in sorted(runs["workflow_runs"], key=lambda r: r["id"], reverse=True):
        if run["id"] >= before or run["conclusion"] != "success":
            continue
        jobs = api(f"runs/{run['id']}/attempts/{run['run_attempt']}/jobs")["jobs"]
        if any(j["name"] == "pages" and j["conclusion"] == "success" for j in jobs):
            return run
    raise ValueError("No previous successful Pages publication found")


def fetch(name, attempt):
    token = f"{os.environ['GITHUB_RUN_ID']}-{os.environ['GITHUB_RUN_ATTEMPT']}-{attempt}"
    url = os.environ["PAGE_URL"].rstrip("/") + "/" + name + "?verify=" + token
    with urlopen(Request(url, headers={"Cache-Control": "no-cache"}), timeout=25) as response:
        return response.read()


def checked(name, digest, attempt):
    data = fetch(name, attempt)
    actual = hashlib.sha256(data).hexdigest()
    if actual != digest:
        raise ValueError(f"{name} expected {digest}, received {actual}")
    return data


def duplicate(run, now):
    # This guard is only for due-only triggers in the serialized queue.
    if run["head_sha"] != os.environ["GITHUB_SHA"]:
        return False
    if now - datetime.fromisoformat(run["updated_at"]) >= timedelta(minutes=15):
        return False
    manifest = json.loads(fetch("build-provenance.json", "queue"))
    if (manifest["sourceCommit"], manifest["workflowRunId"], manifest["workflowRunAttempt"]) != (
            run["head_sha"], str(run["id"]), str(run["run_attempt"])):
        return False
    stamp = datetime.fromisoformat(manifest["sourceCheckedAt"])
    if (not timedelta(0) <= now - stamp < timedelta(minutes=15)
            or stamp.astimezone(DUBLIN).date() != now.astimezone(DUBLIN).date()):
        return False
    schedule = json.loads(checked("data/schedule.json", manifest["scheduleSha256"], "queue"))
    checked("editorial-ledger.json", manifest["editorialLedgerSha256"], "queue")
    checks = schedule["channelChecks"]
    days = [checks.get((now.astimezone(DUBLIN).date() + timedelta(days=i)).isoformat())
            for i in range(7)]
    return (datetime.fromisoformat(schedule["attemptedAt"]) == stamp and all(days)
            and all(unit["status"] == "complete" for d in days[:2] for unit in d.values())
            and all(unit["status"] != "deferred" for d in days for unit in d.values()))


def verify(expected, delays=(0, 10, 10, 15, 20, 30, 45, 60, 90, 90)):
    # Read the small provenance file first while the previous build propagates.
    for attempt, delay in enumerate(delays, 1):
        if delay:
            time.sleep(delay)
        try:
            for name, digest in expected.items():
                checked(name, digest, attempt)
        except (OSError, ValueError) as error:
            print(f"Verification {attempt}: {name}: {error}", flush=True)
            continue
        print(f"Public provenance, schedule and ledger match the validated build on attempt {attempt}.")
        return
    raise SystemExit("::error::Public files did not converge on the validated build.")


def main():
    if sys.argv[1] == "verify":
        verify({"build-provenance.json": os.environ["EXPECTED_MANIFEST"],
                "data/schedule.json": os.environ["EXPECTED_SHA"],
                "editorial-ledger.json": os.environ["EXPECTED_LEDGER"]})
        return
    run = prior_publication(int(sys.argv[2]))
    if sys.argv[1] == "previous":
        print(run["id"], run["run_attempt"])
        return
    skip = False
    if os.environ["DUE_ONLY"] == "true":
        try:
            skip = duplicate(run, datetime.now(timezone.utc))
        except (OSError, ValueError, KeyError, TypeError) as error:
            print(f"Could not confirm a duplicate, continuing refresh: {error}")
    if skip:
        print(f"Recent verified publication {run['id']} already covers this queued refresh.")
    with open(os.environ["GITHUB_OUTPUT"], "a") as out:
        print(f"skip={str(skip).lower()}", file=out)
        print(f"prior={run['id']} {run['run_attempt']} {run['head_sha']}", file=out)


if __name__ == "__main__":
    main()
