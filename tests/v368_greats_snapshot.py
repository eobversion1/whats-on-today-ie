"""V368 premerge evidence: actual authorised Greats schedule + V367 release.

The new rows are added only to a local rehearsal, not a published snapshot.
Provider identities and coverage are validated by the same production parser.
"""
from datetime import datetime, UTC
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from guide import sky_epg, public_epg
from guide.config import DUBLIN
from guide.model import key, iso

BASE = "6383b574f5b0033e984b5c6306611dc16ed8cacf"
DIGEST = "03348c2220dd6c55659c57c1a0c5bf30c76d0961bb6c695663e5c4be2227a001"
DAY = "2026-12-15"

def main(base):
    manifest = json.loads((base/"build-provenance.json").read_text())
    payload = (base/"data/schedule.json").read_bytes()
    assert manifest["sourceCommit"] == BASE
    assert hashlib.sha256(payload).hexdigest() == manifest["scheduleSha256"] == DIGEST
    for name in ("app.js","logic.js","index.html","sw.js","style.css","data/public-defaults.json","data/channels.json"):
        assert (base/name).read_bytes() == (ROOT/"site"/name).read_bytes(), name
    old_catalogue = json.loads((base/"data/editorial.json").read_text())
    new_catalogue = json.loads((ROOT/"site/data/editorial.json").read_text())
    assert {k for k in old_catalogue.keys() | new_catalogue.keys()
            if old_catalogue.get(k) != new_catalogue.get(k)} == {"Raiders of the Lost Ark"}
    fetch = public_epg.EPGFetcher(budget=4)
    raw = json.loads(fetch(f"{sky_epg.ROOT}/services/{sky_epg.DIRECTORIES['IE']}"))
    candidate = [i for i in raw["services"] if i.get("sid")=="4015"]
    print("Greats candidate identity:", [{k:i.get(k) for k in ("sid","t","sf","c","sg","xsg","adult","avail")} for i in candidate], flush=True)
    service = sky_epg.services(raw,region="IE").get("4015")
    assert service is not None, "Irish directory did not confirm the registered Greats identity"
    compact=DAY.replace("-","")
    raw_rows=sky_epg.parse_schedule(json.loads(fetch(f"{sky_epg.ROOT}/schedule/{compact}/4015")), service=service, requested_day=compact)
    # Inspect day boundaries before deciding on a repair; do not persist provider prose.
    print("Requested-day coverage:", sky_epg.coverage(raw_rows,requested_day=compact),flush=True)
    print("Requested-day intervals:", [(r["start"],r["end"],r["category"]) for r in raw_rows],flush=True)
    from datetime import timedelta
    civil = datetime.strptime(compact,"%Y%m%d").date()
    batches = [raw_rows]
    for offset in (-1,1):
        adjacent = (civil+timedelta(days=offset)).strftime("%Y%m%d")
        try:
            extra=sky_epg.parse_schedule(json.loads(fetch(f"{sky_epg.ROOT}/schedule/{adjacent}/4015")), service=service, requested_day=adjacent)
            batches.append(extra)
            print("Adjacent",adjacent,"intervals:",[(r["start"],r["end"]) for r in extra],flush=True)
        except (OSError,ValueError) as error:
            print("Adjacent",adjacent,"unavailable:",type(error).__name__,flush=True)
    lo,hi=sky_epg._bounds(civil)
    from guide.model import utc
    merged=sky_epg.merge_schedules(*[[r for r in batch if utc(r["start"])<hi and utc(r["end"])>lo] for batch in batches])
    print("Adjacent combined coverage:",sky_epg.coverage(merged,requested_day=compact),flush=True)
    public_epg.coverage_error(sky_epg.coverage(merged,requested_day=compact))
    checked = datetime.now(UTC)
    rows=[public_epg.schedule_row(i) for i in raw_rows]
    raiders=[i for i in rows if i["date"]==DAY and key(i["title"]) in {"raiders of the lost ark","raiders of the lost ark 1981"}]
    assert raiders and all(i["category"]=="Films" and i["channel"]=="sky-cinema-greats" for i in raiders), "Dated actual Raiders airing not found"
    print("Verified provider slots:", [(i["title"],i["start"],i["end"]) for i in raiders], flush=True)
    data=json.loads(payload)
    # First check the unmodified V367 reference using its own publication clock.
    # Then rehearse the real new rows at the actual probe clock. Never relabel
    # a failed check or use these test rows to publish data.
    with tempfile.TemporaryDirectory() as work:
        site=Path(work)/"site"
        shutil.copytree(base,site)
        shutil.copy2(ROOT/"site/data/editorial.json",site/"data/editorial.json")
        def report(clock):
            result=json.loads(subprocess.check_output(["node",str(ROOT/"scripts/editorial_gate.mjs"),str(site/"data"),clock,
                str(ROOT/"guide/editorial_broadcasts.json")],text=True))
            assert not result["failures"],result["failures"]
            return result
        baseline=report(data["attemptedAt"])
        def browser(r):
            path=Path(work)/"report.json"
            path.write_text(json.dumps(r))
            subprocess.run([sys.executable,str(ROOT/"tests/production_editorial_gate.py"),str(site),str(path)],check=True)
        browser(baseline)
        if checked.astimezone(DUBLIN).date().isoformat()!=DAY:
            # The actual December 15 film is now an elapsed historical slot.
            # Do not backdate the check to manufacture fresh current evidence.
            print("Probe passed after midnight; historical slot no longer in current daily edition.",flush=True)
            return
        data["listings"].extend({**i,"retrievedAt":iso(checked),"verifiedAt":iso(checked),"maxAgeHours":12,"stale":False} for i in raiders)
        (site/"data/schedule.json").write_text(json.dumps(data))
        candidate_report=report(iso(checked))
        today=next(i for i in candidate_report["days"] if i["day"]==DAY)
        ids={i["id"] for i in raiders}
        common=ids.intersection(today["stageKeys"]["timeline"],today["stageKeys"]["magazine"])
        assert common, "Actual Raiders slot missing from either For You projection"
        today["required"].append("actual-raiders-slot")
        for stage in ("magazine","timeline"):
            for uid in common:
                today["stageKeys"][stage][uid].append("actual-raiders-slot")
        browser(candidate_report)
    print("PASS: verified Greats identity, complete dated source schedule, Raiders in both personal projections, existing reader and seven-day release gates preserved.",flush=True)

if __name__=="__main__":
    main(Path(sys.argv[1]))
