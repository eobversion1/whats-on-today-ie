import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import test from "node:test";
import {
  weekdayEditorial, firstRunSoap, regularSoap, irishFootballQualifier, protectedWeekdaySport, dailyEditorialPriority, currentPersonalChoices,
  shift, normalize, remainingTime, contextualFollows, editorialDiscoveries, seasonalClassic, rankSearchResults, matchesListingSearch, newIrishRelease, migrateBroadcasts, editorialPriority, sportingPriority, elapsedLabel, timeLabel, observedLive, nowAndNext, displayTitle, promotionLabel, promotionPool, filmBreaks, personalScreenings, dailyFilmGroups, suppressedDailyFilms, preferredDailyFilms, festiveDate, favouriteGaps, currentCredits, accessAllowed, accessLabel, compactAccessLabel, playerLinks, clashAdvice, personalArchivePicks, personalStreamingReleases, canonicalEditorialItem, clashes, curatedBroadcasts, curatedRadioPicks, isStale, editorialEdition, eveningEditorial, overnightWrestling, editorialMatch, editorialReplay, lateNightFirstRunAllowed, followMatcher, followMatch, groupStreamingReleases, irelandDate, localTime,
  completedProgramme, acceptableSnapshot, singleFlight, freshChannelCounts, makePreferences, importPreferences, isRadioChannel, liveSportEligible, liveSportRemaining, monday, personalRelevant, premiumWrestling, priorityDarts, rugbyEditorialScope, provincePriority, daytimeFilmWindow, majorEvent, seasonalPick, upcomingExceptional, stateOf, validDate, weeklyEditorial,
} from "../site/logic.js";
import { createHost } from "../worker/host.js";
import {coverageReviews, evidenceForDay, wrestlingKey, datedSoapKey, datedProgrammeKey, datedSoapExpectations, datedSoapKeysForDay, datedProgrammeReviewKeys, datedReviewDeadline, specialEvidenceKey, eventEvidenceReview, stageKeyMap, missingStageKeys} from "../scripts/editorial_contract.mjs";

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
  assert.equal(editorialMatch(radio, profile, makePreferences({genres: ["Crime"]}), {}).radioFavourite, true);
});

test("same day same platform streaming episodes form one card without losing identities", () => {
  const base = {category: "Streaming", title: "Synthetic Series", seriesId: "show:1", platform: "Netflix",
    date: "2026-12-11", status: "confirmed", season: 1};
  const first = {...base, id: "a", episodeId: "episode:1", episodeNumber: 1};
  const second = {...base, id: "b", episodeId: "episode:2", episodeNumber: 2};
  const [group] = groupStreamingReleases([second, first, first]);
  assert.equal(group.id, "a");
  assert.equal(group.releaseFormat, "2 episodes released");
  assert.deepEqual(group.releaseEpisodes.map(x => x.episodeId), ["episode:1", "episode:2"]);
  assert.equal(groupStreamingReleases([first, second]).length, 1);
});

test("streaming grouping does not merge different shows, dates, outlets, or unconfirmed rows", () => {
  const base = {category: "Streaming", title: "Synthetic Series", seriesId: "show:1", platform: "Netflix",
    date: "2026-12-11", status: "confirmed", id: "a", episodeId: "episode:1"};
  const others = [{...base, seriesId: "show:2"}, {...base, date: "2026-12-12"},
    {...base, platform: "Apple TV"}, {...base, status: "unverified"}, {...base, seriesId: null}];
  assert.equal(groupStreamingReleases([base, ...others]).length, 6);
});

test("TMDB enrichment improves film recommendations without relabelling its rating as TVmaze", () => {
  const item = {title: "Synthetic film", category: "Films", status: "confirmed", tmdb: {id:123,matchMethod:"exact-title-year",year: 1998,
    rating: 8.4, voteCount: 1500, genres: ["Drama", "Crime"], director: "Synthetic Director"}};
  const result = editorialMatch(item, profile, preferences, {});
  assert.ok(result.fit >= 3.5);
  assert.match(result.why, /TMDB/);
  assert.equal(editorialMatch({...item, tmdb: {...item.tmdb, voteCount: 3}}, profile, preferences, {}), null);
  assert.match(editorialMatch(item, profile, makePreferences({directors: ["Synthetic Director"]}), {}).why, /director/);
});

test("sport aliases support local team follows without substring matching", () => {
  const item = {category: "Sport", title: "NFL Eagles @ Steelers", sportAliases: ["Philadelphia Eagles", "Eagles", "Pittsburgh Steelers", "Steelers", "NFL"]};
  assert.equal(followMatch(item, profile, makePreferences({extraFollows: ["Philadelphia Eagles"]})), "Philadelphia Eagles");
  assert.equal(followMatch(item, {...profile,follow:{...profile.follow,"Competitions and wrestling":[]}}, makePreferences({extraFollows: ["Eagle"]})), undefined);
  assert.equal(followMatch(item, profile, makePreferences()), "NFL");
  assert.equal(followMatch({...item, category: "TV"}, profile, makePreferences({extraFollows: ["Eagles"]})), undefined);
});

test("verified followed live sport is prioritised; stale and secondary coverage are not", () => {
  const item = {category: "Sport", title: "Synthetic match", sportKind: "live-event", status: "confirmed", sportAliases: ["Munster Rugby"], market: "IE", significance: 3};
  const prefs = makePreferences({extraFollows: ["Munster Rugby"]});
  assert.equal(editorialMatch(item, profile, prefs, {}).fit, 5);
  for (const changes of [{stale: true}, {status: "unverified"}, {status: "cancelled"}, {sportKind: "highlights"}, {sportKind: "preview"}, {sportKind: "studio"}, {sportKind: "replay"}, {sportKind: "documentary"}]) {
    assert.equal(editorialMatch({...item, ...changes}, profile, prefs, {}), null);
  }
});


test("retained offline broadcasts age without a new refresh", () => {
  const item = {status: "confirmed", start: "2026-12-11T20:00:00Z", end: "2026-12-11T21:00:00Z",
    endConfidence: "confirmed", verifiedAt: "2026-12-11T06:00:00Z", maxAgeHours: 12, stale: false};
  assert.equal(isStale(item, later("2026-12-11T17:59:00Z")), false);
  assert.equal(stateOf(item, later("2026-12-11T20:10:00Z")), "Older verification");
  assert.equal(isStale({...item, stale: true}, later("2026-12-11T07:00:00Z")), true);
  assert.equal(isStale({...item, verifiedAt: null, retrievedAt: null}, later("2026-12-11T07:00:00Z")), true);
});

test("aged retained broadcasts do not generate viewing clashes", () => {
  const item = {id: "a", status: "confirmed", start: "2026-12-11T20:00:00Z", end: "2026-12-11T21:00:00Z",
    endConfidence: "confirmed", verifiedAt: "2026-12-11T06:00:00Z", maxAgeHours: 12};
  assert.deepEqual(clashes([item, {...item, id: "b"}], later("2026-12-11T19:00:00Z")), []);
});


test("taste import updates only supplied taste fields and preserves device-specific settings", () => {
  const current = makePreferences({theme: "light", accessOnly: true, subscriptions: ["Synthetic service"],
    availableChannels: ["film4"], excludedChannels: ["rte-one"], saved: ["a"], hidden: ["b"], directors: ["Original director"],
    favouriteTV: ["Existing series"], actors: ["Original actor"]});
  const imported = importPreferences({favouriteFilms: [" Synthetic Film "], priorityFollows: ["Synthetic Team"],
    radio: true, priorityRadioStations: ["bbc-radio-3-unwind"], subscriptions: ["Wrong service"], saved: [], theme: "dark"}, current, true);
  assert.deepEqual(imported.favouriteFilms, ["Synthetic Film"]);
  assert.deepEqual(imported.priorityFollows, ["Synthetic Team"]);
  assert.deepEqual(imported.priorityRadioStations, ["bbc-radio-3-unwind"]);
  assert.equal(imported.radio, true);
  for (const key of ["theme", "accessOnly", "subscriptions", "availableChannels", "excludedChannels", "saved", "hidden", "directors", "favouriteTV", "actors"]) {
    assert.deepEqual(imported[key], current[key], key);
  }
  assert.deepEqual(current.favouriteFilms, []);
});

test("full backup round-trips and legacy backups receive compatible defaults", () => {
  const prefs = makePreferences({theme: "light", actors: ["Synthetic Actor"], priorityFollows: ["Synthetic Team"],
    priorityRadioStations: [], genres: [], favouriteFilms: ["Synthetic Film"], saved: ["a"], radio: true});
  assert.deepEqual(importPreferences(JSON.parse(JSON.stringify(prefs)), makePreferences(), false), prefs);
  const legacy = importPreferences({theme: "light", favouriteTV: ["Synthetic Series"], radio: false}, prefs);
  assert.equal(legacy.theme, "light");
  assert.deepEqual(legacy.actors, []);
  assert.deepEqual(legacy.priorityFollows, []);
  assert.equal(legacy.priorityRadioStations, null);
  assert.deepEqual(legacy.saved, []);
});

test("invalid or unrelated imports are rejected without changing the existing profile", () => {
  const original = makePreferences({theme: "light", extraFollows: ["Original"]});
  for (const raw of [null, [], {}, {unknown: 1}, {radio: "false"}, {actors: "Name"}, {genres: [1]},
      {favouriteFilms: [" "]}, {directors: ["x".repeat(161)]}, {theme: "invalid"}, {extraFollows: Array(1001).fill("x")}]) {
    assert.throws(() => importPreferences(raw, original));
  }
  assert.throws(() => importPreferences({subscriptions: ["Example"]}, original, true));
  assert.equal(original.theme, "light");
  assert.deepEqual(original.extraFollows, ["Original"]);
});

test("film favourites do not match an unrelated television series of the same name", () => {
  const prefs = makePreferences({favouriteFilms: ["Synthetic Title"], favouriteTV: ["Synthetic Series — Season 1"]});
  assert.equal(editorialMatch({category: "Films", title: "Synthetic Title"}, profile, prefs, {}).fit, 5);
  assert.equal(editorialMatch({category: "TV", title: "Synthetic Title"}, profile, prefs, {}), null);
  assert.equal(editorialMatch({category: "Streaming", mediaType: "movie", title: "Synthetic Title"}, profile, prefs, {}).fit, 5);
  assert.equal(editorialMatch({category: "Streaming", title: "Synthetic Title"}, profile, prefs, {}), null);
  assert.equal(editorialMatch({category: "Streaming", mediaType: "tv", title: "Synthetic Series", season: 1}, profile, prefs, {}).fit, 5);
  assert.equal(editorialMatch({category: "Streaming", mediaType: "tv", title: "Synthetic Series", season: 2}, profile, prefs, {}), null);
});

test("verified cast and director evidence can rank personal favourites without unrelated genre or rating claims", () => {
  const item = {category: "Films", title: "Synthetic Feature", status: "confirmed", tmdb: {id:123,matchMethod:"exact-title-year",rating:7.8,voteCount:400,mediaType: "movie", year: 2001,
    cast: ["Synthetic Actor"], director: "Synthetic Director", genres: ["Drama"]}};
  const prefs = makePreferences({actors: ["synthetic actor"], genres: []});
  const result = editorialMatch(item, profile, prefs, {});
  assert.equal(result.fit, 3.8);
  assert.equal(editorialMatch({...item,tmdb:{...item.tmdb,rating:null}},profile,prefs,{}),null);
  assert.match(result.why, /Synthetic Actor/);
  assert.doesNotMatch(result.why, /rating/);
  assert.equal(editorialMatch({...item, tmdb: undefined}, profile, prefs, {}), null);
  assert.equal(editorialMatch(item, profile, makePreferences({actors: ["Actor"], genres: []}), {}), null);
  assert.equal(editorialMatch(item, profile, makePreferences({directors: ["synthetic director"], genres: []}), {}).fit, 4.1);
});

test("top priority team follows outrank secondary follows without changing access rights", () => {
  const prefs = makePreferences({priorityFollows: ["Synthetic Primary"], extraFollows: ["Synthetic Secondary"], accessOnly: true});
  const item = {category: "Sport", title: "Synthetic match", sportKind: "live-event", status: "confirmed", market: "IE", access: "additional subscription", channel: "synthetic-sports"};
  const primary = {...item, sportAliases: ["Synthetic Primary"]};
  const secondary = {...item, sportAliases: ["Synthetic Secondary"]};
  assert.equal(followMatch(primary, profile, prefs), "Synthetic Primary");
  assert.equal(editorialMatch(primary, profile, prefs, {}).fit, 5);
  assert.equal(editorialMatch(secondary, profile, prefs, {}).fit, 4.5);
  assert.equal(accessAllowed(primary, prefs), false);
  assert.equal(editorialMatch({...primary, sportKind: "highlights"}, profile, prefs, {}), null);
});

test("selected radio stations make routine schedules browsable without making them headline picks", () => {
  const station = "rte-gold";
  const item = {category: "Radio", title: "Synthetic overnight music", channel: station};
  const prefs = makePreferences({priorityRadioStations: [station], radio: true, genres: ["Film music"]});
  assert.equal(editorialMatch(item, profile, prefs, {}), null);
  assert.equal(editorialMatch({...item, genres: ["Film music"]}, profile, prefs, {}).fit, 4);
  assert.equal(editorialMatch(item, profile, makePreferences({priorityRadioStations: []}), {}), null);
  const pick = {category: "Radio", title: "Cinematic Soundtracks", channel: "bbc-radio-3-unwind"};
  assert.equal(editorialMatch(pick, profile, prefs, {}).fit, 4.8);
  assert.equal(editorialMatch(pick, profile, makePreferences({genres: ["Crime"]}), {}).radioFavourite, true);
  assert.equal(isRadioChannel("christmas-fm-classical"), true);
  assert.equal(isRadioChannel("film4"), false);
  assert.deepEqual(makePreferences({priorityRadioStations: [station, "film4", station]}).priorityRadioStations, [station]);
});

// Synthetic magazine inputs are deliberately independent of the current date,
// real broadcaster payloads, and any owner's actual preferences.
const editionNow = later("2026-12-11T18:00:00Z"), editionDay = "2026-12-11";
const pickRow = (id, changes = {}) => ({id, source:changes.category==="Streaming"?"tvmaze-web-ie":undefined, title: `Synthetic ${id}`, date: editionDay, category: "Films",
  start: "2026-12-11T20:00:00Z", end: "2026-12-11T22:00:00Z", endConfidence: "confirmed",
  market: "IE", access: "free-to-air", channel: "rte-one", status: "confirmed", editorial: {fit: 4, why: "Synthetic reason"},
  verifiedAt: "2026-12-11T17:00:00Z", ...changes});
const edition = (rows, prefs = {}) => editorialEdition(rows, editionDay, editionNow, makePreferences(prefs));
const flattened = e => [e.lead, ...e.sections.flatMap(s=>s.items), ...e.upcoming].filter(Boolean);

test("magazine favours verified live sport then offers distinct category sections", () => {
  const sport = pickRow("match", {category: "Sport", sportKind: "live-event", competition: "Synthetic Cup"});
  const film = pickRow("film", {editorial: {fit: 5}});
  const tv = pickRow("tv", {category: "TV"});
  const news = pickRow("news", {category: "News", editorial: null, following: "Synthetic news"});
  const result = edition([film,tv,news,sport]);
  assert.equal(result.lead.id,"match");
  assert.deepEqual(result.sections.map(s=>s.view),["Films","TV","News"]);
  assert.equal(new Set(flattened(result).map(x=>x.id)).size,4);
});
test("magazine never promotes cancelled, stale, finished, private or uncertain records", () => {
  const invalid = [{status:"cancelled"},{status:"announced"},{stale:true},{publicationEligible:false},
    {market:"unverified"},{market:null},{market:"US"},{access:"UK-only"},
    {start:"2026-12-11T10:00:00Z",end:"2026-12-11T12:00:00Z"},{start:"2026-12-11T16:00:00Z",endConfidence:"estimated"},
    {category:"Sport",sportKind:"highlights"},{category:"Sport",sportKind:"live-labelled-event"},
    {category:"Sport",sportKind:"fixture"},{category:"Streaming",platform:"Example",market:"GB",start:null,end:null}];
  assert.equal(flattened(edition(invalid.map((c,i)=>pickRow(String(i),c)))).length,0);
});
test("magazine preserves provider-dependent UK listings without inventing access", () => {
  const film = pickRow("uk", {market:"GB",access:"provider-dependent",channel:"film4"});
  assert.equal(edition([film]).lead.access,"provider-dependent");
  assert.equal(edition([film],{accessOnly:true}).lead,null);
  assert.equal(edition([film],{accessOnly:true,availableChannels:["film4"]}).lead.id,"uk");
});
test("magazine respects hidden picks, radio preference and category settings", () => {
  const rows = [pickRow("hidden"),pickRow("radio",{category:"Radio",channel:"rte-gold"}),pickRow("tv",{category:"TV"})];
  assert.equal(flattened(edition(rows,{hidden:["hidden"],categories:["Films","Radio"],radio:false})).length,0);
  assert.equal(edition(rows,{hidden:["hidden"],categories:["Films","Radio"],radio:true}).lead.id,"radio");
});
test("magazine groups simultaneous streaming episodes, not separate platforms or dates", () => {
  const release = {category:"Streaming",start:null,end:null,channel:null,platform:"Example",seriesId:"series:1",broadcast:"Premiere"};
  const rows=[pickRow("episode1",{...release,episodeId:"e1",episodeNumber:1}),pickRow("episode2",{...release,episodeId:"e2",episodeNumber:2}),
    pickRow("other",{...release,platform:"Other",episodeId:"e1",episodeNumber:1}),
    pickRow("next-day",{...release,date:"2026-12-12",episodeId:"e3",episodeNumber:3})];
  const result=flattened(edition(rows));
  assert.equal(result.length,2);
  assert.equal(result.find(i=>i.platform==="Example" && i.date===editionDay).releaseFormat,"2 episodes released");
});
test("daily magazine excludes previous and future dates; planner owns multi-day viewing", () => {
  const ongoing=pickRow("overnight",{date:"2026-12-10",start:"2026-12-10T23:00:00Z",end:"2026-12-11T19:00:00Z"});
  const next=pickRow("next",{date:"2026-12-12",start:"2026-12-12T01:00:00Z",end:"2026-12-12T03:00:00Z",category:"Sport",sportKind:"live-event"});
  const distant=pickRow("distant",{date:"2026-12-13",start:"2026-12-13T20:00:00Z",end:"2026-12-13T22:00:00Z"});
  const result=edition([ongoing,next,distant]);
  assert.equal(result.lead,null); assert.deepEqual(result.upcoming,[]);
  assert.equal(weeklyEditorial([ongoing,next,distant],editionDay,3,editionNow,makePreferences())[1].picks[0].id,"next");
});
test("magazine deduplicates repeat picks while retaining separate identified films", () => {
  const rows = [pickRow("first",{title:"Synthetic repeat",programmeId:"p1"}),pickRow("repeat",{title:"Synthetic repeat",programmeId:"p1",start:"2026-12-11T22:00:00Z",end:"2026-12-12T00:00:00Z"}),pickRow("distinct",{title:"Synthetic repeat",programmeId:"p2"})];
  assert.deepEqual(flattened(edition(rows)).map(i=>i.id).sort(),["distinct","first"]);
});

test("only explicitly live provider fixtures qualify across the editorial edition", () => {
  const prefs = makePreferences({priorityFollows:["Synthetic Team"]});
  const base = pickRow("scheduled", {category:"Sport", source:"sky-epg-authorised",
    sportKind:"event-unverified", teams:["Synthetic Team","Synthetic Opponent"], sportAliases:["Synthetic Team"]});
  const item = {...base, following:followMatch(base,profile,prefs), editorial:editorialMatch(base,profile,prefs,{})};
  assert.equal(item.editorial,null);
  assert.equal(flattened(editorialEdition([item],editionDay,editionNow,prefs)).length,0);
  const live={...item,sportKind:"live-labelled-event",editorial:{fit:4.8}};
  assert.equal(editorialMatch(live,profile,prefs,{}).fit,4.8);
  assert.equal(editorialEdition([live],editionDay,editionNow,prefs).sections[0].title,"Provider-labelled live sport");
  const tomorrow={...live,id:"tomorrow",date:"2026-12-12",start:"2026-12-12T20:00:00Z",end:"2026-12-12T22:00:00Z"};
  assert.equal(editorialEdition([tomorrow],editionDay,editionNow,prefs).upcoming.length,0);
  assert.equal(weeklyEditorial([tomorrow],editionDay,2,editionNow,prefs)[1].picks[0].id,"tomorrow");
  assert.equal(editorialMatch({...live,stale:true},profile,prefs,{}),null);
});
test("Coronation Street uses only sourced ITV1 airings in curated views", () => {
  const soap = {category:"Soaps",title:"Coronation Street",following:"Coronation Street"};
  const rows = [
    pickRow("virgin-repeat",{...soap,channel:"vm-one",start:"2026-12-11T16:00:00Z"}),
    pickRow("utv",{...soap,channel:"utv",start:"2026-12-11T20:30:00Z"}),
    pickRow("virgin",{...soap,channel:"vm-one",start:"2026-12-11T20:30:00Z"}),
    pickRow("itv",{...soap,channel:"itv1",market:"GB",start:"2026-12-11T20:30:00Z"}),
    pickRow("virgin-three",{...soap,channel:"vm-three",start:"2026-12-11T23:00:00Z"})
  ];
  const picks=curatedBroadcasts(rows,makePreferences(),editionNow);
  assert.deepEqual(picks.map(r=>r.id),["itv"]);
  assert.equal(rows.length,5);
  assert.equal(flattened(edition(rows)).filter(r=>r.category==="Soaps")[0].channel,"itv1");
  assert.deepEqual(curatedBroadcasts(rows.filter(r=>r.channel!=="itv1"),makePreferences(),editionNow),[]);
});

test("curated soaps keep separately timed original-channel episodes and sourced alternatives", () => {
  const base = {category:"Soaps",title:"Coronation Street",following:"Coronation Street"};
  const rows = [pickRow("first",{...base,channel:"itv1",start:"2026-12-11T19:00:00Z"}),
    pickRow("second",{...base,channel:"utv",start:"2026-12-11T20:00:00Z",alternatives:[
      {channel:"itv1",outlet:"ITV1",market:"GB",access:"provider-dependent",start:"2026-12-11T20:00:00Z",source:"sky-epg-authorised",url:"https://example.test/itv"}]})];
  assert.deepEqual(curatedBroadcasts(rows,makePreferences(),editionNow).map(r=>[r.id,r.channel]),[["first","itv1"],["second","itv1"]]);
});

test("curated dedup keeps distinct episodes and separate broadcast times", () => {
  const title="Synthetic Feature";
  const rows = [pickRow("one",{title,channel:"film4",source:"sky-epg-authorised"}),
    pickRow("two",{title,channel:"sky-one",source:"tvmaze-gb"}),
    pickRow("different",{title,channel:"sky-one",start:"2026-12-11T22:00:00Z"}),
    pickRow("episode",{title,channel:"sky-one",episodeNumber:2})];
  assert.deepEqual(curatedBroadcasts(rows,makePreferences(),editionNow).map(r=>r.id).sort(),["different","episode","one","two"]);
});

test("same-channel disputed episode numbering offers one curated viewing opportunity without merging", () => {
  const title="Synthetic programme";
  const sky=pickRow("sky",{title,category:"TV",channel:"channel-4",source:"sky-epg-authorised",
    season:2026,episodeNumber:4,programmeId:"sky:one"});
  const tv=pickRow("tv",{title,category:"TV",channel:"channel-4",source:"tvmaze-gb",
    season:14,episodeNumber:4,episodeId:"tvmaze:two"});
  const ids=(rows,prefs=makePreferences())=>curatedBroadcasts(rows,prefs,editionNow).map(i=>i.id).sort();
  for(const rows of [[sky,tv],[tv,sky]]) {
    assert.deepEqual(ids(rows),["sky"]);
    assert.equal(rows.length,2);
    assert.equal(curatedBroadcasts(rows,makePreferences(),editionNow)[0].episodeId,undefined);
  }
  assert.deepEqual(ids([sky,tv],makePreferences({hidden:["sky"]})),["tv"]);
  assert.deepEqual(ids([sky,tv],makePreferences({saved:["tv"]})),["sky","tv"]);
  assert.deepEqual(ids([sky,{...tv,channel:"bbc-one"}]),["sky","tv"]);
  assert.deepEqual(ids([sky,{...tv,start:"2026-12-11T22:00:00Z"}]),["sky","tv"]);
  assert.deepEqual(ids([{...sky,stale:true},tv]),["sky","tv"]);
});

test("same-title simultaneous films with distinct known programme identities survive", () => {
  const rows = [pickRow("a",{title:"Synthetic Same Title",programmeId:"sky:one"}),
    pickRow("b",{title:"Synthetic Same Title",programmeId:"sky:two"})];
  assert.deepEqual(curatedBroadcasts(rows,makePreferences(),editionNow).map(r=>r.id),["a","b"]);
});

test("radio defaults on, but explicit saved opt-out remains respected", () => {
  assert.equal(makePreferences().radio,true);
  assert.equal(makePreferences({radio:false}).radio,false);
  const base=pickRow("unwind",{category:"Radio",channel:"bbc-radio-3-unwind",
    title:"Night Tracks",source:"bbc-rms-authorised",market:"GB",access:"Irish online access unverified"});
  const prefs=makePreferences({priorityRadioStations:["bbc-radio-3-unwind"],genres:["Ambient music"]});
  const item={...base,editorial:editorialMatch(base,profile,prefs,{})};
  assert.equal(flattened(editorialEdition([item],editionDay,editionNow,prefs)).length,0);
  const feature={...item,id:"soundtrack",title:"Cinematic Soundtracks",editorial:{fit:4.3,radioTheme:"Film music"}};
  assert.ok(flattened(editorialEdition([feature],editionDay,editionNow,prefs)).some(r=>r.id==="soundtrack"));
  assert.equal(flattened(editorialEdition([item],editionDay,editionNow,makePreferences({...prefs,accessOnly:true}))).length,0);
  assert.equal(flattened(editorialEdition([item],editionDay,editionNow,makePreferences({...prefs,radio:false}))).length,0);
  const routine={...base,title:"Synthetic overnight"};
  assert.equal(editorialMatch(routine,profile,prefs,{}),null);
  assert.equal(flattened(editorialEdition([{...routine,editorial:{fit:3}}],editionDay,editionNow,prefs)).length,0);
});
test("unranked cinema schedules are not editorial recommendations", () => {
  const film=pickRow("film4",{channel:"film4",editorial:null});
  const sky=pickRow("sky",{channel:"sky-cinema-thriller",editorial:null,access:"additional subscription"});
  const short=pickRow("short",{channel:"film4",editorial:null,end:"2026-12-11T20:20:00Z"});
  const result=edition([film,sky,short]);
  assert.equal(result.lead,null);
  assert.deepEqual(result.sections,[]);
  assert.equal(edition([sky],{accessOnly:true}).sections.length,0);
});

test("wrestling is a dedicated personal pick, not a fictional live event", () => {
  const match=pickRow("aew",{category:"Sport",competition:"AEW",source:"verified",sportKind:"replay",originalDate:"2026-12-09",market:"GB",channel:"itv4",following:"AEW"});
  const prefs=makePreferences({extraFollows:["AEW"]});
  const item={...match,editorial:editorialMatch(match,profile,prefs,{})};
  assert.equal(item.editorial,null);
  assert.equal(flattened(editorialEdition([item],editionDay,editionNow,prefs)).length,0);
  const live={...match,sportKind:"live-event",originalDate:null,market:"IE",editorial:{fit:4.2}};
  assert.equal(editorialMatch(live,profile,prefs,{}).fit,4.2);
  assert.equal(flattened(editorialEdition([live],editionDay,editionNow,prefs))[0].id,"aew");
});

test("daily news selects the principal channel across simulcasts and aliases", () => {
  const b={category:"News",following:"RTÉ News",editorial:null};
  const rows=[
    pickRow("six-channel",{...b,title:"RTÉ News: Six One",channel:"rte-news",source:"sky-epg-authorised"}),
    pickRow("six-main",{...b,title:"Six One News",channel:"rte-one",source:"tvmaze-ie"}),
    pickRow("six-other-source",{...b,title:"RTÉ News: Six One and Weather",channel:"rte-one",source:"sky-epg-authorised"}),
    pickRow("nine",{...b,title:"RTÉ News: Nine O’Clock",channel:"rte-one",start:"2026-12-11T21:00:00Z"}),
    pickRow("tomorrow-six",{...b,title:"RTÉ News: Six One",channel:"rte-one",date:"2026-12-12",start:"2026-12-12T18:01:00Z",end:"2026-12-12T19:00:00Z"}),
    pickRow("regional",{...b,title:"BBC Newsline",channel:"bbc-one-ni"}),
    pickRow("rolling-a",{...b,title:"RTÉ News Now",channel:"rte-news",start:"2026-12-11T19:00:00Z"}),
    pickRow("rolling-b",{...b,title:"RTÉ News Now",channel:"rte-news",start:"2026-12-11T20:00:00Z"})
  ];
  const picks=curatedBroadcasts(rows,makePreferences(),editionNow);
  assert.deepEqual(picks.map(r=>r.id).sort(),["nine","regional","rolling-a","rolling-b","six-other-source","tomorrow-six"].sort());
  assert.deepEqual(curatedBroadcasts(rows.slice(0,1),makePreferences(),editionNow),[]);
  assert.deepEqual(curatedBroadcasts([rows[0],{...rows[1],stale:true}],makePreferences(),editionNow),[]);
});
test("same daily bulletin with conflicting source times uses the better source", () => {
  const b={category:"News",title:"5 News at Lunchtime",channel:"5"};
  const rows=[pickRow("secondary",{...b,source:"tvmaze-gb",start:"2026-12-11T12:45:00Z"}),
              pickRow("schedule",{...b,source:"sky-epg-authorised",start:"2026-12-11T12:30:00Z"}),
              pickRow("evening",{...b,title:"5 News at 5",start:"2026-12-11T17:00:00Z"})];
  assert.deepEqual(curatedBroadcasts(rows,makePreferences(),editionNow).map(r=>r.id),["schedule","evening"]);
});

test("personal timeline suppresses secondary generic sports coverage but retains scheduled viewing value", () => {
  const prefs=makePreferences();
  const base=pickRow("fixture",{category:"Sport",following:"NFL",editorial:{fit:4.2},sportKind:"live-labelled-event",source:"sky-epg-authorised"});
  assert.equal(personalRelevant(base,prefs),true);
  for (const sportKind of ["highlights","replay","studio","preview","documentary","event-unverified","fixture","other"]) {
    assert.equal(personalRelevant({...base,sportKind},prefs),false);
  }
  assert.equal(personalRelevant({...base,editorial:null},prefs),false);
  assert.equal(personalRelevant({...base,stale:true},prefs),false);
  assert.equal(personalRelevant(base,makePreferences({categories:["Films"]})),false);
  assert.equal(personalRelevant({...base,source:"verified",competition:"AEW",following:"AEW",sportKind:"replay",originalDate:"2026-12-09"},prefs),false);
  assert.equal(personalRelevant({...base,source:"verified",competition:"AEW",sportKind:"replay"},prefs),false);
});
test("personal timeline respects explicit hidden and radio preferences and Irish streaming confirmation", () => {
  const radio=pickRow("radio",{category:"Radio",editorial:{fit:4}});
  assert.equal(personalRelevant(radio,makePreferences()),true);
  assert.equal(personalRelevant(radio,makePreferences({radio:false})),false);
  assert.equal(personalRelevant(radio,makePreferences({hidden:["radio"]})),false);
  const stream=pickRow("release",{category:"Streaming",platform:"Netflix",market:"IE",broadcast:"New"});
  assert.equal(personalRelevant(stream,makePreferences()),true);
  assert.equal(personalRelevant({...stream,market:"GB"},makePreferences()),false);
});

test("misclassified prefixed soaps and news cannot bypass preferred outlet rules", () => {
  const s={title:"New: Coronation Street",category:"TV",start:"2026-12-11T20:30:00Z"};
  const n={title:"RTÉ News: Six One and Weather",category:"TV",start:"2026-12-11T18:01:00Z"};
  const rows=[pickRow("s-vm",{...s,channel:"vm-one"}),pickRow("s-itv",{...s,channel:"itv1",source:"sky-epg-authorised",programmeId:"sky:one"}),
    pickRow("s-itv2",{...s,title:"Coronation Street",channel:"itv1",source:"tvmaze-gb",episodeId:"tvmaze:2",episodeNumber:3}),
    pickRow("n-rte-news",{...n,channel:"rte-news"}),pickRow("n-rte-one",{...n,channel:"rte-one"})];
  assert.deepEqual(curatedBroadcasts(rows,makePreferences(),editionNow).map(r=>[r.id,r.category]),[["n-rte-one","News"],["s-itv","Soaps"]]);
  assert.equal(followMatch(canonicalEditorialItem(rows[1]),profile,makePreferences()),"Coronation Street");
  assert.equal(followMatch(canonicalEditorialItem(rows[4]),profile,makePreferences()),"RTÉ News: Six One");
});
test("live sports simulcasts prefer a verified broadcast without removing separate events", () => {
  const b={category:"Sport",competition:"NFL",teams:["Philadelphia Eagles","Indianapolis Colts"],sportKind:"live-labelled-event",source:"sky-epg-authorised"};
  const rows=[pickRow("main",{...b,channel:"sky-sports-main-event",programmeId:"sky:main"}),
    pickRow("nfl",{...b,channel:"sky-sports-nfl",programmeId:"sky:nfl"}),
    pickRow("verified",{...b,source:"verified",sportKind:"live-event",channel:"sky-sports-nfl",start:"2026-12-11T19:45:00Z"}),
    pickRow("separate",{...b,start:"2026-12-11T23:00:00Z"})];
  assert.deepEqual(curatedBroadcasts(rows,makePreferences(),editionNow).map(r=>r.id),["verified","separate"]);
  assert.equal(liveSportEligible({...rows[0],broadcast:"Delayed coverage"}),false);
});

test("live sports excludes finished games, delayed wrestling and archive-labelled broadcasts", () => {
  const base=pickRow("game",{category:"Sport",sportKind:"live-event",source:"verified",competition:"NFL"});
  assert.equal(liveSportRemaining(base,editionNow),true);
  assert.equal(liveSportRemaining({...base,start:"2026-12-11T10:00:00Z",end:"2026-12-11T12:00:00Z"},editionNow),false);
  assert.equal(liveSportRemaining({...base,start:"2026-12-11T16:00:00Z",end:"2026-12-11T22:00:00Z",endConfidence:"confirmed"},editionNow),true);
  assert.equal(liveSportEligible({...base,competition:"AEW",sportKind:"live-labelled-event",source:"sky-epg-authorised",channel:"itv4"}),false);
  assert.equal(liveSportEligible({...base,competition:"WWE",sportKind:"live-event",source:"verified",platform:"Netflix"}),true);
  assert.equal(liveSportEligible({...base,competition:"AEW",sportKind:"live-event",source:"verified",platform:"MyAEW",broadcast:"Delayed coverage"}),false);
});
test("radio choices are programme-led, capped and diverse, not station dumps", () => {
  const pref=makePreferences();
  const base={category:"Radio",channel:"rte-gold"};
  assert.equal(editorialMatch({...base,title:"Generic Morning Show"},profile,pref,{}),null);
  assert.equal(editorialMatch({...base,title:"The Classic Countdown - December 1994"},profile,pref,{}).radioTheme,"Oldies");
  assert.equal(editorialMatch({...base,title:"Sound of Cinema"},profile,pref,{}),null);
  const radio=(id,channel,theme,fit=4.3,title=id)=>pickRow(id,{category:"Radio",title,channel,editorial:{fit,radioTheme:theme}});
  const rows=[radio("a","rte-gold","Oldies"),radio("b","rte-gold","Oldies"),radio("c","rte-gold","Oldies"),
    radio("d","bbc-radio-3","Film music"),radio("e","bbc-radio-3-unwind","Ambient music"),
    radio("f","gold","Oldies"),radio("g","gold","Other",3)];
  const picks=curatedRadioPicks(rows,pref,editionNow);
  assert.equal(picks.length,3);
  assert.equal(picks.filter(x=>x.channel==="rte-gold").length,1);
  assert.ok(picks.some(x=>x.id==="d") && picks.some(x=>x.id==="e"));
  assert.deepEqual(curatedRadioPicks(rows,makePreferences({radio:false}),editionNow),[]);
});

test("Late Late is a flagship TV pick rather than a metadata-dependent film match", () => {
  const raw=pickRow("late",{title:"The Late Late Show",category:"TV",channel:"rte-one",start:"2026-12-11T21:35:00Z",end:"2026-12-11T23:00:00Z"});
  const prefs=makePreferences();
  const item={...raw,following:followMatch(raw,profile,prefs),editorial:editorialMatch(raw,profile,prefs,{})};
  assert.equal(item.editorial.fit,4.7);
  assert.ok(flattened(editorialEdition([item],editionDay,editionNow,prefs)).some(i=>i.id==="late"));
  assert.equal(curatedBroadcasts([item,{...item,id:"repeat",channel:"rte-one-plus-1"}],prefs,editionNow).length,1);
});
test("weekly planner has one date row per day including confirmed and announced choices", () => {
  const late=pickRow("late",{title:"The Late Late Show",category:"TV",channel:"rte-one",date:"2026-12-18",start:"2026-12-18T21:35:00Z",end:"2026-12-18T23:00:00Z",editorial:{fit:4.7}});
  const radio=pickRow("messiah",{category:"Radio",title:"RTÉ lyric Live: Handel's Messiah",date:"2026-12-18",start:null,end:null,channel:"rte-lyric",status:"announced",source:"verified",editorial:{fit:4.9}});
  const plan=weeklyEditorial([late,radio],"2026-12-14",7,editionNow,makePreferences());
  assert.equal(plan.length,7);
  assert.deepEqual(plan[4].picks.map(x=>x.id),["late"]);
  assert.deepEqual(plan[4].announced.map(x=>x.id),["messiah"]);
});

test("named radio favourites bypass genre and discovery limits, opera remains selective", () => {
  const prefs=makePreferences({genres:["Crime"]});
  const base=(id,title,channel,day="2026-12-12",hour="09:00") => pickRow(id,{category:"Radio",title,channel,date:day,start:day+"T"+hour+":00Z",end:day+"T23:59:00Z"});
  const rows=[
    base("marty","Marty in the Morning with Marty Whelan","rte-lyric"),
    base("movies","Movies and Musicals with Aedín Gormley","rte-lyric","2026-12-12","13:00"),
    base("movies-duplicate","Movies and Musicals","rte-lyric","2026-12-12","13:00"),
    base("breakfast","Gold Breakfast with Will Leahy","rte-gold"),
    base("wrong-station","Gold Breakfast","gold"),
    base("opera","Opera Night with Paul Herriott","rte-lyric","2026-12-12","19:00"),
  ].map(i=>({...i,editorial:editorialMatch(i,profile,prefs,{})}));
  const picks=curatedRadioPicks(rows,prefs,editionNow);
  assert.equal(picks.length,3);
  assert.equal(picks.filter(x=>x.editorial.radioKey==="movies and musicals").length,1);
  assert.equal(rows.find(i=>i.id==="wrong-station").editorial,null);
  assert.equal(rows.find(i=>i.id==="opera").editorial,null);
  const operaPrefs=makePreferences();
  const selected=rows.map(i=>({...i,editorial:editorialMatch(i,profile,operaPrefs,{})}));
  const withOpera=curatedRadioPicks(selected,operaPrefs,editionNow);
  assert.equal(withOpera.length,4);
  assert.ok(withOpera.some(i=>i.id==="opera"));
  const editionResult=editorialEdition(selected,"2026-12-12",editionNow,operaPrefs);
  const all=flattened(editionResult);
  assert.equal(all.filter(i=>i.editorial?.radioFavourite).length,3);
  assert.ok(all.some(i=>i.id==="opera"));
  assert.equal(weeklyEditorial(selected,"2026-12-12",1,editionNow,operaPrefs)[0].picks.filter(i=>i.editorial?.radioFavourite).length,3);
  assert.deepEqual(curatedRadioPicks(selected,makePreferences({radio:false}),editionNow),[]);
});

test("all six named radio favourites survive the editorial shelf and weekly planner", () => {
  const prefs=makePreferences({genres:["Crime"]});
  const titles=[
    ["marty","Marty in the Morning","rte-lyric","07:00"],
    ["movies","Movies and Musicals with Aedín Gormley","rte-lyric","13:00"],
    ["gold","Gold Breakfast","rte-gold","07:00"],
    ["night","Through the Night","bbc-radio-3","00:30"],
    ["wind","Classical Wind Down","bbc-radio-3-unwind","17:00"],
    ["cinema","Cinematic Soundtracks","bbc-radio-3-unwind","20:00"]
  ];
  const rows=titles.map(([id,title,channel,hour])=>pickRow(id,{
    category:"Radio",title,channel,date:"2026-12-12",start:"2026-12-12T"+hour+":00Z",end:"2026-12-12T23:59:00Z",
    source:channel.startsWith("bbc-")?"bbc-rms-authorised":"verified",
    market:channel.startsWith("bbc-")?"GB":"IE",
    access:channel==="bbc-radio-3-unwind"?"Irish online access unverified":"free-to-air"
  })).map(i=>({...i,editorial:editorialMatch(i,profile,prefs,{})}));
  assert.equal(curatedRadioPicks(rows,prefs,editionNow).length,6);
  assert.equal(flattened(editorialEdition(rows,"2026-12-12",editionNow,prefs)).filter(i=>i.editorial?.radioFavourite).length,6);
  assert.equal(weeklyEditorial(rows,"2026-12-12",1,editionNow,prefs)[0].picks.filter(i=>i.editorial?.radioFavourite).length,6);
  assert.equal(editorialMatch({...rows[3],channel:"bbc-radio-3-unwind"},profile,prefs,{}),null);
  assert.equal(editorialMatch({...rows[4],channel:"bbc-radio-3"},profile,prefs,{}),null);
  assert.equal(editorialMatch({...rows[5]},profile,makePreferences({unfollowed:["Cinematic Soundtracks"],genres:[]}),{}),null);
  assert.equal(flattened(editorialEdition(rows,"2026-12-12",editionNow,makePreferences({...prefs,accessOnly:true}))).filter(i=>i.channel==="bbc-radio-3-unwind").length,0);
});

test("premium wrestling headlines For You and survives weekly planning without admitting replays", () => {
  const prefs=makePreferences();
  const base={category:"Sport",sportKind:"live-event",source:"verified",market:"IE",platform:"Netflix",competition:"WWE",following:"WWE",significance:5};
  const rows=[
    pickRow("raw",{...base,title:"WWE Raw: Special",start:"2026-12-11T19:00:00Z"}),
    pickRow("ple",{...base,title:"WWE Wrestlepalooza",releaseFormat:"Premium live event",start:"2026-12-11T20:00:00Z"}),
    pickRow("ppv",{...base,title:"AEW Worlds End",competition:"AEW",following:"AEW",platform:"MyAEW",releaseFormat:"Pay-per-view",start:"2026-12-11T21:00:00Z"}),
    pickRow("replay",{...base,title:"WWE Wrestlepalooza replay",releaseFormat:"Premium live event",sportKind:"replay"}),
    pickRow("future",{...base,title:"WWE NXT TLC",releaseFormat:"Premium live event",date:"2026-12-13",start:"2026-12-13T00:00:00Z",end:"2026-12-13T03:00:00Z"}),
    pickRow("match",{category:"Sport",sportKind:"live-event",competition:"NFL",source:"verified",market:"IE",channel:"sky-sports-nfl",editorial:{fit:5},following:"NFL"})
  ].map(i=>({...i,editorial:i.id==="match"?i.editorial:editorialMatch(i,profile,prefs,{})}));
  const result=editorialEdition(rows,editionDay,editionNow,prefs);
  assert.equal(result.lead.id,"ple");
  assert.equal(result.sections.find(s=>s.title.startsWith("Must-watch")).items[0].id,"ppv");
  assert.deepEqual(result.upcomingPremium,[]);
  assert.equal(weeklyEditorial(rows,editionDay,3,editionNow,prefs)[2].picks[0].id,"future");
  assert.equal(premiumWrestling(rows[0]),false);
  assert.equal(premiumWrestling(rows[3]),false);
  assert.equal(flattened(result).some(i=>i.id==="replay"),false);
  const week=weeklyEditorial(rows,editionDay,1,editionNow,prefs)[0];
  assert.deepEqual(week.picks.slice(0,2).map(i=>i.id),["ple","ppv"]);
  const hidden=editorialEdition(rows,editionDay,editionNow,makePreferences({hidden:["ple","ppv","future"]}));
  assert.equal(hidden.upcomingPremium.length,0);
  assert.notEqual(hidden.lead.id,"ple");
});

test("film rules favour major mainstream films and protect classics on every outlet", () => {
  const catalogue={"spectre":{filmTier:"major",category:"Films",reputation:2,reviewedMainstream:true},"dune":{filmTier:"major",category:"Films",reviewedMainstream:true},"casablanca":{filmTier:"classic",year:1942,category:"Films"},"blade runner":{filmTier:"acclaimed",category:"Films"}};
  const prefs=makePreferences({genres:[]});
  const mk=(title,channel="rte-one",details={})=>({category:"Films",title,channel,...details});
  assert.equal(editorialMatch(mk("Spectre"),profile,prefs,catalogue).fit,4.3);
  assert.equal(editorialMatch(mk("Dune","bbc-one-ni",{access:"provider-dependent"}),profile,prefs,catalogue).fit,4.3);
  for(const channel of ["film4","sky-cinema-premiere"]){
    assert.equal(editorialMatch(mk("Spectre",channel),profile,prefs,catalogue),null);
    assert.equal(editorialMatch(mk("Casablanca",channel),profile,prefs,catalogue).filmClassic,true);
    assert.equal(editorialMatch(mk("Blade Runner",channel),profile,prefs,catalogue).fit,4.6);
    assert.equal(editorialMatch(mk("Unranked",channel),profile,prefs,catalogue),null);
  }
  assert.equal(editorialMatch(mk("Casablanca","film4",{releaseYear:2020}),profile,prefs,catalogue),null);
  assert.equal(editorialMatch(mk("Spectre","film4"),profile,makePreferences({favouriteFilms:["Spectre"]}),catalogue).fit,5);
  assert.ok(editorialMatch(mk("Synthetic","film4",{tmdb:{id:123,matchMethod:"tmdb-id",genres:["Drama"],year:1994,rating:8.1,voteCount:400}}),profile,preferences,catalogue));
  assert.equal(editorialMatch(mk("Synthetic","film4",{tmdb:{id:123,matchMethod:"tmdb-id",genres:["Drama"],year:1994,rating:8.1,voteCount:5}}),profile,preferences,catalogue),null);
  const classics=Array.from({length:6},(_,i)=>pickRow("classic"+i,{editorial:{fit:4.9,filmClassic:true},channel:"film4"}));
  assert.equal(flattened(edition(classics)).length,6);
  assert.equal(weeklyEditorial(classics,editionDay,1,editionNow,prefs)[0].picks.length,6);
});

test("BBC network and NI simulcasts reconcile across mismatched metadata, preserving different episodes",()=>{
  const base={title:"Shetland",category:"TV",market:"GB",access:"provider-dependent",date:editionDay};
  const ni=pickRow("ni",{...base,channel:"bbc-one-ni",source:"sky-epg-authorised",programmeId:"sky:one"});
  const uk=pickRow("uk",{...base,channel:"bbc-one",source:"tvmaze-gb",episodeId:"tvmaze:3832071",season:11,episodeNumber:6});
  const prefs=makePreferences();
  for(const rows of [[ni,uk],[uk,ni]]) assert.deepEqual(curatedBroadcasts(rows,prefs,editionNow).map(i=>i.id),["ni"]);
  assert.deepEqual(curatedBroadcasts([{...ni,season:11,episodeNumber:5},uk],prefs,editionNow).map(i=>i.id),["ni","uk"]);
  assert.deepEqual(curatedBroadcasts([{...ni,stale:true},uk],prefs,editionNow).map(i=>i.id),["uk"]);
  assert.deepEqual(curatedBroadcasts([ni,{...uk,start:"2026-12-11T22:00:00Z"}],prefs,editionNow).map(i=>i.id),["ni","uk"]);
  assert.equal(curatedBroadcasts([ni,uk],makePreferences({accessOnly:true,availableChannels:["bbc-one"]}),editionNow)[0].id,"uk");
});

test("replays stay out of personal recommendations and weekly editorial planning", () => {
  const prefs = makePreferences();
  const base = pickRow("late-repeat",{title:"The Late Late Show",category:"TV",channel:"rte-one",date:"2026-12-14",start:"2026-12-14T21:35:00Z",end:"2026-12-14T23:00:00Z",following:"The Late Late Show",editorial:{fit:4.7}});
  const friday = {...base,id:"late-friday",date:"2026-12-18",start:"2026-12-18T21:35:00Z",end:"2026-12-18T23:00:00Z"};
  const explicitNew = {...base,id:"new-special",broadcast:"New"};
  assert.equal(editorialReplay(base),true);
  assert.equal(editorialReplay(friday),false);
  assert.equal(editorialReplay(explicitNew),false);
  assert.equal(personalRelevant(base,prefs),false);
  assert.equal(editorialMatch(base,profile,prefs,{}),null);
  assert.equal(flattened(editorialEdition([base],base.date,editionNow,prefs,true)).length,0);
  assert.equal(weeklyEditorial([base,friday],"2026-12-14",7,editionNow,prefs)[0].picks.length,0);
  assert.equal(weeklyEditorial([base,friday],"2026-12-14",7,editionNow,prefs)[4].picks[0].id,"late-friday");
  for (const changes of [{broadcast:"Repeat"},{broadcast:"Replay"},{title:"Repeat: Synthetic TV"},{title:"Synthetic TV (Repeat)"}]) {
    const row=pickRow("rerun",{category:"TV",following:"Synthetic TV",...changes});
    assert.equal(editorialReplay(row),true);
    assert.equal(personalRelevant(row,prefs),false);
    assert.equal(flattened(editorialEdition([row],editionDay,editionNow,prefs,true)).length,0);
  }
  const classic=pickRow("classic",{category:"Films",title:"Classic cinema",originalDate:"1942-11-26",editorial:{fit:4.9,filmClassic:true}});
  assert.equal(editorialReplay(classic),false);
  assert.equal(personalRelevant(classic,prefs),true);
});

test("World Darts Championship live sessions receive seasonal priority without promoting replays", () => {
  const prefs=makePreferences();
  const base=pickRow("darts-am",{category:"Sport",title:"Live World Darts Championship",competition:"World Darts Championship",
    source:"sky-epg-authorised",sportKind:"live-labelled-event",channel:"sky-sports-main-event",
    start:"2026-12-11T19:00:00Z",end:"2026-12-11T21:00:00Z",programmeId:"same-tournament"});
  const evening={...base,id:"darts-pm",start:"2026-12-11T22:00:00Z",end:"2026-12-12T00:00:00Z"};
  const rows=[base,evening].map(i=>({...i,editorial:editorialMatch(i,profile,prefs,{})}));
  for (const row of rows) {
    assert.equal(priorityDarts(row),true);
    assert.equal(row.editorial.fit,5);
    assert.equal(personalRelevant(row,prefs),true);
  }
  const ordinary=pickRow("ordinary",{category:"Sport",sportKind:"live-event",competition:"Synthetic Cup",editorial:{fit:5}});
  const replay={...rows[0],id:"darts-replay",sportKind:"replay",title:"World Darts Championship Replay"};
  const other={...rows[0],id:"other-darts",competition:"Premier League Darts",title:"Live Premier League Darts"};
  assert.equal(priorityDarts(replay),false);
  assert.equal(priorityDarts(other),false);
  assert.equal(personalRelevant(replay,prefs),false);
  const result=editorialEdition([...rows,ordinary,replay],editionDay,editionNow,prefs);
  assert.equal(result.lead.id,"darts-am");
  assert.ok(result.sections.find(s=>s.title==="PDC World Darts Championship").items.some(i=>i.id==="darts-pm"));
  assert.equal(flattened(result).some(i=>i.id==="darts-replay"),false);
  const plan=weeklyEditorial([...rows,ordinary,replay],editionDay,1,editionNow,prefs);
  assert.ok(plan[0].picks.some(i=>i.id==="darts-am"));
  assert.ok(plan[0].picks.some(i=>i.id==="darts-pm"));
});

test("Gold Nightcap and Late Night Gold Radio are regular station-specific favourites", () => {
  const prefs=makePreferences({genres:["Crime"]});
  const base={category:"Radio",date:"2026-12-12",start:"2026-12-12T22:00:00Z",end:"2026-12-13T02:00:00Z"};
  const rows=[
    pickRow("nightcap",{...base,title:"Gold Nightcap",channel:"rte-gold"}),
    pickRow("nightcap-spaced",{...base,title:"Gold Night Cap",channel:"rte-gold"}),
    pickRow("late-gold",{...base,title:"Late Night Gold Radio",channel:"gold",market:"GB",access:"provider-dependent"}),
  ].map(i=>({...i,editorial:editorialMatch(i,profile,prefs,{})}));
  for (const row of rows) {
    assert.equal(row.editorial.radioFavourite,true);
    assert.equal(personalRelevant(row,prefs),true);
  }
  assert.equal(curatedRadioPicks(rows,prefs,editionNow).length,2);
  assert.equal(flattened(editorialEdition(rows,"2026-12-12",editionNow,prefs)).filter(i=>i.editorial?.radioFavourite).length,2);
  assert.equal(weeklyEditorial(rows,"2026-12-12",1,editionNow,prefs)[0].picks.filter(i=>i.editorial?.radioFavourite).length,2);
  assert.equal(editorialMatch({...rows[0],channel:"gold"},profile,prefs,{}),null);
  assert.equal(editorialMatch({...rows[2],channel:"rte-gold"},profile,prefs,{}),null);
});

test("late-night comedy favourites qualify without metadata and SNL UK receives priority", () => {
  const prefs=makePreferences({genres:["Crime"]});
  const titles=["Real Time with Bill Maher","The Daily Show","Last Week Tonight","Saturday Night Live","SNL UK"];
  const rows=titles.map((title,i)=>pickRow("comedy-"+i,{title,category:"TV",channel:"sky-one",market:"GB",access:"subscription",broadcast:"New"}))
    .map(i=>({...i,following:followMatch(i,profile,prefs),editorial:editorialMatch(i,profile,prefs,{})}));
  for (const row of rows) {
    assert.ok(row.following);
    assert.ok(row.editorial.fit>=4.8);
    assert.equal(personalRelevant(row,prefs),true);
  }
  assert.equal(rows[3].editorial.prioritySNLUK,false);
  assert.equal(rows[4].editorial.prioritySNLUK,true);
  const ordinary=pickRow("ordinary-film",{editorial:{fit:5}});
  const replay={...rows[4],id:"snl-repeat",broadcast:"Repeat"};
  assert.equal(editorialMatch(replay,profile,prefs,{}),null);
  assert.equal(personalRelevant(replay,prefs),false);
  const result=editorialEdition([...rows,ordinary,replay],editionDay,editionNow,prefs);
  assert.equal(result.lead.id,"comedy-4");
  assert.equal(flattened(result).filter(i=>i.editorial?.lateNightFavourite).length,5);
  assert.ok(result.sections.find(s=>s.title==="Late-night comedy & satire"));
  assert.equal(weeklyEditorial([...rows,ordinary],editionDay,1,editionNow,prefs)[0].picks.filter(i=>i.editorial?.lateNightFavourite).length,5);
  const stream=pickRow("snl-stream",{category:"Streaming",title:"Saturday Night Live (UK)",market:"IE",platform:"NOW",channel:null,start:null,end:null,broadcast:"New"});
  const decorated={...stream,following:followMatch(stream,profile,prefs),editorial:editorialMatch(stream,profile,prefs,{})};
  assert.equal(decorated.editorial.prioritySNLUK,true);
  assert.equal(editorialEdition([decorated],editionDay,editionNow,prefs).lead.id,"snl-stream");
  assert.equal(editorialEdition([{...decorated,market:"US"}],editionDay,editionNow,prefs).lead,null);
});

test("late-night favourites require positive evidence of a first-run local airing", () => {
  const prefs=makePreferences();
  for (const title of ["Real Time with Bill Maher","The Daily Show","Last Week Tonight","Saturday Night Live","Saturday Night Live UK"]) {
    const row=pickRow("first",{title,category:"TV",market:"GB",channel:"sky-one",following:title,editorial:{fit:5,lateNightFavourite:title}});
    for (const changes of [{},{broadcast:"Live"},{broadcast:"Repeat",providerNewFlag:true},{providerNewFlag:false,broadcast:"New"},{channel:"sky-one-plus-1",broadcast:"New"},{title:title+" (Repeat)",broadcast:"New"}]) {
      const candidate={...row,...changes};
      assert.equal(lateNightFirstRunAllowed(candidate),false);
      assert.equal(personalRelevant(candidate,prefs),false);
      assert.equal(editorialMatch(candidate,profile,prefs,{}),null);
      assert.equal(flattened(editorialEdition([candidate],editionDay,editionNow,prefs,true)).length,0);
    }
    for (const changes of [{broadcast:"New"},{broadcast:"Premiere"},{providerNewFlag:true},{providerNewLabel:true},{title:"New: "+title},{broadcast:"New",originalDate:"2026-12-10"}]) {
      const candidate={...row,...changes};
      assert.equal(lateNightFirstRunAllowed(candidate),true);
      assert.equal(personalRelevant(candidate,prefs),true);
    }
  }
  const stream=pickRow("stream",{title:"SNL UK",category:"Streaming",market:"IE",platform:"NOW",start:null,end:null,broadcast:"New"});
  assert.equal(lateNightFirstRunAllowed(stream),true);
  assert.equal(lateNightFirstRunAllowed({...stream,broadcast:undefined}),false);
  assert.equal(lateNightFirstRunAllowed({...stream,market:"US"}),false);
  assert.equal(lateNightFirstRunAllowed(pickRow("ordinary",{category:"TV",title:"Unrelated programme"})),true);
});

test("completed picks remain visible but never lead; relevant new releases get a prominent shelf", () => {
  const prefs=makePreferences();
  const finished=pickRow("finished",{start:"2026-12-11T10:00:00Z",end:"2026-12-11T12:00:00Z",editorial:{fit:5}});
  const stream=pickRow("stream",{category:"Streaming",platform:"Netflix",channel:null,start:null,end:null,broadcast:"Premiere",editorial:{fit:4.8}});
  const later=pickRow("later",{editorial:{fit:4}});
  const result=editorialEdition([finished,stream,later],editionDay,editionNow,prefs,true);
  assert.equal(result.lead.id,"stream");
  assert.ok(flattened(result).some(i=>i.id==="finished"));
  assert.equal(editorialEdition([finished],editionDay,editionNow,prefs,true).lead,null);
  const sports=pickRow("sport",{category:"Sport",sportKind:"live-event",editorial:{fit:5}});
  const ranked=editorialEdition([sports,finished,stream,later],editionDay,editionNow,prefs,true);
  assert.equal(ranked.lead.id,"sport");
  assert.equal(ranked.sections[0].view,"Streaming");
});

test("significant confirmed new Irish streaming releases can qualify before ratings arrive", () => {
  const prefs=makePreferences({genres:["Documentary"]});
  const base=pickRow("release",{category:"Streaming",platform:"Netflix",channel:null,start:null,end:null,source:"verified",
    rightsUrl:"https://example.test/irish-release",broadcast:"New",significance:4,genres:["Documentary"],editorial:null});
  const fit=editorialMatch(base,profile,prefs,{});
  assert.equal(fit.fit,4.7);
  for (const changes of [{market:"US"},{significance:2},{broadcast:"Repeat"},{rightsUrl:null},{source:"tvmaze-web-global"},{genres:["Horror"]}]) {
    assert.equal(editorialMatch({...base,...changes},profile,prefs,{}),null);
  }
});

test("evening edition spans Irish midnight without altering daily dates or showing repeats", () => {
  const prefs=makePreferences();
  const event=pickRow("overnight",{category:"Sport",sportKind:"live-event",date:"2026-12-12",start:"2026-12-12T01:00:00Z",end:"2026-12-12T03:00:00Z"});
  const radio=pickRow("overnight-radio",{category:"Radio",channel:"rte-gold",date:"2026-12-12",start:"2026-12-12T00:30:00Z",end:"2026-12-12T05:00:00Z",editorial:{fit:4.8,radioFavourite:true,radioKey:"nightcap"}});
  const normal=pickRow("evening",{category:"TV"});
  const finished=pickRow("finished",{category:"TV",start:"2026-12-11T10:00:00Z",end:"2026-12-11T11:00:00Z"});
  const morning={...event,id:"morning",start:"2026-12-12T06:00:00Z",end:"2026-12-12T07:00:00Z"};
  const repeat={...normal,id:"repeat",broadcast:"Repeat"};
  const result=eveningEditorial([event,radio,normal,finished,morning,repeat],editionDay,editionNow,prefs);
  assert.deepEqual(result.viewing.map(i=>i.id),["evening","overnight"]);
  assert.deepEqual(result.listening.map(i=>i.id),["overnight-radio"]);
  assert.equal(result.viewing[1].date,"2026-12-12");
  assert.equal(eveningEditorial([radio],editionDay,editionNow,makePreferences({radio:false})).listening.length,0);
  assert.equal(eveningEditorial([{...event,stale:true}],editionDay,editionNow,prefs).viewing.length,0);
  const summerDay="2026-07-10", summerNow=new Date(summerDay+"T17:00:00Z");
  const summer={...event,date:"2026-07-11",start:"2026-07-11T04:30:00Z",end:"2026-07-11T05:00:00Z",verifiedAt:summerNow.toISOString()};
  assert.equal(eveningEditorial([summer],summerDay,summerNow,prefs).viewing.length,1);
  assert.equal(eveningEditorial([{...summer,start:"2026-07-11T05:00:00Z",end:"2026-07-11T06:00:00Z"}],summerDay,summerNow,prefs).viewing.length,0);
});

test("daily overview includes a verified midday premium wrestling event and excludes its replay", () => {
  const prefs=makePreferences();
  const day="2026-12-12", now=new Date(day+"T09:00:00Z");
  const event=pickRow("midday-ple",{title:"WWE Wrestlepalooza: Perth",date:day,
    category:"Sport",sportKind:"live-event",source:"verified",competition:"WWE",
    following:"WWE",platform:"Netflix",access:"subscription",releaseFormat:"Premium live event",
    start:day+"T12:00:00Z",end:null,endConfidence:null,verifiedAt:day+"T08:00:00Z",
    editorial:{fit:5}});
  const replay={...event,id:"midday-replay",sportKind:"replay",broadcast:"Replay"};
  const overnight=pickRow("next-morning",{category:"Sport",sportKind:"live-event",date:"2026-12-13",
    start:"2026-12-13T01:00:00Z",end:"2026-12-13T03:00:00Z",verifiedAt:day+"T08:00:00Z"});
  assert.deepEqual(eveningEditorial([event,replay,overnight],day,now,prefs).viewing.map(i=>i.id),["midday-ple","next-morning"]);
  assert.equal(eveningEditorial([event],day,now,makePreferences({hidden:["midday-ple"]})).viewing.length,0);
  const started=new Date(day+"T12:40:00Z");
  const ordinary=pickRow("bulls",{category:"Sport",date:day,title:"Montpellier vs Vodacom Bulls",competition:"European Champions Cup",teams:["Montpellier","Vodacom Bulls"],sportKind:"live-event",source:"verified",start:day+"T15:10:00Z",end:day+"T17:15:00Z",verifiedAt:day+"T08:00:00Z",editorial:{fit:5,majorEvent:"Champions Cup rugby"}});
  assert.deepEqual(eveningEditorial([event,ordinary,replay],day,started,prefs).viewing.map(i=>i.id),["midday-ple"]);
  assert.equal(stateOf(event,started),"Start passed");
  const completed={...event,end:day+"T14:00:00Z",endConfidence:"confirmed"};
  const later=new Date(day+"T15:00:00Z");
  assert.deepEqual(eveningEditorial([completed,ordinary],day,later,prefs).viewing.map(i=>i.id),["midday-ple"]);
  assert.equal(stateOf(completed,later),"Finished");
  assert.ok(flattened(editorialEdition([ordinary],day,started,prefs)).some(i=>i.id==="bulls"));
  assert.deepEqual(eveningEditorial([{...ordinary,stage:"QF"}],day,started,prefs).viewing.map(i=>i.id),["bulls"]);
  assert.equal(eveningEditorial([event],day,started,makePreferences({hidden:["midday-ple"]})).viewing.length,0);
  assert.equal(eveningEditorial([{...event,stale:true}],day,started,prefs).viewing.length,0);
});

test("compact daily overview balances premium wrestling, provincial rugby and one live darts session", () => {
  const day="2026-12-12", now=new Date(day+"T09:00:00Z"), prefs=makePreferences();
  const base={date:day,category:"Sport",sportKind:"live-event",source:"verified",verifiedAt:day+"T08:00:00Z",broadcast:"Live",editorial:{fit:5}};
  const rugby=(id,team,hour)=>pickRow(id,{...base,title:team+" vs Synthetic Opponent",teams:[team,"Synthetic Opponent"],competition:"European Champions Cup",channel:"premier-sports-1",start:day+"T"+hour+":00:00Z",end:day+"T23:00:00Z"});
  const darts=(id,hour)=>pickRow(id,{...base,title:"Live World Darts Championship",competition:"World Darts Championship",channel:"sky-sports-main-event",source:"sky-epg-authorised",sportKind:"live-labelled-event",start:day+"T"+hour+":00:00Z",end:day+"T23:30:00Z"});
  const ple=pickRow("ple",{...base,title:"WWE Wrestlepalooza",competition:"WWE",following:"WWE",platform:"Netflix",access:"subscription",releaseFormat:"Premium live event",start:day+"T12:00:00Z",end:null,endConfidence:null});
  const rows=[darts("d1","11"),darts("d2","15"),darts("d3","20"),rugby("munster","Munster","19"),rugby("leinster","Leinster","17"),rugby("ulster","Ulster","13"),ple];
  const picks=eveningEditorial(rows,day,now,prefs).viewing;
  assert.deepEqual(picks.map(i=>i.id),["d1","ple","leinster","munster"]);
  assert.ok(flattened(editorialEdition(rows,day,now,prefs)).some(i=>i.id==="ulster"));
  const atNoon=eveningEditorial(rows,day,new Date(day+"T12:15:00Z"),prefs).viewing;
  assert.ok(atNoon.some(priorityDarts));
  assert.ok(atNoon.some(i=>i.id==="ple"));
  assert.ok(!atNoon.some(i=>i.id==="ulster"));
  const onlyUlster=rows.filter(i=>i.id==="ulster");
  assert.deepEqual(eveningEditorial(onlyUlster,day,now,prefs).viewing.map(i=>i.id),["ulster"]);
  const knockout={...onlyUlster[0],id:"ulster-knockout",stage:"QF"};
  assert.ok(eveningEditorial([knockout,...rows.filter(priorityDarts)],day,now,prefs).viewing.some(i=>i.id==="ulster-knockout"));
  assert.equal(flattened(editorialEdition(rows,day,now,prefs)).filter(priorityDarts).length,3);
  assert.deepEqual(eveningEditorial(rows.filter(priorityDarts),day,now,prefs).viewing.map(i=>i.id),["d1"]);
  const four=[...rows,rugby("connacht","Connacht","16")];
  assert.deepEqual(new Set(eveningEditorial(four,day,now,prefs).viewing.map(i=>i.id)),new Set(["ple","munster","leinster","connacht","d1"]));
  assert.deepEqual(new Set(eveningEditorial(four.filter(i=>!priorityDarts(i)),day,now,prefs).viewing.map(i=>i.id)),new Set(["ple","munster","leinster","connacht","ulster"]));
  const secondPLE={...ple,id:"second-ple",title:"AEW Synthetic PPV",competition:"AEW",following:"AEW",start:day+"T21:00:00Z",releaseFormat:"Pay-per-view"};
  assert.deepEqual(new Set(eveningEditorial([...rows,secondPLE],day,now,prefs).viewing.map(i=>i.id)),new Set(["ple","second-ple","munster","leinster","d1"]));
  assert.equal(eveningEditorial([...rows,{...rugby("replay","Connacht","10"),sportKind:"replay",broadcast:"Replay"}],day,now,prefs).viewing.some(i=>i.id==="replay"),false);
});

test("explicit late championship stages outrank provincial rugby without guessing rounds", () => {
  const day="2026-12-12", now=new Date(day+"T09:00:00Z"), prefs=makePreferences();
  const base={date:day,category:"Sport",sportKind:"live-event",source:"verified",verifiedAt:day+"T08:00:00Z",broadcast:"Live",start:day+"T15:00:00Z",end:day+"T23:00:00Z",editorial:{fit:5}};
  const rugby=pickRow("munster",{...base,title:"Munster vs Synthetic Opponent",teams:["Munster","Synthetic Opponent"],competition:"European Champions Cup"});
  const ple=pickRow("ple",{...base,title:"WWE Synthetic PLE",competition:"WWE",following:"WWE",platform:"Netflix",releaseFormat:"Premium live event"});
  const darts=(id,stage)=>pickRow(id,{...base,title:"Live World Darts Championship: "+stage,competition:"World Darts Championship"});
  const snooker=(id,stage)=>{const row=pickRow(id,{...base,title:"Live World Snooker Championship: "+stage,competition:"Snooker"});return {...row,editorial:editorialMatch(row,profile,prefs,{})};};
  const rows=[ple,rugby,darts("early","First Round"),darts("quarter","Quarter-finals"),darts("semi","Semi-finals"),snooker("snooker-final","Final"),snooker("snooker-quarter","Quarter-finals"),snooker("qualifier","Qualifying Final"),snooker("unknown","Session 2")];
  const picks=eveningEditorial(rows,day,now,prefs).viewing;
  assert.deepEqual(new Set(picks.map(i=>i.id)),new Set(["ple","munster","semi","snooker-final"]));
  assert.equal(majorEvent(snooker("qualifier","Qualifying Final")),null);
  assert.equal(majorEvent(snooker("unknown","Session 2")),null);
  const nonWorld={...snooker("masters","Final"),title:"Live Snooker: The Masters Final"};
  assert.equal(majorEvent(nonWorld),null);
  const replay={...snooker("replay","Final"),sportKind:"replay",broadcast:"Replay"};
  assert.equal(eveningEditorial([replay],day,now,prefs).viewing.length,0);
  const provinces=["Munster","Leinster","Connacht","Ulster"].map((team,i)=>({...rugby,id:"r"+i,title:team+" vs Opponent",teams:[team,"Opponent"]}));
  const q=darts("q","Quarter-finals");
  const crowded=eveningEditorial([ple,...provinces,q,snooker("s","Semi-finals")],day,now,prefs).viewing;
  assert.deepEqual(new Set(crowded.map(i=>i.id)),new Set(["ple","r0","r1","q","s"]));
  assert.equal(eveningEditorial([darts("generic","Final session of the first round"),darts("real","Quarter-finals")],day,now,prefs).viewing[0].id,"real");
});

test("Munster and senior Ireland are highest; late Champions Cup and Springboks or All Blacks tests are very high", () => {
  const day="2026-12-12", now=new Date(day+"T09:00:00Z"), prefs=makePreferences();
  const base={date:day,category:"Sport",sportKind:"live-event",source:"verified",verifiedAt:day+"T08:00:00Z",broadcast:"Live",start:day+"T15:00:00Z",end:day+"T23:00:00Z",editorial:{fit:5}};
  const game=(id,competition,teams,stage="")=>{const row=pickRow(id,{...base,competition,teams,title:teams.join(" vs ")+(stage?" — "+stage:"")});return {...row,editorial:editorialMatch(row,profile,prefs,{})};};
  const munster=game("munster","United Rugby Championship",["Munster","Bulls"]);
  const ireland=game("ireland","Six Nations",["Ireland","France"]);
  const cup=game("cup","European Champions Cup",["Toulouse","Bath"],"Semi-final");
  const sa=game("sa","The Rugby Championship",["South Africa","Australia"]);
  const nz=game("nz","Autumn Nations Series",["New Zealand","England"]);
  const leinster=game("leinster","European Champions Cup",["Leinster","Sale"]);
  const club=game("club","United Rugby Championship",["Bulls","Stormers"]);
  const youth=game("youth","Six Nations U20",["Ireland","France"]);
  const ple=pickRow("ple",{...base,title:"WWE Synthetic PLE",competition:"WWE",following:"WWE",platform:"Netflix",releaseFormat:"Premium live event"});
  const darts=pickRow("darts",{...base,title:"Live World Darts Championship Final",competition:"World Darts Championship"});
  const picks=eveningEditorial([munster,ireland,cup,sa,nz,leinster,club,youth,ple,darts],day,now,prefs).viewing;
  assert.ok(picks.some(i=>i.id==="munster")&&picks.some(i=>i.id==="ireland"));
  assert.ok(picks.some(i=>i.id==="cup")&&picks.some(i=>i.id==="ple"));
  assert.ok(!picks.some(i=>["leinster","club","youth"].includes(i.id)));
  for(const row of [cup,sa,nz]) assert.equal(clashAdvice(row,leinster,now).preferred.id,row.id);
  for(const row of [munster,ireland]) assert.equal(clashAdvice(row,ple,now).preferred.id,row.id);
  assert.equal(clashAdvice({...cup,title:"Toulouse vs Bath"},leinster,now).preferred.id,"leinster");
  assert.equal(editorialEdition([ple,munster],day,now,prefs).lead.id,"munster");
  assert.equal(editorialEdition([ple,ireland],day,now,prefs).lead.id,"ireland");
  assert.equal(eveningEditorial([{...sa,broadcast:"Highlights"}],day,now,prefs).viewing.length,0);
});

test("major occasions and seasonal highlights depend on actual qualified listings", () => {
  const prefs=makePreferences();
  const match=pickRow("irish",{category:"Sport",sportKind:"live-event",competition:"European Champions Cup",teams:["Munster","Bristol Bears"],title:"Munster vs Bristol Bears"});
  assert.equal(majorEvent(match),"Irish rugby interest");
  assert.equal(majorEvent({...match,sportKind:"replay"}),null);
  const bowl={...match,id:"bowl",competition:"NFL",title:"Super Bowl",teams:[]};
  assert.equal(majorEvent(bowl),"Major sporting occasion");
  assert.equal(majorEvent({...bowl,title:"Super Bowl Highlights"}),null);
  const awards=pickRow("awards",{category:"TV",title:"The Oscars",broadcast:"Live"});
  assert.equal(majorEvent(awards),"Major cultural occasion");
  assert.equal(majorEvent({...awards,broadcast:"Repeat"}),null);
  assert.equal(majorEvent({...awards,broadcast:undefined}),null);
  const film=pickRow("film",{title:"White Christmas"});
  assert.equal(seasonalPick(film,{filmTier:"classic"}),true);
  assert.equal(seasonalPick({...film,date:"2026-07-12"},{filmTier:"classic"}),false);
  assert.equal(seasonalPick(film),false);
  const next={...bowl,date:"2026-12-12",start:"2026-12-12T20:00:00Z",end:"2026-12-12T22:00:00Z"};
  const row={...next,editorial:editorialMatch(next,profile,prefs,{})};
  assert.equal(row.editorial.fit,5);
  assert.deepEqual(upcomingExceptional([row],editionDay,editionNow,prefs).map(i=>i.id),["bowl"]);
  assert.deepEqual(upcomingExceptional([{...row,sportKind:"replay"}],editionDay,editionNow,prefs),[]);
});

test("later airing of named radio favourite wins over completed earlier airing", () => {
  const prefs=makePreferences();
  const base=pickRow("ended",{category:"Radio",title:"Cinematic Soundtracks",channel:"bbc-radio-3-unwind",
    start:"2026-12-11T16:00:00Z",end:"2026-12-11T18:00:00Z",editorial:{fit:4.8,radioFavourite:true,radioKey:"cinematic soundtracks"}});
  const later={...base,id:"later-radio",start:"2026-12-11T21:00:00Z",end:"2026-12-11T22:00:00Z"};
  assert.deepEqual(curatedRadioPicks([base,later],prefs,editionNow,true).map(i=>i.id),["later-radio"]);
  assert.deepEqual(curatedRadioPicks([base],prefs,editionNow,true).map(i=>i.id),["ended"]);
  assert.equal(editorialEdition([base],editionDay,editionNow,prefs,true).lead,null);
  assert.equal(eveningEditorial([base],editionDay,editionNow,prefs).listening.length,0);
  assert.equal(editorialEdition([{...base,end:null}],editionDay,editionNow,prefs,true).lead,null);
});

test("subscription labels distinguish premium packages without granting access",()=>{
  assert.equal(accessLabel({channel:"sky-sports-f1",access:"additional subscription"}),"Sports subscription / add-on");
  assert.equal(accessLabel({channel:"sky-cinema-greats",access:"additional subscription"}),"Cinema add-on");
  assert.equal(accessLabel({platform:"Netflix",access:"subscription"}),"Subscription");
  assert.equal(accessLabel({access:"PPV"}),"Pay-per-view");
  assert.equal(accessLabel({market:"unverified",access:"subscription"}),"Irish viewing unverified");
  assert.equal(accessAllowed({channel:"premier-sports-1",market:"IE",access:"additional subscription",irishOptions:["NOW Sports Extra Membership"]},makePreferences({accessOnly:true,subscriptions:["NOW"]})),false);
});

test("modern classics require established age and strong audience evidence",()=>{
  const base=pickRow("modern",{category:"Films",channel:"film4",tmdb:{id:123,matchMethod:"tmdb-id",genres:["Drama"],year:2000,rating:8.2,voteCount:2000}});
  const prefs=makePreferences();
  assert.equal(editorialMatch(base,profile,prefs,{}).modernClassic,true);
  assert.notEqual(editorialMatch({...base,tmdb:{...base.tmdb,year:2025}},profile,prefs,{}).modernClassic,true);
  assert.equal(editorialMatch({...base,tmdb:{...base.tmdb,voteCount:5}},profile,prefs,{}),null);
});

test("compact guide hides access caveats without changing package labels or availability checks",()=>{
  for (const item of [{market:"GB",access:"provider-dependent"},{market:"GB",access:"Irish online access unverified"},{market:"unverified",access:"subscription"},{market:"IE",access:"free-to-air"},{market:"IE",access:"online radio"}]) {
    assert.equal(compactAccessLabel(item),"");
  }
  assert.equal(compactAccessLabel({market:"IE",channel:"sky-sports-f1",access:"additional subscription"}),"Sports subscription / add-on");
  assert.equal(compactAccessLabel({market:"IE",access:"PPV"}),"Pay-per-view");
  assert.equal(accessAllowed({market:"GB",access:"Irish online access unverified"},makePreferences({accessOnly:true})),false);
});

test("soap repeats, omnibus and unmarked daytime airings stay out of personal editorial views",()=>{
  const base=pickRow("soap",{category:"Soaps",title:"Fair City",channel:"rte-one",following:"Fair City",editorial:null});
  const prefs=makePreferences();
  const cases=[
    {...base,broadcast:"Repeat"},
    {...base,providerNewFlag:false},
    {...base,originalDate:"2026-12-10"},
    {...base,title:"Fair City Omnibus"},
    {...base,channel:"rte-one-plus-1"},
    {...base,start:"2026-12-11T13:00:00Z",end:"2026-12-11T13:30:00Z"},
  ];
  for (const row of cases) {
    assert.equal(editorialReplay(row),true);
    assert.equal(personalRelevant(row,prefs),false);
    assert.equal(flattened(editorialEdition([row],editionDay,editionNow,prefs,true)).length,0);
  }
  assert.equal(editorialReplay(base),false);
  assert.equal(editorialReplay({...cases[5],broadcast:"New"}),false);
  assert.equal(editorialReplay({...base,originalDate:"2026-12-10",providerNewFlag:true}),false);
  assert.equal(personalRelevant(base,prefs),true);
});

test("daytime films retain a conservative quality floor at weekends",()=>{
  const prefs=makePreferences();
  const base=pickRow("matinee",{date:"2026-12-12",start:"2026-12-12T14:00:00Z",end:"2026-12-12T16:00:00Z",channel:"rte-one",tmdb:{id:123,matchMethod:"tmdb-id",genres:["Drama"],year:2005,rating:7.3,voteCount:120}});
  assert.equal(daytimeFilmWindow(base),"weekend");
  assert.equal(editorialMatch(base,profile,prefs,{}).daytimeFilm,true);
  assert.equal(editorialMatch({...base,tmdb:{...base.tmdb,rating:6.5,voteCount:1000}},profile,prefs,{}),null);
  assert.equal(editorialMatch({...base,start:"2026-12-12T20:00:00Z"},profile,prefs,{}),null);
  assert.equal(editorialMatch({...base,date:editionDay,start:"2026-12-11T14:00:00Z"},profile,prefs,{}),null);
  assert.equal(editorialMatch({...base,tmdb:{rating:6.5,voteCount:2}},profile,prefs,{}),null);
});
test("personal rugby permits provinces, Champions Cup and major internationals only",()=>{
  const prefs=makePreferences();
  const base=pickRow("rugby",{category:"Sport",sportKind:"live-event",competition:"United Rugby Championship",teams:["Munster","Bulls"],title:"Munster vs Bulls"});
  const other={...base,teams:["Bulls","Stormers"],title:"Bulls vs Stormers"};
  assert.equal(rugbyEditorialScope(base),"Irish rugby interest");
  assert.equal(rugbyEditorialScope(other),false);
  assert.equal(rugbyEditorialScope({...other,competition:"The Rugby Championship",teams:["South Africa","New Zealand"],title:"South Africa vs New Zealand"}),"Major international rugby");
  assert.equal(personalRelevant(other,prefs),false);
  assert.equal(flattened(editorialEdition([other],editionDay,editionNow,prefs)).length,0);
  assert.equal(editorialMatch(other,profile,prefs,{}),null);
  assert.equal(rugbyEditorialScope({...other,competition:"European Champions Cup"}),"Champions Cup rugby");
  assert.equal(rugbyEditorialScope({...other,competition:"European Challenge Cup"}),false);
  assert.equal(rugbyEditorialScope({...other,competition:"Six Nations",teams:["France","England"],title:"France vs England"}),"Major international rugby");
  assert.equal(rugbyEditorialScope({...other,competition:"NFL",title:"Synthetic NFL",teams:["Team A","Team B"]}),null);
});

test("Irish provincial rugby highlights follow Munster, Leinster, Connacht, Ulster order",()=>{
  const teams=["Ulster","Connacht","Leinster","Munster"];
  const rows=teams.map(team=>pickRow(team,{category:"Sport",sportKind:"live-event",competition:"United Rugby Championship",
    title:team+" vs Bulls",teams:[team,"Bulls"],editorial:{fit:5,majorEvent:"Irish rugby interest"}}));
  const result=edition(rows);
  assert.deepEqual(flattened(result).map(x=>x.id),["Munster","Leinster","Connacht","Ulster"]);
  assert.equal(provincePriority({...rows[0],title:"Ulster vs Munster",teams:["Ulster","Munster"]}),4);
  assert.equal(provincePriority({...rows[0],title:"Bulls vs Stormers",teams:["Bulls","Stormers"]}),0);
  assert.deepEqual(weeklyEditorial(rows,editionDay,1,editionNow,makePreferences())[0].picks.map(x=>x.id),["Munster","Leinster","Connacht","Ulster"]);
});

test("dated Christmas FM selections qualify without inventing continuous schedules",()=>{
  const base=pickRow("festive-radio",{category:"Radio",channel:"christmas-fm",source:"verified",title:"Winter Wonderland"});
  assert.equal(editorialMatch(base,profile,makePreferences(),{}).radioTheme,"Seasonal music");
  assert.equal(editorialMatch({...base,title:"Continuous Christmas Classics"},profile,makePreferences(),{}),null);
  assert.equal(editorialMatch({...base,date:"2026-07-12"},profile,makePreferences(),{}),null);
  assert.equal(editorialMatch({...base,source:"unverified"},profile,makePreferences(),{}),null);
});

test("weekly planner keeps remaining daily highlights and multiple recommended streaming releases",()=>{
  const past=pickRow("ended",{start:"2026-12-11T12:00:00Z",end:"2026-12-11T14:00:00Z",editorial:{fit:5}});
  const laterFilm=pickRow("later-film");
  const release=n=>pickRow("release-"+n,{category:"Streaming",title:"New release "+n,platform:"Netflix",channel:null,start:null,end:null,broadcast:"Premiere",editorial:{fit:4.7}});
  const picks=weeklyEditorial([past,laterFilm,release(1),release(2)],editionDay,1,editionNow,makePreferences())[0].picks;
  assert.ok(!picks.some(i=>i.id==="ended"));
  assert.ok(picks.some(i=>i.id==="later-film"));
  assert.equal(picks.filter(i=>i.category==="Streaming").length,2);
});

test("official playback entry points are distinct from confirmed catch-up or rights",()=>{
  const base=pickRow("player",{category:"TV",channel:"rte-one"});
  assert.deepEqual(playerLinks(base,editionNow),[{url:"https://www.rte.ie/player/",label:"Open RTÉ Player"}]);
  assert.deepEqual(playerLinks({...base,market:"GB",channel:"bbc-one-ni"},editionNow),[]);
  assert.deepEqual(playerLinks({...base,status:"announced"},editionNow),[]);
  const radio={...base,category:"Radio",channel:"gold",market:"GB",end:"2026-12-11T17:00:00Z"};
  assert.equal(playerLinks(radio,editionNow).length,2);
  assert.equal(playerLinks({...radio,endConfidence:"estimated"},editionNow).length,1);
  assert.equal(playerLinks({...base,category:"Streaming",platform:"Netflix",channel:null,watchUrl:"https://www.netflix.com/ie/title/123"},editionNow)[0].label,"Open title on Netflix");
});

test("exceptional programme discovery requires positive airing and quality evidence",()=>{
  const base=pickRow("documentary",{category:"TV",title:"A new history documentary",source:"verified",broadcast:"New",significance:4,genres:["History","Documentary"]});
  const match=editorialMatch(base,profile,makePreferences(),{});
  assert.equal(match.exceptionalProgramme,"Noteworthy new documentary");
  for (const changes of [{broadcast:"Repeat"},{broadcast:null},{providerNewFlag:false},{significance:1},{channel:"rte-one-plus-1"},{title:"Ordinary drama",genres:["Drama"]}]) {
    assert.ok(!editorialMatch({...base,...changes},profile,makePreferences(),{})?.exceptionalProgramme);
  }
  const special={...base,category:"News",title:"Special report: synthetic interview",theme:"A topical interview",genres:[],broadcast:"Live"};
  assert.equal(editorialMatch(special,profile,makePreferences(),{}).exceptionalProgramme,"Exceptional interview or special");
  const concert={...base,title:"Orchestra concert",performers:["Synthetic orchestra"],genres:[],broadcast:"Live"};
  assert.equal(editorialMatch(concert,profile,makePreferences(),{}).exceptionalProgramme,"Special music programme");
});

test("upcoming exceptional picks distinguish separate confirmed darts sessions",()=>{
  const day="2026-12-12";
  const session=(id,start,end)=>pickRow(id,{date:day,category:"Sport",title:"Live: World Darts Championship",competition:"World Darts Championship",source:"verified",sportKind:"live-event",start:day+"T"+start+":00Z",end:day+"T"+end+":00Z",editorial:{fit:5,priorityDarts:true}});
  const picks=upcomingExceptional([session("afternoon","13:00","17:00"),session("evening","19:00","23:00")],editionDay,editionNow,makePreferences());
  assert.deepEqual(picks.map(i=>i.id),["afternoon","evening"]);
});

test("upcoming shelf preserves exceptional events rather than repeated early darts",()=>{
  const day="2026-12-12",prefs=makePreferences();
  const base={date:day,category:"Sport",sportKind:"live-event",source:"verified",start:day+"T13:00:00Z",end:day+"T17:00:00Z",editorial:{fit:5}};
  const darts=n=>pickRow("d"+n,{...base,title:"Live World Darts Championship",competition:"World Darts Championship",start:day+"T"+(12+n)+":00:00Z"});
  const munster=pickRow("munster",{...base,title:"Munster vs Bristol",competition:"European Champions Cup",teams:["Munster","Bristol"],editorial:{fit:5,majorEvent:"Irish rugby interest"}});
  const picks=upcomingExceptional([darts(1),darts(2),darts(3),darts(4),darts(5),munster],editionDay,editionNow,prefs);
  assert.equal(picks.length,4);
  assert.ok(picks.some(i=>i.id==="munster"));
});
test("clash advice favours confirmed live sport and avoids inventing catch-up",()=>{
  const game=pickRow("game",{category:"Sport",title:"Munster vs Leinster",source:"verified",competition:"United Rugby Championship",teams:["Munster","Leinster"],sportKind:"live-event"});
  const film=pickRow("film",{channel:"film4",editorial:{fit:5}});
  assert.equal(clashAdvice(film,game,editionNow).preferred.id,"game");
  assert.equal(clashAdvice(film,game,editionNow).laterBroadcast,null);
  assert.equal(clashAdvice({...film,alternatives:[{start:"2026-12-11T22:30:00Z",outlet:"Film4"}]},game,editionNow).laterBroadcast.outlet,"Film4");
  const choices=[{start:"2026-12-12T00:00:00Z",outlet:"Late"},
    {start:"2026-12-11T22:15:00Z",outlet:"Cancelled",status:"cancelled"},
    {start:"2026-12-11T22:30:00Z",outlet:"Early"},
    {start:"2026-12-11T22:20:00Z",outlet:"Blocked",publicationEligible:false}];
  assert.equal(clashAdvice({...film,alternatives:choices},game,editionNow).laterBroadcast.outlet,"Early");
  const denied={...film,alternatives:[{start:"2026-12-11T22:30:00Z",channel:"sky-sports-darts",outlet:"Excluded",access:"additional subscription",market:"IE"}]};
  assert.equal(clashAdvice(denied,game,editionNow,makePreferences({accessOnly:true})).laterBroadcast,null);
  assert.equal(clashAdvice({...film,alternatives:choices},{...game,endConfidence:"estimated"},editionNow).laterBroadcast,null);
  const catchup={...film,source:"verified",market:"IE",endConfidence:"confirmed",catchupUrl:"https://example.test/irish-catchup",catchupUntil:"2026-12-13T23:00:00Z"};
  assert.equal(clashAdvice(catchup,game,editionNow).catchup.url,catchup.catchupUrl);
  for(const changes of [{catchupUntil:"2026-12-11T18:00:00Z"},{market:"GB"},{stale:true},{catchupUrl:null},{endConfidence:"estimated"}])
    assert.equal(clashAdvice({...catchup,...changes},game,editionNow).catchup,null);
  assert.equal(clashes([{...film,episodeId:"same"},{...game,episodeId:"same"}],editionNow).length,0);
});
test("date-only verified announcements expire separately and remain untimed",()=>{
  const item=pickRow("festive",{date:"2026-12-12",category:"Radio",channel:"rte-gold",source:"verified",status:"announced",start:null,end:null,significance:4,maxAgeHours:336,editorial:{fit:4.9}});
  assert.equal(isStale(item,later("2026-12-18T18:00:00Z")),false);
  assert.equal(isStale({...item,status:"confirmed"},later("2026-12-18T18:00:00Z")),true);
  assert.equal(stateOf(item,editionNow),"Time TBC");
  assert.equal(weeklyEditorial([item],"2026-12-12",1,editionNow,makePreferences())[0].announced[0].id,"festive");
});

test("significant dated festive announcements are separate, eligible and expire normally",()=>{
  const day="2026-12-24",now=later("2026-12-12T12:00:00Z"),prefs=makePreferences();
  const raw=pickRow("festive-advance",{date:day,title:"Synthetic Christmas Eve music special",category:"Radio",channel:"rte-radio-1",source:"verified",status:"announced",start:null,end:null,verifiedAt:"2026-12-12T11:00:00Z",maxAgeHours:336,significance:4,theme:"Special Christmas music",editorial:null});
  const item={...raw,editorial:editorialMatch(raw,profile,prefs,{})};
  assert.ok(item.editorial.seasonal);
  assert.equal(weeklyEditorial([item],day,1,now,prefs)[0].announced[0].id,item.id);
  assert.deepEqual(eveningEditorial([item],day,now,prefs).viewing,[]);
  assert.deepEqual(eveningEditorial([item],day,now,prefs).listening,[]);
  assert.deepEqual(weeklyEditorial([{...item,publicationEligible:false}],day,1,now,prefs)[0].announced,[]);
  assert.deepEqual(weeklyEditorial([item],day,1,now,makePreferences({radio:false}))[0].announced,[]);
  assert.deepEqual(weeklyEditorial([item],day,1,later("2026-12-27T12:00:00Z"),prefs)[0].announced,[]);
  assert.ok(!editorialMatch({...raw,source:"unverified"},profile,prefs,{})?.seasonal);
});
test("structured tournament stages affect priority without inventing match identity",()=>{
  const prefs=makePreferences(),day=editionDay;
  const generic=pickRow("darts-stage",{category:"Sport",title:"Live World Darts Championship",competition:"World Darts Championship",sportKind:"live-event",source:"verified"});
  const munster=pickRow("munster-stage",{category:"Sport",title:"Munster vs Bristol",competition:"European Champions Cup",teams:["Munster","Bristol"],sportKind:"live-event",source:"verified"});
  const leinster={...munster,id:"leinster-stage",title:"Leinster vs Sale",teams:["Leinster","Sale"]};
  assert.equal(clashAdvice({...generic,stage:"QF"},leinster,editionNow).preferred.id,generic.id);
  assert.equal(clashAdvice({...generic,stage:"SF"},munster,editionNow).preferred.id,munster.id);
  assert.equal(clashAdvice({...generic,stage:"First round"},leinster,editionNow).preferred.id,leinster.id);
});
test("V352 excludes Sherlock Holmes from default personal editorial but preserves explicit choices and all listings",()=>{
  const base=pickRow("sherlock",{category:"TV",title:"The Adventures of Sherlock Holmes",channel:"itv4",market:"GB",start:"2026-12-11T19:00:00Z",end:"2026-12-11T20:00:00Z"});
  const vm={...base,id:"vm",channel:"vm-four",market:"IE",start:"2026-12-11T20:00:00Z",end:"2026-12-11T21:00:00Z"};
  const early={...base,id:"early",start:"2026-12-11T06:00:00Z",end:"2026-12-11T07:00:00Z"};
  assert.deepEqual(personalArchivePicks([base,vm,early],makePreferences(),editionNow),[]);
  assert.deepEqual(flattened(edition([base,vm,early])),[]);
  assert.ok(!personalRelevant(vm,makePreferences()));
  assert.ok(!currentPersonalChoices([vm],editionNow,makePreferences()).watch);
  assert.deepEqual(promotionPool([base,vm,early],editionNow,makePreferences()),[]);
  const saved=makePreferences({saved:["vm"]});
  assert.deepEqual(personalArchivePicks([base,vm,early],saved,editionNow).map(i=>i.id),["vm"]);
  assert.ok(personalRelevant(vm,saved));
  assert.deepEqual(flattened(edition([base,vm,early],{saved:["vm"]})).map(i=>i.id),["vm"]);
  assert.equal(curatedBroadcasts([base,vm,early],makePreferences(),editionNow).length,3);
});
test("V352 keeps a secondary film in For You without headline or discovery promotion",()=>{
  const prefs=makePreferences();
  const row=pickRow("chicken",{title:"Chicken Run",channel:"sky-cinema-animation",editorial:{fit:3.8,filmTier:"acclaimed",modernClassic:true,forYouOnly:true,secondaryRecommendation:true,why:"A worthwhile film."}});
  assert.ok(personalRelevant(row,prefs));
  assert.ok(flattened(edition([row])).some(i=>i.id===row.id));
  assert.equal(edition([row]).lead,null);
  assert.deepEqual(eveningEditorial([row],editionDay,editionNow,prefs).viewing,[]);
  assert.deepEqual(editorialDiscoveries([{...row,editorial:{...row.editorial,fit:4.8}}],editionNow),[]);
  assert.equal(currentPersonalChoices([row],new Date("2026-12-11T19:00:00Z"),prefs).watch,undefined);
});
test("personal streaming is strictly date-specific and omits unverified releases",()=>{
  const release=pickRow("release",{category:"Streaming",platform:"Netflix",channel:null,start:null,end:null,broadcast:"Premiere"});
  const now=later("2026-12-12T00:01:00Z"),day="2026-12-12",prefs=makePreferences();
  assert.deepEqual(personalStreamingReleases([release],day,now,prefs),[]);
  const today={...release,id:"new",date:day};
  assert.deepEqual(personalStreamingReleases([release,today],day,now,prefs),[today]);
  for(const changed of [{market:"GB"},{stale:true},{broadcast:"Repeat"},{status:"unverified"}])
    assert.deepEqual(personalStreamingReleases([{...today,...changed}],day,now,prefs),[]);
  assert.deepEqual(personalStreamingReleases([today],"2026-12-13",now,prefs),[]);
  for(const broadcast of [undefined,"Catalogue","New rental","New purchase","New trailer","New repeat","Coming soon"]){
    const row={...today,broadcast};
    assert.deepEqual(personalStreamingReleases([row],day,now,prefs),[]);
    assert.equal(editorialEdition([row],day,now,prefs).lead,null);
    assert.deepEqual(weeklyEditorial([row],day,1,now,prefs)[0].picks,[]);
  }
  assert.equal(editorialEdition([today],day,now,prefs).lead.id,today.id);
});

test("coverage counts only distinct fresh confirmed broadcasts on the actual Irish date",()=>{
  const base=pickRow("coverage",{category:"TV",channel:"rte-one"});
  const alt={channel:"rte2",start:"2026-12-11T21:00:00Z",verifiedAt:"2026-12-11T17:00:00Z"};
  const rows=[{...base,alternatives:[alt,alt,{...alt,channel:"tg4",stale:true},{...alt,channel:"bbc-one-ni",start:"2026-12-12T00:30:00Z"}]},
    {...base,id:"duplicate"},{...base,id:"stale",channel:"vm-one",stale:true},{...base,id:"cancelled",channel:"vm-two",status:"cancelled"},{...base,id:"blocked",channel:"vm-three",publicationEligible:false},{...base,id:"announced",channel:"vm-four",start:null,status:"announced"}];
  assert.deepEqual([...freshChannelCounts(rows,editionDay,editionNow)],[["rte-one",1],["rte2",1]]);
  assert.deepEqual([...freshChannelCounts(rows,"2026-12-12",editionNow)],[["bbc-one-ni",1]]);
});

test("snapshot updates cannot regress to stale cached data or rejected builds",()=>{
  const now=new Date("2026-12-12T12:00:00Z");
  const row={schemaVersion:1,market:"IE",timezone:"Europe/Dublin",attemptedAt:"2026-12-12T11:00:00Z",range:[editionDay,"2026-12-12"],
    listings:[pickRow("a",{source:"verified"})],sources:[{id:"verified",status:"ok"}]};
  assert.equal(acceptableSnapshot(row,null,now),true);
  assert.equal(acceptableSnapshot({...row,attemptedAt:"2026-12-12T11:30:00Z"},row,now),true);
  for(const candidate of [null,{...row,attemptedAt:"2026-12-12T10:00:00Z"},{...row,attemptedAt:"2026-12-12T13:00:00Z"},{...row,attemptedAt:null},{...row,market:"GB"},{...row,quality:{status:"rejected"}},{...row,listings:null},{...row,listings:[]},{...row,sources:[null]},{...row,sources:[{id:"verified",status:"ok",errors:42}]},{...row,quality:{status:"partial",warnings:"bad"}},
    {...row,listings:[...row.listings,...row.listings]},...[{id:""},{title:null},{date:"2026-12-12"},{start:"garbage"},
      {end:editionDay+"T17:00:00Z"},{teams:"bad"},{corroboration:[null]},
      {maxAgeHours:"bad"},{publicationEligible:"false"},{stale:0},{providerNewFlag:"false"},
      {alternatives:[{source:"verified",maxAgeHours:-1}]},
      {irishOptions:"not an array"},{tmdb:{cast:"not an array"}},{tmdb:{director:{name:"bad"}}},
      {fixtureStart:"not a timestamp"},{alternatives:[{source:"verified",start:"bad"}]},
      {corroboration:[{source:"verified",alternatives:[null]}]},{releaseEpisodes:[null]}].map(changes=>({...row,listings:[{...row.listings[0],...changes}]}))])
    assert.equal(acceptableSnapshot(candidate,row,now),false);
});
test("concurrent refreshes share work and failures allow a new attempt",async()=>{
  let calls=0;
  const load=singleFlight(async()=>{calls++;if(calls===2)throw Error("synthetic");return calls;});
  assert.deepEqual(await Promise.all([load(),load(),load()]),[1,1,1]);
  await assert.rejects(load(),/synthetic/);
  assert.equal(await load(),3);
});

test("a verified completed broadcast is dimmable without an invented end time",()=>{
  const day="2026-12-12", now=new Date(day+"T13:07:00Z");
  const smackdown=pickRow("smackdown",{category:"Sport",title:"WWE SmackDown",competition:"WWE",following:"WWE",source:"verified",
    date:day,start:day+"T01:00:00Z",end:null,endConfidence:null,verifiedAt:day+"T00:00:00Z",
    platform:"Netflix",access:"subscription",sportKind:"live-event",broadcast:"Live",completionVerifiedAt:day+"T13:06:55Z",completionUrl:"https://example.test/completion"});
  assert.equal(completedProgramme(smackdown,now),true);
  assert.equal(stateOf(smackdown,now),"Finished");
  assert.equal(liveSportRemaining(smackdown,now),false);
  assert.ok(flattened(editorialEdition([smackdown],day,now,makePreferences(),true)).some(i=>i.id==="smackdown"));
  for(const changed of [{completionVerifiedAt:day+"T14:00:00Z"},{completionVerifiedAt:day+"T00:00:00Z"},{completionUrl:null},{source:"sky-epg-authorised"},{status:"announced"}])
    assert.equal(completedProgramme({...smackdown,...changed},now),false);
  assert.equal(stateOf({...smackdown,completionVerifiedAt:undefined,completionUrl:undefined},now),"Start passed · end unknown");
});

test("named listening additions remain station-specific and respect radio opt-out",()=>{
  for (const [channel,title] of [["gold","Sixties Sunday"],["bbc-radio-3-unwind","Piano Focus"],
    ["rte-gold","Irelands Biggest Jukebox"],["christmas-fm","Jingle Bell Rock"],["bbc-radio-3","Christmas Around Europe"]]) {
    const row=pickRow(title,{category:"Radio",channel,title,source:channel.startsWith("bbc")?"bbc-rms-authorised":"verified"});
    row.editorial=editorialMatch(row,profile,preferences,{});
    assert.ok(row.editorial,title);
    assert.equal(editorialMatch({...row,channel:"unrelated"},profile,preferences,{}),null);
    assert.equal(flattened(edition([row],{radio:false})).length,0);
  }
});

test("seasonal New Year broadcasts require affirmative evidence and exclude repeats",()=>{
  const item=pickRow("annual",{title:"New Year's Eve Fireworks",category:"TV",date:"2026-12-31",broadcast:"Live"});
  assert.ok(seasonalPick(item));
  for (const change of [{broadcast:""}, {broadcast:"Repeat"}, {date:"2027-01-07"}])
    assert.equal(seasonalPick({...item,...change}),false);
});

test("discovery, rental and catalogue evidence never passes the personal timeline",()=>{
  const item=pickRow("stream",{category:"Streaming",platform:"Netflix",broadcast:"Premiere"});
  for(const change of [{broadcast:"Catalogue"},{releaseFormat:"Trailer"},{access:"rental"},{source:"tvmaze-web-gb"},{source:"verified"}]) {
    assert.equal(personalRelevant({...item,...change},preferences),false);
    assert.equal(flattened(edition([{...item,...change}])).length,0);
  }
});

test("dated guest matches are exact and expire independently of the broadcast",()=>{
  const prefs=makePreferences({actors:["Saoirse Example"], genres:[]});
  const guest=pickRow("guest",{category:"TV",source:"tvmaze-gb",broadcast:"New",guests:["Saoirse Example","Other Name"],
    creditsVerifiedAt:"2026-12-11T12:00:00Z"});
  const checked=currentCredits(guest,editionNow);
  assert.deepEqual(checked.guests,["Saoirse Example","Other Name"]);
  assert.match(editorialMatch(checked,profile,prefs,{}).why,/Saoirse Example/);
  assert.equal(editorialMatch(checked,profile,makePreferences({actors:["Example"]}),{}),null);
  for(const changes of [{creditsVerifiedAt:"2026-12-09T12:00:00Z"},{creditsVerifiedAt:"2026-12-12T12:00:00Z"},{stale:true},{publicationEligible:false},{status:"cancelled"}]){
    const hidden=currentCredits({...guest,...changes},editionNow);
    assert.equal(hidden.guests,undefined);
    assert.equal(editorialMatch(hidden,profile,prefs,{}),null);
  }
  assert.equal(editorialMatch({...checked,broadcast:"Repeat"},profile,prefs,{}),null);
});

test("year-specific favourites require real film evidence and respect remake and media type",()=>{
  const catalog={arrival:{category:"Films",year:2016,cast:["Amy Adams"],director:"Denis Villeneuve",filmTier:"acclaimed"}};
  const prefs=makePreferences({favouriteFilms:["Arrival (2016)"],actors:["Amy Adams"],directors:["Denis Villeneuve"]});
  const film=pickRow("feature",{title:"Arrival (2016)",channel:"film4"});
  assert.equal(editorialMatch(film,profile,prefs,catalog).fit,5);
  assert.equal(editorialMatch({...film,title:"Arrival",releaseYear:"2016-09-01"},profile,prefs,catalog).fit,5);
  assert.equal(editorialMatch({...film,title:"Arrival",releaseYear:1996},profile,prefs,catalog),null);
  assert.equal(editorialMatch({...film,title:"Arrival",category:"TV"},profile,prefs,catalog),null);
  const match=editorialMatch({...film,title:"Arrival"},profile,prefs,catalog);
  assert.equal(match.fit,4.9);
  assert.match(match.why,/Denis Villeneuve.*Amy Adams/);
  assert.equal(editorialMatch({...film,title:"Blade Runner 2049"},profile,makePreferences({favouriteFilms:["Blade Runner"]}),{}),null);
});

test("a full planner retains a seasonal performance and replaces its untimed announcement",()=>{
  const day="2026-12-12";
  const slot={date:day,start:day+"T20:00:00Z",end:day+"T21:00:00Z"};
  const strong=Array.from({length:6},(_,n)=>pickRow("sport"+n,{...slot,category:"Sport",sportKind:"live-event",
    channel:"sport"+n,competition:"Competition "+n,editorial:{majorEvent:"Major event",fit:5}}));
  const concert=pickRow("concert",{...slot,title:"Christmas Around Europe",category:"Radio",channel:"bbc-radio-3",
    source:"bbc-rms-authorised",editorial:{fit:4.8,seasonal:true,radioSpecial:true}});
  const tbc={...concert,id:"tbc",source:"verified",start:null,end:null,status:"announced",significance:4};
  const [plan]=weeklyEditorial([...strong,concert,tbc],day,1,editionNow,preferences);
  assert.ok(plan.picks.length>5);
  assert.ok(plan.picks.some(i=>i.id==="concert"));
  assert.deepEqual(plan.announced,[]);
  assert.deepEqual(upcomingExceptional([concert,tbc],editionDay,editionNow,preferences).map(i=>i.id),["concert"]);
  assert.deepEqual(upcomingExceptional([concert],editionDay,editionNow,makePreferences({radio:false})),[]);
  assert.deepEqual(weeklyEditorial([{...concert,stale:true},tbc],day,1,editionNow,preferences)[0].announced,[tbc]);
});

test("one film across an evidenced news break, separate original slots for browsing",()=>{
  const base={source:"sky-epg-authorised",status:"confirmed",date:"2026-12-12",channel:"itv4",skyServiceId:"6534",
    category:"Films",title:"Apollo 13",programmeId:"sky:movie",endConfidence:"confirmed"};
  const time=t=>"2026-12-12T"+t+":00Z";
  const first={...base,id:"first",start:time("18:15"),end:time("19:25")};
  const news={...base,id:"break",category:"TV",title:"FYI Daily",programmeId:"sky:news",start:first.end,end:time("19:30")};
  const last={...base,id:"last",start:news.end,end:time("21:00")};
  const annotated=filmBreaks([first,news,last]);
  assert.deepEqual(annotated.map(i=>i.end),[first.end,news.end,last.end]);
  const [film,bulletin]=personalScreenings(annotated,makePreferences());
  assert.equal(film.end,last.end);
  assert.equal(bulletin.id,news.id);
  assert.equal(stateOf(film,new Date(time("19:25"))),"News break");
  assert.equal(stateOf(film,new Date(time("19:30"))),"On now");
  assert.equal(completedProgramme(film,new Date(time("21:00"))),true);
  for(const change of [{programmeId:"another"},{endConfidence:"estimated"},{stale:true},{channel:"itv2"},{start:time("19:35")}])
    assert.equal(filmBreaks([first,news,{...last,...change}])[0].filmBreak,undefined);
  assert.equal(filmBreaks([first,{...news,title:"Trailer"},last])[0].filmBreak,undefined);
});

test("a followed presenter needs a current credit and cannot bypass first-run comedy",()=>{
  const prefs=makePreferences({extraFollows:["Test Presenter"]});
  const item={category:"TV",source:"tvmaze-gb",title:"An Evening",hosts:["Test Presenter"],
    creditsVerifiedAt:"2026-12-12T12:00:00Z",status:"confirmed",start:"2026-12-13T21:00:00Z"};
  const pick=(row,time)=>editorialMatch(currentCredits(row,new Date(time)),profile,prefs,{});
  assert.match(pick(item,"2026-12-12T13:00:00Z").why,/Test Presenter/);
  assert.equal(pick(item,"2026-12-14T13:00:00Z"),null);
  assert.equal(pick({...item,title:"Saturday Night Live",broadcast:"Repeat"},"2026-12-12T13:00:00Z"),null);
});

test("missing favourites distinguish dated absence, incomplete, failed, old and unverified checks",()=>{
  const day="2026-12-12",now=new Date(day+"T14:00:00Z");
  const check={status:"complete",checkedAt:day+"T09:00:00Z",maxAgeHours:12,rows:18};
  const row={title:"Other programme",channel:"rte-one",category:"News",date:day,start:day+"T13:00:00Z",status:"confirmed"};
  const gap=(c,changes={})=>favouriteGaps({channelChecks:{[day]:{"rte-one":c}},listings:[{...row,...changes}]},
    day,now,profile,makePreferences()).find(g=>g.name.includes("Six One"))?.reason;
  assert.match(gap(check),/Absent from this channel/);
  assert.match(gap({...check,status:"deferred"}),/Incomplete/);
  assert.match(gap({...check,status:"failed"}),/failed/);
  assert.match(gap({...check,checkedAt:"2026-12-10T12:00:00Z"}),/expired/);
  assert.match(gap(check,{title:"Six One News",access:"UK-only"}),/entitlement unverified/);
  assert.equal(gap(check,{title:"Six One News",access:"free-to-air"}),undefined);
});

test("Christmas Eve keeps all significant date-only items apart from timed picks",()=>{
  const date="2026-12-24",now=new Date("2026-12-12T12:00:00Z");
  const items=Array.from({length:4},(_,i)=>({id:String(i),title:"Christmas special "+i,category:"Radio",date,
    channel:"rte-lyric",source:"verified",status:"announced",significance:4,verifiedAt:now.toISOString(),
    maxAgeHours:336,editorial:{fit:4.7,seasonal:true}}));
  const [plan]=weeklyEditorial(items,date,1,now,makePreferences());
  assert.equal(plan.announced.length,4);
  assert.equal(plan.picks.length,0);
  assert.equal(festiveDate("2026-12-26"),"St Stephen’s Day");
  assert.equal(festiveDate("2027-01-01"),"New Year’s Day");
});

test("presenter matches survive the complete broadcast selection path",()=>{
  const prefs=makePreferences({extraFollows:["Presenter Example"]});
  const item=pickRow("talk",{category:"TV",hosts:["Presenter Example"],source:"verified"});
  item.editorial=editorialMatch(item,profile,prefs,{});
  assert.equal(curatedBroadcasts([item],prefs,editionNow)[0].id,item.id);
  assert.equal(editorialEdition([item],editionDay,editionNow,prefs).lead.id,item.id);
});

test("planner prefers a full evening screening, honours saves and preserves remakes and access filters",()=>{
  const early=pickRow("early",{title:"Same title",programmeId:"sky:one",releaseYear:1977,channel:"film4",
    start:"2026-12-11T23:50:00Z",end:"2026-12-12T02:00:00Z",editorial:{fit:4.7,filmClassic:true}});
  const later={...early,id:"evening",channel:"sky-arts",access:"additional subscription",date:"2026-12-12",
    start:"2026-12-12T19:00:00Z",end:"2026-12-12T21:10:00Z"};
  const remake={...early,id:"remake",programmeId:"sky:two",releaseYear:2020,channel:"itv4"};
  const rows=[early,later,remake];
  const ids=p=>weeklyEditorial(rows,editionDay,2,editionNow,makePreferences(p)).flatMap(d=>d.picks.map(i=>i.id));
  assert.deepEqual(ids({}),["remake","evening"]);
  assert.deepEqual(ids({saved:["early"]}).sort(),["early","remake"]);
  assert.deepEqual(ids({accessOnly:true}).sort(),["early","remake"]);
  assert.equal(curatedBroadcasts(rows,preferences,editionNow).length,3);
  assert.equal(ids({hidden:["evening"]}).includes("early"),true);
});

test("station-specific discoveries and TG4 film strands require matching evidence",async()=>{
  const catalogue=JSON.parse(await readFile(new URL("../site/data/editorial.json",import.meta.url),"utf8"));
  const doc=pickRow("special",{category:"TV",title:"A Christmas History of Sacred Music",
    source:"sky-epg-authorised",channel:"bbc-four",providerNewFlag:false});
  const pick=(r,p={})=>editorialMatch(r,profile,makePreferences(p),
    {"a christmas history of sacred music":catalogue[doc.title],"scent of a woman":catalogue["Scent of a Woman"]});
  assert.equal(pick(doc).exceptionalProgramme,"Editorial selection");
  for(const change of [{source:"unverified"},{channel:"another"},{broadcast:"Repeat"},{stale:true}])
    assert.equal(pick({...doc,...change}),null);
  assert.equal(pick(doc,{genres:[]}),null);
  const movie=pickRow("movie",{channel:"tg4",title:"Scannán: Scent of a Woman"});
  assert.equal(pick(movie,{actors:["Al Pacino"]}).personalCinema,true);
  assert.equal(pick({...movie,releaseYear:1974}),null);
  assert.equal(pick({...movie,channel:"another"}),null);
});

test("a dated talk show line-up is never inferred on another edition",()=>{
  const row=pickRow("talk",{title:"The Graham Norton Show",category:"TV",source:"tvmaze-gb",
    episodeId:"tvmaze:example",hosts:["Graham Norton"],guests:["Example Guest"],genres:["Comedy"],
    creditsVerifiedAt:"2026-12-11T17:00:00Z",broadcast:"New"});
  const pick=r=>editorialMatch(currentCredits(r,editionNow),profile,preferences,{});
  assert.match(pick(row).why,/Example Guest/);
  for(const change of [{broadcast:"Repeat"},{creditsVerifiedAt:"2026-12-09T17:00:00Z"},{episodeId:null},{guests:[]}])
    assert.equal(pick({...row,...change}),null);
});

test("new favourite series retain distinct episodes ahead of routine series picks",()=>{
  const prefs=makePreferences({favouriteTV:["Selected series"]});
  const rows=[1,2].map(n=>{
    const row=pickRow("ep"+n,{category:"TV",title:"Selected series",seriesId:"show",episodeId:"episode:"+n,
      season:1,episodeNumber:n,broadcast:"New",start:"2026-12-11T"+(18+n)+":00:00Z"});
    return {...row,editorial:editorialMatch(row,profile,prefs,{})};
  });
  assert.equal(weeklyEditorial(rows,editionDay,1,editionNow,prefs)[0].picks.length,2);
  assert.equal(weeklyEditorial(rows.map(i=>({...i,editorial:{fit:4},broadcast:undefined})),editionDay,1,editionNow,prefs)[0].picks.length,1);
});

test("schedule certainty and viewing entitlement are independent",()=>{
  for(const access of ["subscription","additional subscription","unverified","Irish online access unverified"]) {
    const row=pickRow("a",{access,market:"GB",channel:"film4"});
    const free=pickRow("b",{market:"GB",channel:"film4"});
    assert.equal(edition([free,row]).lead.id,"a");
    assert.equal(edition([row],{accessOnly:true}).lead,null);
    assert.equal(edition([{...row,status:"unverified"}]).lead,null);
    assert.equal(edition([{...row,stale:true}]).lead,null);
    assert.equal(nowAndNext([row],editionNow,makePreferences()).next.id,"a");
    assert.equal(nowAndNext([row],editionNow,makePreferences({accessOnly:true})).next,undefined);
  }
  const offer=pickRow("provider",{access:"unverified",category:"Streaming",platform:"Example",market:"GB",broadcast:"New"});
  assert.equal(edition([offer]).lead,null);
});

test("Now & Next spans Irish midnight without leaking completed or superseded slots",()=>{
  const prefs=makePreferences();
  const overnight=pickRow("on",{start:"2026-12-11T23:30:00Z",end:"2026-12-12T00:40:00Z"});
  const next=pickRow("next",{date:"2026-12-12",start:"2026-12-12T00:45:00Z",end:"2026-12-12T02:00:00Z"});
  const invalid=[{status:"cancelled"},{status:"rescheduled"},{status:"superseded"},{status:"announced"},
    {stale:true},{publicationEligible:false},{broadcast:"Repeat"},{market:"unverified"},
    {category:"Sport",sportKind:"highlights"}].map((x,n)=>({...next,id:"bad"+n,start:"2026-12-12T00:35:00Z",...x}));
  const at=t=>nowAndNext([next,overnight,...invalid],new Date(t),prefs);
  for(const t of ["2026-12-11T23:55:00Z","2026-12-12T00:15:00Z"]) {
    assert.equal(at(t).now.id,"on");
    assert.equal(at(t).next.id,"next");
  }
  assert.equal(at("2026-12-12T00:40:00Z").now,undefined);
  assert.equal(at("2026-12-12T00:45:00Z").now.id,"next");
  assert.equal(at("2026-12-12T02:00:00Z").now,undefined);
  const completed={...overnight,source:"verified",completionUrl:"https://example.test/ended",completionVerifiedAt:"2026-12-11T23:50:00Z"};
  for(const row of [completed,{...overnight,endConfidence:"estimated"},{...overnight,end:null}])
    assert.equal(nowAndNext([row],new Date("2026-12-11T23:55:00Z"),prefs).now,undefined);
});

test("overnight ordering follows Dublin summer time and both clock changes",()=>{
  for(const [clock,start,label] of [
    ["2026-07-12T22:59Z","2026-07-12T23:05Z","00:05"],
    ["2026-03-29T00:59Z","2026-03-29T01:05Z","02:05"],
    ["2026-10-25T00:45Z","2026-10-25T01:30Z","01:30"]]) {
    const now=new Date(clock);
    const row=pickRow("next",{start,date:irelandDate(start),end:new Date(Date.parse(start)+3600000).toISOString(),verifiedAt:clock});
    const result=nowAndNext([row],now,makePreferences());
    assert.equal(localTime(result.next.start),label);
    assert.equal(result.now,undefined);
  }
});

test("promotional wrappers are display-only and do not rewrite meaningful names",()=>{
  const row=pickRow("sky",{source:"sky-epg-authorised",title:"New: Summerfolk: National Theatre Live: New"});
  assert.equal(displayTitle(row),"Summerfolk: National Theatre Live");
  assert.equal(promotionLabel(row),"New");
  assert.equal(displayTitle({...row,source:"verified"}),row.title);
  assert.equal(promotionLabel({...row,broadcast:"Premiere"}),"Premiere");
  assert.equal(promotionLabel({...row,providerNewFlag:false}),"");
  for(const title of ["New Year Live","New York","Brand New","What's New","A Story: New","Blade Runner 2049 (2017)","Die Hard 2","Christmas Special: Episode 3"]) {
    assert.equal(displayTitle({...row,title}),title);
    if(!title.endsWith(": New")) assert.equal(displayTitle({...row,title:"New: "+title}),title);
  }
  assert.equal(row.title,"New: Summerfolk: National Theatre Live: New");
});

test("Prime Time preserves both actual ends and the secondary source ID",()=>{
  const one=pickRow("one",{category:"News",title:"Prime Time",seriesId:"sky:series",programmeId:"sky:1",season:2026,episodeNumber:88});
  const news={...one,id:"news",channel:"rte-news",programmeId:"sky:2",episodeNumber:0,end:"2026-12-11T21:55:00Z"};
  const group=(r,p={})=>curatedBroadcasts(r,makePreferences(p),editionNow);
  for(const rows of [[one,news],[news,one]]) {
    const result=group(rows);
    assert.equal(result.length,1);
    assert.equal(result[0].id,"one");
    assert.equal(result[0].end,one.end);
    assert.equal(result[0].alternatives[0].id,"news");
    assert.equal(result[0].alternatives[0].end,news.end);
    assert.equal(one.alternatives,undefined);
    assert.equal(group(rows,{hidden:["one"]})[0].id,"news");
    assert.equal(group(rows,{accessOnly:true,excludedChannels:["rte-one"]})[0].id,"news");
  }
  for(const change of [{episodeNumber:89},{seriesId:"sky:other"},{seriesId:null},{channel:"unknown"},{start:"2026-12-11T20:01:00Z"},{end:"2026-12-11T21:00:00Z"}])
    assert.equal(group([one,{...news,...change}]).length,2);
  assert.equal(group([{...one,channel:"bbc-one"},{...news,channel:"bbc-one-ni",episodeNumber:89}]).length,2);
});

test("later sports joins need a shared session and retain each outlet's time",()=>{
  const main=pickRow("main",{category:"Sport",title:"Live World Darts Championship",source:"sky-epg-authorised",channel:"sky-sports-darts",
    seriesId:"sky:championship",episodeNumber:6,sportKind:"live-labelled-event",competition:"World Darts Championship",start:"2026-12-11T19:00:00Z"});
  const join={...main,id:"join",channel:"sky-sports-main-event",start:"2026-12-11T21:00:00Z"};
  const grouped=x=>curatedBroadcasts([x,main],makePreferences(),editionNow);
  assert.equal(grouped(join).length,1);
  assert.equal(grouped(join)[0].alternatives[0].start,join.start);
  assert.equal(grouped(join)[0].start,main.start);
  for(const change of [{episodeNumber:7},{seriesId:null},{endConfidence:"estimated"},{end:"2026-12-11T23:00:00Z"},{channel:main.channel},
    {start:main.start,seriesId:null}]) assert.equal(grouped({...join,...change}).length,2);
});

test("weekly promotion selects useful alternatives without watch history or lost episodes",()=>{
  const movie=pickRow("late",{title:"Love Actually",programmeId:"film",start:"2026-12-11T23:55:00Z",end:"2026-12-12T02:00:00Z"});
  const evening={...movie,id:"evening",date:"2026-12-12",start:"2026-12-12T19:00:00Z",end:"2026-12-12T21:30:00Z"};
  const archive={...movie,id:"classic",category:"TV",title:"Synthetic Archive Mystery",seriesId:"show",episodeNumber:1,programmeId:"one"};
  const later={...evening,id:"later",category:"TV",title:archive.title,seriesId:"show",episodeNumber:2,programmeId:"two"};
  const rows=[movie,evening,archive,later];
  const picks=(rows,p={})=>promotionPool(rows,editionNow,makePreferences(p)).map(i=>i.id);
  assert.deepEqual(picks(rows),["evening","later"]);
  assert.deepEqual(picks(rows,{saved:["late","classic"]}),["late","classic"]);
  assert.ok(picks(rows,{hidden:["evening"]}).includes("late"));
  assert.equal(curatedBroadcasts(rows,makePreferences(),editionNow).length,4);
  const fresh=[archive,later].map(i=>({...i,editorial:{fit:5,newFavourite:true},broadcast:"New"}));
  assert.deepEqual(picks(fresh),["classic","later"]);
  const regular=[archive,later].map(i=>({...i,category:"Radio",editorial:{fit:4,radioKey:"music"}}));
  assert.equal(picks(regular).length,1);
  assert.equal(picks(regular.map(i=>({...i,editorial:{...i.editorial,radioFavourite:true}}))).length,2);
  const laterClock=new Date("2026-12-12T03:00:00Z");
  assert.ok(promotionPool(rows,laterClock,makePreferences({saved:["late"]})).includes(evening));
});

test("regional titles alone cannot merge local programmes or displace distinct episodes",()=>{
  const base=pickRow("network",{category:"TV",channel:"bbc-one",title:"Regional magazine"});
  const local={...base,id:"local",channel:"bbc-one-ni"};
  for(const rows of [[base,local],[{...base,programmeId:"s:1",episodeTitle:"London"},
    {...local,programmeId:"s:1",episodeTitle:"Belfast"}]]) {
    assert.equal(curatedBroadcasts(rows,makePreferences(),editionNow).length,2);
    assert.equal(flattened(edition(rows)).length,2);
  }
});

test("unknown ends dim at three elapsed hours in Dublin across midnight, DST and New Year",()=>{
  for(const [stamp,day,time] of [
    ["2026-03-29T00:00Z","2026-03-29","04:00"],["2026-10-25T00:00Z","2026-10-25","03:00"],
    ["2026-12-31T23:30Z","2027-01-01","02:30"],["2026-07-14T21:40Z","2026-07-15","01:40"]]) {
    const boundary=Date.parse(stamp)+10800000;
    assert.equal(irelandDate(boundary),day);
    assert.equal(localTime(boundary),time);
    for(const category of ["Films","TV","Sport","Radio","News","Soaps"]) {
      const row=Object.freeze(pickRow("open",{category,start:stamp,verifiedAt:stamp,end:null,endConfidence:null}));
      assert.equal(elapsedLabel(row,new Date(boundary-1)),"");
      assert.equal(timeLabel(row,new Date(boundary)),"Start passed · end unknown");
      assert.equal(completedProgramme(row,new Date(boundary+1)),false);
      assert.equal(row.end,null);
      assert.equal(clashes([row,{...row,id:"two"}],new Date(boundary-1)).length,0);
    }
  }
});

test("lifecycle respects evidence and never promotes presentation expiry to completion",()=>{
  const row=pickRow("open",{source:"verified",start:"2026-12-11T14:00Z",end:null,verifiedAt:"2026-12-11T13:59Z"});
  for(const change of [{status:"cancelled"},{status:"rescheduled"},{status:"announced"},{status:"unverified"},
      {start:null},{category:"Streaming"},{end:"2026-12-11T19:00Z"},{end:"2026-12-11T19:00Z",endConfidence:"estimated"}])
    assert.equal(elapsedLabel({...row,...change},editionNow),"");
  assert.equal(timeLabel({...row,end:"2026-12-11T17:00Z",endConfidence:"estimated"},editionNow),"Estimated end passed");
  const live={...row,ongoingVerifiedAt:"2026-12-11T17:50Z",ongoingUrl:"https://example.test/coverage"};
  assert.equal(observedLive(live,editionNow),true);
  assert.equal(timeLabel(live,editionNow),"On now");
  assert.equal(timeLabel({...live,end:"2026-12-11T17:00Z",endConfidence:"estimated"},editionNow),"On now");
  assert.equal(timeLabel({...live,end:"2026-12-11T17:00Z",endConfidence:"confirmed"},editionNow),"Finished");
  assert.equal(nowAndNext([live],editionNow,preferences).now.id,"open");
  assert.equal(timeLabel(live,new Date("2026-12-11T18:05Z")),"Start passed · end unknown");
  assert.equal(timeLabel({...live,completionVerifiedAt:"2026-12-11T17:58Z",completionUrl:"https://example.test/done"},editionNow),"Finished");
  for(const change of [{ongoingUrl:null},{source:"tvmaze-gb"},{ongoingVerifiedAt:"2026-12-11T18:01Z"},{stale:true}])
    assert.equal(observedLive({...live,...change},editionNow),false);
  assert.equal(edition([row]).lead,null);
  assert.equal(nowAndNext([row],editionNow,preferences).now,undefined);
});

test("an expired premium event cannot crowd upcoming highlights out of the overview",()=>{
  const expired=pickRow("premium",{category:"Sport",sportKind:"live-event",source:"verified",competition:"WWE",following:"WWE",
    releaseFormat:"Premium live event",start:"2026-12-11T14:00Z",end:null});
  const upcoming=Array.from({length:5},(_,i)=>pickRow("up"+i,{editorial:{fit:5,filmClassic:true}}));
  const rows=[expired,...upcoming];
  assert.ok(!eveningEditorial(rows,editionDay,editionNow,preferences).viewing.some(i=>i.id===expired.id));
  assert.ok(weeklyEditorial(rows,editionDay,1,editionNow,preferences)[0].picks.every(i=>i.id!==expired.id));
});

test("long-form discoveries need a relevant subject, outlet, time and usable evidence",()=>{
  const base=pickRow("documentary",{title:"The Making of a Cinema Classic",category:"TV",channel:"bbc-four",source:"sky-epg-authorised"});
  const pick=(change={},genres)=>editorialMatch({...base,...change},profile,makePreferences({genres}),{});
  assert.equal(pick().discovery,true);
  for(const [programmeForm,interest] of [["concert","Classical music"],["stand-up","Comedy"],["retrospective","History"],
    ["interview","Current affairs"],["behind the scenes","Documentary"],["documentary","History"]]) {
    const row={title:"A specific subject",programmeForm,providerNewFlag:true};
    assert.equal(pick(row,[interest]).discovery,true);
    assert.equal(pick(row,[]),null);
  }
  for(const invalid of [{stale:true},{providerNewFlag:false,episodeNumber:12},{source:"private"},{channel:"unknown"},
      {status:"unverified"},{broadcast:"Repeat"},{publicationEligible:false},{end:null},{end:"2026-12-11T20:12Z"},
      {title:"The Making of a..."},{title:"At the BBC"},{title:"The Making of a Classic Preview"}])
    assert.equal(pick(invalid),null);
});

test("smaller film discoveries require unambiguous identity and audience evidence",()=>{
  const tmdb={id:1234,year:2022,genres:["Drama"],voteCount:120,rating:7.6,matchMethod:"exact-title-year"};
  const film=pickRow("small",{title:"Sample Film",channel:"film4",releaseYear:2022,tmdb});
  const match=change=>editorialMatch({...film,...change},profile,preferences,{});
  assert.equal(match({}).discovery,true);
  assert.equal(match({releaseYear:1987}),null);
  for(const change of [{matchMethod:null},{voteCount:9},{rating:6.4},{genres:[]}])
    assert.equal(match({tmdb:{...tmdb,...change}}),null);
});

test("local basketball and football team follows outrank routine games and respect opt-outs",()=>{
  const row=pickRow("game",{category:"Sport",sportKind:"live-labelled-event",source:"sky-epg-authorised"});
  for(const [league,team] of [["NBA","Boston Celtics"],["NBA","Chicago Bulls"],["NFL","Philadelphia Eagles"],["NFL","Pittsburgh Steelers"],["NFL","San Francisco 49ers"]]) {
    const prefs=makePreferences({priorityFollows:[team]});
    const game=(teams,p=prefs,extras={})=>{
      const r={...row,teams,competition:league,id:teams[0],...extras};
      return {...r,following:followMatch(r,profile,p),editorial:editorialMatch(r,profile,p,{})};
    };
    const chosen=game([team,"Other"]), ordinary=game(["Another","Rival"]);
    assert.equal(chosen.editorial.priorityTeam,true);
    assert.ok(editorialPriority(chosen,prefs)>editorialPriority(ordinary,prefs));
    assert.equal(edition([ordinary,chosen],prefs).lead.id,team);
    assert.equal(weeklyEditorial([ordinary,chosen],editionDay,1,editionNow,prefs)[0].picks[0].id,team);
    assert.ok(!game([team,"Other"],makePreferences({unfollowed:[team]})).editorial?.priorityTeam);
    assert.equal(game([team,"Other"],prefs,{broadcast:"Replay"}).editorial,null);
  }
});

test("sporting hierarchy protects senior rugby and premium events above deciding sessions and routine fixtures",()=>{
  const game=(title,competition,teams=[],change={})=>pickRow(title,{category:"Sport",title,competition,teams,source:"verified",sportKind:"live-event",...change});
  const score=(...args)=>sportingPriority(game(...args));
  const top=score("Munster v Ulster","United Rugby Championship",["Munster","Ulster"]);
  assert.equal(top,score("Ireland v France","Six Nations",["Ireland","France"]));
  for(const competition of ["WWE","AEW"]) {
    const premium=score("Event",competition,[],{releaseFormat:"PPV"});
    assert.ok(top>premium && premium>score("Final","European Champions Cup"));
  }
  for(const team of ["South Africa","New Zealand"]) {
    assert.ok(score(team+" v France","Test Rugby",[team,"France"])>score("Leinster","United Rugby Championship",["Leinster","Ulster"]));
    assert.equal(score(team+" v France","Under 20 Test Rugby",[team,"France"]),0);
  }
  for(const stage of ["QF 2","SF 1","Championship decider","Final"])
    assert.ok(score("World Snooker Championship","Snooker",[],{stage})>score("Leinster","United Rugby Championship",["Leinster","Ulster"]));
  assert.equal(score("World Snooker Championship","Snooker",[],{stage:"Qualifying SF 1"}),0);
});

test("an explicit save or new favourite can beat an ordinary league game",()=>{
  const game=pickRow("league",{category:"Sport",competition:"NFL",sportKind:"live-event",following:"NFL",editorial:{fit:4}});
  const film=pickRow("film",{editorial:{fit:4}});
  const fresh=pickRow("fresh",{category:"TV",editorial:{fit:5,newFavourite:true}});
  assert.equal(edition([game,fresh]).lead.id,"fresh");
  assert.equal(edition([game,film],{saved:["film"]}).lead.id,"film");
  assert.equal(clashAdvice(game,film,editionNow,makePreferences({saved:["film"]})).preferred.id,"film");
});

test("Irish civil occasions follow the actual year and require a dated special",()=>{
  for(const date of ["2027-03-17","2027-03-28","2027-03-29","2028-04-16","2030-02-01","2027-02-01",
      "2027-05-03","2027-06-07","2027-08-02","2027-10-25"]) assert.ok(festiveDate(date),date);
  for(const date of ["2027-03-30","2030-02-04","2027-04-16","2027-10-18"]) assert.equal(festiveDate(date),undefined);
  const event={title:"Easter Concert",date:"2027-03-28",category:"TV",source:"verified",status:"announced",significance:4};
  assert.equal(seasonalPick(event),true);
  for(const change of [{date:"2028-03-28"},{significance:1},{broadcast:"Repeat"},{title:"Morning news"}])
    assert.equal(seasonalPick({...event,...change}),false);
});

test("extended listening discoveries and explicit daytime follows keep their own places",()=>{
  const item=pickRow("orchestra",{title:"A Philharmonic Celebration",category:"Radio",channel:"rte-lyric"});
  const score=i=>editorialMatch(i,profile,makePreferences({genres:["Classical music"]}),{});
  assert.equal(score(item).radioSpecial,true);
  assert.equal(score({...item,end:"2026-12-11T20:20Z"}),null);
  const other={...item,id:"followed",title:"A regular choice",following:"A regular choice",editorial:{fit:4,radioRoutine:true}};
  assert.equal(curatedRadioPicks([{...item,editorial:score(item)},other],preferences,editionNow).length,2);
});

test("streaming needs a local source and separate season identities",()=>{
  const row=pickRow("one",{category:"Streaming",platform:"NOW",seriesId:"show",episodeId:"episode",season:1,broadcast:"New"});
  for(const change of [{source:"other"},{source:undefined},{broadcast:"New to catalogue"},{releaseFormat:"Sneak peek"},
      {access:"New purchase"},{releaseFormat:"Teaser"}]) assert.equal(newIrishRelease({...row,...change}),false);
  assert.equal(groupStreamingReleases([row,{...row,season:2,id:"two",episodeId:"second"}]).length,2);
});

test("one-to-one save migration retains hidden items, rejects competing showings and expired evidence",()=>{
  const announcement=pickRow("before",{status:"announced",start:null,end:null,source:"verified",category:"TV"});
  const timed={...announcement,id:"timed",status:"confirmed",start:editionDay+"T21:00Z"};
  const prefs=makePreferences({saved:["before","other"],hidden:["before"],theme:"dark"});
  const migrate=(rows,old=announcement)=>migrateBroadcasts({listings:[old]},{listings:rows},prefs,editionNow);
  assert.deepEqual(migrate([timed]),{...prefs,saved:["timed","other"],hidden:["timed"]});
  for(const rows of [[timed,{...timed,id:"other"}],[{...timed,stale:true}],[{...timed,channel:"bbc-four"}],[announcement,timed]])
    assert.equal(migrate(rows),prefs);
  assert.equal(migrate([{...timed,eventId:"game",channel:"tg4"}],{...announcement,eventId:"game"}).saved[0],"timed");
});

test("planner keeps a saved transmission below editorial thresholds with all gates intact",()=>{
  const item=pickRow("saved",{editorial:null});
  const picks=change=>weeklyEditorial([{...item,...change}],editionDay,7,editionNow,makePreferences({saved:["saved"]}))[0].picks;
  assert.equal(picks({category:"TV"}).length,1);
  assert.equal(picks({}).length,0); // Unqualified films stay in the manual Watchlist.
  for(const change of [{category:"TV",status:"cancelled"},{category:"TV",stale:true},{category:"Sport",sportKind:"replay"},{category:"Streaming",broadcast:"Rental"}])
    assert.equal(picks(change).length,0);
});

test("live coverage respects stage conflicts and distinguishes uncorroborated joins",()=>{
  const game=pickRow("one",{category:"Sport",competition:"NFL",teams:["A","B"],sportKind:"live-event",stage:"Semi-final"});
  const size=change=>curatedBroadcasts([game,{...game,id:"two",channel:"other",...change}],preferences,editionNow).length;
  assert.equal(size({}),1);
  assert.equal(size({stage:"Final"}),2);
  assert.equal(size({start:editionDay+"T20:15:00Z",end:null}),2);
});

test("coverage checks distinguish failed soap and incomplete current affairs schedules",()=>{
  const result=favouriteGaps({channelChecks:{[editionDay]:{tg4:{status:"failed"}}}},editionDay,editionNow,profile,preferences);
  assert.match(result.find(i=>i.name==="Ros na Rún").reason,/failed/);
  assert.match(result.find(i=>i.name==="Prime Time").reason,/Incomplete/);
});

test("postponements remain clear after the old slot and never become active again",()=>{
  const item=pickRow("moved",{postponed:true,status:"rescheduled",start:editionDay+"T12:00Z",end:null});
  assert.equal(stateOf(item,editionNow),"Postponed");
  assert.equal(elapsedLabel(item,editionNow),"");
  assert.equal(flattened(edition([item])).length,0);
});

test("older backups keep explicit access, watchlist, hidden entries and local follows",()=>{
  const old={theme:"light",saved:["old-key"],hidden:["old-hidden"],favouriteTV:["Series"],actors:["Actor"],
    favouriteFilms:["Film"],directors:["Director"],radio:false,accessOnly:true,availableChannels:["film4"],
    priorityFollows:["Team"],extraFollows:["Show"],priorityRadioStations:["gold"],subscriptions:["NOW"]};
  const prefs=importPreferences(old,preferences);
  for(const [name,value] of Object.entries(old)) assert.deepEqual(prefs[name],value);
  assert.deepEqual(importPreferences(JSON.parse(JSON.stringify(prefs)),preferences),prefs);
  assert.deepEqual(importPreferences({actors:["Another"]},prefs,true),{...prefs,actors:["Another"]});
});

test("live remaining time never invents an unknown end",()=>{
  const now=new Date("2026-12-11T18:15:00Z");
  const row={id:"remaining",title:"Test",category:"TV",status:"confirmed",source:"verified",start:"2026-12-11T18:00:00Z",end:"2026-12-11T19:00:00Z",endConfidence:"confirmed",verifiedAt:"2026-12-11T17:00:00Z",maxAgeHours:36};
  assert.equal(remainingTime(row,now),"45 min left");
  assert.equal(remainingTime({...row,endConfidence:"estimated"},now),"≈ 45 min left");
  assert.equal(remainingTime({...row,end:null},now),"");
  assert.equal(remainingTime({...row,status:"cancelled"},now),"");
  assert.equal(remainingTime(row,new Date("2026-12-11T19:00:00Z")),"");
});
test("contextual follows never use the fixture title; search includes streaming and credits",()=>{
  assert.deepEqual(contextualFollows({category:"Sport",title:"Fixture",teams:["Team A","Team B"],competition:"League"}),[{key:"extraFollows",name:"Team A"},{key:"extraFollows",name:"Team B"},{key:"extraFollows",name:"League"}]);
  assert.deepEqual(contextualFollows({category:"Films",title:"Scannán: Scent of a Woman",channel:"tg4"}),[{key:"favouriteFilms",name:"Scent of a Woman"}]);
  assert.deepEqual(contextualFollows({category:"TV",title:"One-off"}),[]);
  assert.equal(matchesListingSearch({title:"Film",platform:"Apple TV",tmdb:{cast:["Test Actor"]}},"test actor"),true);
  assert.equal(matchesListingSearch({title:"Film",platform:"Apple TV"},"apple tv"),true);
});

test("discovery shelf prioritises evidenced non-routine discoveries without repeating a pick",()=>{
  const now=new Date("2026-12-11T18:00:00Z");
  const row={title:"Scent of a Woman",category:"Films",status:"confirmed",source:"verified",start:"2026-12-11T21:00:00Z",end:"2026-12-11T23:30:00Z",endConfidence:"confirmed",verifiedAt:"2026-12-11T17:00:00Z",maxAgeHours:36,editorial:{fit:4.7,filmTier:"acclaimed",why:"Acclaimed cinema."},id:"film"};
  const doc={...row,id:"doc",title:"A special documentary",category:"TV",editorial:{fit:4.6,exceptionalProgramme:"Documentary",why:"An extended feature."}};
  const routine={...row,id:"routine",title:"Routine",editorial:{fit:5,why:"Routine."}};
  assert.deepEqual(editorialDiscoveries([row,doc,routine,{...row,id:"copy"}],now).map(i=>i.id),["copy","doc"]);
  assert.deepEqual(editorialDiscoveries([row,doc,routine],now,new Set(["film"])).map(i=>i.id),["doc"]);
  assert.deepEqual(editorialDiscoveries([{...row,stale:true},{...doc,following:"Series"}],now),[]);
});

test("overnight seasonal classic remains an immediate discovery even with a later weekly repeat",()=>{
  const now=new Date("2026-12-13T00:15:00Z"),day="2026-12-13",prefs=makePreferences();
  const base=pickRow("early",{date:day,title:"It's a Wonderful Life (1946)",source:"sky-epg-authorised",channel:"sky-cinema-christmas",programmeId:"classic-film",start:"2026-12-13T02:50:00Z",end:"2026-12-13T05:10:00Z",verifiedAt:"2026-12-13T00:00:00Z"});
  const catalogue={"it s a wonderful life":{category:"Films",year:1946,filmTier:"classic",reputation:3}};
  const early={...base,editorial:editorialMatch(base,profile,prefs,catalogue)};
  const repeat={...early,id:"prime",start:"2026-12-13T20:00:00Z",end:"2026-12-13T22:20:00Z"};
  const tomorrow={...repeat,id:"tomorrow",date:"2026-12-14",start:"2026-12-14T20:00:00Z",end:"2026-12-14T22:20:00Z"};
  assert.equal(seasonalClassic(early),true);
  assert.match(early.editorial.why,/seasonal classic/);
  const routine=Array.from({length:6},(_,n)=>({...early,id:"routine"+n,title:"Routine "+n,programmeId:"routine"+n,category:"TV",editorial:{fit:5,why:"Routine"},start:"2026-12-13T01:00:00Z",end:"2026-12-13T02:00:00Z"}));
  const rows=[early,repeat,tomorrow,...routine];
  const pool=promotionPool(rows,now,prefs);
  assert.ok(pool.some(i=>i.id==="early"));
  assert.equal(editorialEdition(pool,day,now,prefs).lead.id,"early");
  assert.ok(eveningEditorial(pool,day,now,prefs).viewing.some(i=>i.id==="early"));
  assert.equal(weeklyEditorial(rows,day,2,now,prefs).flatMap(d=>d.picks).filter(i=>i.programmeId==="classic-film").length,1);
  assert.ok(!eveningEditorial(pool,day,now,makePreferences({hidden:["early"]})).viewing.some(i=>i.id==="early"));
  assert.ok(!eveningEditorial(pool,day,new Date("2026-12-13T06:00:00Z"),prefs).viewing.some(i=>i.id==="early"));
  assert.ok(!seasonalClassic({...early,editorial:editorialMatch({...base,date:"2026-07-13"},profile,prefs,catalogue)}));
  const rugby={...early,id:"munster",title:"Munster vs Bath",category:"Sport",sportKind:"live-event",competition:"European Champions Cup",teams:["Munster","Bath"],editorial:{fit:5,majorEvent:"Champions Cup rugby"},source:"verified"};
  assert.ok(editorialPriority(rugby,prefs)>editorialPriority(early,prefs));
});
test("search prioritises current and future evidence without losing history or mutating input",()=>{
  const upcoming=pickRow("up"),past=pickRow("past",{start:"2026-12-11T10:00:00Z",end:"2026-12-11T12:00:00Z"}),stale=pickRow("old",{stale:true});
  const rows=[past,stale,upcoming];
  assert.equal(rankSearchResults(rows,editionNow)[0].id,"up");
  assert.equal(rankSearchResults(rows,editionNow).length,3);
  assert.equal(rows[0].id,"past");
});
test("soap follows use the same explicit programme matching as the editorial engine",()=>{
  const row=pickRow("soap",{category:"Soaps",title:"Fair City"});
  assert.deepEqual(contextualFollows(row),[{key:"extraFollows",name:"Fair City"}]);
  assert.equal(followMatch(row,profile,makePreferences({extraFollows:["Fair City"]})),"Fair City");
});

test("imminent overnight seasonal classic cannot be crowded out by locally followed sport",()=>{
  const now=new Date("2026-12-13T01:15:44Z"),day="2026-12-13",prefs=makePreferences();
  const film=pickRow("overnight-classic",{date:day,title:"It's A Wonderful Life",source:"sky-epg-authorised",channel:"sky-cinema-christmas",market:"IE",access:"additional subscription",start:"2026-12-13T02:50:00Z",end:"2026-12-13T05:10:00Z",verifiedAt:"2026-12-12T21:58:12Z",editorial:{fit:4.9,filmClassic:true,seasonal:true,year:1946}});
  const sports=Array.from({length:6},(_,n)=>pickRow("local-sport"+n,{date:day,title:"Synthetic league match "+n,category:"Sport",sportKind:"live-event",competition:"NBA",teams:["Team "+n,"Opponent "+n],following:"Team "+n,start:`2026-12-13T${String(10+n).padStart(2,"0")}:00:00Z`,end:`2026-12-13T${String(12+n).padStart(2,"0")}:00:00Z`,verifiedAt:"2026-12-13T01:00:00Z",editorial:{fit:5,priorityTeam:true}}));
  const darts=pickRow("darts",{date:day,title:"Live World Darts Championship",category:"Sport",competition:"PDC World Championship",sportKind:"live-event",start:"2026-12-13T12:30:00Z",end:"2026-12-13T16:30:00Z",verifiedAt:"2026-12-13T01:00:00Z",editorial:{fit:5,priorityDarts:true}});
  const rows=[film,...sports,darts];
  const picks=eveningEditorial(rows,day,now,prefs).viewing;
  assert.ok(picks.some(i=>i.id===film.id));
  assert.equal(picks.length,5);
  assert.ok(!eveningEditorial(rows,day,now,makePreferences({hidden:[film.id]})).viewing.some(i=>i.id===film.id));
  assert.ok(!eveningEditorial(rows,day,now,makePreferences({accessOnly:true})).viewing.some(i=>i.id===film.id));
  assert.ok(!eveningEditorial(rows,day,new Date("2026-12-13T06:00:00Z"),prefs).viewing.some(i=>i.id===film.id));
});

test("favouriting a classic preserves its occasion through the daily promotion path",()=>{
  const day="2026-12-13",now=new Date(day+"T01:35:00Z");
  const catalogue={"white christmas":{year:1954,category:"Films",filmTier:"classic",why:"A musical."}};
  const prefs=makePreferences({favouriteFilms:["White Christmas"]});
  const film=pickRow("first",{title:"White Christmas",date:day,channel:"film4",programmeId:"same",
    start:day+"T02:50:00Z",end:day+"T05:10:00Z",verifiedAt:day+"T01:10:00Z"});
  film.editorial=editorialMatch(film,profile,prefs,catalogue);
  assert.ok(film.editorial.personalFavourite && seasonalClassic(film));
  const later={...film,id:"later",date:"2026-12-14",start:"2026-12-14T20:00:00Z",end:"2026-12-14T22:20:00Z"};
  const rows=[film,later];
  const get=(clock,items=rows)=>eveningEditorial(promotionPool(items,clock,prefs),day,clock,prefs).viewing;
  assert.deepEqual(get(now).map(i=>i.id),["first"]);
  assert.deepEqual(get(new Date(day+"T03:00:00Z")).map(i=>i.id),["first"]);
  assert.deepEqual(get(new Date(film.end)),[]);
  assert.deepEqual(get(now,[{...film,stale:true}]),[]);
  assert.ok(!seasonalClassic({...film,editorial:editorialMatch({...film,releaseYear:2020},profile,prefs,catalogue)}));
});

test("one evidenced cultural pick can break a sports sweep without displacing protected games",()=>{
  const day="2026-12-13",now=new Date(day+"T01:35:00Z");
  const at={date:day,start:day+"T14:00:00Z",end:day+"T16:00:00Z",verifiedAt:day+"T01:05:00Z"};
  const film=pickRow("discovery",{...at,title:"Cinema",editorial:{fit:4.7,filmTier:"acclaimed"}});
  const sports=Array.from({length:5},(_,n)=>pickRow("sport"+n,{...at,category:"Sport",title:"Match "+n,
    competition:"NBA",teams:["Side "+n,"Visitor "+n],sportKind:"live-event",following:"Side "+n,
    editorial:{fit:5,priorityTeam:true},start:day+"T"+(10+n)+":00:00Z"}));
  const picks=(other,prefs=makePreferences())=>eveningEditorial([...sports,other],day,now,prefs).viewing;
  assert.equal(picks(film).length,5);
  assert.ok(picks(film).includes(film));
  const saved=makePreferences({saved:sports.map(i=>i.id)});
  assert.equal(picks(film,saved).length,5);
  assert.ok(!picks(film,saved).includes(film));
  const imminent={...film,start:day+"T02:00:00Z",editorial:{fit:4.9,seasonal:true,filmClassic:true}};
  assert.equal(picks(imminent,saved).length,6);
});

test("a varied discovery shelf retains the strongest film and an evidenced feature",()=>{
  const rows=["first","second","third"].map(id=>pickRow(id,{title:id,editorial:{filmClassic:true,fit:4.9,why:"A classic."}}));
  const doc=pickRow("feature",{title:"A portrait",category:"TV",editorial:{discovery:true,fit:4.4,why:"A documentary."}});
  assert.deepEqual(editorialDiscoveries([...rows,doc],editionNow).map(i=>i.id),["first","feature","second"]);
  assert.equal(editorialDiscoveries(rows,editionNow,new Set(),1).length,1);
});

test("a run of reviewed features leaves space for another outlet and still fills quiet lists",()=>{
  const features=Array.from({length:3},(_,n)=>pickRow("feature"+n,{category:"TV",channel:"sky-arts",
    start:"2026-12-11T"+(19+n)+":00:00Z",end:"2026-12-11T"+(20+n)+":00:00Z",
    editorial:{fit:4.6,strandChannel:"sky-arts",exceptionalProgramme:"Editorial selection"}}));
  const films=Array.from({length:3},(_,n)=>pickRow("movie"+n,{channel:"film4",programmeId:"movie"+n,
    start:"2026-12-11T"+(19+n)+":00:00Z",end:"2026-12-11T"+(20+n)+":00:00Z",
    editorial:{fit:4.6,filmTier:"acclaimed"}}));
  const picks=rows=>eveningEditorial(rows,editionDay,editionNow,preferences).viewing;
  assert.equal(picks(features).length,3);
  assert.equal(picks([...features,...films]).filter(i=>i.channel==="film4").length,3);
});

test("year-specific film catalogue variants require actual matching identity",()=>{
  const catalogue={"true grit 1969":{category:"Films",year:1969,filmTier:"classic",director:"Henry Hathaway"},
    "true grit 2010":{category:"Films",year:2010,filmTier:"acclaimed",director:"Joel Coen, Ethan Coen"}};
  const item=pickRow("variant",{title:"True Grit (1969)",channel:"sky-cinema-drama"});
  assert.equal(editorialMatch(item,profile,makePreferences(),catalogue).director,"Henry Hathaway");
  assert.equal(editorialMatch({...item,title:"True Grit (2010)"},profile,makePreferences(),catalogue).year,2010);
  assert.equal(editorialMatch({...item,title:"True Grit"},profile,makePreferences(),catalogue),null);
  assert.equal(editorialMatch({...item,releaseYear:2010},profile,makePreferences(),catalogue),null);
});
test("modern seasonal classics retain protection for a favourite",()=>{
  const item=pickRow("arthur",{title:"Arthur Christmas",channel:"sky-cinema-christmas"});
  const catalogue={"arthur christmas":{category:"Films",year:2011,filmTier:"acclaimed",modernClassic:true,why:"A festive animated film."}};
  const prefs=makePreferences({favouriteFilms:["Arthur Christmas"]});
  const match=editorialMatch(item,profile,prefs,catalogue);
  assert.ok(seasonalClassic({...item,editorial:match}));
  assert.equal(match.personalFavourite,true);
  assert.equal(seasonalClassic({...item,editorial:editorialMatch({...item,date:"2026-07-11"},profile,prefs,catalogue)}),false);
});
test("discovery diversity prefers a third different outlet but does not lose strong titles",()=>{
  const film=(id,channel)=>pickRow(id,{title:id,channel,editorial:{filmClassic:true,fit:4.9,why:"A classic."}});
  const a=film("a","film4"),b=film("b","film4"),c=film("c","talking-pictures");
  const doc=pickRow("d",{title:"Feature",channel:"sky-arts",category:"TV",editorial:{discovery:true,fit:4.4,why:"Feature."}});
  assert.deepEqual(editorialDiscoveries([a,b,c,doc],editionNow).map(i=>i.id),["a","d","c"]);
  assert.deepEqual(editorialDiscoveries([a,b,doc],editionNow).map(i=>i.id),["a","d","b"]);
  assert.deepEqual(editorialDiscoveries([a,b],editionNow,new Set(),0),[]);
});
test("radio permits a different evidenced special when the diverse quota has a spare slot",()=>{
  const radio=(id,theme,radioSpecial)=>pickRow(id,{category:"Radio",channel:"bbc-radio-3",editorial:{fit:4.7,radioTheme:theme,radioSpecial}});
  const rows=[radio("concert","Classical music",true),radio("soundtrack","Film music",true),radio("routine","Ambient music",false)];
  assert.deepEqual(curatedRadioPicks(rows,makePreferences(),editionNow).map(i=>i.id),["concert","soundtrack"]);
});

test("a reviewed vintage title needs independent quality evidence",()=>{
  const row=pickRow("vintage",{title:"Synthetic vintage",channel:"talking-pictures"});
  const catalogue={"synthetic vintage":{category:"Films",year:1953,filmTier:"vintage",reputation:2,genres:["History"],why:"A reviewed historical film."}};
  const e=editorialMatch(row,profile,makePreferences({genres:["History"]}),catalogue);
  assert.equal(e,null);
  assert.equal(editorialMatch({...row,start:"2026-12-11T14:00:00Z",end:"2026-12-11T16:00:00Z"},profile,makePreferences({genres:["History"]}),catalogue),null);
  const tmdb={id:1234,year:1953,rating:7.9,voteCount:400,matchMethod:"exact-title-year"};
  assert.ok(editorialMatch({...row,tmdb},profile,makePreferences({genres:["History"]}),catalogue)?.fit>=4.35);
  assert.equal(editorialMatch(row,profile,makePreferences({genres:["Science Fiction"]}),catalogue),null);
});

test("catalogue exclusions precede favourite, seasonal, genre, outlet and metadata scoring",async()=>{
  const catalogue=Object.fromEntries(Object.entries(JSON.parse(await readFile(new URL("../site/data/editorial.json",import.meta.url),"utf8"))).map(([name,value])=>[normalize(name),value]));
  const names=["Shaun the Sheep the Movie","Shaun the Sheep Movie","The Phoenician Scheme","A Boy Called Christmas","The Steel Key","Nativity!"];
  const prefs=makePreferences({genres:["Comedy","Crime","Fantasy","Drama","Family","Animation"],favouriteFilms:names,actors:["Maggie Smith","Justin Fletcher"],directors:["Wes Anderson"]});
  const rows=names.map((title,n)=>{
    const row=pickRow("excluded"+n,{title,channel:n%2?"film4":"rte-one"});
    for(const variant of [row,{...row,channel:"sky-cinema-christmas",start:"2026-12-11T14:00:00Z",end:"2026-12-11T16:00:00Z"},{...row,title:"New: "+title+" ("+catalogue[normalize(title)].year+")"},{...row,tmdb:{id:1234,year:catalogue[normalize(title)].year,rating:9,voteCount:2000,matchMethod:"exact-title-year"}}]){
      assert.equal(editorialMatch(variant,profile,prefs,catalogue),null,title);
    }
    const decorated={...row,editorial:editorialMatch(row,profile,prefs,catalogue)};
    assert.equal(personalRelevant(decorated,prefs),false,title);
    return decorated;
  });
  assert.equal(flattened(editorialEdition(rows,editionDay,editionNow,prefs)).length,0);
  assert.equal(eveningEditorial(rows,editionDay,editionNow,prefs).viewing.length,0);
  assert.equal(weeklyEditorial(rows,editionDay,1,editionNow,prefs)[0].picks.length,0);
  assert.equal(editorialDiscoveries(rows,editionNow).length,0);
  const classic=pickRow("classic-control",{title:"It's A Wonderful Life",channel:"sky-cinema-christmas"});
  assert.ok(seasonalClassic({...classic,editorial:editorialMatch(classic,profile,prefs,catalogue)}));
  const discovery=pickRow("discovery-control",{title:"Scannán: Scent of a Woman",channel:"tg4"});
  assert.ok(editorialMatch(discovery,profile,prefs,catalogue)?.fit>=4.35);
  assert.equal(seasonalPick(pickRow("seasonal-weak",{title:"Nativity!"}),{category:"Films",filmTier:"major"}),false);
});

test("Nativity sequel titles do not inherit the original film's curated metadata",()=>{
  const catalogue={nativity:{category:"Films",year:2009,filmTier:"major",recommendationEligible:false}};
  for(const title of ["Nativity 2: Danger in the Manger!","Nativity 3: Dude Where's My Donkey"]){
    const row=pickRow("sequel",{title,channel:"sky-cinema-christmas"});
    assert.equal(editorialMatch(row,profile,makePreferences(),catalogue),null);
  }
});

test("film quality precedes mainstream, daytime, genre and actor boosts",()=>{
  const base=pickRow("quality",{title:"Synthetic Major",channel:"rte-one"});
  const catalogue={"synthetic major":{category:"Films",filmTier:"major",reputation:2,genres:["Comedy"],cast:["Example Actor"]}};
  const prefs=makePreferences({genres:["Comedy"],actors:["Example Actor"]});
  assert.equal(editorialMatch(base,profile,prefs,catalogue),null);
  assert.equal(editorialMatch({...base,start:"2026-12-11T14:00:00Z"},profile,prefs,catalogue),null);
  assert.ok(editorialMatch({...base,tmdb:{id:123,matchMethod:"tmdb-id",year:2001,rating:7.8,voteCount:500}},profile,prefs,catalogue)?.fit>=4.35);
  assert.equal(editorialMatch({...base,releaseYear:2002,tmdb:{year:2001,rating:9,voteCount:500}},profile,makePreferences({favouriteFilms:[base.title]}),catalogue),null);
  assert.equal(editorialMatch(base,profile,makePreferences({favouriteFilms:[base.title]}),catalogue).fit,5);
  const review={"synthetic major":{...catalogue["synthetic major"],filmTier:"acclaimed",reviewRequired:true}};
  assert.equal(editorialMatch(base,profile,prefs,review),null);
  assert.equal(editorialMatch({...base,tmdb:{year:2001,rating:9,voteCount:500}},profile,prefs,review),null);
  assert.ok(editorialMatch({...base,tmdb:{id:1234,year:2001,rating:8,voteCount:500,matchMethod:"exact-title-year"}},profile,prefs,review));
});
test("future seasonal previews choose a single useful showing while protecting today",()=>{
  const now=new Date("2026-12-11T18:00:00Z"),p=makePreferences();
  const base=pickRow("today",{title:"White Christmas",programmeId:"film:seasonal",channel:"sky-cinema-christmas",editorial:{fit:4.9,filmClassic:true,seasonal:true,year:1954}});
  const later=Array.from({length:3},(_,n)=>({...base,id:"later"+n,date:"2026-12-"+(12+n),start:"2026-12-"+(12+n)+"T20:00:00Z",end:"2026-12-"+(12+n)+"T22:00:00Z",verifiedAt:"2026-12-11T17:00:00Z"}));
  const rows=[base,...later],pool=promotionPool(rows,now,p);
  assert.ok(pool.some(i=>i.id===base.id));
  assert.ok(pool.filter(i=>i.id.startsWith("later")).length<=1);
  assert.equal(weeklyEditorial(rows,editionDay,4,now,p).flatMap(d=>d.picks).filter(i=>i.programmeId===base.programmeId).length,1);
});
test("excluded categories cannot be revived by following a programme in the magazine",()=>{
  const row=pickRow("follow",{title:"Synthetic Series",category:"TV",following:"Synthetic Series",editorial:{fit:5}});
  const prefs=makePreferences({categories:["Films","Sport"],extraFollows:["Synthetic Series"]});
  assert.equal(personalRelevant(row,prefs),false);
  assert.equal(flattened(editorialEdition([row],editionDay,editionNow,prefs)).length,0);
});

const rawCatalogue=JSON.parse(await readFile(new URL("../site/data/editorial.json",import.meta.url),"utf8"));
const catalogue300=Object.fromEntries(Object.entries(rawCatalogue).map(([k,v])=>[normalize(k),v]));

test("every reviewed film has a year, an explicit decision and no contradictory edition",()=>{
  const keys=Object.entries(catalogue300).filter(([,v])=>v.category==="Films");
  for(const [name,v] of keys) {
    assert.ok(Number.isInteger(v.year),name);
    assert.ok(v.recommendationEligible===false || v.reviewRequired || v.reviewedMainstream ||
      ["acclaimed","classic","vintage"].includes(v.filmTier),name);
    const bare=name.replace(new RegExp(" "+v.year+"$"),"");
    const wrong=pickRow(name,{title:bare+" ("+v.year+")",releaseYear:v.year+1});
    assert.equal(editorialMatch(wrong,profile,makePreferences({favouriteFilms:[bare]}),catalogue300),null,name);
    if(v.requireYear) assert.equal(editorialMatch(pickRow(name,{title:name}),profile,
      makePreferences({favouriteFilms:[name]}),catalogue300),null,name);
  }
  assert.equal(keys.length,Object.values(rawCatalogue).filter(v=>v.category==="Films").length);
});

test("saved and followed exclusions and provisional decisions stay out of automatic editions",()=>{
  const titles=["Shaun the Sheep the Movie","The Shaun the Sheep Movie","Shaun the Sheep Movie","The Phoenician Scheme",
    "A Boy Called Christmas","The Steel Key","Nativity!","The Long Kiss Goodnight","The Holiday",
    "Cloudy with a Chance of Meatballs","Love Actually"];
  const prefs=makePreferences({favouriteFilms:titles,extraFollows:titles,saved:titles,actors:["Bruce Willis","Geena Davis"]});
  for(const title of titles) {
    const base=pickRow(title,{title,following:title});
    for(const row of [base,{...base,status:"announced",source:"verified",start:null,significance:5},
        {...base,category:"Streaming",platform:"Netflix",source:"verified",broadcast:"New",market:"IE",
          mediaType:"movie",rightsUrl:"https://example.test/ie",significance:5,genres:["Drama"]}]) {
      const decorated={...row,editorial:editorialMatch(row,profile,prefs,catalogue300)};
      assert.equal(decorated.editorial,null,title);
      assert.equal(personalRelevant(decorated,prefs),false,title);
      assert.deepEqual(flattened(editorialEdition([decorated],editionDay,editionNow,prefs)),[],title);
      assert.deepEqual(weeklyEditorial([decorated],editionDay,1,editionNow,prefs)[0],{date:editionDay,picks:[],announced:[]});
      assert.equal(nowAndNext([decorated],editionNow,prefs).next,undefined);
      assert.equal(personalStreamingReleases([decorated],editionDay,editionNow,prefs).length,0);
      assert.equal(eveningEditorial([decorated],editionDay,editionNow,prefs).viewing.length,0);
      assert.equal(matchesListingSearch(decorated,normalize(title)),true);
    }
  }
});

test("film identity precedes affinity, including uncertain credits and provider IDs",()=>{
  const base=pickRow("scent",{title:"Scannán: Scent of a Woman (1992)",channel:"tg4"});
  const prefs=makePreferences({actors:["Al Pacino"],favouriteFilms:["Scent of a Woman","True Grit","Heat","Psycho","Dune"]});
  const match=change=>editorialMatch({...base,...change},profile,prefs,catalogue300);
  assert.equal(match({}).personalFavourite,true);
  for(const change of [{title:"True Grit"},{title:"Dune"},{title:"Heat"},{title:"Psycho (1998)"},{title:"Heat..."},
      {releaseYear:1974},{mediaType:"tv"},{tmdb:{mediaType:"tv"}},{tmdbId:45,tmdb:{id:123}},
      {tmdb:{director:"Someone Else"}},{tmdb:{cast:["Someone","Another","Other"]}},
      {stale:true},{publicationEligible:false}]) assert.equal(match(change),null);
  assert.equal(match({title:"Psycho (1960)"}).filmClassic,true);
  assert.equal(match({title:"Heat (1995)"}).filmTier,"acclaimed");
  const high={year:2010,id:23,rating:9,voteCount:3000,genres:["Drama"],matchMethod:"tmdb-id"};
  for(const change of [{id:null},{year:null},{matchMethod:"title"},{genres:[]},{rating:12}])
    assert.equal(match({title:"Synthetic unknown",tmdb:{...high,...change}}),null);
});

test("different provider programme IDs do not duplicate a reviewed film or collapse a remake",()=>{
  const row=(id,title,offset)=>{
    const date=shift(editionDay,offset);
    const r=pickRow(id,{programmeId:id,title,date,start:date+"T20:00:00Z",end:date+"T21:30:00Z"});
    return {...r,editorial:editorialMatch(r,profile,preferences,catalogue300)};
  };
  const rows=[row("a","True Grit (1969)",1),row("b","True Grit (1969)",2),row("c","True Grit (2010)",3)];
  assert.deepEqual(promotionPool(rows,editionNow,preferences).map(i=>i.id),["a","c"]);
  assert.ok(promotionPool(rows,editionNow,makePreferences({hidden:["a"]})).some(i=>i.id==="b"));
  assert.equal(weeklyEditorial(rows,editionDay,5,editionNow,preferences).flatMap(d=>d.picks).length,2);
});

test("a followed series retains confirmed guest significance before a generic discovery",()=>{
  const item=pickRow("arts",{category:"TV",channel:"sky-arts",source:"verified",title:"In Conversation With a Composer",
    guests:["Synthetic Actor"],broadcast:"New",programmeForm:"interview"});
  const prefs=makePreferences({actors:["Synthetic Actor"],favouriteTV:[item.title]});
  const e=editorialMatch(item,profile,prefs,{});
  assert.equal(e.newFavourite,true);
  assert.equal(e.exceptionalProgramme,"Selected guest");
  assert.match(e.why,/Synthetic Actor/);
  const old=currentCredits({...item,creditsVerifiedAt:"2026-12-07T01:00Z"},editionNow);
  assert.notEqual(editorialMatch(old,profile,prefs,{}).exceptionalProgramme,"Selected guest");
});

test("arts and opera need dated long-form evidence, with no claim of a live transmission",()=>{
  const item=pickRow("concert",{title:"A Quartet: Live at The Hall",category:"TV",source:"sky-epg-authorised",channel:"sky-arts"});
  const match=change=>editorialMatch({...item,...change},profile,preferences,{});
  assert.ok(match({}).discovery);
  assert.doesNotMatch(match({}).why,/live/i);
  for(const change of [{title:"Live at The Hall"},{title:"Band: Live at..."},{end:null},{broadcast:"Repeat"},
      {end:editionDay+"T20:47:00Z"},{title:"Reality Show",programmeForm:"behind the scenes",providerNewFlag:false}])
    assert.equal(match(change),null);
  const opera={category:"Radio",channel:"bbc-radio-3",title:"Opera on 3",source:"bbc-rms-authorised"};
  assert.ok(match(opera).radioSpecial);
  assert.equal(match({...opera,channel:"bbc-radio-3-unwind",title:"A regular show"}),null);
  assert.ok(!match({...opera,end:null})?.radioSpecial);
});

test("release eligibility rejects promotional, undated and transactional entries",()=>{
  const row=pickRow("new",{category:"Streaming",platform:"NOW",source:"verified",broadcast:"Premiere",rightsUrl:"https://example.test/ie"});
  assert.ok(newIrishRelease(row));
  for(const change of [{rightsUrl:"https://"},{rightsUrl:"https://u@example.test/"},{stale:true},{date:null},{date:"2026-02-31"},
      {platform:" "},{access:"PPV"},{releaseFormat:"UK only"},{broadcast:"New announcement"},{access:"To own"}])
    assert.equal(newIrishRelease({...row,...change}),false);
});

test("broadcast evidence supports a TG4 discovery and keeps other adaptations distinct",()=>{
  const pick=(title,channel="tg4")=>editorialMatch(pickRow("cinema",{title,channel}),profile,preferences,catalogue300);
  assert.equal(pick("Scannán: Black Hawk Down").director,"Ridley Scott");
  assert.equal(pick("Scannán: Black Hawk Down (2024)"),null);
  assert.equal(pick("An Western: The Magnificent Seven"),null);
  assert.equal(pick("An Western: The Magnificent Seven (1960)").filmClassic,true);
  assert.equal(pick("An Western: The Magnificent Seven (2016)"),null);
  assert.equal(pick("Air","film4"),null);
  assert.match(pick("Air (2023)","sky-cinema-drama").why,/Bulls/);
  assert.equal(pick("The Bourne Ultimatum","film4").year,2007);
  assert.equal(pick("She Wore a Yellow Ribbon","bbc-two-ni").filmClassic,true);
});

test("reused provider event IDs cannot collapse separate NFL games or RedZone",()=>{
  const base={category:"Sport",competition:"NFL",source:"sky-epg-authorised",sportKind:"live-labelled-event",
    broadcast:"Live",eventId:"reused-id",channel:"sky-sports-nfl",editorial:{fit:4.5}};
  const a=pickRow("eagles",{...base,title:"Live NFL Eagles @ Colts",teams:["Philadelphia Eagles","Indianapolis Colts"]});
  const b=pickRow("steelers",{...base,title:"Live NFL Steelers @ Bengals",teams:["Pittsburgh Steelers","Cincinnati Bengals"]});
  const red=pickRow("redzone",{...base,title:"Live NFL RedZone",channel:"sky-sports-mix"});
  const rows=[a,b,red];
  assert.equal(curatedBroadcasts(rows,makePreferences(),editionNow).length,3);
  assert.deepEqual(new Set(flattened(edition(rows)).map(i=>i.id)),new Set(["eagles","steelers","redzone"]));
  assert.ok(eveningEditorial(rows,editionDay,editionNow,makePreferences()).viewing.some(i=>i.id==="eagles"));
});

test("live NFL and darts survive generic timeline fit thresholds without bypassing eligibility",()=>{
  const base={category:"Sport",sportKind:"live-labelled-event",source:"sky-epg-authorised",broadcast:"Live",editorial:null};
  const rows=[
    pickRow("ordinary-nfl",{...base,title:"Live NFL Falcons @ Browns",competition:"NFL",channel:"sky-sports-nfl"}),
    pickRow("redzone",{...base,title:"Live NFL Red Zone",competition:"NFL",channel:"sky-sports-mix",editorial:{fit:1}}),
    pickRow("darts",{...base,title:"Live World Darts Championship",competition:"World Darts Championship",channel:"sky-sports-darts"})
  ];
  for(const row of rows){
    assert.equal(personalRelevant(row,makePreferences()),true);
    assert.equal(personalRelevant(row,makePreferences({hidden:[row.id]})),false);
    assert.equal(personalRelevant(row,makePreferences({categories:["Films"]})),false);
    for(const change of [{sportKind:"replay"},{broadcast:"Highlights"},{market:"unverified"},{access:"UK-only"},
      {stale:true},{publicationEligible:false},{status:"unverified"},{source:"unverified"}])
      assert.equal(personalRelevant({...row,...change},makePreferences()),false);
  }
  assert.equal(personalRelevant(pickRow("ordinary-other",{...base,title:"Live Synthetic Cup",competition:"Synthetic Cup"}),makePreferences()),false);
  assert.deepEqual(new Set(flattened(edition(rows)).map(i=>i.id)),new Set(rows.map(i=>i.id)));
});

test("RedZone aliases reconcile only corroborated simulcasts without shared IDs",()=>{
  const base={category:"Sport",competition:"NFL",source:"sky-epg-authorised",sportKind:"live-labelled-event",
    broadcast:"Live",editorial:{fit:4.2}};
  const mix=pickRow("mix",{...base,title:"Live NFL RedZone",channel:"sky-sports-mix"});
  const nfl=pickRow("nfl",{...base,title:"Live NFL Red Zone",channel:"sky-sports-nfl"});
  const main=pickRow("main",{...base,title:"Live RedZone",channel:"sky-sports-main-event"});
  const prefs=makePreferences();
  const combined=curatedBroadcasts([mix,nfl,main],prefs,editionNow);
  assert.equal(combined.length,1);
  assert.equal(combined[0].alternatives.length,2);
  assert.equal(flattened(edition([mix,nfl,main])).length,1);
  for(const changed of [{start:"2026-12-11T20:30:00Z"},{end:"2026-12-11T23:00:00Z"},
    {endConfidence:"estimated"},{channel:"unrelated-channel"}])
    assert.equal(curatedBroadcasts([mix,{...nfl,...changed}],prefs,editionNow).length,2);
  assert.equal(curatedBroadcasts([{...mix,eventId:"one"},{...nfl,eventId:"two"}],prefs,editionNow).length,2);
});

test("headline cinema favours an acclaimed classic over an ordinary seasonal modern classic",()=>{
  const base={category:"Sport",sportKind:"live-event",source:"verified",broadcast:"Live",editorial:{fit:5}};
  const red=pickRow("red",{...base,title:"Live NFL RedZone",competition:"NFL",channel:"sky-sports-mix"});
  const nfl=pickRow("nfl",{...base,title:"Live NFL Rams @ 49ers",competition:"NFL",channel:"sky-sports-nfl",teams:["Los Angeles Rams","San Francisco 49ers"]});
  const darts=pickRow("darts",{...base,title:"Live World Darts Championship",competition:"World Darts Championship"});
  const rugby=pickRow("rugby",{...base,title:"Connacht vs Exeter Chiefs",competition:"European Champions Cup",teams:["Connacht","Exeter Chiefs"]});
  const elf=pickRow("elf",{title:"Elf",channel:"itv1",editorial:{fit:4.9,filmTier:"major",modernClassic:true,seasonal:true,reputation:2}});
  const jaws=pickRow("jaws",{title:"Jaws",channel:"bbc-two-ni",start:"2026-12-11T21:00:00Z",end:"2026-12-11T23:00:00Z",editorial:{fit:4.9,filmTier:"classic",filmClassic:true,reputation:3}});
  const earlier=pickRow("earlier",{title:"Some Like It Hot",channel:"sky-arts",start:"2026-12-11T18:15:00Z",end:"2026-12-11T20:15:00Z",editorial:{...jaws.editorial}});
  const rows=[red,nfl,darts,rugby,elf,jaws,earlier],prefs=makePreferences();
  assert.ok(seasonalClassic(elf));
  assert.ok(editorialPriority(jaws,prefs)>editorialPriority(elf,prefs));
  const picks=eveningEditorial(rows,editionDay,editionNow,prefs).viewing;
  assert.deepEqual(new Set(picks.map(i=>i.id)),new Set(["red","nfl","darts","rugby","jaws"]));
  assert.ok(flattened(edition(rows)).some(i=>i.id==="elf"));
  assert.ok(eveningEditorial(rows,editionDay,editionNow,makePreferences({saved:["elf"]})).viewing.some(i=>i.id==="elf"));
});

test("busy weekly planner retains one ordinary live NFL game when preferred teams and RedZone are absent",()=>{
  const base={category:"Sport",sportKind:"live-labelled-event",source:"sky-epg-authorised",broadcast:"Live",editorial:null};
  const game=pickRow("ordinary-nfl",{...base,title:"Live NFL Falcons @ Browns",competition:"NFL",channel:"sky-sports-nfl"});
  const other=pickRow("other-game",{...base,title:"Live NFL Giants @ Seahawks",competition:"NFL",channel:"sky-sports-plus"});
  const darts=Array.from({length:6},(_,n)=>pickRow("darts"+n,{...base,title:"Live World Darts Championship",
    competition:"World Darts Championship",channel:"sky-sports-darts",start:"2026-12-11T"+(18+n)+":00:00Z",
    end:"2026-12-12T02:00:00Z"}));
  const prefs=makePreferences();
  const picks=rows=>weeklyEditorial(rows,editionDay,1,editionNow,prefs)[0].picks;
  assert.equal(picks([...darts,game,other]).filter(i=>i.competition==="NFL").length,1);
  assert.equal(picks([...darts,{...game,broadcast:"Replay"},{...other,stale:true}]).filter(i=>i.competition==="NFL").length,0);
  const red=pickRow("red",{...base,title:"Live NFL RedZone",competition:"NFL",channel:"sky-sports-mix",following:"Philadelphia Eagles"});
  const eagles=pickRow("eagles",{...base,title:"Live NFL Eagles @ Colts",competition:"NFL",channel:"sky-sports-nfl"});
  assert.ok(editorialPriority(eagles,prefs)>editorialPriority(red,prefs));
  assert.ok(picks([...darts,game,red,eagles]).some(i=>i.id==="eagles"));
});

test("weekly fallback uses the same film quality policy as the daily overview",()=>{
  const base={category:"Sport",sportKind:"live-labelled-event",source:"sky-epg-authorised",broadcast:"Live",editorial:{fit:5}};
  const darts=Array.from({length:6},(_,n)=>pickRow("darts"+n,{...base,title:"Live World Darts Championship",
    competition:"World Darts Championship",channel:"sky-sports-darts",start:"2026-12-11T"+(18+n)+":00:00Z",
    end:"2026-12-12T02:00:00Z"}));
  const ordinary=pickRow("ordinary-film",{title:"Ordinary film",channel:"film4",editorial:{fit:4.9,filmTier:"major"}});
  const acclaimed=pickRow("acclaimed-film",{title:"Acclaimed film",channel:"bbc-two-ni",editorial:{fit:4.6,filmTier:"acclaimed"}});
  const rows=[...darts,ordinary,acclaimed],prefs=makePreferences();
  assert.ok(editorialPriority(acclaimed,prefs)>editorialPriority(ordinary,prefs));
  const films=weeklyEditorial(rows,editionDay,1,editionNow,prefs)[0].picks.filter(i=>i.category==="Films");
  assert.deepEqual(films.map(i=>i.id),["acclaimed-film"]);
  assert.ok(weeklyEditorial(rows,editionDay,1,editionNow,makePreferences({saved:["ordinary-film"]}))[0].picks.some(i=>i.id==="ordinary-film"));
  assert.ok(!weeklyEditorial(rows,editionDay,1,editionNow,makePreferences({hidden:["acclaimed-film"]}))[0].picks.some(i=>i.id==="acclaimed-film"));
});

test("public edition identity uses allowlisted CI identifiers and hashes the actual bytes", async () => {
  const {buildIdentity, editionManifest, sha256} = await import("../scripts/build_identity.mjs");
  const attemptedAt = "2026-12-13T13:56:00Z", generatedAt = "2026-12-13T14:00:00Z";
  const env = {GITHUB_ACTIONS:"true", GITHUB_SHA:"a".repeat(40), GITHUB_RUN_ID:"123", GITHUB_RUN_ATTEMPT:"2", SECRET:"never publish"};
  const inputs = {env, attemptedAt, generatedAt, policyBytes:"abc", scheduleBytes:"{}"};
  const identity = buildIdentity(inputs);
  assert.deepEqual(identity,{schema:1,sourceCommit:"a".repeat(40),workflowRunId:"123",workflowRunAttempt:"2",
    generatedAt,sourceCheckedAt:attemptedAt,publicationPolicySha256:"ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad",
    scheduleSha256:sha256("{}")});
  assert.equal(editionManifest(identity,"ireland-guide-123-2.html","abc").downloadableEdition.sha256,sha256("abc"));
  assert.notEqual(editionManifest(identity,"ireland-guide-123-2.html","abd").downloadableEdition.sha256,sha256("abc"));
  assert.throws(()=>editionManifest(identity,"../guide.html","abc"));
  assert.throws(()=>buildIdentity({...inputs,env:{...env,GITHUB_SHA:"invalid"}}));
  assert.throws(()=>buildIdentity({...inputs,attemptedAt:"unknown"}));
  assert.equal(buildIdentity({...inputs,env:{}}).sourceCommit,null);
});

test("dated service coverage distinguishes empty, expired, failed, deferred and missing checks",async()=>{
  const {dayCoverage,channelCheckState}=await import("../site/logic.js");
  const now=new Date("2026-12-13T14:00:00Z");
  const complete={status:"complete",checkedAt:"2026-12-13T13:00:00Z",maxAgeHours:12,rows:24};
  const data={channelChecks:{"2026-12-13":{a:complete,b:{...complete,rows:0},c:{...complete,checkedAt:"2026-12-11T13:00:00Z"},
    d:{status:"failed",rows:18},e:{status:"deferred",rows:0},f:{status:"complete",rows:10}},
    "2026-12-14":{g:complete},"2026-12-15":{a:complete,b:complete,c:complete,d:complete,e:complete,f:complete,g:complete}}};
  const day=dayCoverage(data,"2026-12-13",now);
  assert.deepEqual(Object.fromEntries(Object.entries(day).filter(([k])=>k!=="message")),
    {planned:7,recorded:6,current:2,failed:1,elapsedGaps:0,deferred:1,expired:1,unverified:1,empty:1,notChecked:1,state:"partial"});
  assert.match(day.message,/Picks may be missing/);
  assert.equal(dayCoverage(data,"2026-12-14",now).state,"partial");
  assert.equal(dayCoverage(data,"2026-12-15",now).state,"checked");
  assert.match(dayCoverage(data,"2026-12-15",now).message,/other outlets may be incomplete/);
  assert.equal(dayCoverage(data,"2026-12-20",now).state,"unavailable");
  assert.match(dayCoverage(data,"2026-12-20",now).message,/Full channel schedule not established/);
  assert.equal(channelCheckState({...complete,checkedAt:"invalid"},now),"unverified");
  assert.equal(channelCheckState({...complete,maxAgeHours:0},now),"unverified");
  assert.equal(channelCheckState(complete,new Date("2026-12-14T03:00:00Z")),"expired");
  assert.equal(dayCoverage({}, "2026-12-20",now).current,0);
});

test("snapshot diagnostics reject nonnumeric counts and malformed coverage maps",()=>{
  const now=new Date("2026-12-12T12:00:00Z");
  const source={id:"verified",status:"ok",count:1,candidateCount:0};
  const day=editionDay;
  const check={status:"complete",rows:24,checkedAt:day+"T09:00:00Z",maxAgeHours:12};
  const coverage={services:["Netflix"],byDate:{[day]:{Netflix:{confirmed:0,unverifiedEpisodes:1}}},
    filmCandidatesByDate:{[day]:{awaitingConfirmation:1,unknownPlatform:0,olderEvidence:0}}};
  const snapshot={schemaVersion:1,market:"IE",timezone:"Europe/Dublin",attemptedAt:"2026-12-12T11:00:00Z",
    range:[day,"2026-12-12"],listings:[pickRow("a",{source:"verified"})],sources:[source],
    quality:{status:"partial",freshNetworkRows:1,staleRows:0},metadata:{tmdb:{enrichedListings:0}},
    channelChecks:{[day]:{"rte-one":check}},streamingCoverage:coverage};
  assert.equal(acceptableSnapshot(snapshot,null,now),true);
  const marker="<b>unexpected markup</b>";
  for(const value of [marker,"1",-1,1.5,true,Number.MAX_SAFE_INTEGER+1,{}]){
    for(const changes of [
      {sources:[{...source,count:value}]},{sources:[{...source,candidateCount:value}]},
      {quality:{...snapshot.quality,freshNetworkRows:value}},
      {metadata:{tmdb:{enrichedListings:value}}},
      {channelChecks:{[day]:{"rte-one":{...check,rows:value}}}},
      {streamingCoverage:{...coverage,byDate:{[day]:{Netflix:{confirmed:value}}}}},
      {streamingCoverage:{...coverage,byDate:{[day]:{Netflix:{unverifiedEpisodes:value}}}}},
      {streamingCoverage:{...coverage,filmCandidatesByDate:{[day]:{awaitingConfirmation:value}}}}
    ]) assert.equal(acceptableSnapshot({...snapshot,...changes},null,now),false);
  }
  for(const changes of [{channelChecks:[]},{channelChecks:{[day]:null}},{channelChecks:{bad:{}}},
    {channelChecks:{[day]:{"rte-one":null}}},{streamingCoverage:{services:"Netflix"}},
    {streamingCoverage:{byDate:{[day]:{Netflix:null}}}},{metadata:{tmdb:[]}},
    {sources:[{...source,status:"unknown"}]}])
    assert.equal(acceptableSnapshot({...snapshot,...changes},null,now),false);
  const legacy={...snapshot};
  for(const key of ["quality","metadata","channelChecks","streamingCoverage"]) delete legacy[key];
  assert.equal(acceptableSnapshot(legacy,null,now),true);
});

test("editorial notices omit routine service failures while health counts stay accurate",async()=>{
  const {dayCoverage,editorialCoverageNote}=await import("../site/logic.js");
  const now=new Date("2026-12-13T14:00:00Z");
  const check={status:"complete",checkedAt:"2026-12-13T13:00:00Z",maxAgeHours:12,rows:24};
  const checks=Object.fromEntries(Array.from({length:66},(_,i)=>["channel-"+i,i<64?check:{status:"failed",rows:0}]));
  const data={channelChecks:{"2026-12-13":checks,"2026-12-14":{"channel-0":{status:"deferred",rows:0}}}};
  const today=dayCoverage(data,"2026-12-13",now);
  assert.equal(today.current,64);
  assert.equal(today.failed,2);
  assert.match(today.message,/64 of 66 known service checks current/);
  assert.equal(editorialCoverageNote(today),"");
  assert.equal(editorialCoverageNote(dayCoverage(data,"2026-12-14",now)),"Limited schedule information for this date.");
  assert.equal(editorialCoverageNote(dayCoverage(data,"2026-12-20",now)),"Limited schedule information for this date.");
  assert.equal(editorialCoverageNote(dayCoverage({channelChecks:{"2026-12-13":{"channel-0":check}}},"2026-12-13",now)),"");
});

test("Irish URC coverage keeps both window times and separates other fixtures",()=>{
  const base={category:"Sport",competition:"United Rugby Championship",source:"sky-epg-authorised",
    title:"Live United Rugby Championship: Munster v Scarlets",teams:["Munster","Scarlets"],
    sportKind:"live-labelled-event",editorial:{fit:5,majorEvent:"Irish rugby interest"}};
  const premier=pickRow("pay",{...base,channel:"premier-sports-1",seriesId:"sky:urc",access:"additional subscription",
    start:editionDay+"T19:15:00Z",end:editionDay+"T22:15:00Z"});
  const tg4=pickRow("free",{...base,channel:"tg4",seriesId:"sky:beo",
    start:editionDay+"T19:25:00Z",end:editionDay+"T22:00:00Z"});
  const group=(a,b,prefs=preferences)=>curatedBroadcasts([a,b],prefs,editionNow);
  const combined=group(premier,tg4);
  assert.equal(combined.length,1);
  assert.equal(combined[0].alternatives[0].start,tg4.start);
  assert.equal(combined[0].alternatives[0].end,tg4.end);
  assert.equal(group(premier,tg4,makePreferences({accessOnly:true}))[0].id,"free");
  for(const delta of [{teams:["Munster","Ospreys"]},{start:editionDay+"T21:00:00Z"},
      {endConfidence:"estimated"},{market:"GB"},{episodeNumber:3},{competition:"Six Nations"}])
    assert.equal(group(premier,{...tg4,...delta}).length,2);
  assert.equal(group({...premier,eventId:"one"},{...tg4,eventId:"two"}).length,2);
});

test("routine NFL remains in the schedule without taking the lead or a headline slot",()=>{
  const game=pickRow("league",{category:"Sport",competition:"NFL",sportKind:"live-event",source:"verified",
    title:"Live NFL Falcons @ Browns",channel:"sky-sports-nfl",following:"NFL",editorial:{fit:5}});
  const watch=(row,prefs=preferences)=>eveningEditorial([row],editionDay,editionNow,prefs).viewing;
  assert.equal(edition([game]).lead,null);
  assert.ok(flattened(edition([game])).some(i=>i.id===game.id));
  assert.equal(watch(game).length,0);
  assert.equal(watch(game,makePreferences({saved:[game.id]})).length,1);
  for(const change of [{title:"Live NFL RedZone"},{stage:"Divisional round"},{teams:["Eagles","Cowboys"]},
      {editorial:{fit:5,priorityTeam:true}},{editorial:{fit:5,decider:true}}]) {
    assert.equal(watch({...game,...change}).length,1);
    assert.equal(watch({...game,...change,stale:true}).length,0);
  }
});

test("late listening keeps a playing favourite across midnight and one near-term Unwind option",()=>{
  const next=shift(editionDay,1);
  const radio=(id,title,channel,start,end)=>{
    const row=pickRow(id,{category:"Radio",channel,title,start,end,source:"verified"});
    return {...row,editorial:editorialMatch(row,profile,preferences,{})};
  };
  const night=radio("night","Gold Nightcap","rte-gold",editionDay+"T22:00:00Z",next+"T02:00:00Z");
  const sleep=radio("sleep","Sleep Tracks","bbc-radio-3-unwind",next+"T00:30:00Z",next+"T06:00:00Z");
  const forecast=radio("forecast","The Sleeping Forecast","bbc-radio-3-unwind",editionDay+"T23:30:00Z",next+"T00:30:00Z");
  const listen=(stamp,opts={},rows=[night,sleep,forecast])=>eveningEditorial(rows,irelandDate(stamp),
    new Date(stamp),makePreferences(opts)).listening.map(i=>i.id);
  assert.deepEqual(listen(editionDay+"T18:00:00Z"),["night"]);
  assert.deepEqual(listen(editionDay+"T22:00:00Z"),["night","forecast"]);
  const now=next+"T00:45:00Z";
  assert.deepEqual(listen(now),["night","sleep"]);
  assert.deepEqual(listen(next+"T02:00:00Z"),["sleep"]);
  assert.deepEqual(listen(now,{priorityRadioStations:[]}),["night"]);
  assert.deepEqual(listen(now,{radio:false}),[]);
  assert.deepEqual(listen(now,{hidden:["night","sleep"]}),[]);
  assert.deepEqual(listen(now,{},[{...night,endConfidence:"estimated"},{...sleep,stale:true}]),[]);
  assert.deepEqual(listen(now,{accessOnly:true},[{...sleep,access:"Irish online access unverified"}]),[]);
});


test("reviewed personal cinema enters the compact overview; Die Hard 2 stays in extended picks",()=>{
  const prefs=makePreferences();
  const film=(id,title,channel="bbc-two")=>{
    const row=pickRow(id,{title,channel});
    return {...row,editorial:editorialMatch(row,profile,prefs,catalogue300)};
  };
  const arrival=film("arrival","Arrival (2016)");
  const blade=film("blade","Blade Runner 2049 (2017)");
  const terminator=film("terminator","Terminator 2: Judgment Day (1991)");
  for(const row of [arrival,blade,terminator]) {
    assert.equal(row.editorial?.overviewPriority,true,row.title);
    assert.ok(eveningEditorial([row],editionDay,editionNow,prefs).viewing.some(i=>i.id===row.id));
    assert.equal(eveningEditorial([{...row,stale:true}],editionDay,editionNow,prefs).viewing.length,0);
    assert.equal(eveningEditorial([row],editionDay,editionNow,makePreferences({hidden:[row.id]})).viewing.length,0);
  }
  const die=film("die-hard-2","Die Hard 2 (1990)","vm-one");
  assert.ok(die.editorial?.fit>=3.5);
  assert.equal(die.editorial?.forYouOnly,true);
  assert.ok(flattened(editorialEdition([die],editionDay,editionNow,prefs)).some(i=>i.id===die.id));
  assert.equal(editorialEdition([die],editionDay,editionNow,prefs).lead,null);
  assert.equal(eveningEditorial([die],editionDay,editionNow,prefs).viewing.length,0);
  assert.ok(eveningEditorial([die],editionDay,editionNow,makePreferences({saved:[die.id]})).viewing.some(i=>i.id===die.id));
  const wrong={...die,title:"Die Hard 2 (2000)",releaseYear:2000};
  assert.equal(editorialMatch(wrong,profile,prefs,catalogue300),null);
});


test("owner reviewed films survive overview specialist section caps",()=>{
  const prefs=makePreferences();
  const reviewed=pickRow("reviewed",{title:"Blade Runner 2049",channel:"sky-cinema-sci-fi-horror",
    start:editionDay+"T20:00:00Z",end:editionDay+"T22:50:00Z",
    editorial:{fit:4.6,filmTier:"acclaimed",year:2017,overviewPriority:true}});
  const competition=Array.from({length:5},(_,n)=>pickRow("film-"+n,{
    title:"Other film "+n,channel:"sky-cinema-sci-fi-horror",start:editionDay+"T"+(12+n)+":00:00Z",
    end:editionDay+"T"+(14+n)+":00:00Z",editorial:{fit:4.9,filmTier:"acclaimed",year:1980+n}}));
  const rows=[...competition,reviewed];
  assert.ok(eveningEditorial(rows,editionDay,editionNow,prefs).viewing.some(i=>i.id===reviewed.id));
  assert.ok(!eveningEditorial(rows,editionDay,editionNow,makePreferences({hidden:[reviewed.id]})).viewing.some(i=>i.id===reviewed.id));
});

test("verified weekly WWE shows appear in the preceding evening without moving their date",()=>{
  const next=shift(editionDay,1);
  const row=pickRow("wwe-overnight",{category:"Sport",title:"WWE NXT",source:"verified",
    channel:null,platform:"Netflix",market:"IE",access:"subscription",competition:"WWE",
    broadcast:"Live",sportKind:"live-event",following:"WWE",date:next,
    start:next+"T01:00:00Z",end:null,editorial:{fit:4.2}});
  const picks=(rows,prefs=makePreferences())=>overnightWrestling(rows,editionDay,editionNow,prefs);
  assert.deepEqual(picks([row]).map(i=>[i.id,i.date]),[[row.id,next]]);
  assert.equal(picks([{...row,stale:true}]).length,0);
  assert.equal(picks([{...row,source:"sky-epg-authorised"}]).length,0);
  assert.equal(picks([row],makePreferences({hidden:[row.id]})).length,0);
  assert.equal(picks([{...row,start:next+"T06:00:00Z"}]).length,0);
});


test("carry verified weekly AEW across midnight without promoting delayed or unverified coverage",()=>{
  const next=shift(editionDay,1);
  const event=pickRow("aew-night",{category:"Sport",title:"AEW Dynamite",source:"verified",
    channel:null,platform:"MyAEW",market:"IE",access:"subscription",competition:"AEW",
    broadcast:"Live",sportKind:"live-event",following:"AEW",date:next,
    start:next+"T01:00:00Z",end:null,editorial:{fit:4.2}});
  const picks=(patch={},prefs=makePreferences())=>overnightWrestling([{...event,...patch}],editionDay,editionNow,prefs);
  assert.deepEqual(picks().map(i=>[i.id,i.date]),[[event.id,next]]);
  assert.equal(picks({title:"AEW Collision"}).length,1);
  for(const patch of [{stale:true},{broadcast:"Delayed coverage"},{broadcast:"Scheduled coverage"},
      {source:"sky-epg-authorised"},{start:next+"T06:00:00Z"},{releaseFormat:"PPV"},{following:null}])
    assert.equal(picks(patch).length,0);
  assert.equal(picks({},makePreferences({hidden:[event.id]})).length,0);
});

test("weekday editorial priorities are contextual, with Friday evening and weekend transition",()=>{
  const day="2026-12-14", now=new Date(day+"T17:00:00Z"), prefs=makePreferences();
  const base={date:day,start:day+"T18:00:00Z",end:day+"T20:00:00Z",verifiedAt:day+"T16:00:00Z"};
  const news=pickRow("news",{...base,title:"News",category:"News",following:"News",editorial:null});
  const soap=pickRow("soap",{...base,title:"Coronation Street",category:"Soaps",channel:"itv-one",following:"Coronation Street",providerNewFlag:true,editorial:null});
  const repeat={...soap,id:"repeat",providerNewFlag:false};
  const unknown={...soap,id:"unknown",providerNewFlag:undefined};
  const film=pickRow("film",{...base,title:"Reviewed film",editorial:{fit:4.7,filmClassic:true}});
  const routine=pickRow("darts",{...base,title:"Live World Darts Championship",category:"Sport",competition:"World Darts Championship",sportKind:"live-event",stage:"First round",source:"verified",editorial:{fit:5}});
  const later={...routine,id:"later",stage:"Quarter-finals"};
  assert.ok(dailyEditorialPriority(news,prefs)>dailyEditorialPriority(routine,prefs));
  assert.ok(dailyEditorialPriority(soap,prefs)>dailyEditorialPriority(routine,prefs));
  assert.ok(dailyEditorialPriority(film,prefs)>dailyEditorialPriority(routine,prefs));
  assert.ok(dailyEditorialPriority(later,prefs)>dailyEditorialPriority(news,prefs));
  assert.equal(firstRunSoap(repeat),false);assert.equal(firstRunSoap(unknown),false);assert.equal(firstRunSoap(soap),true);
  assert.equal(weekdayEditorial("2026-12-18","17:59"),true);
  assert.equal(weekdayEditorial("2026-12-18","18:00"),false);
  assert.equal(weekdayEditorial("2026-12-19"),false);
  assert.equal(editorialEdition([routine,film],day,now,prefs).lead.id,film.id);
  assert.ok(flattened(editorialEdition([routine,film],day,now,prefs)).some(i=>i.id===routine.id));
  const result=editorialEdition([routine,film,news],day,now,prefs);
  assert.ok(result.sections.findIndex(s=>s.view==="News")<result.sections.findIndex(s=>s.view==="Sport"));
});

test("Irish senior football qualifiers receive equal protected selection; no inferred events",()=>{
  const day="2026-12-14", now=new Date(day+"T17:00:00Z"), prefs=makePreferences();
  const base={date:day,start:day+"T19:45:00Z",end:day+"T22:00:00Z",verifiedAt:day+"T16:00:00Z",
    category:"Sport",sportKind:"live-event",source:"verified",broadcast:"Live",editorial:null};
  const men=pickRow("men",{...base,title:"Republic of Ireland v France",teams:["Republic of Ireland","France"],competition:"FIFA World Cup Qualifiers"});
  const women=pickRow("women",{...base,title:"Republic of Ireland Women v France Women",teams:["Republic of Ireland Women","France Women"],competition:"UEFA Women's Euro Qualifiers"});
  for(const item of [men,women]){
    assert.equal(irishFootballQualifier(item),true);
    assert.equal(protectedWeekdaySport(item,prefs),true);
    assert.equal(personalRelevant(item,prefs),true);
    assert.equal(editorialMatch(item,profile,prefs,{}).fit,5);
    assert.ok(flattened(editorialEdition([item],day,now,prefs)).some(i=>i.id===item.id));
    assert.ok(eveningEditorial([item],day,now,prefs).viewing.some(i=>i.id===item.id));
    assert.equal(editorialEdition([{...item,stale:true}],day,now,prefs).lead,null);
    assert.equal(editorialEdition([item],day,now,makePreferences({hidden:[item.id]})).lead,null);
  }
  assert.equal(sportingPriority(men),sportingPriority(women));
  for(const bad of [{teams:["Northern Ireland","France"]},{competition:"UEFA Under 19 Euro Qualifiers"},
    {competition:"Rugby World Cup Qualifiers"},{competition:"International Friendly"},{broadcast:"Replay"},{market:"UK-only"},{stale:true}])
    assert.equal(irishFootballQualifier({...men,...bad}),false);
});

test("current choices surface independently verified watch and listen options without forced fillers",()=>{
  const day="2026-12-14", now=new Date(day+"T19:10:00Z"), prefs=makePreferences();
  const base={date:day,start:day+"T19:00:00Z",end:day+"T20:00:00Z",verifiedAt:day+"T18:00:00Z"};
  const news=pickRow("news-now",{...base,category:"News",title:"News",following:"News",editorial:null});
  const film=pickRow("film-now",{...base,editorial:{fit:4.5,filmClassic:true}});
  const radio=pickRow("radio-now",{...base,category:"Radio",channel:"bbc-radio-3-unwind",editorial:{fit:4.5,radioRoutine:true}});
  const choose=(rows,p=prefs)=>currentPersonalChoices(rows,now,p);
  assert.equal(choose([news,film,radio]).watch.id,news.id);
  assert.equal(choose([news,film,radio]).listen.id,radio.id);
  assert.equal(choose([film,radio],makePreferences({radio:false})).listen,undefined);
  assert.equal(choose([{...film,stale:true},{...radio,endConfidence:"estimated"}]).watch,undefined);
  assert.equal(choose([{...radio,endConfidence:"estimated"}]).listen,undefined);
  assert.equal(choose([{...film,editorial:{fit:2}}]).watch,undefined);
});


test("V346 retains weekday flagship bulletins, same-day original soaps and elapsed verified WWE",()=>{
  const day="2026-12-14", now=new Date(day+"T14:00:00Z"), prefs=makePreferences();
  const base={date:day,verifiedAt:day+"T08:00:00Z",market:"GB",status:"confirmed",source:"sky-epg-authorised",editorial:null,following:null};
  const news=[["RTÉ News: One O’Clock","rte-one","13:00"],["RTÉ News: Six One","rte-one","18:01"],["RTÉ News: Nine O’Clock","rte-one","21:00"],["5 News at Lunchtime","5","12:30"],["5 News at 5","5","17:00"]].map(([title,channel,time],n)=>pickRow("bulletin-"+n,{...base,title,channel,category:"News",start:day+"T"+time+":00Z",end:null}));
  const soap=pickRow("eastenders",{...base,title:"EastEnders",category:"Soaps",channel:"bbc-one",start:day+"T19:30:00Z",end:null,originalDate:day});
  const repeat={...soap,id:"repeat-soap",providerNewFlag:false};
  const older={...soap,id:"older-soap",originalDate:"2026-12-13"};
  const raw=pickRow("raw-overnight",{...base,source:"verified",category:"Sport",title:"WWE Raw",channel:null,platform:"Netflix",market:"IE",access:"subscription",competition:"WWE",broadcast:"Live",sportKind:"live-event",following:"WWE",start:day+"T01:00:00Z",end:day+"T04:00:00Z",endConfidence:"confirmed"});
  const result=flattened(editorialEdition([...news,soap,repeat,older,raw],day,now,prefs,true));
  for(const item of [...news,soap,raw]) assert.ok(result.some(i=>i.id===item.id),item.id);
  assert.ok(regularSoap(soap));
  assert.ok(!regularSoap(repeat));
  assert.ok(!regularSoap(older));
  assert.ok(!result.some(i=>[repeat.id,older.id].includes(i.id)));
  assert.ok(overnightWrestling([raw],"2026-12-13",now,prefs).some(i=>i.id===raw.id));
});


test("V347 keeps every eligible live championship darts session and avoids weak headline films",()=>{
  const day="2026-12-14", now=new Date(day+"T14:00:00Z"), prefs=makePreferences();
  const base={date:day,verifiedAt:day+"T08:00:00Z",market:"GB",status:"confirmed",source:"sky-epg-authorised"};
  const darts=["Live World Championship Darts","Live PDC World Darts Championship"].map((title,n)=>pickRow("darts-v347-"+n,{...base,title,category:"Sport",channel:"sky-sports-darts",start:day+"T"+(15+n*4)+":00:00Z",end:null,sportKind:"live-labelled-event",broadcast:"Live",editorial:null}));
  for(const item of darts) {
    assert.ok(priorityDarts(item));
    assert.ok(personalRelevant(item,prefs));
    assert.ok(!priorityDarts({...item,title:"World Championship Darts Highlights"}));
    assert.ok(!priorityDarts({...item,broadcast:"Replay"}));
  }
  assert.equal(canonicalEditorialItem({...darts[0],category:"TV"}).category,"Sport");
  const films=["Arthur Christmas","Ghostbusters","Chicken Run","Once Upon a Time in Hollywood"].map((title,n)=>pickRow("film-v347-"+n,{...base,title,category:"Films",channel:"film4",start:day+"T"+(17+n)+":00:00Z",end:null,editorial:{fit:4.8,modernClassic:true,overviewPriority:n===3}}));
  const rows=[...darts,...films];
  const edition=flattened(editorialEdition(rows,day,now,prefs,true));
  for(const item of darts) assert.ok(edition.some(i=>i.id===item.id),item.id);
  for(const item of films) assert.ok(edition.some(i=>i.id===item.id),item.id);
  const overview=eveningEditorial(rows,day,now,prefs).viewing;
  assert.ok(overview.some(i=>i.id===films[3].id));
  for(const item of films.slice(0,3)) assert.ok(!overview.some(i=>i.id===item.id),item.id);
});


test("V348 preserves presenter-branded five o'clock news and both distinct Raw broadcasts",()=>{
  const day="2026-12-14", now=new Date(day+"T15:37:00Z"), prefs=makePreferences();
  const base={date:day,verifiedAt:day+"T15:37:00Z",status:"confirmed",editorial:null,following:null};
  const news=pickRow("five-dan",{...base,title:"5 News with Dan Walker",category:"TV",channel:"5",source:"sky-epg-authorised",market:"GB",start:day+"T17:00:00Z",end:null});
  const canonical=canonicalEditorialItem(news);
  assert.equal(canonical.category,"News");
  assert.ok(personalRelevant(canonical,prefs));
  assert.equal(canonicalEditorialItem({...news,start:day+"T18:00:00Z"}).category,"TV");
  assert.equal(curatedBroadcasts([canonical,{...canonical,id:"five-alias",title:"5 News at 5"}],prefs,now).length,1);
  const raw=pickRow("perth-raw",{...base,title:"WWE Raw – Perth",category:"Sport",source:"verified",channel:null,platform:"Netflix",market:"IE",access:"subscription",competition:"WWE",following:"WWE",broadcast:"Live",sportKind:"live-event",eventId:"wwe:raw-perth-2026-12-14",start:day+"T11:00:00Z",end:null});
  const special=pickRow("cena-raw",{...raw,id:"cena-raw",title:"WWE Raw: John Cena Classic",date:"2026-12-15",start:"2026-12-15T01:00:00Z",eventId:"wwe:john-cena-classic-2026",editorial:{fit:5}});
  assert.ok(personalRelevant(raw,prefs));
  assert.ok(elapsedLabel(raw,now));
  const picks=flattened(editorialEdition([news,raw,special],day,now,prefs,true));
  assert.ok(picks.some(i=>i.id===news.id));
  assert.ok(picks.some(i=>i.id===raw.id));
  assert.ok(overnightWrestling([raw,special],day,now,prefs).some(i=>i.id===special.id));
  assert.ok(!personalRelevant({...raw,broadcast:"Replay"},prefs));
});

test("V349 explicit non-live evidence beats live flags, priority follows and saves",()=>{
  const base=pickRow("darts",{title:"Live PDC World Darts Championship",source:"sky-epg-authorised",
    category:"Sport",sportKind:"live-labelled-event",channel:"sky-sports-darts",following:"Darts"});
  const prefs=makePreferences({saved:[base.id],priorityFollows:["Darts"]});
  for(const label of ["Full replay","Delayed transmission","Archive","Highlights","Hlts","Recorded","As live","Re-run"]) {
    for(const row of [{...base,title:base.title+" "+label},{...base,broadcast:label},{...base,releaseFormat:label}]) {
      assert.ok(!liveSportEligible(row),label);
      assert.ok(!personalRelevant(row,prefs),label);
      assert.deepEqual(flattened(editorialEdition([row],editionDay,editionNow,prefs,true)),[]);
      assert.deepEqual(eveningEditorial([row],editionDay,editionNow,prefs).viewing,[]);
    }
  }
});

test("V349 scoped bulletin aliases and regular selections respect opt-outs",()=>{
  const news=pickRow("news",{title:"BBC News",category:"TV",channel:"bbc-one-ni",start:editionDay+"T18:00:00Z"});
  assert.equal(canonicalEditorialItem({...news,channel:"bbc-two-ni"}).category,"TV");
  assert.equal(canonicalEditorialItem({...news,start:editionDay+"T02:00:00Z"}).category,"TV");
  const rows=[canonicalEditorialItem(news),pickRow("soap",{title:"EastEnders",category:"Soaps",
    channel:"bbc-one",providerNewFlag:true}),pickRow("five",{title:"5 News at 5",category:"News",channel:"5"})];
  const prefs=makePreferences({unfollowed:["BBC News at Six","EastEnders","5 News"]});
  assert.ok(!personalRelevant(rows[0],preferences));
  for(const row of rows.slice(1)) {
    assert.ok(personalRelevant(row,preferences));
    assert.ok(!personalRelevant(row,prefs));
  }
  assert.deepEqual(flattened(editorialEdition(rows,editionDay,editionNow,prefs,true)),[]);
});

test("V349 a sparse shortlist does not promote weak seasonal films or strand aliases",()=>{
  for(const title of ["Scannán: Ghostbusters (1984)","Arthur Christmas","Chicken Run","Synthetic festive film"]) {
    const row=pickRow("seasonal",{title,channel:"tg4",editorial:{fit:4.9,modernClassic:true,seasonal:true}});
    assert.deepEqual(eveningEditorial([row],editionDay,editionNow,preferences).viewing,[]);
    assert.equal(flattened(edition([row]))[0].id,row.id);
    assert.equal(eveningEditorial([row],editionDay,editionNow,makePreferences({saved:[row.id]})).viewing.length,1);
  }
});


test("V350 only RTÉ and Channel 5 news qualify and routine soaps never make the overview",()=>{
  const day="2026-12-14", now=new Date(day+"T16:00:00Z"), prefs=makePreferences();
  const base={date:day,start:day+"T19:30:00Z",end:day+"T20:00:00Z",verifiedAt:day+"T15:00:00Z",source:"verified",broadcast:"New"};
  const blocked=[["BBC News at Six","bbc-one"],["ITV Evening News","itv1"],["Channel 4 News","channel-4"],["Virgin Media News at 5.30","vm-one"],["Nuacht TG4","tg4"]].map(([title,channel],n)=>pickRow("blocked-"+n,{...base,title,channel,category:"News",following:title,editorial:{fit:5,majorEvent:true,exceptionalProgramme:"Special"}}));
  const saved=makePreferences({saved:blocked.map(i=>i.id)});
  for(const row of blocked) {
    assert.ok(!personalRelevant(row,saved));
    assert.deepEqual(flattened(editorialEdition([row],day,now,saved,true)),[]);
    assert.deepEqual(eveningEditorial([row],day,now,saved).viewing,[]);
  }
  for(const [title,channel] of [["EastEnders","bbc-one"],["Emmerdale","itv1"],["Coronation Street","itv1"]]) {
    const soap=pickRow(title,{...base,title,channel,category:"Soaps",providerNewFlag:true,following:title,editorial:{fit:5}});
    assert.ok(personalRelevant(soap,prefs));
    assert.ok(flattened(editorialEdition([soap],day,now,prefs,true)).some(i=>i.id===soap.id));
    assert.deepEqual(eveningEditorial([soap],day,now,prefs).viewing,[]);
    assert.equal(eveningEditorial([{...soap,significance:4}],day,now,prefs).viewing[0]?.id,soap.id);
    assert.deepEqual(eveningEditorial([{...soap,significance:4,source:"sky-epg-authorised"}],day,now,prefs).viewing,[]);
    assert.deepEqual(eveningEditorial([{...soap,significance:4,providerNewFlag:false}],day,now,prefs).viewing,[]);
  }
});

test("V354 editorial writing is specific without changing the owner-approved secondary-film and essential-pick rules",async()=>{
  const catalogue=JSON.parse(await readFile(new URL("../site/data/editorial.json",import.meta.url),"utf8"));
  const catalog=Object.fromEntries(Object.entries(catalogue).map(([k,v])=>[normalize(k),v]));
  const prefs=makePreferences();
  assert.match(catalogue["Dog Day Afternoon"].why,/Al Pacino.*John Cazale/);
  assert.match(catalogue["Paddington 2"].why,/Hugh Grant/);
  assert.match(catalogue["Arrival"].why,/Amy Adams.*sound design/);
  assert.match(catalogue["Chicken Run"].why,/Aardman.*prison-escape/);
  for(const name of ["Arrival","Blade Runner 2049","Terminator 2: Judgment Day"]) assert.equal(catalogue[name].overviewPriority,true);
  assert.equal(catalogue["Chicken Run"].secondaryRecommendation,true);
  assert.equal(catalogue["Chicken Run"].forYouOnly,true);
  assert.equal(catalogue["Die Hard 2"].forYouOnly,true);
  const title="Dog Day Afternoon";
  const lead=pickRow("essential-v354",{title,channel:"film4",releaseYear:1975});
  const decorated={...lead,editorial:editorialMatch(lead,profile,prefs,catalog)};
  assert.equal(decorated.editorial.why,catalogue[title].why);
  const chicken=pickRow("secondary-v354",{title:"Chicken Run",channel:"film4",releaseYear:2000});
  const secondary={...chicken,editorial:editorialMatch(chicken,profile,prefs,catalog)};
  assert.equal(editorialEdition([decorated,secondary],editionDay,editionNow,prefs).lead.id,lead.id);
  assert.equal(editorialEdition([secondary],editionDay,editionNow,prefs).lead,null);
  assert.equal(editorialEdition([{...decorated,end:"2026-12-11T17:00:00Z",start:"2026-12-11T15:00:00Z"},secondary],editionDay,editionNow,prefs,true).lead,null);
  for(const [name,channel] of [["Gold Nightcap","rte-gold"],["Cinematic Soundtracks","bbc-radio-3-unwind"]]){
    const row=pickRow(name,{category:"Radio",title:name,channel});
    const note=editorialMatch(row,profile,prefs,catalog);
    assert.equal(note.why,profile.radioPicks[name][1]);
    assert.equal(note.radioFavourite,true);
  }
});

test("V355 preserves evening championship darts and a verified special Raw over surplus weekday films",()=>{
  const day="2026-12-14",next="2026-12-15",now=new Date(day+"T20:50:00Z"),prefs=makePreferences();
  const row=(id,changes={})=>pickRow(id,{title:id,date:day,channel:"film4",market:"GB",source:"sky-epg-authorised",verifiedAt:day+"T20:45:00Z",start:day+"T21:00:00Z",end:day+"T23:00:00Z",editorial:{fit:4.7,filmTier:"acclaimed"},...changes});
  const films=[
    row("once",{title:"Once Upon a Time in Hollywood",start:day+"T22:30:00Z",end:next+"T01:28:00Z",editorial:{fit:4.7,filmTier:"acclaimed",academyAwardNominations:10,academyAwardsSource:"https://www.oscars.org/oscars/ceremonies/2020"}}),
    row("bring",{title:"Bring Them Down",channel:"bbc-two-ni",start:day+"T23:15:00Z",end:next+"T00:55:00Z"}),
    row("bob",{title:"Bob & Carol & Ted & Alice",channel:"talking-pictures",start:day+"T23:50:00Z",end:next+"T01:55:00Z",editorial:{fit:4.6,filmTier:"acclaimed"}}),
    row("clock",{title:"A Clockwork Orange",channel:"sky-cinema-thriller",date:next,start:next+"T00:45:00Z",end:next+"T03:10:00Z",editorial:{fit:4.9,filmClassic:true}})
  ];
  const news=row("news",{category:"News",title:"RTÉ News: Nine O'Clock",channel:"rte-one",market:"IE",end:day+"T21:35:00Z",editorial:null});
  const darts=row("darts",{category:"Sport",title:"Live World Darts Championship",competition:"World Darts Championship",sportKind:"live-labelled-event",channel:"sky-sports-darts",start:day+"T19:00:00Z",end:day+"T23:00:00Z",editorial:{fit:5,priorityDarts:true}});
  const raw=row("raw",{category:"Sport",title:"WWE Raw: John Cena Classic",competition:"WWE",following:"WWE",source:"verified",market:"IE",channel:null,platform:"Netflix",access:"subscription",date:next,start:next+"T01:00:00Z",end:null,sportKind:"live-event",broadcast:"Live",eventId:"wwe:john-cena-classic-2026",significance:5,editorial:{fit:5}});
  const base=[...films,news],all=[...base,darts,raw];
  const picks=(rows,p=prefs)=>eveningEditorial(rows,day,now,p).viewing.map(i=>i.id);
  assert.deepEqual(picks(all),["darts","news","once","clock","raw"]); // V358 owner-reviewed film preference
  assert.ok(picks(all,makePreferences({saved:["bring"]})).includes("bring"));
  assert.ok(!picks(all,makePreferences({hidden:["once"]})).includes("once"));
  assert.ok(picks(all.filter(i=>i.id!=="once")).includes("bring"));
  // The same evidence must work independently of the actual film titles or input order.
  const renamed=all.map(i=>i.id==="once"?{...i,title:"Acclaimed example A"}:i.id==="bring"?{...i,title:"Acclaimed example B"}:i);
  assert.deepEqual(picks(renamed),picks(all));
  assert.deepEqual(picks([...renamed].reverse()),picks(all));
  const noEvidence=renamed.map(i=>i.id==="once"?{...i,editorial:{fit:4.7,filmTier:"acclaimed",academyAwardNominations:10}}:i);
  assert.deepEqual(picks(noEvidence),picks(noEvidence.map(i=>i.id==="once"?{...i,editorial:{fit:4.7,filmTier:"acclaimed"}}:i)));
  const ended=renamed.map(i=>i.id==="once"?{...i,start:day+"T18:00:00Z",end:day+"T20:00:00Z"}:i);
  assert.ok(!picks(ended).includes("once"));
  assert.ok(picks(base).includes("bob")); // not a blanket film ban
  assert.ok(flattened(editorialEdition(all,day,now,prefs,true)).some(i=>i.id==="bob"));
  assert.ok(overnightWrestling(all,day,now,prefs).some(i=>i.id==="raw"));
  for(const changed of [{broadcast:"Replay"},{stale:true},{status:"announced"}]) {
    assert.ok(!picks([...base,{...darts,...changed},raw]).includes("darts"));
    assert.ok(!picks([...base,darts,{...raw,...changed}]).includes("raw"));
  }
  assert.ok(!picks([...base,{...raw,significance:1}]).includes("raw"));
  assert.ok(!picks([...base,{...raw,source:"sky-epg-authorised"}]).includes("raw"));
  assert.ok(!picks(all,makePreferences({hidden:["raw","darts"]})).some(i=>i==="raw"||i==="darts"));
  assert.ok(picks(all,makePreferences({saved:["bob"]})).includes("bob"));
  const afternoon={...darts,id:"afternoon",start:day+"T15:00:00Z",end:day+"T22:00:00Z"};
  assert.ok(!picks([...base,afternoon,raw]).includes("afternoon"));
  assert.ok(picks([...base,darts,afternoon,raw]).filter(i=>["darts","afternoon"].includes(i)).length===1);
});

test("V356 bounded calendar caches preserve absolute timestamps, Irish DST and mutable dates",()=>{
  const dateFmt=new Intl.DateTimeFormat("sv-SE",{timeZone:"Europe/Dublin",year:"numeric",month:"2-digit",day:"2-digit"});
  const timeFmt=new Intl.DateTimeFormat("en-IE",{timeZone:"Europe/Dublin",hour:"2-digit",minute:"2-digit",hourCycle:"h23"});
  const instants=["2026-03-29T00:59:00Z","2026-03-29T01:00:00Z","2026-06-01T23:30:00Z",
    "2026-10-25T00:59:00Z","2026-10-25T01:00:00Z","2026-12-14T20:50:00+02:00","2026-12-14T20:50:00"];
  for(let n=0;n<3;n++) for(const value of instants) {
    for(const input of [value,Date.parse(value),new Date(value)]) {
      assert.equal(irelandDate(input),dateFmt.format(new Date(input)));
      assert.equal(localTime(input),timeFmt.format(new Date(input)));
    }
  }
  const moving=new Date(instants[0]);
  assert.equal(localTime(moving),"00:59");moving.setTime(Date.parse(instants[1]));
  assert.equal(localTime(moving),"02:00");
  for(let n=0;n<2;n++) {
    assert.equal(validDate("2028-02-29"),true);
    assert.equal(validDate("2026-02-29"),false);
    assert.equal(validDate("2026-13-01"),false);
    assert.throws(()=>irelandDate("not-a-date"),RangeError);
    assert.equal(localTime(null),"TBC");
  }
  // Exercise cache turnover without relying on wall-clock timing in CI.
  for(let n=0;n<16400;n++) {
    const value=Date.UTC(2026,0,1)+n*60000;
    assert.equal(localTime(value),timeFmt.format(new Date(value)));
  }
  assert.equal(localTime(instants[1]),"02:00");
});
test("V356 ranking memoization is scoped to one edition and recomputes after clock or preference changes",()=>{
  const day="2026-12-14", now=new Date(day+"T19:00:00Z");
  const base={date:day,verifiedAt:day+"T18:00:00Z",start:day+"T20:00:00Z",end:day+"T22:00:00Z",channel:"film4"};
  const a=pickRow("a",{...base,editorial:{fit:5,filmClassic:true}});
  const b=pickRow("b",{...base,start:day+"T22:00:00Z",end:"2026-12-15T00:00:00Z",editorial:{fit:4.7,filmTier:"acclaimed"}});
  const rows=[a,b];
  assert.equal(editorialEdition(rows,day,now,makePreferences()).lead.id,"a");
  assert.equal(editorialEdition(rows,day,now,makePreferences({saved:["b"]})).lead.id,"b");
  assert.equal(editorialEdition(rows,day,new Date(day+"T22:01:00Z"),makePreferences()).lead.id,"b");
  assert.equal(editorialEdition(rows,day,now,makePreferences()).lead.id,"a");
});


test("V360 weekday evening soaps remain visible without inventing first-run evidence",()=>{
  const day="2026-12-15",now=new Date("2026-12-14T21:40:00Z"),prefs=makePreferences();
  const soaps=[["EastEnders","bbc-one"],["Emmerdale","itv1"],["Coronation Street","itv1"]].map(([title,channel],n)=>pickRow("v360-soap-"+n,{title,channel,date:day,category:"Soaps",source:"sky-epg-authorised",market:"GB",verifiedAt:"2026-12-14T21:00:00Z",start:day+"T19:30:00Z",end:day+"T20:00:00Z",editorial:null,following:null,broadcast:undefined,providerNewFlag:undefined,originalDate:undefined}));
  for(const soap of soaps){
    assert.ok(personalRelevant(soap,prefs));
    assert.ok(flattened(editorialEdition([soap],day,now,prefs,true)).some(i=>i.id===soap.id));
    assert.ok(!firstRunSoap(soap));assert.ok(!regularSoap(soap));
    assert.deepEqual(eveningEditorial([soap],day,now,prefs).viewing,[]);
    for(const changes of [{providerNewFlag:false},{broadcast:"Repeat"},{originalDate:"2026-12-14"},{start:day+"T13:00:00Z"}]){
      const repeat={...soap,...changes};assert.ok(!personalRelevant(repeat,prefs));
      assert.deepEqual(flattened(editorialEdition([repeat],day,now,prefs,true)),[]);
    }
    assert.deepEqual(flattened(editorialEdition([soap],day,now,makePreferences({unfollowed:[soap.title]}),true)),[]);
  }
  assert.deepEqual(flattened(editorialEdition([{...soaps[0],channel:"bbc-one-ni"},{...soaps[2],channel:"utv"}],day,now,prefs,true)),[]);
});

test("V360 routine lunchtime news stays in the edition but not the headline shortlist",()=>{
  const day="2026-12-15",now=new Date("2026-12-14T21:40:00Z"),prefs=makePreferences();
  const base={date:day,verifiedAt:"2026-12-14T21:00:00Z",source:"sky-epg-authorised",market:"GB",editorial:null,following:null};
  const lunch=pickRow("lunch-v360",{...base,title:"5 News at Lunchtime",channel:"5",category:"News",start:day+"T12:30:00Z",end:day+"T13:00:00Z"});
  const evening=pickRow("evening-v360",{...base,title:"5 News with Dan Walker",channel:"5",category:"News",start:day+"T17:00:00Z",end:day+"T17:30:00Z"});
  const film=pickRow("film-v360",{...base,title:"Acclaimed evening thriller",channel:"film4",start:day+"T21:00:00Z",end:day+"T23:00:00Z",editorial:{fit:4.6,filmTier:"acclaimed"}});
  assert.ok(flattened(editorialEdition([lunch,evening,film],day,now,prefs,true)).some(i=>i.id===lunch.id));
  const picks=eveningEditorial([lunch,evening,film],day,now,prefs).viewing.map(i=>i.id);
  assert.ok(!picks.includes(lunch.id));assert.ok(picks.includes(evening.id));assert.ok(picks.includes(film.id));
  assert.ok(eveningEditorial([lunch],day,now,makePreferences({saved:[lunch.id]})).viewing.some(i=>i.id===lunch.id));
});


test("V362 daily mainstream cinema remains available when the weekly pool omits it",()=>{
  const day="2026-12-15",now=new Date("2026-12-14T22:00:00Z"),prefs=makePreferences();
  const base={date:day,verifiedAt:"2026-12-14T22:00:00Z",source:"sky-epg-authorised",market:"GB"};
  const film=pickRow("v362-cinema",{...base,title:"Acclaimed example",category:"Films",channel:"film4",start:day+"T21:00:00Z",end:day+"T23:00:00Z",editorial:{fit:4.7,filmTier:"acclaimed"}});
  assert.ok(eveningEditorial([],day,now,prefs,[film]).viewing.some(i=>i.id===film.id));
  assert.deepEqual(eveningEditorial([],day,now,makePreferences({hidden:[film.id]}),[film]).viewing,[]);
  assert.deepEqual(eveningEditorial([],day,now,prefs,[{...film,editorial:{fit:3.6}}]).viewing,[]);
  assert.deepEqual(eveningEditorial([],day,new Date(day+"T23:30:00Z"),prefs,[film]).viewing,[]);
});


test("V363 dated editorial evidence is independent of the refreshed schedule and never rolls forward",()=>{
  const now=new Date("2026-12-14T22:15:00Z");
  const row={title:"EastEnders",category:"Soaps",channel:"bbc-one",start:"2026-12-15T19:30:00Z",broadcast:"New",originalDate:"2026-12-15",verifiedAt:"2026-12-14T22:00:00Z",url:"https://example.test/dated-guide"};
  const key=datedSoapKey(row);
  assert.ok(key);
  assert.deepEqual(datedSoapExpectations([row,row],now),[key]);
  assert.equal(datedSoapKey({...row,channel:"bbc-one-ni"}),null);
  assert.equal(datedSoapKey({...row,providerNewFlag:false}),null);
  assert.notEqual(datedSoapKey({...row,start:"2026-12-15T20:00:00Z"}),key);
  assert.deepEqual(datedSoapExpectations([{...row,originalDate:undefined}],now),[]);
  assert.deepEqual(datedSoapExpectations([{...row,url:undefined}],now),[]);
  assert.deepEqual(datedSoapExpectations([{...row,verifiedAt:"2026-12-10T12:00:00Z"}],now),[]);
  assert.deepEqual(datedSoapExpectations([row],new Date("2026-12-16T00:01:00Z")),[]);
});


test("V364 stage-local editorial checks cannot borrow proof from another card or projection",()=>{
  const required=new Set(["soap:eastenders","dated-soap:eastenders:bbc-one:2026-12-15T19:30:00.000Z","darts:evening"]);
  const common=[...required];
  const magazine=stageKeyMap([{id:"same",keys:[common[0],common[1]]},{id:"same",keys:[common[2]]}],i=>i.keys);
  const timeline=stageKeyMap([{id:"same",keys:[common[0],common[2]]}],i=>i.keys);
  assert.deepEqual(missingStageKeys(required,magazine),[]);
  assert.deepEqual(missingStageKeys(required,timeline),[common[1]]);
  assert.deepEqual(missingStageKeys(required,magazine,["not-rendered"]),common);
  assert.deepEqual(missingStageKeys(required,timeline,["same"]),[common[1]]);
});
test("V364 dated source contract uses Irish civil date for midnight-crossing schedules",()=>{
  const row={title:"EastEnders",category:"Soaps",channel:"bbc-one",start:"2027-06-22T23:30:00Z",broadcast:"New",originalDate:"2027-06-23",verifiedAt:"2027-06-22T20:00:00Z",url:"https://example.test/dated-guide"};
  const keys=datedSoapExpectations([row],new Date("2027-06-22T21:00:00Z"));
  assert.equal(keys.length,1);
  assert.deepEqual(datedSoapKeysForDay(keys,"2027-06-22"),[]);
  assert.deepEqual(datedSoapKeysForDay(keys,"2027-06-23"),keys);
});


test("V366 protects new BBC One magazine episodes and original RTÉ Fair City",()=>{
  const prefs=makePreferences();
  const raw=pickRow("one-show",{title:"The One Show",category:"TV",channel:"bbc-one",source:"verified",
    broadcast:"New",originalDate:editionDay,editorial:null});
  const decorate=(row,p=prefs)=>({...row,following:followMatch(row,profile,p),editorial:editorialMatch(row,profile,p,{})});
  const show=decorate(raw);
  assert.equal(show.following,"The One Show");
  assert.ok(datedProgrammeKey(show).startsWith("dated-tv:the one show:bbc-one:"));
  assert.equal(datedProgrammeKey({...show,providerNewFlag:false}),null);
  assert.ok(personalRelevant(show,prefs));
  const network={...show,programmeId:"sky:one-show-episode"};
  const regional={...network,id:"regional-one-show",channel:"bbc-one-ni",source:"sky-epg-authorised",providerNewFlag:false,broadcast:null,originalDate:null};
  for(const rows of [[regional,network],[network,regional]]){
    const timeline=curatedBroadcasts(rows,prefs,editionNow).filter(i=>personalRelevant(i,prefs));
    assert.deepEqual(timeline.map(i=>i.id),[network.id]);
  }
  assert.ok(flattened(editorialEdition([show],editionDay,editionNow,prefs,true)).some(x=>x.id===show.id));
  assert.ok(!eveningEditorial([show],editionDay,editionNow,prefs).viewing.some(x=>x.id===show.id));
  for(const changes of [{channel:"bbc-two"},{providerNewFlag:false},{broadcast:"Repeat"},{originalDate:"2026-12-10"},{broadcast:null,originalDate:null}]){
    const row=decorate({...raw,...changes});
    assert.equal(personalRelevant(row,prefs),false);
    assert.ok(!flattened(editorialEdition([row],editionDay,editionNow,prefs,true)).some(x=>x.id===row.id));
  }
  assert.equal(personalRelevant(show,makePreferences({unfollowed:["The One Show"]})),false);
  const fair=decorate(pickRow("fair-city",{title:"Fair City",category:"Soaps",channel:"rte-one",source:"verified",
    broadcast:"New",originalDate:editionDay,editorial:null}));
  assert.ok(personalRelevant(fair,prefs));
  assert.ok(flattened(editorialEdition([fair],editionDay,editionNow,prefs,true)).some(x=>x.id===fair.id));
  assert.ok(!eveningEditorial([fair],editionDay,editionNow,prefs).viewing.some(x=>x.id===fair.id));
  assert.ok(datedSoapKey(fair).startsWith("dated-soap:fair city:rte-one:"));
  assert.equal(datedSoapKey({...fair,channel:"rte2"}),null);
  assert.deepEqual(curatedBroadcasts([{...fair,channel:"rte2"}],prefs,editionNow),[]);
});

test("Raiders is an owner-reviewed modern classic without forcing an overview place",async()=>{
  const catalogue=Object.fromEntries(Object.entries(JSON.parse(await readFile(new URL("../site/data/editorial.json",import.meta.url),"utf8"))).map(([k,v])=>[normalize(k),v]));
  const row=pickRow("raiders-greats",{title:"Raiders Of The Lost Ark",category:"Films",channel:"sky-cinema-greats",market:"IE",access:"additional subscription",source:"sky-epg-authorised",start:editionDay+"T21:00:00Z",end:editionDay+"T23:00:00Z"});
  row.editorial=editorialMatch(row,profile,preferences,catalogue);
  assert.equal(row.editorial.modernClassic,true);
  assert.ok(personalRelevant(row,preferences));
  const edition=editorialEdition([row],editionDay,editionNow,preferences);
  assert.ok([edition.lead,...edition.sections.flatMap(s=>s.items)].filter(Boolean).some(i=>i.id===row.id));
  assert.notEqual(row.editorial.overviewPriority,true);
  assert.equal(personalRelevant(row,makePreferences({accessOnly:true,availableChannels:[]})),false);
  assert.equal(personalRelevant({...row,stale:true},preferences),false);
  assert.equal(editorialMatch({...row,releaseYear:2000},profile,preferences,catalogue),null);
});

test("V369 Arthur Christmas is occasional seasonal mainstream cinema, not repeated specialist promotion",async()=>{
  const catalogue=Object.fromEntries(Object.entries(JSON.parse(await readFile(new URL("../site/data/editorial.json",import.meta.url),"utf8"))).map(([k,v])=>[normalize(k),v]));
  const row=pickRow("arthur369",{title:"Arthur Christmas",channel:"sky-cinema-christmas",access:"additional subscription",source:"sky-epg-authorised"});
  const match=(i,prefs=preferences)=>editorialMatch(i,profile,prefs,catalogue);
  assert.equal(match(row),null);
  const main={...row,id:"arthur-main",channel:"channel-4",access:"provider-dependent"};
  const e=match(main);
  assert.equal(e.forYouOnly,true);
  assert.equal(e.fit,3.6);
  assert.ok(personalRelevant({...main,editorial:e},preferences));
  assert.ok(flattened(edition([{...main,editorial:e}])).some(i=>i.id===main.id));
  assert.equal(edition([{...main,editorial:e}]).lead,null);
  assert.equal(eveningEditorial([{...main,editorial:e}],editionDay,editionNow,preferences).viewing.length,0);
  assert.equal(match({...main,date:"2026-07-11",start:"2026-07-11T20:00:00Z"}),null);
  assert.equal(match({...main,releaseYear:2000}),null);
  assert.ok(match(row,makePreferences({saved:[row.id]})));
  assert.equal(match(row,makePreferences({favouriteFilms:["Arthur Christmas"]})).personalFavourite,true);
  assert.equal(match({...row,title:"Raiders of the Lost Ark",releaseYear:1981}).modernClassic,true);
});

test("V370 indexed follows preserve preference order, aliases and opt-outs",()=>{
  for(const prefs of [preferences,makePreferences({priorityFollows:["NFL","Eagles"],extraFollows:["Eagles"]}),
      makePreferences({unfollowed:["NFL","5 News","EastEnders"]})]) {
    const match=followMatcher(profile,prefs);
    for(const item of [{category:"Sport",title:"Live NFL",competition:"NFL",teams:["Eagles","Dallas Cowboys"]},
        {category:"News",channel:"5",title:"5 News at 5"}, {category:"Soaps",title:"New: EastEnders"},
        {category:"TV",title:"The One Show"}]) assert.equal(match(item),followMatch(item,profile,prefs));
  }
});

test("V370 Channel 5 weekend bulletin keeps the actual outlet slot and respects opt-out",()=>{
  const now=new Date("2026-12-19T15:00:00Z");
  const row=canonicalEditorialItem(pickRow("weekend",{title:"5 News Weekend",category:"TV",channel:"5",
    date:"2026-12-19",source:"sky-epg-authorised",start:"2026-12-19T18:40:00Z",end:"2026-12-19T18:45:00Z"}));
  assert.equal(row.category,"News");
  const other={...row,id:"estimate",source:"tvmaze-gb",start:"2026-12-19T19:25:00Z",end:"2026-12-19T19:30:00Z"};
  assert.deepEqual(curatedBroadcasts([other,row],preferences,now).map(i=>i.id),[row.id]);
  assert.ok(personalRelevant(row,preferences));
  assert.ok(!personalRelevant(row,makePreferences({unfollowed:["5 News"]})));
  assert.ok(!personalRelevant({...row,channel:"bbc-one"},preferences));
});

test("V370 live contract survives missing inputs, rejects substitutes and reports expiry",()=>{
  const day="2026-12-22", now=new Date("2026-12-16T12:00Z");
  const raw={title:"WWE Raw",eventId:"wwe:raw-2026-12-21",market:"IE",competition:"WWE",
    category:"Sport",broadcast:"Live",platform:"Netflix",start:day+"T00:00:00Z",
    url:"https://example.test/dated",rightsUrl:"https://example.test/ie",verifiedAt:now.toISOString()};
  const {live}=evidenceForDay([raw],day,now);
  assert.deepEqual([...live],[wrestlingKey(raw)]);
  assert.deepEqual(missingStageKeys(live,{}),[wrestlingKey(raw)]);
  for(const change of [{start:day+"T01:00Z"},{broadcast:"Delayed coverage"},{market:"GB"},
      {status:"cancelled"},{platform:"Other service"},{eventId:"other"},{rightsUrl:null}]) {
    assert.ok(!live.has(wrestlingKey({...raw,...change})));
  }
  assert.equal(evidenceForDay([raw],"2026-12-21",now).live.size,0);
  const old=evidenceForDay([raw],day,new Date("2026-12-18T12:00Z"));
  assert.equal(old.live.size,0);
  assert.equal(old.expired.length,1);
});

test("V378 expiring dated originals cannot silently leave the current-day acceptance contract",()=>{
  const base={broadcast:"New",originalDate:"2026-12-17",verifiedAt:"2026-12-15T22:08:00Z",url:"https://example.test/dated"};
  const show={...base,title:"The One Show",category:"TV",channel:"bbc-one",start:"2026-12-17T19:00:00Z"};
  const soap={...base,title:"Fair City",category:"Soaps",channel:"rte-one",start:"2026-12-17T20:00:00Z"};
  const rows=[show,soap], keys=rows.map(datedProgrammeKey);
  const before=new Date("2026-12-17T09:59:01Z"), after=new Date("2026-12-17T11:10:10Z");
  assert.deepEqual(datedSoapExpectations(rows,before,datedProgrammeKey),keys);
  assert.deepEqual(datedSoapExpectations(rows,after,datedProgrammeKey),[]);
  assert.deepEqual(datedProgrammeReviewKeys(rows,before),keys);
  assert.deepEqual(datedProgrammeReviewKeys(rows,after),keys);
  assert.deepEqual(datedProgrammeReviewKeys(rows.map(r=>({...r,verifiedAt:"2026-12-17T11:09:00Z"})),after),[]);
  assert.deepEqual(datedProgrammeReviewKeys(rows.map(r=>({...r,providerNewFlag:false})),after),[]);
  assert.deepEqual(datedProgrammeReviewKeys(rows,new Date("2026-12-17T21:00:00Z")),[]);
  assert.deepEqual(datedProgrammeReviewKeys(rows,new Date("2026-12-18T09:00:00Z")),[]);
  assert.equal(datedReviewDeadline(show,after).toISOString(),"2026-12-17T15:10:10.000Z");
});

test("V379 future dated originals remain reviewable through the seven-day horizon",()=>{
  const now=new Date("2026-12-18T23:35:00Z");
  const row={title:"Fair City",category:"Soaps",channel:"rte-one",start:"2026-12-20T20:00:00Z",
    broadcast:"New",originalDate:"2026-12-20",verifiedAt:"2026-12-17T11:19:44Z",url:"https://example.test/dated"};
  const k=datedProgrammeKey(row);
  assert.deepEqual(datedSoapExpectations([row],now,datedProgrammeKey),[]);
  assert.deepEqual(datedProgrammeReviewKeys([row],now),[k]);
  assert.deepEqual(datedSoapKeysForDay(datedProgrammeReviewKeys([row],now),"2026-12-20"),[k]);
  assert.deepEqual(datedProgrammeReviewKeys([{...row,verifiedAt:"2026-12-18T23:30:00Z"}],now),[]);
  assert.deepEqual(datedProgrammeReviewKeys([{...row,start:"2026-12-25T20:00:00Z",originalDate:"2026-12-25"}],now),[]);
  assert.deepEqual(datedProgrammeReviewKeys([{...row,broadcast:"Repeat"}],now),[]);
});

test("V380 platform-only events remain explicit expiry obligations rather than silent omissions",()=>{
  const day="2026-12-20";
  const event={title:"AEW Worlds End",category:"Sport",market:"IE",competition:"AEW",platform:"MyAEW",
    eventId:"aew:worlds-end-2026",broadcast:"Live",start:day+"T00:00:00Z",
    verifiedAt:"2026-12-17T12:44:22Z",url:"https://example.test/event",rightsUrl:"https://example.test/rights"};
  const first=eventEvidenceReview([event],day,new Date("2026-12-17T12:45:00Z"))[0];
  assert.ok(first.expiresBeforeAiring);
  assert.equal(first.due,false);
  assert.equal(first.liveKey,wrestlingKey(event));
  const expired=eventEvidenceReview([event],day,new Date("2026-12-19T23:00:00Z"))[0];
  assert.equal(expired.due,true);
  assert.equal(expired.stale,true);
  assert.equal(expired.liveKey,first.liveKey);
  const onAir=eventEvidenceReview([event],day,new Date(day+"T01:00:00Z"))[0];
  assert.equal(onAir.due,true);
  assert.deepEqual(eventEvidenceReview([event],day,new Date(day+"T03:01:00Z")),[]);
  for(const change of [{market:"GB"},{rightsUrl:undefined},{status:"cancelled"},{broadcast:"Repeat"}])
    assert.equal(specialEvidenceKey({...event,...change}),null);
  const scheduled={...event,broadcast:"Scheduled coverage"};
  const review=eventEvidenceReview([scheduled],day,new Date("2026-12-19T23:00:00Z"))[0];
  assert.equal(review.requiresPersonal,false);
  assert.equal(review.liveKey,null);
  assert.equal(review.due,true);
  assert.notEqual(specialEvidenceKey(scheduled),specialEvidenceKey(event));
});
test("V380 dated special evidence retains exact date, outlet and significance",()=>{
  const day="2026-12-19";
  const special={title:"RTÉ Sport Awards 2026",category:"TV",channel:"rte-one",significance:4,
    broadcast:"Live",start:day+"T20:05:00Z",end:day+"T22:00:00Z",
    verifiedAt:"2026-12-17T12:44:22Z",url:"https://example.test/award"};
  const review=eventEvidenceReview([special],day,new Date(day+"T19:00:00Z"))[0];
  assert.equal(review.requiresPersonal,true);
  assert.equal(review.due,true);
  assert.equal(review.key,specialEvidenceKey(special));
  assert.notEqual(specialEvidenceKey({...special,channel:"rte2"}),review.key);
  assert.equal(specialEvidenceKey({...special,significance:3}),null);
  assert.deepEqual(eventEvidenceReview([special],day,new Date(day+"T22:00:00Z")),[]);
});

test("V380 significant verified flagship retains magazine visibility outside ordinary TV capacity",()=>{
  const prefs=makePreferences();
  const raw=pickRow("awards",{category:"TV",title:"RTÉ Sport Awards 2026",source:"verified",
    significance:4,broadcast:"Live",editorial:null});
  const award={...raw,following:followMatch(raw,profile,prefs),editorial:editorialMatch(raw,profile,prefs,{})};
  assert.ok(award.editorial?.regularMagazine);
  const competitors=Array.from({length:5},(_,i)=>pickRow("competing-tv-"+i,{category:"TV",
    editorial:{fit:5,personalFavourite:true},following:"Synthetic favourite"}));
  const before=flattened(edition(competitors)).map(i=>i.id);
  const after=flattened(edition([...competitors,award])).map(i=>i.id);
  assert.ok(after.includes(award.id));
  assert.deepEqual(after.filter(id=>id!==award.id),before);
  for(const change of [{source:"sky-epg-authorised"},{significance:3},{broadcast:"Repeat"}])
    assert.ok(!editorialMatch({...raw,...change},profile,prefs,{})?.regularMagazine);
  assert.ok(!flattened(edition([...competitors,award],{hidden:[award.id]})).some(i=>i.id===award.id));
});

test("V381 shared daily screening projection retains one evidenced work and never changes raw listings",()=>{
  const base=pickRow("early-film",{title:"Example Film (2006)",source:"sky-epg-authorised",programmeId:"sky:one",
    releaseYear:2006,start:editionDay+"T20:00:00Z",end:editionDay+"T22:00:00Z",editorial:{fit:4.7,filmTier:"acclaimed",year:2006}});
  const laterFilm={...base,id:"late-film",title:"Example Film",programmeId:"sky:two",channel:"film4",
    start:editionDay+"T22:40:00Z",end:shift(editionDay,1)+"T00:40:00Z"};
  const remake={...base,id:"remake-film",title:"Example Film (2020)",releaseYear:2020,programmeId:"sky:three",
    editorial:{fit:4.7,filmTier:"acclaimed",year:2020}};
  const tomorrow={...laterFilm,id:"tomorrow-film",date:shift(editionDay,1),start:shift(editionDay,1)+"T20:00:00Z",end:shift(editionDay,1)+"T22:00:00Z"};
  const rows=[laterFilm,base,remake,tomorrow];
  const prefs=makePreferences();
  const ids=p=>preferredDailyFilms(rows,p,editionNow).map(i=>i.id).sort();
  assert.deepEqual(ids(prefs),["early-film","remake-film","tomorrow-film"]);
  assert.deepEqual(ids(makePreferences({saved:["late-film"]})),["late-film","remake-film","tomorrow-film"]);
  assert.deepEqual(ids(makePreferences({hidden:["early-film"]})),["early-film","late-film","remake-film","tomorrow-film"]); // hidden row is subsequently excluded by the existing personal filter
  const projected=preferredDailyFilms(rows,prefs,editionNow);
  assert.equal(rows.length,4);
  assert.deepEqual(curatedBroadcasts(rows,prefs,editionNow).map(i=>i.id).sort(),rows.map(i=>i.id).sort());
  const picks=flattened(editorialEdition(projected,editionDay,editionNow,prefs,true));
  assert.ok(picks.some(i=>i.id==="early-film"));
  assert.ok(!picks.some(i=>i.id==="late-film"));
  assert.ok(!eveningEditorial(promotionPool(projected,editionNow,prefs),editionDay,editionNow,prefs,projected).viewing.some(i=>i.id==="late-film"));
  const groups=dailyFilmGroups(rows,prefs,editionNow);
  assert.deepEqual([...suppressedDailyFilms(groups,prefs,later(editionDay+"T22:10:00Z"))],["early-film"]);
  assert.deepEqual(preferredDailyFilms([...rows].reverse(),prefs,editionNow).map(i=>i.id).sort(),ids(prefs));
});
test("V381 distinct or ambiguous film identities are not merged",()=>{
  const a=pickRow("a",{title:"Same title",programmeId:"sky:one",releaseYear:2006,imdbId:"tt0000001",editorial:{fit:4.5,year:2006}});
  const b={...a,id:"b",programmeId:"sky:two",imdbId:"tt0000002"};
  const ambiguous={...a,id:"ambiguous",imdbId:undefined};
  assert.equal(dailyFilmGroups([a,b,ambiguous],preferences,editionNow).length,0);
  const unknown={...a,releaseYear:undefined,editorial:{fit:4.5},imdbId:undefined};
  assert.equal(dailyFilmGroups([unknown,{...unknown,id:"other",programmeId:"sky:two"}],preferences,editionNow).length,0);
  const duplicate={...a,id:"same",programmeId:"sky:two",imdbId:undefined};
  assert.equal(dailyFilmGroups([a,duplicate],preferences,editionNow).length,1);
  assert.equal(dailyFilmGroups([a,{...duplicate,stale:true}],preferences,editionNow).length,0);
});

test("V389 midnight Raw stays elapsed at 11:22 without a fabricated duration or live state",()=>{
  const now=new Date("2026-12-22T11:22Z");
  const raw=Object.freeze(pickRow("raw",{title:"WWE Raw",competition:"WWE",category:"Sport",
    source:"verified",start:"2026-12-22T00:00Z",verifiedAt:"2026-12-21T16:08:30Z",
    date:"2026-12-22",end:null,endConfidence:null,sportKind:"live-event",broadcast:"Live"}));
  assert.equal(timeLabel(raw,now),"Start passed · end unknown");
  assert.equal(completedProgramme(raw,now),false);
  assert.equal(remainingTime(raw,now),"");
  assert.equal(liveSportRemaining(raw,now),false);
});

test("V389 a distant overnight seasonal cover yields only to a comparable eligible classic",()=>{
  const date="2026-12-25", now=new Date("2026-12-22T11:22Z");
  const film=(id,title,time,seasonal=true)=>pickRow(id,{date,title,start:date+"T"+time+"Z",
    end:null,verifiedAt:now.toISOString(),editorial:{filmClassic:true,seasonal,fit:4.9}});
  const early=film("early","It's A Wonderful Life","01:50");
  const later=film("later","White Christmas","13:00");
  const other=film("other","Some Like It Hot","13:30",false);
  const projected=(rows,prefs={},clock=now)=>editorialEdition(rows,date,clock,makePreferences(prefs),true);
  const result=projected([early,other,later]);
  assert.equal(result.lead.id,"later");
  assert.ok(flattened(result).some(i=>i.id==="early"));
  assert.equal(projected([early,other]).lead.id,"other");
  assert.equal(projected([early,{...later,stale:true}]).lead.id,"early");
  assert.equal(projected([early,later],{saved:["early"]}).lead.id,"early");
  assert.equal(projected([early,later],{hidden:["later"]}).lead.id,"early");
  assert.equal(projected([early,{...later,editorial:{...later.editorial,fit:4.5}}]).lead.id,"early");
  const near=new Date("2026-12-24T23:00Z");
  assert.equal(projected([early,later].map(i=>({...i,verifiedAt:near.toISOString()})),{},near).lead.id,"early");
});

test("the Sunday rugby and darts clash survives three earlier overlaps",async()=>{
  const {viewingClashes}=await import("../site/logic.js");
  const early=Array.from({length:3},(_,n)=>pickRow("early"+n,{channel:"early"+n,
    start:editionDay+"T18:00:00Z",end:editionDay+"T19:00:00Z"}));
  const sport={category:"Sport",sportKind:"live-event",source:"verified"};
  const match=pickRow("match",{...sport,title:"Munster v Leinster",teams:["Munster","Leinster"],
    competition:"United Rugby Championship",channel:"premier-sports-1",start:editionDay+"T19:40:00Z"});
  const darts=pickRow("darts",{...sport,title:"Live World Darts Championship",
    channel:"sky-sports-darts",start:editionDay+"T19:00:00Z",end:editionDay+"T23:00:00Z"});
  const rows=[...early,darts,match];
  assert.equal(clashes(rows,editionNow).length,4);
  const picks=viewingClashes(rows,editionNow);
  assert.equal(picks.length,3);
  assert.deepEqual([picks[0].first.id,picks[0].second.id,picks[0].advice.preferred.id],["darts","match","match"]);
  for(const flags of [{broadcast:"Replay"},{stale:true},{publicationEligible:false},{status:"announced"}])
    assert.equal(viewingClashes([match,{...darts,...flags}],editionNow).length,0);
  for(const prefs of [{hidden:["match"]},{accessOnly:true,excludedChannels:["sky-sports-darts"]}])
    assert.equal(viewingClashes([match,darts],editionNow,makePreferences(prefs)).length,0);
});

test("viewing clashes respect favourites, first runs and verified ways to watch later",async()=>{
  const {viewingClashes}=await import("../site/logic.js");
  const a=pickRow("a",{channel:"a",editorial:{fit:5}});
  const b=pickRow("b",{channel:"b"});
  const c=pickRow("c",{channel:"c"});
  const top=(item,prefs)=>viewingClashes([a,b,item],editionNow,makePreferences(prefs))[0].second.id;
  assert.equal(top(c),"b");
  assert.equal(top(c,{saved:["c"]}),"c");
  assert.equal(top({...c,editorial:{fit:4,personalCinema:true}}),"c");
  assert.equal(top({...c,category:"Soaps",providerNewFlag:true}),"c");
  const alternative={start:editionDay+"T22:30:00Z",outlet:"Film4"};
  for(const option of [{alternatives:[alternative]},
    {source:"verified",catchupUrl:"https://example.test/film",catchupUntil:"2026-12-13T23:00:00Z"}]){
    const pairs=viewingClashes([a,{...b,...option},c],editionNow);
    assert.equal(pairs[0].second.id,"c");
  }
  assert.equal(top({...c,channel:"a"}),"b");
});

test("1 January evening: all 25 elapsed gaps stay in Source health without a reader alert",async()=>{
  const {dayCoverage,editorialCoverageNote}=await import("../site/logic.js");
  const now=new Date("2027-01-01T23:35:10Z");
  const full={status:"complete",checkedAt:"2027-01-01T23:21:52Z",maxAgeHours:12,rows:24};
  const gaps=[1200,2400,4800,1200,600,900,3000,1200,1800,7200,1800,1800,300,21600,
    1800,900,900,1500,3600,3600,3600,3600,3600,3600,3600];
  const checks=Object.fromEntries(Array.from({length:68},(_,i)=>[i,i<25?
    {...full,status:"failed",failureKind:"incomplete day",partialCoverageSeconds:gaps[i]}:full]));
  const coverage=(override={},day="2027-01-01")=>dayCoverage(
    {channelChecks:{[day]:{...checks,0:{...checks[0],...override}}}},day,now);
  const c=coverage();
  assert.equal(c.current,43);
  assert.equal(c.failed,25);
  assert.equal(c.elapsedGaps,25);
  assert.equal(c.state,"partial");
  assert.match(c.message,/43 of 68 known service checks current .*25 failed/);
  assert.equal(editorialCoverageNote(c),"");
  for(const override of [{partialCoverageSeconds:undefined},{partialCoverageSeconds:0},
    {partialCoverageSeconds:21601},{rows:1},{failureKind:"overlapping schedule"},
    {status:"deferred"},{checkedAt:"invalid"},{checkedAt:"2027-01-01T23:50:00Z"},
    {checkedAt:"2027-01-01T17:59:59Z"},{checkedAt:"2027-01-01T18:00:00Z",maxAgeHours:1},
    {maxAgeHours:0}])
    assert.equal(editorialCoverageNote(coverage(override)),"Listings still updating",JSON.stringify(override));
  for(const day of ["2026-12-31","2027-01-02"])
    assert.equal(editorialCoverageNote(coverage({},day)),"Listings still updating");
});

test("evening coverage follows Irish summer time and expires at local midnight",async()=>{
  const {dayCoverage,editorialCoverageNote}=await import("../site/logic.js");
  const full={status:"complete",checkedAt:"2027-06-14T17:00:00Z",maxAgeHours:12,rows:20};
  const gap={...full,status:"failed",failureKind:"incomplete day",partialCoverageSeconds:600};
  const data={channelChecks:{"2027-06-14":{a:full,b:gap,c:gap,d:gap,e:gap,f:gap}}};
  const note=time=>editorialCoverageNote(dayCoverage(data,"2027-06-14",new Date(time)));
  assert.equal(note("2027-06-14T22:59:59Z"),"");
  assert.equal(note("2027-06-14T23:00:00Z"),"Listings still updating");
});

test("the 29 December eight-check gap is flagged, small gaps stay quiet",async()=>{
  const {editorialCoverageNote}=await import("../site/logic.js");
  for(const current of [60,61,62,63])
    assert.equal(editorialCoverageNote({planned:68,current}),"Listings still updating");
  for(const current of [64,66,67,68])
    assert.equal(editorialCoverageNote({planned:68,current}),"");
});

test("V393 reviewed specials and films require the actual channel, date and transmission",()=>{
  const now=new Date("2026-12-24T21:30:00Z");
  const rows=[
    ["Carúil na Nollag","rte-one",24,"18:20","19:20"],
    ["Mortimer & Whitehouse: Gone Christmas Fishing","bbc-two-ni",24,"21:00","22:00"],
    ["A Ghost Story for Christmas: The Bride's Chamber","bbc-two-ni",24,"22:00","22:35"],
    ["The Princess Bride","vm-one",25,"16:30","18:30",1987],
    ["Daniel Saves Christmas","rte-one",25,"21:30","22:00"],
    ["Geantraí na Nollag 2026","tg4",25,"22:00","22:58"],
    ["Gladiator II","rte-one",25,"22:00","23:59",2024],
  ].map(([title,channel,n,start,end,year])=>{
    const date="2026-12-"+n;
    const raw=pickRow(title,{title,channel,date,category:year?"Films":"TV",source:"sky-epg-authorised",
      start:date+"T"+start+":00Z",end:date+"T"+end+":00Z",verifiedAt:"2026-12-24T17:23:10Z",
      providerNewFlag:false,providerNewLabel:false,editorial:null});
    const match=(change,p=preferences)=>editorialMatch({...raw,...change},profile,p,catalogue300);
    const editorial=match({});
    assert.ok(editorial?.reviewedSlot,title);
    assert.ok(!editorial.newFavourite && !editorial.broadcast);
    for(const delta of [{channel:"other"},{source:"unverified"},{broadcast:"Repeat"},{publicationEligible:false},
      {status:"cancelled"},{date:shift(date,1)},{start:date+"T02:30:00Z"},{stale:true},
      {date:shift(date,1),start:shift(date,1)+"T"+start+":00Z"}])
      assert.ok(!match(delta)?.reviewedSlot,title);
    if(year) assert.equal(match({releaseYear:year+1}),null);
    else assert.equal(match({},makePreferences({genres:[]})),null);
    const row={...raw,editorial};
    assert.ok(personalRelevant(row,preferences));
    assert.ok(!personalRelevant(row,makePreferences({hidden:[title]})));
    assert.ok(!personalRelevant(row,makePreferences({accessOnly:true,excludedChannels:[channel]})));
    return row;
  });
  for(const date of ["2026-12-24","2026-12-25"]){
    const cards=flattened(editorialEdition(rows,date,now,preferences,true));
    assert.deepEqual(cards.map(i=>i.id).sort(),rows.filter(i=>i.date===date).map(i=>i.id).sort());
    assert.deepEqual(editorialDiscoveries(cards,now),[]);
    assert.deepEqual(eveningEditorial(rows,date,now,preferences).viewing.map(i=>i.id),
      date==="2026-12-25"?["Gladiator II"]:[]);
  }
});

test("V393 a reviewed live matchup competes once and can lose to stronger picks",()=>{
  const date="2026-12-25", now=new Date("2026-12-24T21:30:00Z");
  const raw=pickRow("heat",{date,category:"Sport",title:"Live NBA: Heat @ Celtics",competition:"NBA",
    teams:["Miami Heat","Boston Celtics"],source:"sky-epg-authorised",channel:"sky-sports-main-event",
    sportKind:"live-labelled-event",verifiedAt:"2026-12-24T17:23:10Z",start:date+"T19:30:00Z",end:date+"T22:00:00Z"});
  const match=(change,p=preferences)=>editorialMatch({...raw,...change},profile,p,catalogue300);
  const game={...raw,following:followMatch(raw,profile,preferences),editorial:match({})};
  assert.ok(game.editorial.reviewedSlot);
  assert.equal(match({broadcast:"Replay"}),null);
  for(const delta of [{teams:["Miami Heat","Other"]},{start:date+"T20:30:00Z"},{channel:"other"}])
    assert.ok(!match(delta)?.reviewedSlot);
  assert.ok(!match({},makePreferences({unfollowed:["Boston Celtics"]}))?.reviewedSlot);
  const rivals=Array.from({length:5},(_,n)=>pickRow("film"+n,{date,verifiedAt:raw.verifiedAt,
    start:date+"T"+(12+n)+":00:00Z",end:date+"T"+(14+n)+":00:00Z",
    editorial:{filmClassic:true,fit:4.9}}));
  const picks=rows=>eveningEditorial([game,...rows],date,now,preferences).viewing;
  assert.equal(picks(rivals).filter(i=>i.id===game.id).length,1);
  assert.equal(picks(rivals.map(i=>({...i,editorial:{...i.editorial,seasonal:true}}))).some(i=>i.id===game.id),false);
  assert.equal(eveningEditorial([game],date,new Date(date+"T22:01:00Z"),preferences).viewing.length,0);
});

test("St Stephen's Day selections stay on their reviewed Irish transmissions",()=>{
  const date="2026-12-26", now=new Date("2026-12-25T13:50:00Z");
  const rows=[
    ["Wicked","rte-one","18:30","21:20",2024],
    ["Wild London with David Attenborough","rte2","20:35","21:40"],
    ["Mission Impossible: Dead Reckoning","rte-one","21:40","00:35",2023],
    ["The Holdovers","rte2","21:40","00:05",2023]
  ].map(([title,channel,start,end,year])=>{
    const raw=pickRow(title,{title,channel,date,category:year?"Films":"TV",source:"sky-epg-authorised",
      start:date+"T"+start+":00Z",end:(end<start?shift(date,1):date)+"T"+end+":00Z",
      verifiedAt:"2026-12-25T13:00:00Z",providerNewFlag:false,providerNewLabel:false,editorial:null});
    const match=(delta,p=preferences)=>editorialMatch({...raw,...delta},profile,p,catalogue300);
    const editorial=match({});
    assert.ok(editorial?.reviewedSlot,title);
    for(const delta of [{channel:"other"},{broadcast:"Repeat"},{publicationEligible:false},
      {status:"cancelled"},{date:shift(date,1),start:shift(date,1)+"T"+start+":00Z"},{stale:true}])
      assert.ok(!match(delta)?.reviewedSlot,title);
    if(year) assert.equal(match({releaseYear:year+1}),null);
    else assert.equal(match({},makePreferences({genres:[]})),null);
    const row={...raw,editorial};
    assert.ok(personalRelevant(row,preferences));
    assert.ok(!personalRelevant(row,makePreferences({hidden:[title]})));
    assert.ok(!personalRelevant(row,makePreferences({accessOnly:true,excludedChannels:[channel]})));
    return row;
  });
  const cards=flattened(editorialEdition(rows,date,now,preferences,true));
  assert.deepEqual(cards.map(i=>i.id).sort(),rows.map(i=>i.id).sort());
  assert.deepEqual(eveningEditorial(rows,date,now,preferences).viewing.map(i=>i.id),["The Holdovers"]);
});

test("A full weekend film section still shows the reviewed transmission without expanding the shortlist",()=>{
  const date="2026-12-26", now=new Date("2026-12-25T13:50:00Z");
  const film=(id,fit)=>pickRow(id,{date,start:date+"T21:40:00Z",end:"2026-12-27T00:35:00Z",
    verifiedAt:"2026-12-25T13:00:00Z",editorial:{fit,filmTier:"major",forYouOnly:true}});
  const busy=Array.from({length:9},(_,i)=>film("ordinary"+i,4.9));
  const last=film("dead-reckoning",3.6);
  const cards=rows=>flattened(editorialEdition(rows,date,now,preferences,true)).map(i=>i.id);
  const baseline=cards([...busy,last]);
  assert.equal(baseline.length,8);
  assert.ok(!baseline.includes(last.id));
  const reviewed={...last,editorial:{...last.editorial,reviewedSlot:{start:last.start,channels:[last.channel]}}};
  assert.deepEqual(cards([...busy,reviewed]),[...baseline,last.id]);
  assert.deepEqual(eveningEditorial([...busy,reviewed],date,now,preferences).viewing,[]);
});

test("V397.7 lets both reviewed Irish specials compete for headlines and preserves the overnight priority",()=>{
  const day="2026-12-31", next=shift(day,1), now=new Date("2026-12-26T13:00:00Z");
  assert.equal(next,"2027-01-01");
  const rows=[
    ["Callan Kicks The Year 2026","rte-one",day,"21:20","21:50"],
    ["The Late Late New Year's Eve Show","rte-one",day,"22:25","00:20"],
    ["The Traitors","bbc-one-ni",next,"20:00","21:05"]
  ].map(([title,channel,date,start,end])=>{
    const raw=pickRow(title,{title,channel,date,category:"TV",source:"sky-epg-authorised",
      start:date+"T"+start+":00Z",end:(end<start?next:date)+"T"+end+":00Z",
      verifiedAt:"2026-12-26T12:50:00Z",maxAgeHours:48,providerNewFlag:false,editorial:null});
    const match=(delta,p=preferences)=>editorialMatch({...raw,...delta},profile,p,catalogue300);
    const editorial=match({});
    assert.ok(editorial?.reviewedSlot,title);
    for(const delta of [{channel:"other"},{broadcast:"Repeat"},{publicationEligible:false},{stale:true},
        {source:"tvmaze-gb"},{status:"cancelled"},{date:shift(date,1),start:shift(date,1)+"T"+start+":00Z"}])
      assert.ok(!match(delta)?.reviewedSlot,title);
    assert.ok(!match({},makePreferences({genres:[]}))?.reviewedSlot);
    assert.ok(!match({},makePreferences({unfollowed:[title]}))?.reviewedSlot);
    const row={...raw,editorial};
    assert.ok(personalRelevant(row,preferences));
    assert.ok(!personalRelevant(row,makePreferences({hidden:[title]})));
    assert.ok(!personalRelevant(row,makePreferences({accessOnly:true,excludedChannels:[channel]})));
    assert.ok(flattened(editorialEdition([row],date,now,preferences,true)).some(i=>i.id===title));
    return row;
  });
  const [callan,late,game]=rows;
  assert.equal(irelandDate(late.end),next);
  assert.ok(!game.editorial.genres.includes("Crime"));
  const london={...game,id:"network",channel:"bbc-one",market:"GB",editorial:null};
  assert.deepEqual(curatedBroadcasts([london,game],preferences,now).filter(i=>personalRelevant(i,preferences)).map(i=>i.id),[game.id]);
  const rivals=Array.from({length:5},(_,k)=>pickRow("daytime"+k,{date:day,start:day+"T"+(12+k)+":00:00Z",
    end:day+"T"+(14+k)+":00:00Z",verifiedAt:late.verifiedAt,editorial:{filmTier:"acclaimed",fit:4.2}}));
  const picks=eveningEditorial([callan,late,...rivals],day,now,preferences).viewing;
  assert.ok(picks.some(i=>i.id===late.id));
  assert.ok(picks.some(i=>i.id===callan.id));
  const film=(id,date,time,fields={})=>pickRow(id,{title:id,date,channel:"sky-cinema-christmas",
    start:date+"T"+time+":00Z",end:next+"T06:30:00Z",verifiedAt:late.verifiedAt,
    editorial:{filmClassic:true,filmTier:"classic",fit:5,seasonal:true,...fields}});
  const white=film("White Christmas",next,"00:00"),heat=film("The Big Heat",next,"04:50",{overviewPriority:true});
  const group=[late,callan,white,heat,film("It's A Wonderful Life",day,"21:45"),
    pickRow("news",{title:"RTÉ News: Six One",date:day,channel:"rte-one",category:"News",
      start:day+"T18:01:00Z",end:day+"T18:30:00Z",verifiedAt:late.verifiedAt,editorial:{fit:5,regularNews:true}})];
  const ids=(items,p=preferences)=>eveningEditorial(items,day,now,p).viewing.map(i=>i.id);
  const shortlist=ids(group);
  assert.ok([callan,late,heat].every(i=>shortlist.includes(i.id)),shortlist.join());
  assert.equal(shortlist.length,5);
  assert.ok(!shortlist.includes(white.id));
  assert.ok(ids(group,makePreferences({saved:[white.id]})).includes(white.id));
  assert.ok(ids(group.filter(i=>i!==callan)).includes(white.id));
  for(const delta of [{stale:true},{publicationEligible:false},{status:"cancelled"}])
    assert.ok(!ids([{...callan,...delta}]).includes(callan.id));
  assert.equal(seasonalPick({category:"Films",title:"White Christmas",date:"2027-01-07"},{filmTier:"classic"}),false);
});

test("V397 reports missing evidence and preserves the actual Irish date of early Raw",async()=>{
  const records=JSON.parse(await readFile(new URL("../guide/launch_announcements.json",import.meta.url),"utf8"));
  const raw=records.find(r=>r.eventId==="wwe:raw-2026-12-28");
  const now=new Date(raw.verifiedAt), day="2026-12-28", next=shift(day,1);
  assert.equal(raw.start,next+"T00:00:00Z");
  assert.ok(wrestlingKey(raw));
  const review=rows=>coverageReviews(day,now,[],[],rows).filter(s=>s.includes("Raw"));
  assert.equal(review([]).length,1);
  assert.equal(review([{...raw,rightsUrl:null}]).length,1);
  for(const delta of [{stale:true},{publicationEligible:false},{verifiedAt:"2026-12-24T11:00:00Z"}])
    assert.equal(review([{...raw,...delta}]).length,1);
  assert.equal(review([{...raw,start:"2026-12-22T00:00:00Z"}]).length,1);
  assert.equal(review(records).length,0);
  assert.equal(review([{...raw,broadcast:"Taped"}]).length,0);
  assert.ok(!wrestlingKey({...raw,broadcast:"Taped"}));
  // Keep the original expiry case independent of later catalogue rechecks.
  const original={...raw,verifiedAt:"2026-12-26T13:17:23Z"};
  const firstCheck=new Date(original.verifiedAt);
  assert.equal(eventEvidenceReview([original],next,firstCheck)[0].expiresBeforeAiring,true);
  assert.equal(eventEvidenceReview([original],next,new Date(firstCheck.valueOf()+37*3600000))[0].stale,true);
  assert.equal(raw.end??null,null);
  assert.equal(eventEvidenceReview([raw],next,now)[0].expiresBeforeAiring,false);
  // Cover the full operational review window without assigning an end time.
  assert.equal(eventEvidenceReview([raw],next,new Date(next+"T02:59:59Z"))[0].stale,false);
  const event=pickRow("early",{...raw,channel:null,date:next,source:"verified",end:null,following:"WWE",sportKind:"live-event"});
  assert.deepEqual(overnightWrestling([event],day,now,preferences).map(x=>x.id),["early"]);
  assert.deepEqual(overnightWrestling([{...event,broadcast:"Replay"}],day,now,preferences),[]);
  assert.equal(coverageReviews(day,now,[],[],records).filter(s=>s.includes("Gold")).length,1);
  const radio={channel:"rte-gold",date:day,status:"confirmed",start:day+"T20:00:00Z",verifiedAt:raw.verifiedAt};
  assert.deepEqual(coverageReviews(day,now,[radio],[],records),[]);
  assert.ok(coverageReviews(day,now,[{...radio,stale:true}],[],records).length);
});

test("V397 flags a rejected evening TG4 episode without promoting the overnight repeat",()=>{
  const now=new Date("2026-12-26T14:00:00Z"),date="2026-12-31";
  const row=pickRow("ros",{title:"Ros na Rún",category:"Soaps",channel:"tg4",date,start:date+"T21:15:00Z",
    end:date+"T21:45:00Z",verifiedAt:now.toISOString(),source:"verified",broadcast:"New",originalDate:date,editorial:null});
  const repeat={...row,date:"2027-01-01",start:"2027-01-01T00:45:00Z",providerNewFlag:false};
  const notes=r=>coverageReviews(date,now,[],[{...r,reason:"explicit repeat flag"}],[]);
  assert.ok(notes(row).some(s=>s.includes("Ros na Rún")));
  assert.deepEqual(notes(repeat),[]);
  assert.ok(datedSoapKey(row));
  assert.equal(datedSoapKey(repeat),null);
  assert.ok(!personalRelevant(repeat,preferences));
  assert.ok(!personalRelevant(row,makePreferences({unfollowed:["Ros na Rún"]})));
  assert.ok(personalRelevant(row,preferences));
  assert.equal(eveningEditorial([row],date,now,preferences).viewing.length,0);
});

test("V397 preserves The Big Heat ahead of Shawshank without overriding hidden or inaccessible screenings",()=>{
  const now=new Date("2026-12-26T13:30:00Z"),day="2026-12-31",next=shift(day,1);
  const movie=(title,date,start,end,channel)=>{
    const row=pickRow(title,{title,date,channel,start:date+"T"+start+":00Z",end:next+"T"+end+":00Z",
      source:"sky-epg-authorised",verifiedAt:now.toISOString(),editorial:null});
    return {...row,editorial:editorialMatch(row,profile,preferences,catalogue300)};
  };
  const heat=movie("The Big Heat",next,"04:50","06:30","sky-cinema-thriller");
  const shaw=movie("The Shawshank Redemption",day,"22:00","00:40","sky-atlantic");
  assert.ok(heat.editorial?.overviewPriority);
  assert.ok(personalRelevant(shaw,preferences));
  const rivals=Array.from({length:4},(_,n)=>pickRow("classic"+n,{date:day,start:day+"T"+(12+n)+":00:00Z",
    end:day+"T"+(14+n)+":00:00Z",verifiedAt:now.toISOString(),editorial:{fit:4.9,filmClassic:true,seasonal:true}}));
  const picks=(p={})=>eveningEditorial([...rivals,shaw,heat],day,now,makePreferences(p)).viewing.map(i=>i.id);
  assert.ok(picks().includes(heat.id));
  assert.ok(!picks().includes(shaw.id));
  assert.ok(picks({hidden:[heat.id]}).includes(shaw.id));
  assert.ok(!picks({accessOnly:true,excludedChannels:[heat.channel]}).includes(heat.id));
});

test("V397 reviewed Vienna simulcast keeps all three source rows and rejects loose matches",()=>{
  const date="2027-01-01", now=new Date("2026-12-26T14:00:00Z");
  const base={date,start:date+"T10:15:00Z",end:date+"T12:45:00Z",category:"TV",verifiedAt:now.toISOString(),source:"sky-epg-authorised"};
  const rte=pickRow("irish",{...base,channel:"rte-one",title:"Vienna Philharmonic's New Year's Concert 2027",
    programmeId:"sky:91d1b9f1-8d9c-44b8-9a28-a194fffa8376"});
  const ni=pickRow("ni",{...base,channel:"bbc-two-ni",title:"New Year's Day Concert: Live from Vienna 2027",
    programmeId:"sky:573e2384-9d0e-4506-8066-663a0edc1eed"});
  const gb=pickRow("network",{...base,channel:"bbc-two",market:"GB",source:"tvmaze-gb",title:"New Year's Day Concert",
    episodeId:"tvmaze:3868408",endConfidence:"estimated"});
  const rows=[gb,ni,rte], group=(items,p={})=>curatedBroadcasts(items,makePreferences(p),now);
  const [card]=group(rows);
  assert.equal(group(rows).length,1);
  assert.equal(card.id,rte.id);
  assert.deepEqual(card.alternatives.map(i=>i.id),["ni","network"]);
  assert.equal(card.alternatives[1].endConfidence,"estimated");
  assert.ok(rows.every(i=>!i.alternatives));
  assert.equal(group(rows,{hidden:["irish"]})[0].id,"ni");
  assert.equal(group(rows,{saved:["network"]})[0].id,"network");
  assert.equal(group(rows,{accessOnly:true,excludedChannels:["bbc-two"]})[0].alternatives.length,1);
  for(const delta of [{episodeId:"tvmaze:other"},{start:date+"T11:00:00Z"},{end:date+"T12:46:00Z"},
      {channel:"bbc-four"},{status:"cancelled"},{broadcast:"Repeat"},{stale:true},{category:"Radio"}])
    assert.equal(group([rte,{...gb,...delta}]).length,2);
});

test("V397.4 requests evidence for The One Show without promoting provider-only repeats",async()=>{
  const day="2027-01-04", start=day+"T19:00:00Z";
  const records=JSON.parse(await readFile(new URL("../guide/editorial_broadcasts.json",import.meta.url),"utf8"));
  const fact=records.find(r=>r.start===start && r.title==="The One Show");
  const now=new Date(fact.verifiedAt);
  const old=pickRow("5c7af59a0f7964f666c0",{category:"TV",channel:"bbc-one",title:fact.title,date:day,
    start,end:fact.end,source:"sky-epg-authorised",providerNewFlag:false,verifiedAt:fact.verifiedAt});
  const notes=rows=>coverageReviews(day,now,rows,[],records).filter(s=>s.includes("One Show"));
  assert.equal(notes([old]).length,1);
  assert.equal(datedProgrammeKey(old),null);
  const reviewed={...old,...fact,source:"verified",providerNewFlag:undefined};
  assert.ok(datedProgrammeKey(reviewed));
  assert.deepEqual(notes([old,reviewed]),[]);
  for(const change of [{stale:true},{channel:"bbc-one-ni"},{start:day+"T10:00:00Z"},{status:"cancelled"}])
    assert.deepEqual(notes([{...old,...change}]),[]);
});

test("V397.5 keeps both New Year’s Smash reviews open without fresh Irish live evidence",()=>{
  for(const [show,us,day,time] of [["Dynamite","2027-01-01","2027-01-01","20:45"],
                                  ["Collision","2027-01-02","2027-01-03","01:00"]]){
    const now=new Date(day+"T00:00:00Z");
    const row={title:"AEW "+show,category:"Sport",market:"IE",competition:"AEW",platform:"MyAEW",
      eventId:"aew:"+show.toLowerCase()+"-"+us,start:day+"T"+time+":00Z",broadcast:"Live",
      verifiedAt:now.toISOString(),url:"https://myaew.com/",rightsUrl:"https://www.allelitewrestling.com/"};
    const notes=(records,date=day)=>coverageReviews(date,now,[],[],records).filter(s=>s.includes(show));
    assert.equal(notes([]).length,1);
    assert.deepEqual(notes([row]),[]);
    assert.deepEqual(notes([],"2027-01-02"),[]);
    for(const change of [{platform:"ITV4"},{market:"US"},{broadcast:"Taped"},{eventId:"aew:other"},
      {start:"2027-01-02T23:15:00Z"},{rightsUrl:""},{stale:true},{verifiedAt:"2026-12-29T12:00:00Z"},
      {verifiedAt:"2027-01-04T00:00:00Z"},{competition:"WWE"},{publicationEligible:false}])
      assert.equal(notes([{...row,...change}]).length,1,JSON.stringify(change));
  }
});

test("V397.6 only uses the reviewed network simulcast when the regional row goes stale",()=>{
  const now=new Date("2026-12-29T22:18:33Z"), date="2027-01-01";
  const network=pickRow("network",{title:"The Traitors",category:"TV",channel:"bbc-one",market:"GB",
    date,start:date+"T20:00:00Z",end:date+"T21:05:00Z",source:"sky-epg-authorised",
    programmeId:"sky:d226384d-808c-4ee7-a40b-ae9032093363",season:5,episodeNumber:1,
    verifiedAt:now.toISOString(),providerNewFlag:false,editorial:null});
  const ni={...network,id:"regional",channel:"bbc-one-ni",market:"IE"};
  const match=(row,p=preferences)=>editorialMatch(row,profile,p,catalogue300);
  const picks=(rows,p=preferences)=>curatedBroadcasts(rows.map(r=>({...r,editorial:match(r,p)})),p,now)
    .filter(r=>personalRelevant(r,p)).map(r=>r.id);
  assert.deepEqual(picks([network,ni]),["regional"]);
  assert.deepEqual(picks([{...ni,stale:true},network]),["network"]);
  assert.deepEqual(picks([network],makePreferences({accessOnly:true,excludedChannels:["bbc-one"]})),[]);
  assert.deepEqual(picks([network],makePreferences({unfollowed:["The Traitors"]})),[]);
  for(const delta of [{episodeNumber:2},{season:4},{programmeId:null},{channel:"bbc-two"},
      {start:date+"T20:05:00Z"},{end:date+"T21:00:00Z"},{stale:true},{broadcast:"Repeat"},
      {source:"tvmaze-gb"},{status:"cancelled"},{publicationEligible:false}])
    assert.ok(!match({...network,...delta})?.reviewedSlot);
});
