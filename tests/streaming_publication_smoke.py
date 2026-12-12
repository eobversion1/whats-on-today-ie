"""Synthetic end-to-end Pages + portable release smoke test; requires Node.
Run from repository root: python -m tests.streaming_publication_smoke if tests
is a package, or python tests/streaming_publication_smoke.py.
No network calls, real schedules, repository writes or deployment.
"""
from datetime import datetime, UTC
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import json
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from guide.model import listing
from guide.refresh import published_snapshot
from guide.streaming import discover
from guide.config import DUBLIN
from scripts import build as builder


def main():
    now = datetime.now(UTC)
    day = now.astimezone(DUBLIN).date()
    ds, stamp = day.isoformat(), now.isoformat()
    raw = {"airdate": ds, "id": 1901, "season": 1, "number": 1,
           "url": "https://www.tvmaze.com/episodes/1901/synthetic",
           "_embedded": {"show": {"id": 500, "name": "Synthetic Discovery Only",
                                  "webChannel": {"name": "Netflix", "country": None}}}}
    candidates = discover([raw], day=ds)
    # Two preferred genres satisfy the EXISTING editorial threshold; this test
    # deliberately avoids changing scoring just to make the fixture appear.
    confirmed = [listing("Synthetic Confirmed Series", "Streaming", "tvmaze-web-ie",
                         f"https://www.tvmaze.com/episodes/200{n}/synthetic", day=ds,
                         platform="Netflix", market="IE", broadcast="New", seriesId="tvmaze:show:600",
                         episodeId=f"tvmaze:200{n}", season=1, episodeNumber=n,
                         genres=["Drama", "Comedy"], externalRating=9.0) for n in (1, 2)]
    units = {k: {"source": s, "day": ds, "rows": r, "attemptedAt": stamp, "succeededAt": stamp}
             for k, s, r in [("candidate", "tvmaze-web-global", candidates), ("confirmed", "tvmaze-web-ie", confirmed)]}
    publication = published_snapshot(units, now, day, day)
    publication["distribution"] = "public"
    with TemporaryDirectory() as temp:
        temp = Path(temp)
        site, dist, edition = temp / "site", temp / "dist", temp / "edition"
        shutil.copytree(ROOT / "site", site, ignore=shutil.ignore_patterns("schedule.json", "private-profile.json"))
        schedule = site / "data/schedule.json"
        schedule.write_text(json.dumps(publication))
        subprocess.run([sys.executable, str(ROOT / "scripts/check_publication.py"), str(schedule)], check=True)
        with patch.multiple(builder, ROOT=temp, SITE=site, DIST=dist):
            builder.build(None, public=True)
            cmd = ["node", str(ROOT / "scripts/github_edition.mjs"), str(dist), str(edition),
                   "ireland-guide-1-1.html", "example/synthetic-guide"]
            subprocess.run(cmd, check=True)
            assert "Synthetic Discovery Only" not in (dist / "data/schedule.json").read_text()
            assert "Synthetic Discovery Only" not in (edition / "ireland-guide-1-1.html").read_text()
            assert "2 episodes released" in (edition / "notes.md").read_text()
            assert not list(dist.rglob("*candidates*"))
            print("PASS: public Pages build and portable GitHub edition; unconfirmed candidate absent, confirmed batch grouped, diagnostics retained.")
            publication["listings"].append({**confirmed[0], "source": "tvmaze-web-global"})
            schedule.write_text(json.dumps(publication))
            try:
                builder.build(None, public=True)
            except ValueError as exc:
                assert "Discovery candidates" in str(exc)
            else:
                raise AssertionError("Public build accepted a discovery candidate")
            (dist / "data/schedule.json").write_text(json.dumps(publication))
            rejected = subprocess.run(cmd, capture_output=True, text=True)
            assert rejected.returncode != 0 and "Private provider input present" in rejected.stderr
            print("PASS: both builders reject a deliberately contaminated candidate listing.")


if __name__ == "__main__":
    main()
