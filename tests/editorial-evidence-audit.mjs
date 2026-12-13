import * as l from "../site/logic.js";
import {readFileSync} from "node:fs";
const url="https://eobversion1.github.io/whats-on-today-ie/data/schedule.json";
const res=await fetch(url,{cache:"no-store"});
if(!res.ok) throw Error("snapshot HTTP "+res.status);
const data=await res.json(),now=new Date(data.attemptedAt),day=l.irelandDate(now),prefs=l.makePreferences();
const profile=JSON.parse(readFileSync("site/data/public-defaults.json"));
const cat=Object.fromEntries(Object.entries(JSON.parse(readFileSync("site/data/editorial.json"))).map(([k,v])=>[l.normalize(k),v]));
const rows=data.listings.filter(i=>i.date>=day&&i.date<=l.shift(day,6)&&i.status==="confirmed"&&!l.isStale(i,now));
const titles=new Map();
for(const i of rows.filter(i=>i.category==="Films")){
 if(l.editorialMatch(i,profile,prefs,cat))continue;
 const key=l.normalize(l.displayTitle(i));
 if(!titles.has(key)) titles.set(key,{title:l.displayTitle(i),year:i.releaseYear??i.tmdb?.year,channels:new Set(),dates:new Set(),minutes:Math.round((Date.parse(i.end)-Date.parse(i.start))/60000)});
 titles.get(key).channels.add(i.channel);titles.get(key).dates.add(i.date);
}
console.log("SNAPSHOT",data.attemptedAt,rows.length,"UNCLASSIFIED_FILMS",titles.size);
console.log("FILMS",JSON.stringify([...titles.values()].filter(i=>i.minutes>=70).map(i=>({...i,channels:[...i.channels],dates:[...i.dates]})).slice(0,240)));
const tv=rows.filter(i=>i.category==="TV"&&i.programmeForm&&!l.editorialMatch(i,profile,prefs,cat));
console.log("FACTUAL",JSON.stringify([...new Map(tv.map(i=>[l.normalize(i.title),[i.title,i.channel,i.programmeForm]])).values()].slice(0,100)));
console.log("CHECKS",JSON.stringify(Object.entries(data.channelChecks??{}).map(([d,c])=>[d,Object.keys(c).length,Object.values(c).filter(x=>x.status==="complete").length])));
console.log("STREAMING",JSON.stringify(data.streamingCoverage));
