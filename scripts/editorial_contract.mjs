// Acceptance criteria for explicitly dated, independently sourced episodes.
// No recurring timetable inference and no synthetic listing creation.
import {normalize, irelandDate, shift, isStale, editorialReplay} from "../site/logic.js";
const outlets=new Map([["eastenders","bbc-one"],["emmerdale","itv1"],["coronation street","itv1"]]);
export function datedSoapKey(row) {
  const name=normalize(row.title).replace(/^(?:new |live )+/,"");
  const instant=Date.parse(row.start);
  if(row.category!=="Soaps" || outlets.get(name)!==row.channel || !Number.isFinite(instant) || editorialReplay(row)) return null;
  return "dated-soap:"+name+":"+row.channel+":"+new Date(instant).toISOString();
}
export function datedSoapExpectations(rows,now) {
  const today=irelandDate(now),end=shift(today,7);
  return [...new Set(rows.filter(row=>{
    if(!row.start || !row.verifiedAt || isStale(row,now) || !/^https:\/\//.test(row.url??"")) return false;
    const day=irelandDate(row.start);
    return day>=today && day<end && row.originalDate===day && row.broadcast==="New";
  }).map(datedSoapKey).filter(Boolean))];
}
