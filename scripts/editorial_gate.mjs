// Production editorial acceptance: independently identify must-retain
// opportunities in the actual refreshed snapshot, not only synthetic fixtures.
import {readFile} from "node:fs/promises";
import path from "node:path";
import {acceptableSnapshot, canonicalEditorialItem, currentCredits, editorialMatch, followMatch,
  isStale, makePreferences, normalize, irelandDate, localTime, shift, validDate, editorialReplay,
  accessAllowed, priorityDarts, liveSportEligible, editorialEdition, eveningEditorial, promotionPool,
  personalRelevant, personalArchivePicks, curatedRadioPicks, curatedBroadcasts, overnightWrestling, filmBreaks, personalScreenings, dailyFilmGroups, suppressedDailyFilms, dayCoverage, channelCheckState, regularOneShow, oneShowTitle} from "../site/logic.js";

import {coverageReviews, evidenceForDay, wrestlingKey, datedProgrammeKey, datedSoapExpectations, datedSoapKeysForDay, datedProgrammeReviewKeys, datedReviewDeadline, specialEvidenceKey, eventEvidenceReview, stageKeyMap, missingStageKeys} from "./editorial_contract.mjs";
const dir=process.argv[2], now=new Date(process.argv[3]);
// Only the real refresh supplies the independent evidence catalogue. Fixtures
// must not inherit production expectations from another date or snapshot.
const sourceContract=process.argv[4] ? JSON.parse(await readFile(process.argv[4],"utf8")) : [];
const events=process.argv[5] ? JSON.parse(await readFile(process.argv[5],"utf8")) : [];
const records=[...sourceContract,...events];
const datedReview=new Set(datedProgrammeReviewKeys(sourceContract,now));
const datedFresh=new Set(datedSoapExpectations(sourceContract,now,datedProgrammeKey));
const datedExpectations=new Set([...datedFresh,...datedReview]);
const read=async name=>JSON.parse(await readFile(path.join(dir,name+".json"),"utf8"));
const [data,profile,rawCatalogue]=await Promise.all(["schedule","public-defaults","editorial"].map(read));
if(!acceptableSnapshot(data,null,now)) throw Error("Editorial gate: invalid refreshed snapshot");
const catalogue=Object.fromEntries(Object.entries(rawCatalogue).map(([k,v])=>[normalize(k),v]));
const prefs=makePreferences();
const soapChannels={"eastenders":["bbc-one"],"emmerdale":["itv1","utv"],
  "coronation street":["itv1"],"fair city":["rte-one"],"ros na run":["tg4"]};
const allowedNews=new Set(["rte-one","rte2","rte-news","5"]);
const title=i=>normalize(i.title).replace(/^(?:new |live )+/,"");
const soapName=i=>Object.hasOwn(soapChannels,title(i))?title(i):null;
const baseEligible=i=>i.status==="confirmed" && i.publicationEligible!==false && i.start &&
  ["IE","GB"].includes(i.market) && i.access!=="UK-only" && accessAllowed(i,prefs) && !isStale(i,now);
function soapEvidence(i) {
  const name=soapName(i);
  if(!name) return null;
  if(!soapChannels[name].includes(i.channel)) return "other outlet";
  if(!baseEligible(i)) return "unavailable or stale";
  if(i.providerNewFlag===false || /\b(?:repeat|repeated|replay|rerun|omnibus|encore)\b/.test(normalize(i.broadcast))) return "explicit repeat flag";
  if(i.originalDate && validDate(i.originalDate) && i.originalDate<irelandDate(i.start) &&
    i.providerNewFlag!==true && i.providerNewLabel!==true && !/\b(?:new|premiere|first run|first airing|first broadcast)\b/.test(normalize(i.broadcast))) return "earlier episode";
  const fresh=i.providerNewFlag===true || i.providerNewLabel===true ||
    /\b(?:new|premiere|first run|first airing|first broadcast)\b/.test(normalize(i.broadcast)) ||
    /^\s*(?:new|premiere)\s*:/i.test(i.title);
  if(fresh || i.originalDate===irelandDate(i.start) && localTime(i.start)>="17:00") return "positive evidence";
  if(!["sky-epg-authorised","verified","tvmaze-ie","tvmaze-gb"].includes(i.source) ||
    localTime(i.start)<"17:00" || localTime(i.start)>="23:00" ||
    i.originalDate && i.originalDate!==irelandDate(i.start)) return "unconfirmed timing or identity";
  return "unmarked evening slot";
}
const raw=data.listings.flatMap(i=>[i,...(i.alternatives??[]).map(a=>({...i,...a,date:a.start?irelandDate(a.start):i.date,alternatives:[]}))]);
const canonical=raw.map(canonicalEditorialItem);
// An alternate outlet with a later join time is not a separate sporting session.
const primaryIds=new Set(data.listings.map(i=>i.id));
const unprojected=personalScreenings(filmBreaks(data.listings.map(raw=>{
  const i=canonicalEditorialItem(currentCredits({...raw,stale:isStale(raw,now)},now));
  return {...i,following:followMatch(i,profile,prefs),editorial:editorialMatch(i,profile,prefs,catalogue)};
})),prefs);
const filmGroups=dailyFilmGroups(unprojected,prefs,now);
const filmSuppressed=suppressedDailyFilms(filmGroups,prefs,now);
const items=unprojected.filter(i=>!filmSuppressed.has(i.id));
const pool=promotionPool(items,now,prefs);
const today=irelandDate(now), days=[], failures=[];
const key=i=>soapName(i)?"soap:"+soapName(i):regularOneShow(i)?"one-show:"+i.start:priorityDarts(i)?"darts:"+i.start:
  i.category==="Sport"&&i.source==="verified"&&liveSportEligible(i)&&i.eventId&&Number(i.significance)>=4&&/^(?:WWE|AEW)$/.test(i.competition??"")?"event:"+i.eventId:null;
// A reconciled card covers its actual sourced alternate broadcasts as well.
// Do not infer identity merely from overlapping time or a shared title.
const directDatedKey=i=>{
  const k=datedProgrammeKey(i);
  if(!baseEligible(i)||!datedExpectations.has(k)) return null;
  if(datedReview.has(k) && !(regularOneShow(i)||soapEvidence(i)==="positive evidence")) return null;
  return k;
};
const verifiedLiveKey=i=>baseEligible(i)&&i.source==="verified"&&liveSportEligible(i)?wrestlingKey(i):null;
const verifiedSpecialKey=i=>baseEligible(i)&&i.source==="verified"&&i.category!=="Sport"?specialEvidenceKey(i):null;
// Watch exact observed transmissions independently of today's changing
// mandatory-key set. A series-level soap name is insufficient across refreshes.
const watchIdentity=i=>{
  if(!i.start||!Number.isFinite(Date.parse(i.start))) return null;
  const start=new Date(i.start).toISOString();
  const soap=soapEvidence(i);
  if(soap==="positive evidence"||soap==="unmarked evening slot")
    return datedProgrammeKey(i)||JSON.stringify(["soap",soapName(i),i.channel,start]);
  if(!baseEligible(i)||editorialReplay(i)) return null;
  if(regularOneShow(i)) return datedProgrammeKey(i);
  if(priorityDarts(i)) return "darts:"+start;
  if(verifiedLiveKey(i)) return verifiedLiveKey(i);
  if(verifiedSpecialKey(i)) return verifiedSpecialKey(i);
  if(liveSportEligible(i)&&/\bred\s*zone\b/.test(normalize(i.title))) return "redzone:"+start;
  return null;
};
function watchEntry(i,k,stages) {
  const verifiedAt=i.verifiedAt||i.retrievedAt;
  const stamp=Date.parse(verifiedAt), hours=Math.min(48,Math.max(1,i.maxAgeHours??36));
  if(!Number.isFinite(stamp)||!Number.isFinite(hours)) return null;
  return {key:k,title:i.title,start:i.start,end:i.end??null,source:i.source,channel:i.channel??null,
    platform:i.platform??null,verifiedAt,expiresAt:new Date(stamp+hours*3600000).toISOString(),stages,
    manualOnly:!!(verifiedLiveKey(i)||verifiedSpecialKey(i))};
}
const cardKeys=i=>[...new Set([key(i),directDatedKey(i),verifiedLiveKey(i),verifiedSpecialKey(i),...(i.alternatives??[]).map(a=>key({...i,...a,date:a.start?irelandDate(a.start):i.date,alternatives:[]}))].filter(Boolean))];
for(let n=0;n<7;n++){
  const day=shift(today,n), sourceRows=canonical.filter(i=>i.date===day), daily=items.filter(i=>i.date===day);
  const soapSource=sourceRows.filter(i=>soapName(i)).map(i=>({title:i.title,channel:i.channel,start:i.start,reason:soapEvidence(i)}));
  const required=new Set(sourceRows.filter(i=>{
    const reason=soapEvidence(i);
    if(reason) return reason==="positive evidence"||reason==="unmarked evening slot";
    if(!baseEligible(i)||editorialReplay(i)) return false;
    if(regularOneShow(i)) return true;
    return primaryIds.has(i.id) && (priorityDarts(i) || key(i)?.startsWith("event:") && Date.parse(i.start)>=now.valueOf());
  }).map(key).filter(Boolean));
  // The dated evidence catalogue is independent of the refreshed snapshot.
  // A dropped input must not make its own acceptance criterion disappear.
  const {live,expired}=evidenceForDay(records,day,now);
  for(const k of live) {
    if(!sourceRows.some(i=>verifiedLiveKey(i)===k)) failures.push(day+" missing verified live transmission "+k);
    required.add(k);
  }
  const eventReviews=eventEvidenceReview(records,day,now);
  for(const review of eventReviews){
    const k=review.liveKey||review.key;
    const matching=sourceRows.filter(i=>review.liveKey?verifiedLiveKey(i)===k:verifiedSpecialKey(i)===k);
    // Scheduled wrestling coverage is a review item, not permission to promote it as live.
    if(review.requiresPersonal && (!review.stale||matching.length)){
      required.add(k);
      if(!matching.length) failures.push(day+" missing verified special transmission "+k);
    }
    review.resolved=matching.some(i=>!isStale(i,new Date(Math.max(now.valueOf(),datedReviewDeadline(i,now).valueOf()))));
    // A prior dated expectation is still an explicit near-term obligation;
    // absence of new source evidence must not masquerade as cancellation.
    review.unresolved=review.requiresPersonal&&review.due&&!review.resolved;
    if(review.unresolved && day===today) failures.push(day+" verified event needs source recheck: "+k);
  }
  const dated=datedSoapKeysForDay(datedExpectations,day), renewalGaps=[];
  for(const k of dated){
    const matching=sourceRows.filter(i=>directDatedKey(i)===k);
    const renewalNeeded=datedReview.has(k)&&!matching.some(i=>!isStale(i,datedReviewDeadline(i,now)));
    if(renewalNeeded) renewalGaps.push(k);
    // Keep every currently confirmed opportunity mandatory. An expired future
    // source gap stays visible to operators without freezing routine refreshes.
    if(datedFresh.has(k)||day===today||matching.length){
      required.add(k);
      if(!matching.length||day===today&&renewalNeeded) failures.push(day+(datedReview.has(k)?" dated original needs source recheck before expiry: ":" source reconciliation missing ")+k);
    }
  }
  const edition=editorialEdition(daily.filter(i=>i.category!=="Streaming"),day,now,prefs,true);
  const selected=[edition.lead,...edition.sections.flatMap(s=>s.items)].filter(Boolean);
  // Mirror the unfiltered For You schedule, including elapsed selections.
  // Streaming has its own panel. Radio curation runs after relevance.
  const broadcasts=curatedBroadcasts(daily.filter(i=>!editorialReplay(i)),prefs,now);
  const eligibleCount=broadcasts.filter(i=>personalRelevant(i,prefs)).length;
  const relevant=personalArchivePicks(broadcasts,prefs,now).filter(i=>personalRelevant(i,prefs) && accessAllowed(i,prefs));
  const timeline=curatedRadioPicks(relevant,prefs,now,true).filter(i=>i.category!=="Streaming");
  const simulcasts=timeline.filter(i=>i.editorial?.reviewedSimulcast).map(i=>({
    id:i.id,alternatives:i.alternatives.filter(a=>a.simulcast).map(a=>({id:a.id,outlet:a.outlet}))
  }));
  for(const card of simulcasts) {
    if(selected.filter(i=>i.id===card.id).length!==1 ||
       [...selected,...timeline].some(i=>card.alternatives.some(alt=>alt.id===i.id)))
      failures.push(day+" reviewed simulcast missing or repeated "+card.id);
  }
  // An eligible overnight stream belongs in the preceding evening's
  // magazine as well as the actual day's protected schedule.
  const overnightIds=overnightWrestling(items,day,now,prefs).filter(i=>verifiedLiveKey(i)).map(i=>i.id);
  const stageKeys={magazine:stageKeyMap(selected,cardKeys),timeline:stageKeyMap(timeline,cardKeys)};
  const exactStages={magazine:stageKeyMap(selected,i=>[watchIdentity(i)].filter(Boolean)),
    timeline:stageKeyMap(timeline,i=>[watchIdentity(i)].filter(Boolean))};
  const seenByStage=Object.fromEntries(Object.entries(exactStages).map(([stage,map])=>[stage,new Set(Object.values(map).flat())]));
  const watchMap=new Map();
  for(const i of [...selected,...timeline]){
    const k=watchIdentity(i);
    if(!k) continue;
    const stages=Object.keys(seenByStage).filter(stage=>seenByStage[stage].has(k));
    // Capture only opportunities actually selected by at least one personal
    // projection; do not make a new recommendation mandate from source volume.
    if(!stages.length) continue;
    const entry=watchEntry(i,k,stages), old=watchMap.get(k);
    if(entry&&(!old||Date.parse(entry.expiresAt)<Date.parse(old.expiresAt))) watchMap.set(k,entry);
  }
  const watchSlots=[...watchMap.values()];
  // A late join can be the only fresh outlet during a source outage.
  // When the primary returns, record only actual grouped offers per stage.
  // These satisfy prior observations without creating new ledger obligations.
  const dartsJoins=[];
  for(const [stage,cards] of Object.entries({magazine:selected,timeline})){
    for(const card of cards){
      if(!priorityDarts(card)||!card.programmeId||card.endConfidence!=="confirmed") continue;
      for(const offer of card.alternatives??[]){
        if(!offer.simulcast||!baseEligible(offer)||!priorityDarts(offer)||editorialReplay(offer)||
           offer.programmeId!==card.programmeId||offer.channel===card.channel||
           offer.endConfidence!=="confirmed"||!offer.end||offer.end!==card.end||
           Date.parse(offer.start)<=Date.parse(card.start)) continue;
        dartsJoins.push({key:watchIdentity(offer),channel:offer.channel,source:offer.source,end:offer.end,stage});
      }
    }
  }
  const explicitChanges=sourceRows.filter(i=>["cancelled","rescheduled"].includes(i.status)&&
    !isStale(i,now)&&i.publicationEligible!==false&&i.verifiedAt).map(i=>{
      const k=watchIdentity({...i,status:"confirmed"});
      return k?{key:k,status:i.status,source:i.source,verifiedAt:i.verifiedAt}:null;
    }).filter(Boolean);
  for(const [stage,map] of Object.entries(stageKeys)){
    for(const k of missingStageKeys(required,map)) failures.push(day+" "+stage+" missing "+k);
  }
  const overview=eveningEditorial(pool,day,now,prefs,items).viewing;
  for(const i of overview){
    if(i.category==="News" && (!allowedNews.has(i.channel)||localTime(i.start)<"17:00"&&!i.editorial?.exceptionalProgramme)) failures.push(day+" inappropriate news headline: "+i.title);
    if(i.category==="Soaps" && !(i.source==="verified"&&Number(i.significance)>=4)) failures.push(day+" routine soap headline: "+i.title);
    if(i.category==="Sport"&&editorialReplay(i)) failures.push(day+" replay headline: "+i.title);
    if(oneShowTitle(i)&&!(i.source==="verified"&&Number(i.significance)>=4)) failures.push(day+" routine One Show headline");
  }
  for(const i of [...selected,...timeline]) {
    if(i.category==="News"&&!allowedNews.has(i.channel)) failures.push(day+" non-personal news: "+i.title);
    if(i.category==="Sport"&&!liveSportEligible(i)) failures.push(day+" non-live personal sport: "+i.title);
    if(oneShowTitle(i)&&!regularOneShow(i)) failures.push(day+" ineligible One Show transmission");
  }
  const soapCoverage=Object.keys(soapChannels).map(name=>({name,eligible:required.has("soap:"+name),
    evidence:soapSource.filter(r=>title(r)===name).length}));
  const shown=overview.map(i=>({id:i.id,title:i.title,channel:i.channel,at:localTime(i.start)}));
  const contenders=daily.filter(i=>i.category==="Films"&&i.editorial?.filmTier==="acclaimed"&&baseEligible(i)&&
    localTime(i.start)>="19:00"&&localTime(i.start)<"23:00"&&!overview.some(x=>x.id===i.id))
    .map(i=>({title:i.title,channel:i.channel,at:localTime(i.start)})).slice(0,12);
  const filmChoices=filmGroups.filter(g=>g[0].date===day).map(g=>({
    preferred:g.find(i=>!filmSuppressed.has(i.id)).id,
    suppressed:g.filter(i=>filmSuppressed.has(i.id)).map(i=>i.id),
    title:g[0].title
  }));
  for(const choice of filmChoices){
    if(!timeline.some(i=>i.id===choice.preferred)) failures.push(day+" preferred film absent from timeline "+choice.title);
    if([...selected,...timeline,...overview].some(i=>choice.suppressed.includes(i.id))) failures.push(day+" duplicate personal film "+choice.title);
  }
  const reviewNotes=process.argv[4] ? coverageReviews(day,now,sourceRows,soapSource,records) : [];
  days.push({day,reviewNotes,simulcasts,overnightIds,expired,renewalGaps,eventReviews,filmChoices,watchSlots,dartsJoins,explicitChanges,watchSourceChecks:Object.fromEntries(Object.entries(data.channelChecks?.[day]??{}).map(([channel,check])=>[channel,channelCheckState(check,now)])),coverage:dayCoverage(data,day,now).message,required:[...required],stageKeys,soapSource,soapCoverage,
    overview:shown,contenders,editionCount:selected.length,eligibleCount,timelineCount:timeline.length,timelineIds:timeline.map(i=>i.id)});
}
console.log(JSON.stringify({clock:now.toISOString(),snapshot:data.attemptedAt,days,failures}));
