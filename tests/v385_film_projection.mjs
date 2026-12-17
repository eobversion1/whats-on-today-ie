// Compare the accepted V384 reader and V385 on identical schedule bytes.
import assert from "node:assert/strict";
import {readFile} from "node:fs/promises";
import {resolve} from "node:path";
import {pathToFileURL} from "node:url";
const [baseline,candidate,clock]=process.argv.slice(2);
const load=dir=>import(pathToFileURL(resolve(dir,"logic.js")));
const [before,after]=await Promise.all([load(baseline),load(candidate)]);
const read=async n=>JSON.parse(await readFile(resolve(baseline,"data",n+".json"),"utf8"));
const [data,profile,raw]=await Promise.all(["schedule","public-defaults","editorial"].map(read));
const catalogue=Object.fromEntries(Object.entries(raw).map(([k,v])=>[before.normalize(k),v]));
const prefs=before.makePreferences(), now=new Date(clock);
const counts={S:0,A:0,B:0,C:0,D:0,U:0}, byDay={}, matched=[], ambiguous=[];
const independentNormalize=s=>String(s).replaceAll("’","'").normalize("NFD").replace(/\p{Diacritic}/gu,"").toLowerCase().replace(/[^a-z0-9]+/g," ").trim();
const index=new Map(after.filmSurveyRecords.map(([t,y,r])=>[independentNormalize(t)+"|"+y,r]));
let nonfilm=0;
for(const raw of data.listings){
  const item=before.canonicalEditorialItem(before.currentCredits({...raw,stale:before.isStale(raw,now)},now));
  const old=before.editorialMatch(item,profile,prefs,catalogue);
  const neu=after.editorialMatch(item,profile,prefs,catalogue);
  if(item.category!=="Films"){
    assert.deepEqual(neu,old,"Nonfilm editorial match changed: "+item.title);
    nonfilm++;
    continue;
  }
  const suffix=/\s+\(((?:18|19|20)\d{2})\)\s*$/.exec(item.title);
  const title=independentNormalize(suffix?item.title.slice(0,suffix.index):item.title)
    .replace(/^(?:new |live |premiere |film premiere )+/,"");
  const years=[item.releaseYear,item.tmdb?.year,suffix?.[1]].filter(v=>v!=null&&v!=="")
    .map(v=>Number(/^(\d{4})(?:-|$)/.exec(String(v))?.[1]));
  const consistent=years.length&&years.every(y=>Number.isInteger(y)&&y===years[0]);
  const expected=consistent?index.get(title+"|"+years[0]):null;
  const rating=after.surveyFilmRating(item);
  if(expected && !item.sportKind && (!item.mediaType||item.mediaType==="movie") &&
    (!item.tmdb?.mediaType||item.tmdb.mediaType==="movie") && !(item.tmdbId&&item.tmdb?.id&&String(item.tmdbId)!==String(item.tmdb.id)) &&
    !(item.imdbId&&item.tmdb?.imdbId&&item.imdbId!==item.tmdb.imdbId)) assert.equal(rating,expected,item.title);
  if(!rating){
    if(!consistent&&after.filmSurveyRecords.some(([t])=>independentNormalize(t)===title)) ambiguous.push({title:item.title,id:item.id,date:item.date,channel:item.channel});
    assert.deepEqual(neu,old,"Unmatched film changed: "+item.title);
    continue;
  }
  counts[rating]++;
  (byDay[item.date]??={D:[],C:[]});
  if(rating==="D"){
    assert.equal(neu,null,item.title);
    byDay[item.date].D.push(item.id);
  } else if(rating==="C"){
    if(!old) assert.equal(neu,null,item.title);
    if(neu) {
      assert.equal(neu.surveyRating,"C",item.title);
      assert.equal(neu.forYouOnly,true,item.title);
      assert.ok(neu.fit<=3.6,item.title);
    }
    byDay[item.date].C.push(item.id);
  } else if(rating==="U") assert.deepEqual(neu,old,item.title);
  else if(neu){
    assert.equal(neu.surveyRating,rating,item.title);
    assert.ok(neu.fit>=(rating==="A"?5:4.3),item.title);
  }
  matched.push({title:item.title,date:item.date,channel:item.channel,rating,before:old?.fit??null,after:neu?.fit??null});
}
assert.ok(matched.length>0,"No actual rating matches; cannot validate personalisation on this snapshot.");
assert.ok(counts.A+counts.B>0,"No actual A/B matches.");
console.log(JSON.stringify({nonfilm,counts,byDay,matched,ambiguous}));
