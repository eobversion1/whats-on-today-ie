"""Refresh and verify the owner-private Site without exposing access credentials."""
import argparse
import json
import os
import sys
from pathlib import Path
from urllib.request import HTTPRedirectHandler, Request, build_opener

from .config import DATA, ROOT
from .refresh import main as refresh_main, read_json, write_json

CACHE = ROOT / ".cache" / "units.json"


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def run(url, token, *, pull=True):
    from urllib.parse import urlsplit
    parsed = urlsplit(url)
    if parsed.scheme != "https" or not parsed.hostname or not parsed.hostname.endswith(".chatgpt.site"):
        raise ValueError("Site URL must be a hosted chatgpt.site HTTPS origin")
    url = f"https://{parsed.netloc}"
    opener = build_opener(NoRedirect())
    headers = {"OAI-Sites-Authorization": f"Bearer {token}", "Content-Type": "application/json"}

    def remote(path, payload=None):
        data = json.dumps(payload, ensure_ascii=False).encode() if payload is not None else None
        request = Request(url + path, data=data, headers=headers)
        with opener.open(request, timeout=30) as response:
            return json.load(response)

    if pull:
        units = remote("/api/cache")
        if units:
            write_json(CACHE, units)
    os.environ["GUIDE_PRIVATE_VIRGIN"] = "1"
    if refresh_main() != 0:
        return 1
    schedule = read_json(DATA / "schedule.json", {})
    units = read_json(CACHE, {})
    result = remote("/api/schedule", {"schedule": schedule, "units": units})
    readback = remote("/api/health")
    if result["attemptedAt"] != readback.get("attemptedAt") or not readback.get("persisted"):
        raise RuntimeError("The refresh did not verify on the published Site")
    print(json.dumps(readback))
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stdin", action="store_true", help="Read Site access from a non-echoed JSON stdin stream")
    parser.add_argument("--no-pull", action="store_true", help="Use the local last-good cache")
    arguments = parser.parse_args()
    settings = json.loads(sys.stdin.readline()) if arguments.stdin else {
        "url": os.environ["GUIDE_SITE_URL"], "token": os.environ["GUIDE_SITE_TOKEN"]
    }
    sys.argv[1:] = []
    return run(settings["url"], settings["token"], pull=not arguments.no_pull)


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, ValueError, RuntimeError) as error:
        # Keep requests, identity headers and response bodies out of logs.
        print(f"Site refresh failed: {type(error).__name__} {getattr(error, 'code', '')}", file=sys.stderr)
        raise SystemExit(1)
