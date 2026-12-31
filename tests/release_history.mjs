// V380 publication 50057471137, 17 Dec 2026. Timing and identities from job
// 154331407699. Replay only the fields needed for the two-screening decision.
import assert from "node:assert/strict";
import {makePreferences, preferredDailyFilms, curatedBroadcasts} from "../site/logic.js";

const clock = new Date("2026-12-17T12:54:28.300Z");
const base = {
  title:"The Departed", category:"Films", date:"2026-12-17", status:"confirmed",
  source:"sky-epg-authorised", publicationEligible:true, access:"provider-dependent",
  programmeId:"sky:d9e2d34f-c510-4278-9484-5b9cff999d14", maxAgeHours:24,
  verifiedAt:"2026-12-17T11:07:36Z", retrievedAt:"2026-12-17T11:07:36Z",
  // Hold relevance constant to isolate the choice of screening.
  editorial:{fit:4.7,filmTier:"acclaimed"}
};
const network = {...base, id:"d9ebfa589a230044e2ea", channel:"bbc-one", market:"GB",
  start:"2026-12-17T22:40:00Z", end:"2026-12-18T01:00:00Z"};
const regional = {...base, id:"c6d03fd9da0e7ecca14f", channel:"bbc-one-ni", market:"IE",
  start:"2026-12-17T23:20:00Z", end:"2026-12-18T01:45:00Z"};
for (const rows of [[network, regional], [regional, network]]) {
  const personal = prefs => preferredDailyFilms(rows,makePreferences(prefs),clock).map(r=>r.id);
  assert.deepEqual(personal({}), [regional.id]);
  assert.deepEqual(personal({saved:[network.id]}), [network.id]);
  assert.deepEqual(curatedBroadcasts(rows,makePreferences(),clock).map(r=>r.id).sort(),
                   [regional.id,network.id].sort());
}
console.log("PASS: The Departed, one preferred screening and both original transmissions");

// Both Monday broadcasts in Pages run 53038400141 have episodeNumber 0.
// The programme IDs differ, the series is shared, and the times are contiguous.
import {doubleBillLabels, displayTitle, normalize} from "../site/logic.js";
const title = "Sport Stories: Joe Brolly";
const catalogue = {[normalize(title)]: {category:"TV"}};
const first = Object.freeze({
  id:"afe52a8bdc613fa0acd1", title, category:"TV", channel:"vm-four", date:"2027-01-04",
  start:"2027-01-04T08:10:00Z", end:"2027-01-04T09:00:00Z", episodeNumber:0,
  seriesId:"sky:5a6506af-f3b3-42a5-a71b-49a6f07941bc", programmeId:"sky:71bb207e-2776-43ab-8a0c-704cd9ff99af",
  source:"sky-epg-authorised", endConfidence:"confirmed", status:"confirmed", publicationEligible:true
});
const second = Object.freeze({...first, id:"88fa0d7910678c221ed6", start:first.end, end:"2027-01-04T10:00:00Z",
  programmeId:"sky:a9252fc5-f8c0-4496-8b12-6900c36238c5"});
const labels = rows=>doubleBillLabels(rows,catalogue);
for(const rows of [[first,second],[second,first]]) {
  const result=labels(Object.freeze(rows));
  assert.deepEqual(result.get(first.id), {order:"First of two",companion:"Next at 09:00"});
  assert.deepEqual(result.get(second.id), {order:"Second of two",companion:"First at 08:10"});
  assert.deepEqual(rows.map(displayTitle), [title,title]);
}
for(const patch of [{programmeId:first.programmeId},{seriesId:"other"},{programmeId:null},{seriesId:null},
    {channel:"vm-one"},{date:"2027-01-05"},{episodeNumber:2},{episodeTitle:"Part two"},
    {start:"2027-01-04T09:01:00Z"},{start:"2027-01-04T08:59:00Z"},{season:3},
    {source:"verified"},{status:"cancelled"},{endConfidence:"estimated"},{stale:true},
    {category:"Sport"},{category:"Films"},{publicationEligible:false},{id:first.id}])
  assert.equal(labels([first,{...second,...patch}]).size,0,JSON.stringify(patch));
assert.equal(labels([first]).size,0);
assert.equal(labels([first,second,{...second,id:"third"}]).size,0);
assert.equal(doubleBillLabels([first,second],{}).size,0);
console.log("PASS: Monday Joe Brolly double bill, original titles, distinct identities and ambiguous pairs");
