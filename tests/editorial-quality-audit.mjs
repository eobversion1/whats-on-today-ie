import * as l from "../site/logic.js";
import {readFileSync} from "node:fs";
const res=await fetch("https://eobversion1.github.io/whats-on-today-ie/data/schedule.json",{cache:"no-store"});
if(!res.ok) throw Error("snapshot HTTP "+res.status);
const data=await res.json(),now=new Date(data.attemptedAt),day=l.irelandDate(now),prefs=l.makePreferences();
const profile=JSON.parse(readFileSync("site/data/public-defaults.json"));
const cat=Object.fromEntries(Object.entries(JSON.parse(readFileSync("site/data/editorial.json"))).map(([k,v])=>[l.normalize(k),v]));
const rows=data.listings.filter(i=>i.date>=day&&i.date<=l.shift(day,6)&&i.status==="confirmed"&&!l.isStale(i,now)).map(raw=>{
 const i=l.canonicalEditorialItem(l.currentCredits(raw,now));
 return {...i,following:l.followMatch(i,profile,prefs),editorial:l.editorialMatch(i,profile,prefs,cat)};
});
const titles=new Map();
for(const i of rows.filter(i=>i.category==="Films"&&l.personalRelevant(i,prefs))){
 const k=l.normalize(l.displayTitle(i));if(!titles.has(k))titles.set(k,{title:l.displayTitle(i),tier:i.editorial.filmTier,fit:i.editorial.fit,reason:i.editorial.why,channels:new Set(),dates:new Set()});titles.get(k).channels.add(i.channel);titles.get(k).dates.add(i.date);
}
console.log("SNAPSHOT",data.attemptedAt,data.listings.length,"ELIGIBLE_FILMS",titles.size);
console.log("FILMS",JSON.stringify([...titles.values()].map(i=>({...i,channels:[...i.channels],dates:[...i.dates]}))));
const pool=l.promotionPool(l.personalScreenings(l.filmBreaks(rows),prefs),now,prefs);
for(let n=0;n<7;n++){const date=l.shift(day,n),e=l.editorialEdition(pool,date,now,prefs),o=l.eveningEditorial(pool,date,now,prefs);console.log("DAILY",JSON.stringify({date,lead:e.lead?.title,watch:o.viewing.map(i=>i.title),listen:o.listening.map(i=>i.title)}));}
