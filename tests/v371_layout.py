"""V371: identical published data, exact editorial DOM, responsive geometry."""
from datetime import datetime, timedelta
import hashlib
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile
from playwright.sync_api import sync_playwright
from local_preview import serve
from v370_benchmark import fixed_clock

ROOT = Path(__file__).resolve().parents[1]
BASE = "ceafcb10eee6b5fa6dca58707e1489b830602e35"
GEOMETRY = """() => {
  const parent=document.querySelector('.magazine .edition-columns');
  if(!parent) return null;
  const box=e=>{const r=e.getBoundingClientRect();return {x:r.x,y:r.y,w:r.width,h:r.height}};
  return {parent:box(parent),sections:[...parent.children].map(s=>({
    ...box(s),title:s.querySelector('h2').textContent,
    cards:[...s.querySelectorAll('.edition-grid > .edition-card')].map(box)
  }))};
}"""

def week(browser,url,width,now,candidate):
    ctx=browser.new_context(viewport={"width":width,"height":844},
        is_mobile=width<600,has_touch=width<600,service_workers="block",timezone_id="Europe/Dublin")
    p=ctx.new_page()
    errors=[]
    p.on("pageerror",lambda e:errors.append(str(e)))
    fixed_clock(p,now)
    assert p.goto(url,timeout=60000).ok
    p.locator("#timeline .listing").first.wait_for(timeout=60000)
    result={}
    pairs=0
    for n in range(7):
        day=(now.date()+timedelta(days=n)).isoformat()
        p.locator(f'.date-cell[data-date="{day}"]').evaluate("e=>e.click()")
        p.locator("#guide-body[aria-busy=false] #timeline").wait_for(state="attached")
        result[day]=p.evaluate("""() => Object.fromEntries(
            ['.magazine','#cover-slot','#tonight-slot','#timeline'].map(s=>[s,document.querySelector(s)?.innerHTML??null]))""")
        assert p.evaluate("document.documentElement.scrollWidth<=innerWidth+1"), (width,day,"overflow")
        geom=p.evaluate(GEOMETRY)
        if candidate and geom:
            sections=geom["sections"]
            for s in sections:
                assert s["w"]>0 and s["h"]>0 and s["cards"], (width,day,s["title"])
                for c in s["cards"]:
                    assert c["w"]>0 and c["h"]>0 and c["x"]>=s["x"]-1 and c["x"]+c["w"]<=s["x"]+s["w"]+1, (width,day,s["title"],c)
            # Every flex row must use the available width; never leave an orphan half.
            rows=[]
            for s in sections:
                if rows and abs(rows[-1][0]["y"]-s["y"])<1: rows[-1].append(s)
                else: rows.append([s])
            for row in rows:
                assert abs(row[0]["x"]-geom["parent"]["x"])<2
                assert abs(row[-1]["x"]+row[-1]["w"]-geom["parent"]["x"]-geom["parent"]["w"])<2,(width,day,row)
                if width<981: assert len(row)==1
                if len(row)==2: pairs+=1
        print(width,day,"candidate" if candidate else "reference",len(result[day][".magazine"] or ""),flush=True)
    if candidate and width==1280: assert pairs>0, "No paired sections in desktop week"
    assert not errors,errors
    ctx.close()
    return result

def main(base):
    manifest=json.loads((base/"build-provenance.json").read_text())
    payload=(base/"data/schedule.json").read_bytes()
    assert manifest["sourceCommit"]==BASE
    assert hashlib.sha256(payload).hexdigest()==manifest["scheduleSha256"]
    now=datetime.fromisoformat(json.loads(payload)["attemptedAt"].replace("Z","+00:00"))
    with tempfile.TemporaryDirectory() as work, sync_playwright() as pw:
        site=Path(work)/"candidate"
        shutil.copytree(base,site)
        for name in ("style.css","app.js","index.html","sw.js"):
            shutil.copyfile(ROOT/"site"/name,site/name)
        assert (site/"data/schedule.json").read_bytes()==payload
        browser=pw.chromium.launch(executable_path=os.environ.get("CHROMIUM_BIN","/usr/bin/google-chrome"))
        with serve(base) as old_url,serve(site) as new_url:
            for width in (1280,768,390):
                old=week(browser,old_url,width,now,False)
                new=week(browser,new_url,width,now,True)
                for day in old:
                    for region in old[day]:
                        assert old[day][region]==new[day][region],(width,day,region,"DOM changed")
        browser.close()
    print("V371: exact magazine, cover, headlines and timeline HTML retained on seven dates at all three widths; geometry passed.")

if __name__=="__main__":
    main(Path(sys.argv[1]))
