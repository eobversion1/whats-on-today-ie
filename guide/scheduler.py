"""Run the standalone updater on startup and at six Irish slots each day."""
import argparse
import fcntl
import json
import logging
import subprocess
import sys
import time
from datetime import datetime, timedelta
from pathlib import Path

from .config import DUBLIN, ROOT
from .refresh import read_json, write_json

HOURS = (6, 9, 12, 15, 18, 21)


def slot(now):
    local = now.astimezone(DUBLIN)
    candidates = [local.replace(hour=h, minute=0, second=0, microsecond=0) for h in HOURS]
    return max((due for due in candidates if due <= local), default=candidates[-1] - timedelta(days=1))


def cycle(root):
    cache = root / "state"
    cache.mkdir(parents=True, exist_ok=True)
    state_path = cache / "scheduler.json"
    due = slot(datetime.now(DUBLIN)).isoformat()
    with (cache / "scheduler.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        if read_json(state_path, {}).get("slot") == due:
            return
        output = ROOT / "site/data/schedule.json"
        for command in [
            ["-m", "guide.refresh", "--cache", str(cache), "--output", str(output)],
            ["scripts/check_publication.py", str(output)],
            ["scripts/build.py"],
            ["scripts/publish_private.py", "dist", str(root)],
        ]:
            subprocess.run([sys.executable, *command], cwd=ROOT, check=True)
        write_json(state_path, {"slot": due, "completedAt": datetime.now(DUBLIN).isoformat(),
                                "listings": len(json.loads(output.read_text())["listings"])})
        print(f"Published slot {due}", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    options = parser.parse_args()
    while True:
        try:
            cycle(options.root.resolve())
            time.sleep(45)
        except (OSError, ValueError, subprocess.SubprocessError):
            logging.exception("Refresh failed. Retrying in five minutes.")
            time.sleep(300)


if __name__ == "__main__":
    main()
