"""Build the portable static site and the owner-private Sites Worker archive."""
import argparse
import base64
import json
import mimetypes
import shutil
import tarfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "site"
DIST = ROOT / "dist"


PUBLIC_FILES = (
    "index.html", "app.js", "logic.js", "style.css", "sw.js", "manifest.webmanifest",
    "icon.svg", "icon-192.png", "icon-512.png", "data/schedule.json", "data/channels.json",
    "data/editorial.json", "data/public-defaults.json",
)


def build(archive, public=False):
    source = ROOT / "site" / "data" / "schedule.json"
    if not source.exists():
        raise SystemExit("Run python -m guide.refresh before building.")
    if public:
        data = json.loads(source.read_text())
        if data.get("distribution") != "public":
            raise ValueError("Build public Pages from a fresh --public refresh")
        if any(s["id"] in {"xmltv", "virgin", "sportsdb"} and s["status"] != "unsupported" for s in data["sources"]):
            raise ValueError("Public build contains a restricted source")
    dist = DIST
    if dist.exists():
        shutil.rmtree(dist)
    if public:
        for name in PUBLIC_FILES:
            destination = dist / name
            destination.parent.mkdir(exist_ok=True, parents=True)
            shutil.copyfile(SITE / name, destination)
        return
    if not archive:
        shutil.copytree(SITE, dist, ignore=shutil.ignore_patterns("package.json"))
        return
    assets = {}
    for path in SITE.rglob("*"):
        if not path.is_file() or path.name == "package.json":
            continue
        mime = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
        binary = mime == "image/png"
        value = base64.b64encode(path.read_bytes()).decode() if binary else path.read_text(encoding="utf-8")
        assets["/" + path.relative_to(SITE).as_posix()] = [mime, value, binary]
    output = dist / "server" / "index.js"
    output.parent.mkdir(parents=True)
    (dist / ".openai").mkdir()
    shutil.copyfile(ROOT / ".openai" / "hosting.json", dist / ".openai" / "hosting.json")
    host = (ROOT / "worker" / "host.js").read_text(encoding="utf-8")
    output.write_text(host + "\nconst assets = " + json.dumps(assets, ensure_ascii=False) +
                      ";\nexport default createHost(assets);\n", encoding="utf-8")
    with tarfile.open(archive, "w:gz") as artifact:
        artifact.add(output, arcname="dist/server/index.js")
        artifact.add(dist / ".openai" / "hosting.json", arcname="dist/.openai/hosting.json")
    print(f"Built {archive} ({archive.stat().st_size} bytes)")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    options = parser.add_mutually_exclusive_group()
    options.add_argument("--archive", type=Path)
    options.add_argument("--public", action="store_true")
    args = parser.parse_args()
    build(args.archive, args.public)
