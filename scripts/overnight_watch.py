"""One bounded follow-up for an overnight publication, independent of cron delivery."""
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts.operational_watch import DUBLIN, MISSED_REFRESH_AGE, stamp
from scripts.publication_run import fetch


def watch(run, read, clock, sleep):
    # A manually dispatched recovery must not start another recovery chain.
    if (run["event"] not in ("schedule", "push") or run["head_branch"] != "main"
            or run["conclusion"] != "success" or run["path"] != ".github/workflows/refresh.yml"):
        return False
    completed = stamp(run["updated_at"])
    if not 1 <= completed.astimezone(DUBLIN).hour < 4:
        return False
    expected = (str(run["id"]), str(run["run_attempt"]), run["head_sha"])
    anchor = None
    # Poll the small public manifest only. A superseding publication retires
    # this check. The existing health workflow independently validates the
    # complete public files, current clock, active runs and cooldown.
    # Nine successful observations span two hours. Share a separate, bounded
    # retry allowance across transport errors and stale Pages edges.
    retries = 11
    for attempt in range(9 + retries):
        try:
            doc = json.loads(read("build-provenance.json", attempt))
            identity = (doc["workflowRunId"], doc["workflowRunAttempt"], doc["sourceCommit"])
            checked = stamp(doc["sourceCheckedAt"])
            version = (int(identity[0]), int(identity[1]))
        except (OSError, KeyError, TypeError, ValueError, AttributeError) as error:
            print("Manifest unavailable:", type(error).__name__, flush=True)
            if not retries:
                raise
            retries -= 1
            sleep(30)
            continue
        if version < (run["id"], run["run_attempt"]):
            # A coalesced refresh may have skipped publication altogether.
            # Never use an older run or attempt to set or satisfy the timer.
            if not retries:
                print("::warning::Pages still shows an older edition. No follow-up authorised.")
                return False
            print(f"Older Pages manifest {version}, retrying in 30s", flush=True)
            retries -= 1
            sleep(30)
            continue
        if identity != expected:
            print("This run is not the current publication.")
            return False
        if checked > completed or (anchor is not None and anchor != checked):
            raise ValueError("Inconsistent publication time")
        anchor = checked
        now = clock()
        remaining = (checked + MISSED_REFRESH_AGE - now).total_seconds()
        print(f"{now.isoformat()} checked publication {run['id']}, {remaining:.0f}s to follow-up", flush=True)
        if remaining <= 0:
            return True
        sleep(min(900, remaining))
    raise RuntimeError("Overnight check did not reach a decision")


if __name__ == "__main__":
    event = json.loads(Path(os.environ["GITHUB_EVENT_PATH"]).read_text())
    due = watch(event["workflow_run"], fetch, lambda: datetime.now(timezone.utc), time.sleep)
    with open(os.environ["GITHUB_OUTPUT"], "a") as out:
        print(f"due={str(due).lower()}", file=out)
