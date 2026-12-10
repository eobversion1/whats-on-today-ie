"""Atomically activate a complete static release on a private host."""
import fcntl
import json
import os
import shutil
import sys
import tempfile
from pathlib import Path

from check_publication import check


def publish(source, root):
    root.mkdir(parents=True, exist_ok=True)
    with (root / "publish.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        schedule = source / "data/schedule.json"
        check(schedule)
        active = root / "current/data/schedule.json"
        if active.is_file() and json.loads(active.read_text())["attemptedAt"] > json.loads(schedule.read_text())["attemptedAt"]:
            raise ValueError("A newer snapshot is already active")
        activate(source, root)


def activate(source, root):
    releases = root / "releases"
    releases.mkdir(parents=True, exist_ok=True)
    release = Path(tempfile.mkdtemp(dir=releases, prefix="guide-"))
    current = root / "current"
    previous = current.resolve() if current.is_symlink() else None
    with tempfile.TemporaryDirectory(dir=root) as scratch:
        shutil.copytree(source, release, dirs_exist_ok=True)
        candidate = Path(scratch) / "current"
        candidate.symlink_to(release)
        os.replace(candidate, current)
    for old in releases.glob("guide-*"):
        if old not in {release, previous} and old.is_dir() and not old.is_symlink():
            shutil.rmtree(old)


if __name__ == "__main__":
    publish(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve())
