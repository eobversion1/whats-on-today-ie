"""One bounded follow-up for a verified publication, independent of cron delivery."""
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts.operational_watch import DUBLIN, MISSED_REFRESH_AGE, stamp
from scripts.publication_run import fetch


def watch(run, read, clock, sleep, *, preventive_id=None, all_hours=False):
    if (run["head_branch"] != "main"
            or run["conclusion"] != "success" or run["path"] != ".github/workflows/refresh.yml"):
        return False
    completed = stamp(run["updated_at"])
    if preventive_id is None:
        if run["event"] not in ("schedule", "push"):
            return False
        if not all_hours and not 1 <= completed.astimezone(DUBLIN).hour < 4:
            return False
    elif (run["event"] != "workflow_dispatch" or run["id"] != preventive_id
          or run["run_attempt"] != 1):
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
    raise RuntimeError("Publication check did not reach a decision")


def preventive_watch(run_id, api, read, clock, sleep):
    """Observe only the preventive run returned to this scheduled health check."""
    if type(run_id) is not int or run_id < 1:
        raise ValueError("Invalid preventive dispatch")
    for attempt in range(21):
        run = api(f"runs/{run_id}")
        if run["id"] != run_id or run["run_attempt"] != 1:
            return False
        if run["status"] == "completed":
            if run["conclusion"] != "success":
                return False
            jobs = api(f"runs/{run_id}/attempts/1/jobs")["jobs"]
            if not any(j["name"] == "pages" and j["conclusion"] == "success" for j in jobs):
                return False
            return watch(run, read, clock, sleep, preventive_id=run_id)
        if attempt < 20:
            sleep(60)
    print("::warning::Preventive run has not completed. No follow-up authorised.")
    return False


if __name__ == "__main__":
    def now():
        return datetime.now(timezone.utc)

    if os.environ.get("PREVENTIVE_RUN"):
        from scripts.publication_run import api
        if os.environ["GITHUB_EVENT_NAME"] != "schedule":
            raise ValueError("Only a scheduled health check can start a preventive observer")
        due = preventive_watch(int(os.environ["PREVENTIVE_RUN"]), api, fetch, now, time.sleep)
    else:
        event = json.loads(Path(os.environ["GITHUB_EVENT_PATH"]).read_text())
        run = event["workflow_run"]
        # A coalesced run has no Pages job. It must not retire the observer
        # of the last real deployment or start a second timer.
        from scripts.publication_run import api
        jobs = api(f"runs/{run['id']}/attempts/{run['run_attempt']}/jobs")["jobs"]
        published = any(j["name"] == "pages" and j["conclusion"] == "success" for j in jobs)
        due = published and watch(run, fetch, now, time.sleep, all_hours=True)
    with open(os.environ["GITHUB_OUTPUT"], "a") as out:
        print(f"due={str(due).lower()}", file=out)
