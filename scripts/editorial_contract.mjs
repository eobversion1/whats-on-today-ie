// Acceptance criteria for explicitly dated, independently sourced episodes.
// No recurring timetable inference and no synthetic listing creation.
import {normalize, irelandDate, shift, isStale, editorialReplay} from "../site/logic.js";
const outlets=new Map([["eastenders","bbc-one"],["emmerdale","itv1"],["coronation street","itv1"],["fair city","rte-one"]]);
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
