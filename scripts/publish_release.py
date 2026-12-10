"""Publish a new private GitHub edition, keeping the previous download until activation."""
import json
import os
import re
import subprocess
from pathlib import Path

repo = os.environ["GITHUB_REPOSITORY"]
tag = "daily-guide"
folder = Path("edition")
asset, = folder.glob("ireland-guide-*.html")


def gh(*arguments):
    return subprocess.check_output(["gh", *arguments], text=True)


metadata = json.loads(gh("api", "repos/" + repo))
if metadata["private"] is not True:
    raise SystemExit("Daily guide publication requires a private repository")
# List authenticated releases. A failed API call must never be treated as an absent release.
releases = json.loads(gh("api", "--paginate", "--slurp", f"repos/{repo}/releases?per_page=100"))
existing = next((r for page in releases for r in page if r["tag_name"] == tag), None)
settings = ["--repo", repo, "--notes-file", str(folder / "notes.md"), "--title", "Your Irish viewing guide"]
if existing:
    gh("release", "upload", tag, str(asset), "--repo", repo)
    gh("release", "edit", tag, *settings)
    for old in existing["assets"]:
        if old["name"] != asset.name and re.fullmatch(r"ireland-guide-\d+-\d+\.html", old["name"]):
            gh("release", "delete-asset", tag, old["name"], "--yes", "--repo", repo)
else:
    gh("release", "create", tag, str(asset), *settings, "--target", os.environ["GITHUB_SHA"])
print(gh("release", "view", tag, "--repo", repo, "--json", "url", "--jq", ".url").strip())
