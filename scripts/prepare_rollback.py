"""Generate and rehearse a reverse patch with a temporary Git index. Never write a branch."""
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

# Leave generated listings, caches and evidence ledgers to the current production refresh.
SCOPES = ["site", "guide", "scripts", "tests", ".github/workflows", "README.md",
          ":(exclude)site/data/schedule.json", ":(exclude)**/editorial-ledger.json",
          ":(exclude)**/build-provenance.json"]


def prepare(base, out, cwd="."):
    if not re.fullmatch("[a-f0-9]{40}", base):
        raise ValueError("Invalid previous release")
    out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as work:
        env = dict(os.environ, GIT_INDEX_FILE=str(Path(work) / "index"))

        def git(*args, payload=None):
            return subprocess.run(["git", *args], input=payload, stdout=subprocess.PIPE,
                                  check=True, env=env, cwd=cwd).stdout

        head = git("rev-parse", "HEAD").decode().strip()
        patch = git("diff", "--binary", "--full-index", "--no-renames", head, base, "--", *SCOPES)
        git("read-tree", head)
        if patch:
            git("apply", "--cached", "--binary", "--whitespace=nowarn", "-", payload=patch)
            (out / "rollback.patch").write_bytes(patch)
        git("diff", "--quiet", "--cached", base, "--", *SCOPES)
        report = dict(candidate=head, restore=base, reversePatchBytes=len(patch), checked=True)
        (out / "rollback.json").write_text(json.dumps(report, indent=2))
        print("Rollback rehearsal passed", report)


if __name__ == "__main__":
    prepare(sys.argv[1], Path(sys.argv[2]))
