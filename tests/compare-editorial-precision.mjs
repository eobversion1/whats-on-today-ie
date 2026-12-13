import {readFileSync} from "node:fs";
import {resolve} from "node:path";
import {pathToFileURL} from "node:url";
import assert from "node:assert/strict";
const response=await fetch("https://eobversion1.github.io/whats-on-today-ie/data/schedule.json",{cache:"no-store"});
assert.ok(response.ok);
const snapshot=await response.json(),now=new Date(snapshot.attemptedAt);
async function reader(dir){
 const l=await import(pathToFileURL(resolve(dir,"site/logic.js")));
 const read=name=>JSON.parse(readFileSync(resolve(dir,"site/data",name+".json")));
 return {l,profile:read("public-defaults"),catalogue:Object.fromEntries(Object.entries(read("editorial")).map(([k,v])=>[l.normalize(k),v]))};
}
const old=await reader("baseline"),next=await reader("candidate"),day=next.l.irelandDate(now);
function build({l,profile,catalogue},overrides={}){
 const prefs=l.makePreferences(overrides);
 const items=l.personalScreenings(l.filmBreaks(snapshot.listings.map(raw=>{
  const i=l.canonicalEditorialItem(l.currentCredits({...raw,stale:l.isStale(raw,now)},now));
  return {...i,following:l.followMatch(i,profile,prefs),editorial:l.editorialMatch(i,profile,prefs,catalogue)};
 })),prefs);
 const pool=l.promotionPool(items,now,prefs);
 const dates=Array.from({length:7},(_,n)=>l.shift(day,n));
 return {items,prefs,editions:dates.map(date=>({date,...l.editorialEdition(pool,date,now,prefs)})),overview:dates.map(date=>({date,...l.eveningEditorial(pool,date,now,prefs)})),plan:l.weeklyEditorial(items,day,7,now,prefs)};
}
const relevant=x=>x.category==="Films"&&x.date>=day&&x.date<=next.l.shift(day,6)&&x.status==="confirmed"&&!next.l.isStale(x,now);
const names=x=>[...new Set(x.items.filter(relevant).filter(i=>next.l.personalRelevant(i,x.prefs)).map(i=>next.l.normalize(next.l.displayTitle(i))))];
const excluded=/^(?:shaun the sheep (?:the )?movie|the phoenician scheme|a boy called christmas|the steel key|nativity)(?: (?:19|20)\d{2})?$/;
const a=build(old),b=build(next),aNames=names(a),bNames=names(b);
assert.ok(!bNames.some(n=>excluded.test(n)));
console.log("COMPARISON",JSON.stringify({snapshot:snapshot.attemptedAt,rows:snapshot.listings.length,baselineFilms:aNames.length,candidateFilms:bNames.length,additional:bNames.filter(n=>!aNames.includes(n)),removed:aNames.filter(n=>!bNames.includes(n)),oldArthur:a.overview.filter(o=>o.viewing.some(i=>next.l.normalize(i.title)==="arthur christmas")).length,newArthur:b.overview.filter(o=>o.viewing.some(i=>next.l.normalize(i.title)==="arthur christmas")).length}));
for(let i=0;i<7;i++){
 const before=a.overview[i],after=b.overview[i];
 console.log("DAY",JSON.stringify({date:before.date,before:before.viewing.map(i=>i.title),after:after.viewing.map(i=>i.title),radio:after.listening.map(i=>i.title)}));
 for(const sport of before.viewing.filter(i=>i.category==="Sport"&&next.l.sportingPriority(i)>=79))assert.ok(after.viewing.some(i=>i.id===sport.id),"protected sport lost "+sport.title);
}
for(const prefs of [{favouriteFilms:["It's a Wonderful Life"]},{priorityFollows:["Munster","Ireland","Boston Celtics","Philadelphia Eagles"]},{categories:["Radio"]}]){
 const x=build(next,prefs);
 assert.ok(!names(x).some(n=>excluded.test(n)));
 if(prefs.categories)assert.ok(x.editions.every(e=>[e.lead,...e.sections.flatMap(s=>s.items)].filter(Boolean).every(i=>i.category==="Radio")));
 console.log("PROFILE",JSON.stringify({type:Object.keys(prefs),lead:x.editions[0].lead?.title,glance:x.overview[0].viewing.map(i=>i.title)}));
}
