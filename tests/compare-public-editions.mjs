import {readFileSync} from "node:fs";
import {resolve} from "node:path";
import {pathToFileURL} from "node:url";
const snapshot=JSON.parse(await (await fetch("https://eobversion1.github.io/whats-on-today-ie/data/schedule.json",{cache:"no-store"})).text());
const now=new Date(snapshot.attemptedAt),day=now.toISOString().slice(0,10);
async function reader(dir){
 const l=await import(pathToFileURL(resolve(dir,"site/logic.js")));
 const read=name=>JSON.parse(readFileSync(resolve(dir,"site/data",name+".json")));
 return {l,profile:read("public-defaults"),catalogue:Object.fromEntries(Object.entries(read("editorial")).map(([k,v])=>[l.normalize(k),v]))};
}
const old=await reader("baseline"),next=await reader("candidate");
function build({l,profile,catalogue},overrides={}){
 const prefs=l.makePreferences(overrides);
 const items=l.personalScreenings(l.filmBreaks(snapshot.listings.map(raw=>{
  const i=l.canonicalEditorialItem(l.currentCredits({...raw,stale:l.isStale(raw,now)},now));
  return {...i,following:l.followMatch(i,profile,prefs),editorial:l.editorialMatch(i,profile,prefs,catalogue)};
 })),prefs);
 const pool=l.promotionPool(items,now,prefs);
 return {items,prefs,overview:l.eveningEditorial(pool,day,now,prefs),edition:l.editorialEdition(pool,day,now,prefs),plan:l.weeklyEditorial(items,day,7,now,prefs)};
}
const a=build(old),b=build(next);
const relevant=x=>x.category==="Films"&&x.date>=day&&x.date<=next.l.shift(day,6)&&x.status==="confirmed"&&!next.l.isStale(x,now);
const names=rows=>[...new Set(rows.filter(relevant).filter(i=>i.editorial?.fit>=3.5).map(i=>next.l.normalize(next.l.displayTitle(i))))];
const n1=names(a.items),n2=names(b.items);
console.log("COMPARISON",JSON.stringify({snapshot:snapshot.attemptedAt,rows:snapshot.listings.length,baselineFilms:n1.length,candidateFilms:n2.length,additional:n2.filter(n=>!n1.includes(n)),lost:n1.filter(n=>!n2.includes(n)),baselineGlance:a.overview.viewing.map(i=>i.title),candidateGlance:b.overview.viewing.map(i=>i.title),baselineListening:a.overview.listening.map(i=>i.title),candidateListening:b.overview.listening.map(i=>i.title)}));
for(const overrides of [{},{favouriteFilms:["It's a Wonderful Life"]},{priorityFollows:["Munster","Ireland","Boston Celtics","Philadelphia Eagles"]}]){
 const x=build(next,overrides);
 const film=x.overview.viewing.find(i=>next.l.normalize(i.title)==="it s a wonderful life");
 const scheduled=x.items.find(i=>i.date===day&&next.l.normalize(i.title)==="it s a wonderful life"&&next.l.localTime(i.start)==="02:50");
 if(scheduled && next.l.stateOf(scheduled,now)!=="Finished"&&Date.parse(scheduled.start)>=now.valueOf()&&Date.parse(scheduled.start)-now.valueOf()<=6*3600000&&!next.l.isStale(scheduled,now)&&!film) throw Error("Seasonal classic regression");
 console.log("PROFILE",JSON.stringify({type:Object.keys(overrides),lead:x.edition.lead?.title,picks:x.overview.viewing.map(i=>i.title)}));
}
