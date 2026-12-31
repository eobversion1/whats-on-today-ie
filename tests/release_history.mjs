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
