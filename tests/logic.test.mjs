import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import test from "node:test";
import {
  accessAllowed, clashes, editorialMatch, followMatch, irelandDate, localTime,
  makePreferences, monday, stateOf, validDate,
} from "../site/logic.js";
import { createHost } from "../worker/host.js";

const profile = JSON.parse(await readFile(new URL("../site/data/public-defaults.json", import.meta.url), "utf8"));
const later = date => new Date(date);
const preferences = makePreferences();

test("Irish civil dates and 24-hour times across daylight saving", () => {
  assert.equal(irelandDate("2026-12-11T01:00:00Z"), "2026-12-11");
  assert.equal(irelandDate("2026-06-22T23:30:00Z"), "2026-06-23");
  assert.equal(localTime("2026-03-29T01:30:00Z"), "02:30");
  assert.equal(localTime("2026-10-25T01:30:00Z"), "01:30");
  assert.equal(monday("2026-12-13"), "2026-12-07");
  assert.equal(validDate("2026-02-31"), false);
});

test("followed soaps bypass artistic thresholds and can be individually disabled", () => {
  const soap = {title: "Coronation Street", category: "Soaps", externalRating: 1};
  assert.equal(editorialMatch(soap, profile, preferences, {}), null);
  assert.equal(followMatch(soap, profile, preferences), "Coronation Street");
  assert.equal(followMatch(soap, profile, makePreferences({unfollowed: ["Coronation Street"]})), undefined);
});

test("a favourite season does not promote unrelated seasons", () => {
  const title = {title: "Example series", category: "TV"};
  const preferences = makePreferences({favouriteTV: ["Example series — Season 1"]});
  assert.equal(editorialMatch({...title, season: 1}, profile, preferences, {}).fit, 5);
  assert.equal(editorialMatch({...title, season: 2}, profile, preferences, {}), null);
});

test("Irish subscriptions and UK provider-dependent stations are filtered explicitly", () => {
  const restricted = makePreferences({accessOnly: true, availableChannels: ["film4"], subscriptions: ["NBA League Pass"]});
  assert.equal(accessAllowed({channel: "film4", market: "GB", access: "provider-dependent"}, restricted), true);
  assert.equal(accessAllowed({platform: "Netflix", market: "IE", access: "subscription"}, restricted), false);
  assert.equal(accessAllowed({platform: "NBA League Pass", market: "IE", access: "additional subscription"}, restricted), true);
  assert.equal(accessAllowed({platform: "ITVX", market: "GB", access: "UK-only"}, restricted), false);
});

test("active, cancelled, and estimated programmes are distinguished", () => {
  const programme = {status: "confirmed", start: "2026-12-10T20:00Z", end: "2026-12-10T21:00Z"};
  const now = later("2026-12-10T20:10Z");
  assert.equal(stateOf({...programme, status: "cancelled"}, now), "Cancelled");
  assert.equal(stateOf({...programme, endConfidence: "confirmed"}, now), "On now");
  assert.equal(stateOf({...programme, endConfidence: "estimated"}, now), "May be on");
});

test("clash detection excludes streaming and cancellations and marks estimates", () => {
  const start = "2026-12-10T20:00Z", end = "2026-12-10T21:00Z";
  const first = {id: "a", start, end, status: "confirmed", endConfidence: "confirmed"};
  const second = {id: "b", start, end, status: "confirmed", endConfidence: "estimated"};
  const result = clashes([first, second, {...second, id: "c", category: "Streaming"},
    {...second, id: "d", status: "cancelled"}], later("2026-12-10T19:00Z"));
  assert.equal(result.length, 1);
  assert.equal(result[0].estimated, true);
});

test("malformed preference imports are reduced to supported keys", () => {
  const imported = makePreferences({theme: "neon", extraFollows: ["Programme", "Programme", 9], hidden: null, identity: "test"});
  assert.equal(imported.theme, "dark");
  assert.deepEqual(imported.extraFollows, ["Programme"]);
  assert.equal("identity" in imported, false);
});

test("private hosted writer rejects cross-origin and invalid snapshots", async () => {
  const host = createHost({});
  const request = new Request("https://private.example.test/api/schedule", {
    method: "POST", headers: {"content-type": "application/json", origin: "https://other.example.test"}, body: "{}",
  });
  assert.equal((await host.fetch(request, {BUCKET: {}})).status, 403);
  const invalid = new Request("https://private.example.test/api/schedule", {
    method: "POST", headers: {"content-type": "application/json"}, body: "{}",
  });
  assert.equal((await host.fetch(invalid, {BUCKET: {}})).status, 422);
});

test("uses the exact Irish sports package and selected radio interest", () => {
  const match = {channel: "premier-sports-1", market: "IE", access: "additional subscription",
    irishOptions: ["NOW Sports Extra Membership"]};
  assert.equal(accessAllowed(match, makePreferences({accessOnly: true, subscriptions: ["NOW"]})), false);
  assert.equal(accessAllowed(match, makePreferences({accessOnly: true, subscriptions: ["NOW Sports Extra Membership"]})), true);
  const radio = {category: "Radio", title: "Cinematic Soundtracks", channel: "bbc-radio-3-unwind"};
  assert.match(editorialMatch(radio, profile, preferences, {}).why, /film/i);
  assert.equal(editorialMatch(radio, profile, makePreferences({genres: ["Crime"]}), {}), null);
});
