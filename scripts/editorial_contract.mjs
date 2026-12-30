// Acceptance criteria for explicitly dated, independently sourced episodes.
// No recurring timetable inference and no synthetic listing creation.
import {normalize, irelandDate, localTime, shift, isStale, editorialReplay, oneShowTitle, regularOneShow} from "../site/logic.js";
const outlets=new Map([["eastenders","bbc-one"],["emmerdale","itv1"],["coronation street","itv1"],["fair city","rte-one"],["ros na run","tg4"]]);
export function datedSoapKey(row) {
  const name=normalize(row.title).replace(/^(?:new |live )+/,"");
  const instant=Date.parse(row.start);
  if(row.category!=="Soaps" || outlets.get(name)!==row.channel || !Number.isFinite(instant) || editorialReplay(row)) return null;
  return "dated-soap:"+name+":"+row.channel+":"+new Date(instant).toISOString();
}
export function datedProgrammeKey(row) {
  const soap=datedSoapKey(row);
  if(soap) return soap;
  const name=normalize(row.title).replace(/^(?:new |live )+/,"");
  const instant=Date.parse(row.start);
  if(row.category!=="TV" || !["the one show","one show"].includes(name) || row.channel!=="bbc-one" ||
      !Number.isFinite(instant) || editorialReplay(row) || row.providerNewFlag===false) return null;
  return "dated-tv:the one show:bbc-one:"+new Date(instant).toISOString();
}
export function datedSoapExpectations(rows,now,key=datedSoapKey) {
  const today=irelandDate(now),end=shift(today,7);
  return [...new Set(rows.filter(row=>{
    if(!row.start || !row.verifiedAt || isStale(row,now) || !/^https:\/\//.test(row.url??"")) return false;
    const day=irelandDate(row.start);
    return day>=today && day<end && row.originalDate===day && row.broadcast==="New";
  }).map(key).filter(Boolean))];
}

// Before an imminent dated original loses its evidence, require a matching
// fresh first-run listing or an explicit source recheck. Four hours covers
// the three-hour publication cadence plus a buffer; never extend freshness.
// Track all seven days; the publisher distinguishes near-term failures from future review advisories.
export function datedReviewDeadline(row,now) {
  return new Date(Math.min(Date.parse(row.start), now.valueOf()+4*3600000));
}
export function datedProgrammeReviewKeys(rows,now) {
  const today=irelandDate(now), end=shift(today,7);
  return [...new Set(rows.filter(row=>{
    const stamp=Date.parse(row.verifiedAt), start=Date.parse(row.start);
    if(!Number.isFinite(stamp)||stamp>now.valueOf()||!Number.isFinite(start)||start<now.valueOf()||
       irelandDate(row.start)<today||irelandDate(row.start)>=end||row.originalDate!==irelandDate(row.start)||row.broadcast!=="New"||
       !/^https:\/\//.test(row.url??"")) return false;
    return isStale(row,datedReviewDeadline(row,now));
  }).map(datedProgrammeKey).filter(Boolean))];
}

/** Group the UTC evidence key by its Irish civil date, including summer time. */
export function datedSoapKeysForDay(keys,day) {
  return [...keys].filter(key=>{
    const timestamp=key.split(":").slice(3).join(":");
    return Number.isFinite(Date.parse(timestamp)) && irelandDate(timestamp)===day;
  });
}

/** Evidence must belong to this projection, not another projection of the same ID. */
export function stageKeyMap(rows,keysForRow) {
  const map=new Map();
  for(const row of rows) {
    if(!row.id) continue;
    map.set(row.id,[...new Set([...(map.get(row.id)??[]),...keysForRow(row)])]);
  }
  return Object.fromEntries(map);
}

export function missingStageKeys(required,map,ids=Object.keys(map)) {
  const covered=new Set(ids.flatMap(id=>Object.hasOwn(map,id)?map[id]:[]));
  return [...required].filter(key=>!covered.has(key));
}

// Independently verified transmission identity. A stream announced without
// a live designation or another airing of the same series cannot satisfy it.
export function wrestlingKey(row) {
  const instant=Date.parse(row.start);
  if(row.category!=="Sport" || row.market!=="IE" || !["WWE","AEW"].includes(row.competition) ||
     !row.eventId || !row.platform || !Number.isFinite(instant) || row.broadcast!=="Live" ||
     row.status && row.status!=="confirmed" || !/^https:\/\//.test(row.rightsUrl??"") ||
     !/^https:\/\//.test(row.url??"") || editorialReplay(row)) return null;
  return JSON.stringify([row.eventId,row.competition,row.platform,new Date(instant).toISOString()]);
}

export function evidenceForDay(records,day,now) {
  const live=new Set(), expired=[];
  for(const row of records) {
    if(!row.verifiedAt || !row.start || !Number.isFinite(Date.parse(row.start)) ||
        irelandDate(row.start)!==day || Date.parse(row.verifiedAt)>now.valueOf()) continue;
    const event=wrestlingKey(row);
    if(!event && !(row.originalDate===day && row.broadcast==="New" && datedProgrammeKey(row))) continue;
    if(isStale(row,now)) expired.push(row.title+" "+row.start);
    else if(event) live.add(event);
  }
  return {live,expired};
}

// A dated platform-exclusive event or significant original special must not
// disappear from the review contract just because its evidence has aged.
// Scheduled/delayed coverage can require review, but cannot prove a live event.
export function specialEvidenceKey(row) {
  const instant=Date.parse(row.start);
  if(!Number.isFinite(instant)||row.status&&row.status!=="confirmed"||
     !/^https:\/\//.test(row.url??"")||editorialReplay(row)) return null;
  if(row.category==="Sport"&&row.market==="IE"&&["WWE","AEW"].includes(row.competition)&&
     row.eventId&&row.platform&&/^https:\/\//.test(row.rightsUrl??"")&&
     ["Live","Scheduled coverage"].includes(row.broadcast))
    return JSON.stringify(["platform-event",row.eventId,row.competition,row.platform,new Date(instant).toISOString(),row.broadcast]);
  if(["TV","Radio"].includes(row.category)&&row.channel&&Number(row.significance)>=4&&
     ["Live","New","Premiere"].includes(row.broadcast))
    return JSON.stringify(["special",row.category,normalize(row.title),row.channel,new Date(instant).toISOString()]);
  return null;
}
export function eventEvidenceReview(records,day,now) {
  const review=new Map();
  for(const row of records){
    const stamp=Date.parse(row.verifiedAt),start=Date.parse(row.start),key=specialEvidenceKey(row);
    if(!key||!Number.isFinite(stamp)||stamp>now.valueOf()||irelandDate(row.start)!==day) continue;
    const end=Date.parse(row.end);
    // Unknown ends are not inferred programme facts. This is only the bounded
    // operational review window, consistent with the guide's elapsed fallback.
    const reviewEnd=Number.isFinite(end)?end:start+3*3600000;
    if(reviewEnd<=now.valueOf()) continue;
    const last=review.get(key);
    if(last&&Date.parse(last.verifiedAt)>=stamp) continue;
    review.set(key,row);
  }
  return [...review].map(([key,row])=>{
    const start=Date.parse(row.start);
    const deadline=new Date(Math.max(now.valueOf(),Math.min(start,now.valueOf()+4*3600000)));
    return {key,title:row.title,start:row.start,verifiedAt:row.verifiedAt,
      liveKey:wrestlingKey(row),requiresPersonal:!!wrestlingKey(row)||row.category!=="Sport",
      stale:isStale(row,now),due:isStale(row,deadline),
      expiresBeforeAiring:isStale(row,new Date(Math.max(start,now.valueOf())))};
  });
}

// Dated review targets keyed by Irish day. Event IDs retain the US date.
// These dates are never used to generate a listing or infer a stream time.
const aewReviews=new Map([
  ["2027-01-01",["Dynamite","aew:dynamite-2027-01-01"]],
  ["2027-01-03",["Collision","aew:collision-2027-01-02"]]
]);

// Operator prompts only. A review day, a negative new flag or a missing
// schedule cannot establish a broadcast, a cancellation or a start time.
export function coverageReviews(day,now,rows,soapSource,records) {
  const notes=[];
  if(new Date(day+"T12:00:00Z").getUTCDay()===1) {
    // Use the event's US date, even if an early start moves the Irish slot
    // either side of midnight. Do not prescribe a recurring airtime.
    const dated=records.some(r=>r.eventId==="wwe:raw-"+day && r.competition==="WWE" &&
      r.platform==="Netflix" && r.market==="IE" && r.url?.startsWith("https://") &&
      r.rightsUrl?.startsWith("https://") && Date.parse(r.verifiedAt)<=now.valueOf() &&
      Number.isFinite(Date.parse(r.start)) && [day,shift(day,1)].includes(irelandDate(r.start)) &&
      r.publicationEligible!==false && !isStale(r,now) &&
      (wrestlingKey(r) || ["cancelled","rescheduled"].includes(r.status) ||
       ["Scheduled coverage","Recorded","Taped"].includes(r.broadcast)));
    if(!dated) notes.push("WWE Raw – check the dated US event, live status and Irish Netflix start.");
  }
  const aew=aewReviews.get(day);
  if(aew) {
    const [show,eventId]=aew;
    const verified=records.some(r=>r.eventId===eventId && r.competition==="AEW" &&
      r.platform==="MyAEW" && r.publicationEligible!==false && wrestlingKey(r) &&
      irelandDate(r.start)===day && Date.parse(r.verifiedAt)<=now.valueOf() && !isStale(r,now));
    if(!verified) notes.push("AEW "+show+" – verify New Year’s Smash live coverage and Irish start on MyAEW.");
  }
  // A negative feed flag also hid the first One Show of 2027. Request
  // a dated review only, without turning a regular slot into evidence.
  const evening=rows.find(r=>r.date===day && r.channel==="bbc-one" && oneShowTitle(r) &&
    r.status==="confirmed" && r.providerNewFlag===false && r.start &&
    r.publicationEligible!==false && !isStale(r,now) && Date.parse(r.start)>now.valueOf() &&
    localTime(r.start)>="17:00" && localTime(r.start)<"23:00");
  if(evening && !rows.some(r=>r.start===evening.start && regularOneShow(r) && !isStale(r,now)))
    notes.push("The One Show "+localTime(evening.start)+" – check the evening repeat flag against the broadcaster.");
  for(const [name,channel] of outlets) {
    const matches=soapSource.filter(r=>r.channel===channel && normalize(r.title).replace(/^(?:new |live )+/,"")===name);
    const suspect=matches.find(r=>r.reason==="explicit repeat flag" && r.start &&
      localTime(r.start)>="17:00" && localTime(r.start)<"23:00");
    if(suspect && !matches.some(r=>r.reason==="positive evidence"))
      notes.push(suspect.title+" "+localTime(suspect.start)+" – check the evening repeat flag against the broadcaster.");
  }
  if(day<=shift(irelandDate(now),2) && !rows.some(r=>r.channel==="rte-gold" &&
      r.date===day && r.start && r.status==="confirmed" && r.publicationEligible!==false && !isStale(r,now)))
    notes.push("RTÉ Gold – no current timed listings. Check the dated schedule.");
  return notes;
}
