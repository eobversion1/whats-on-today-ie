import * as l from "../site/logic.js";
import {readFileSync} from "node:fs";
const base="https://eobversion1.github.io/whats-on-today-ie/";
const res=await fetch(base+"data/schedule.json",{cache:"no-store"});
if(!res.ok) throw Error("snapshot HTTP "+res.status);
const data=await res.json();
const now=new Date("2026-12-13T01:15:44Z"),day=l.irelandDate(now),prefs=l.makePreferences();
const profile=JSON.parse(readFileSync("site/data/public-defaults.json"));
const cat=Object.fromEntries(Object.entries(JSON.parse(readFileSync("site/data/editorial.json"))).map(([k,v])=>[l.normalize(k),v]));
const items=l.personalScreenings(l.filmBreaks(data.listings.map(raw=>{
  const i=l.canonicalEditorialItem(l.currentCredits({...raw,stale:l.isStale(raw,now)},now));
  return {...i,following:l.followMatch(i,profile,prefs),editorial:l.editorialMatch(i,profile,prefs,cat)};
})),prefs);
const pool=l.promotionPool(items,now,prefs);
const picks=l.eveningEditorial(pool,day,now,prefs).viewing;
const matches=items.filter(i=>i.date===day&&l.normalize(i.title).includes("wonderful life"));
console.log("SNAPSHOT",data.attemptedAt,"matches",matches.length);
for(const i of matches)console.log("FILM",JSON.stringify({id:i.id,title:i.title,date:i.date,start:i.start,end:i.end,category:i.category,market:i.market,access:i.access,source:i.source,verifiedAt:i.verifiedAt,releaseYear:i.releaseYear,broadcast:i.broadcast,providerNewFlag:i.providerNewFlag,stale:i.stale,editorial:i.editorial,replay:l.editorialReplay(i),state:l.stateOf(i,now),seasonal:l.seasonalClassic(i),priority:l.editorialPriority(i,prefs),pool:pool.some(x=>x.id===i.id),glance:picks.some(x=>x.id===i.id)}));
console.log("GLANCE",JSON.stringify(picks.map(i=>[i.title,i.start,l.editorialPriority(i,prefs)])));
