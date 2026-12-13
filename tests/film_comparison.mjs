// Run this same read-only report against either reader and one public snapshot.
// No account, private profile, network call or automatic target for title counts.
import {readFile} from "node:fs/promises";
import {resolve} from "node:path";
import {pathToFileURL} from "node:url";

const [site,snapshot,stamp]=process.argv.slice(2);
if(!site || !snapshot || !stamp || !/(Z|[+-]\d\d:\d\d)$/.test(stamp) || !Number.isFinite(Date.parse(stamp)))
  throw Error("Usage: node tests/film_comparison.mjs SITE SCHEDULE OFFSET_AWARE_CLOCK");
const logic=await import(pathToFileURL(resolve(site,"logic.js")));
const read=async file=>JSON.parse(await readFile(file,"utf8"));
const data=await read(snapshot), profile=await read(resolve(site,"data/public-defaults.json"));
const catalogue=Object.fromEntries(Object.entries(await read(resolve(site,"data/editorial.json")))
  .map(([key,v])=>[logic.normalize(key),v]));
const now=new Date(stamp), first=logic.irelandDate(now), end=logic.shift(first,7);
const prefs=logic.makePreferences();
const items=logic.personalScreenings(logic.filmBreaks(data.listings.map(raw=>{
  const item=logic.canonicalEditorialItem(logic.currentCredits({...raw,stale:logic.isStale(raw,now)},now));
  return {...item,following:logic.followMatch(item,profile,prefs),
    editorial:logic.editorialMatch(item,profile,prefs,catalogue)};
})),prefs);
const pool=logic.promotionPool(items,now,prefs);
const qualified=items.filter(i=>i.date>=first && i.date<end && logic.personalRelevant(i,prefs) && logic.accessAllowed(i,prefs));
const titles=rows=>[...new Set(rows.map(i=>logic.normalize(i.title)))].sort();
const films=titles(qualified.filter(i=>i.category==="Films"));
const daily=Array.from({length:7},(_,offset)=>{
  const date=logic.shift(first,offset);
  const issue=logic.editorialEdition(pool.filter(i=>i.category!=="Streaming"),date,now,prefs,true);
  const selected=[issue.lead,...issue.sections.flatMap(s=>s.items)].filter(Boolean);
  const {viewing,listening}=logic.eveningEditorial(pool,date,now,prefs);
  return {date,lead:issue.lead?.title,films:titles(selected.filter(i=>i.category==="Films"&&!logic.elapsedLabel(i,now))),
    viewing:viewing.map(i=>i.title),listening:listening.map(i=>i.title)};
});
console.log(JSON.stringify({snapshot:data.attemptedAt,stamp,eligibleFilmTitles:films.length,films,
  cultural:titles(qualified.filter(i=>i.category==="TV" && (i.editorial?.discovery || i.editorial?.exceptionalProgramme))),
  radioSpecials:titles(qualified.filter(i=>i.category==="Radio" && i.editorial?.radioSpecial)),daily},null,2));
