"""Check the real 31 December publication without refreshing external feeds."""
from pathlib import Path
import json,shutil,os,sys
import tempfile
from v389_snapshot import visit
from production_editorial_gate import check
from playwright.sync_api import sync_playwright
from guide.model import reconciled,utc
from guide.sources import verified_entries
from guide.editorial_renewal import capture_bindings
from scripts.operational_watch import snapshot_identity,gate
from scripts.publication_policy import check_public
from scripts.editorial_ledger import read_ledger


def replay(site, out):
    clock=utc('2026-12-31T11:08:09Z')
    pub,data=snapshot_identity(site/'data',site/'build-provenance.json')
    assert pub["workflowRunId"] == "52950325545"
    assert pub["sourceCommit"] == "b7a17b779c0db1baf09702f23d204609de35bb44"
    ledger=read_ledger(site/'editorial-ledger.json',site/'build-provenance.json',clock)
    rows=data["listings"]
    facts=[dict(r,retrievedAt=r["verifiedAt"],maxAgeHours=36,stale=False) for r in verified_entries("guide/editorial_broadcasts.json") if utc(r["verifiedAt"])==clock]
    assert len(facts)==6
    alias={}
    for f in facts:
        i,=[i for i,r in enumerate(rows) if r['start']==f['start'] and r['channel']==f['channel'] and r['title']==f['title']]
        old=rows[i]
        assert old['end']==f['end']
        if f["title"] == "The One Show" and f["date"] <= "2027-01-05":
            previous = ledger["bindings"][f["id"]]["provider"]
            assert previous["episodeNumber"] == old["episodeNumber"] + 1
            sky = old if old["source"] != "verified" else old["corroboration"][0]
            assert previous["programmeId"] == sky["programmeId"] and sky["providerNewFlag"] is False
        alias[old['id']]=f['id']
        if old['source']=='verified':
            assert f["date"]=="2027-01-05"
            rows[i]={**old,**f}
        else:
            bindings=capture_bindings([old,f],ledger['bindings'],clock)
            assert f['id'] in bindings and bindings[f['id']]['provider']['episodeNumber']==old['episodeNumber']
            rows[i],=reconciled([old,f])
            assert rows[i]['id']==f['id']
    check_public(data)
    shutil.copytree('site',out,dirs_exist_ok=True)
    (out/'data/schedule.json').write_text(json.dumps(data))
    report=gate(out/'data',clock,Path('guide'))
    print(report['failures'],flush=True)
    assert not report['failures']
    days=[r['day'] for r in report['days']]
    assert len(days)==7
    with sync_playwright() as runtime:
        browser=runtime.chromium.launch(executable_path=os.environ["CHROMIUM_BIN"],args=["--no-sandbox"])
        for width in (390,1280):
            before=visit(browser,site,days,width,clock)
            after=visit(browser,out,days,width,clock)
            for day in days:
                added={r['id'] for r in facts if r['date']==day and day!='2027-01-05'}
                for section in ('magazine','timeline','overview','all'):
                    got=set(after[day][section])
                    expected={alias.get(i,i) for i in before[day][section]}
                    if section in ('timeline','magazine'):
                        assert not expected & added
                        expected |= added
                        assert all(r['id'] in got for r in facts if r['date']==day)
                    if section=='all':assert added <= got
                    if day=='2026-12-31':
                        assert {'b9986e6c43b208d69041','04d69830511d5ced4819'} <= got
                        if section=='overview':assert '24dae6c49afdc5fdf643' in got
                    assert got==expected,(width,day,section,expected-got,got-expected)
                print('PASS',width,day,len(after[day]['timeline']),len(after[day]['all']),flush=True)
        browser.close()
    check(out,report)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as work:
        replay(Path(sys.argv[1]), Path(work) / "candidate")
