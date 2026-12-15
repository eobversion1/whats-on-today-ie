"""V369: real V368 snapshot, targeted seasonal and dated evidence changes."""
from pathlib import Path
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from guide import sources, sport
from scripts.publication_policy import check_public

BASE="1916f3b4ffea222a25f8421a8c7c370f722c71d1"
DIGEST="604ec6cb30b5d79f37a63b9a4edea2870516b7b29762b9c213340684b5c50034"
CHECKED="2026-12-15T23:38:46Z"
IDS={"wwe:nxt-2026-12-15","aew:dynamite-2026-12-16","wwe:worlds-collide-doomsday-2026"}

def main(base):
    manifest=json.loads((base/"build-provenance.json").read_text())
    payload=(base/"data/schedule.json").read_bytes()
    assert manifest["sourceCommit"]==BASE and hashlib.sha256(payload).hexdigest()==DIGEST==manifest["scheduleSha256"]
    for name in ("style.css","data/public-defaults.json","data/channels.json"):
        assert (base/name).read_bytes()==(ROOT/"site"/name).read_bytes(),name
    old_catalogue=json.loads((base/"data/editorial.json").read_text())
    new_catalogue=json.loads((ROOT/"site/data/editorial.json").read_text())
    assert {k for k in old_catalogue.keys() | new_catalogue.keys()
            if old_catalogue.get(k)!=new_catalogue.get(k)}=={"Arthur Christmas"}
    assert new_catalogue["Arthur Christmas"]=={**old_catalogue["Arthur Christmas"],"occasionalSeasonal":True}
    for name in ("app.js","index.html","sw.js"):
        expected=(base/name).read_text().replace("3660","3690").replace("Reader 366 ·","Reader 369 ·")
        assert expected==(ROOT/"site"/name).read_text(),name
    data=json.loads(payload)
    additions=[sport.classify(i) for i in sources.verified_entries(ROOT/"guide/launch_announcements.json") if i.get("eventId") in IDS]
    assert len(additions)==3
    assert all(i["verifiedAt"]==CHECKED for i in additions)
    for i in additions:
        i.update(retrievedAt=CHECKED,maxAgeHours=36,stale=False)
        if i["eventId"].startswith("wwe:worlds"):
            assert i["sportKind"]!="live-event" and i["broadcast"]=="Delayed coverage"
        else:
            assert i["sportKind"]=="live-event"
    data["listings"]=[i for i in data["listings"] if i.get("eventId") not in IDS]+additions
    check_public(data)
    with tempfile.TemporaryDirectory() as work:
        site=Path(work)/"site"
        shutil.copytree(base,site)
        for name in ("logic.js","app.js","index.html","sw.js","data/editorial.json"):
            shutil.copy2(ROOT/"site"/name,site/name)
        (site/"data/schedule.json").write_text(json.dumps(data))
        report=json.loads(subprocess.check_output(["node",str(ROOT/"scripts/editorial_gate.mjs"),str(site/"data"),CHECKED,str(ROOT/"guide/editorial_broadcasts.json")],text=True))
        assert not report["failures"],report["failures"]
        for i in additions:
            day=next(d for d in report["days"] if d["day"]==i["date"])
            if i["eventId"].startswith("wwe:worlds"):
                assert all(i["id"] not in keys for keys in day["stageKeys"].values()),"Non-live sports replay policy changed"
                continue
            for stage in ("magazine","timeline"):
                assert i["id"] in day["stageKeys"][stage],(i["title"],stage)
                day["stageKeys"][stage][i["id"]].append(i["eventId"])
            day["required"].append(i["eventId"])
        arthur=[i for i in data["listings"] if i["title"]=="Arthur Christmas" and i["date"]>="2026-12-15"]
        assert len(arthur)>=7
        specialist={i["id"] for i in arthur if i["channel"]=="sky-cinema-christmas"}
        mainstream={i["id"] for i in arthur if i["channel"] in {"channel-4","channel-4-ni"}}
        assert specialist and mainstream
        for stage in ("magazine","timeline"):
            actual={uid for d in report["days"] for uid in d["stageKeys"][stage]}
            assert not actual & specialist,("routine Arthur Christmas exposure",stage)
            assert actual & mainstream,("missing occasional mainstream film",stage)
        # Exercise the actual mainstream listing in both rendered views.
        day=next(d for d in report["days"] if d["day"]=="2026-12-20")
        for stage in ("magazine","timeline"):
            for uid in mainstream.intersection(day["stageKeys"][stage]):
                day["stageKeys"][stage][uid].append("occasional-arthur")
        day["required"].append("occasional-arthur")
        path=Path(work)/"report.json"
        path.write_text(json.dumps(report))
        subprocess.run([sys.executable,str(ROOT/"tests/production_editorial_gate.py"),str(site),str(path)],check=True)
    print("PASS: actual V368 reference, renewed NXT and AEW in both For You projections, Arthur Christmas specialist repeats removed and mainstream showing retained, Worlds Collide non-live, seven-day desktop/mobile contract preserved.",flush=True)

if __name__=="__main__":
    main(Path(sys.argv[1]))
