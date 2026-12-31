import {
  nowAndNext, currentPersonalChoices, displayTitle, doubleBillLabels, promotionLabel, promotionPool, filmBreaks, personalScreenings, dailyFilmGroups, suppressedDailyFilms, festiveDate, favouriteGaps, newIrishRelease, rugbyEditorialScope, rugbyHighlightPriority,
  currentCredits, accessAllowed, accessLabel, playerLinks, viewingClashes, personalArchivePicks, personalStreamingReleases, canonicalEditorialItem, categories, curatedBroadcasts, curatedRadioPicks, displayDate, editorialEdition, eveningEditorial, overnightWrestling, editorialMatch, editorialReplay, followMatcher, groupStreamingReleases, irelandDate, isStale, liveSportRemaining,
  elapsedLabel, timeLabel, remainingTime, contextualFollows, editorialDiscoveries, seasonalClassic, rankSearchResults, matchesListingSearch, migrateBroadcasts, acceptableSnapshot, singleFlight, freshChannelCounts, premiumWrestling, priorityDarts, localTime, makePreferences, importPreferences, editableTasteLists, isRadioChannel, sportCoverageLabel, monday, normalize, personalRelevant, period, shift, stateOf, validDate, weeklyEditorial, upcomingExceptional, zone, channelCheckState, dayCoverage, editorialCoverageNote,
} from "./logic.js?v=39711";

const paths = {
  star: '<path d="m12 3 2.7 5.5 6.1.9-4.4 4.3 1 6.1L12 17l-5.4 2.8 1-6.1-4.4-4.3 6.1-.9L12 3Z"/>',
  sport: '<circle cx="12" cy="12" r="8"/><path d="m12 8 3.8 2.8-1.5 4.5H9.7l-1.5-4.5L12 8ZM12 4v4m7.6 2.1-3.8.7m1 7.8-2.5-3.3m-7 3.3 2.4-3.3m-5.3-5.2 3.8.7"/>',
  films: '<rect x="3" y="5" width="18" height="14" rx="2"/><path d="M7 5v14m10-14v14M3 9h4m-4 6h4m10-6h4m-4 6h4"/>',
  soaps: '<path d="M6 4h12a3 3 0 0 1 3 3v7a3 3 0 0 1-3 3h-6l-5 4v-4H6a3 3 0 0 1-3-3V7a3 3 0 0 1 3-3Z"/><path d="M8 10h.01m4 0h.01m4 0h.01"/>',
  news: '<rect x="5" y="4" width="15" height="16" rx="2"/><path d="M5 8H2v10a2 2 0 0 0 2 2h3M9 8h7m-7 4h7m-7 4h4"/>',
  tv: '<rect x="3" y="7" width="18" height="13" rx="2"/><path d="m8 3 4 4 4-4"/>',
  streaming: '<circle cx="12" cy="12" r="9"/><path d="m10 8 6 4-6 4V8Z"/>',
  radio: '<path d="M6 12a6 6 0 0 1 12 0v5a2 2 0 0 1-2 2h-1v-6h3m-12 0h3v6H8a2 2 0 0 1-2-2v-5Z"/>',
  grid: '<rect x="4" y="4" width="6" height="6" rx="1"/><rect x="14" y="4" width="6" height="6" rx="1"/><rect x="14" y="14" width="6" height="6" rx="1"/><rect x="4" y="14" width="6" height="6" rx="1"/>',
  bookmark: '<path d="M7 4h10a1 1 0 0 1 1 1v15l-6-4-6 4V5a1 1 0 0 1 1-1Z"/>',
  settings: '<circle cx="12" cy="12" r="3"/><path d="m10 3-.8 2.4-2 .9-2.3-.9-1.7 2.9L4.9 10v2.2l-1.7 1.7 1.7 2.9 2.3-.8 2 .9.8 2.4h3.5l.8-2.4 2-.9 2.3.8 1.7-2.9-1.7-1.7V10l1.7-1.7-1.7-2.9-2.3.9-2-.9L13.5 3Z" transform="translate(.25 .8)"/>',
  search: '<circle cx="10.8" cy="10.8" r="5.8"/><path d="m15 15 4 4"/>',
  chevron: '<path d="m9 6 6 6-6 6"/>',
  left: '<path d="m15 6-6 6 6 6"/>',
  down: '<path d="m6 9 6 6 6-6"/>',
  calendar: '<rect x="4" y="5" width="16" height="15" rx="2"/><path d="M8 3v4m8-4v4M4 10h16"/>',
  clock: '<circle cx="12" cy="12" r="8"/><path d="M12 7v5l3 2"/>',
  external: '<path d="M12 5h7v7m0-7-8 8m5 1v4a1 1 0 0 1-1 1H6a1 1 0 0 1-1-1V9a1 1 0 0 1 1-1h4"/>',
  info: '<circle cx="12" cy="12" r="8"/><path d="M12 11v5m0-8h.01"/>',
  pulse: '<path d="M2 12h5l2-6 4 12 2-6h7"/>',
  check: '<path d="m5 12 4 4L19 6"/>',
  close: '<path d="m6 6 12 12M18 6 6 18"/>',
};

function icon(name, size = 18) {
  return `<svg width="${size}" height="${size}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${paths[name] ?? paths.tv}</svg>`;
}

const views = {"For You": "star", Sport: "sport", Films: "films", Soaps: "soaps", News: "news",
  TV: "tv", Streaming: "streaming", Radio: "radio", "All Listings": "grid"};
const tonal = {Sport: "sky", Films: "amber", Soaps: "rose", News: "blue", TV: "mint", Streaming: "violet", Radio: "sky"};
const sections = ["Overnight", "Morning", "Afternoon", "Early evening", "Prime time", "Late night", "Time to be confirmed"];
const viewTitles = {"For You": "Your Daily Edition", Sport: "Sport on TV", Films: "Films on TV",
  Soaps: "Soaps", News: "News & Current Affairs", TV: "Television & Documentaries", Streaming: "New on Streaming",
  Radio: "Radio & Audio", "All Listings": "All Listings", Settings: "Settings", Watchlist: "Your Watchlist",
  "Source health": "Source Health"};
const utilityViews = ["Settings", "Watchlist", "Source health"];
const plannerView = "Week Planner", searchView = "Search";
viewTitles[plannerView] = "Your Viewing Week";
viewTitles[searchView] = "Search the guide";
const sourceNames = {"sky-epg-authorised":"Sky programme schedule","bbc-rms-authorised":"BBC radio schedule","virgin-authorised":"Virgin Media schedule","tvmaze-ie": "TVmaze Ireland", "tvmaze-gb": "TVmaze UK", "tvmaze-web-ie": "TVmaze Irish web",
  rnz: "Radio New Zealand Limited", virgin: "Virgin Media Television", sportsdb: "TheSportsDB", jolpica: "Jolpica F1", xmltv: "Licensed EPG", verified: "Verified announcement"};
const $ = selector => document.querySelector(selector);
const body = $("#guide-body");
const controls = $("#day-controls");
const embeddedGuide = document.getElementById("embedded-guide");
const portableData = embeddedGuide ? JSON.parse(embeddedGuide.textContent) : null;
const tmdbLogo = "./tmdb-logo.png";
const storageKey = "wot-ie-preferences-v1";
const weekday = new Intl.DateTimeFormat("en-IE", {weekday: "short", timeZone: zone});
const shortDate = new Intl.DateTimeFormat("en-IE", {day: "numeric", month: "short", timeZone: zone});

function escape(value) {
  return String(value ?? "").replace(/[&<>"']/g, character => (
    {"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"}[character]
  ));
}

function safeUrl(value) {
  if(!value) return null;
  try {
    const url = new URL(value);
    return url.protocol === "https:" && !url.username && !url.password ? url.href : null;
  } catch {
    return null;
  }
}

function link(url, label) {
  const resolved = safeUrl(url);
  return resolved && !/(^|\.)tvmaze\.com\.?$/i.test(new URL(resolved).hostname) ? `<a href="${escape(resolved)}" target="_blank" rel="noopener noreferrer">${escape(label)} ${icon("external", 14)}</a>` : "";
}

function readPrefs() {
  try {
    return makePreferences(JSON.parse(localStorage.getItem(storageKey) ?? "{}"));
  } catch {
    return makePreferences();
  }
}

function readNavigation() {
  const params = new URLSearchParams(location.search);
  const view = [...Object.keys(views), ...utilityViews, plannerView, searchView].find(item => item.toLowerCase().replaceAll(" ", "-") === params.get("view"));
  return {view: view ?? "For You", date: validDate(params.get("date")) ? params.get("date") : null,
    range: view === plannerView ? (params.get("range") === "14" ? 14 : 7) : 1};
}

function isSchedule() {
  return !utilityViews.includes(state.view);
}

const state = {
  ...readNavigation(), now: new Date(), category: "", query: "", upcoming: false,
  data: null, profile: null, channels: {}, editorial: {}, preferences: readPrefs(), error: "", searchLimit:150,
  openItems: new Set(),
};

function currentDay() {
  return irelandDate(state.now);
}
function selectedDay() {
  return state.date ?? currentDay();
}
let noticeTimeout;
function announce(message) {
  const notice=$("#announcement");
  notice.textContent=message;
  notice.classList.remove("visually-hidden");
  clearTimeout(noticeTimeout);
  noticeTimeout=setTimeout(()=>notice.classList.add("visually-hidden"),3510);
}
function savePreferences() {
  try {
    localStorage.setItem(storageKey, JSON.stringify(state.preferences));
  } catch {
    announce("Browser storage is currently unavailable.");
  }
}

function navigate(changes, push = true) {
  Object.assign(state, changes);
  state.searchLimit=150;
  if (state.view === "For You") state.range = 1;
  if (state.view === plannerView && ![7,14].includes(state.range)) state.range=7;
  const url = new URL(location.href);
  if (state.view === plannerView) url.searchParams.set("range",String(state.range));
  else url.searchParams.delete("range");
  if (state.view === "For You") url.searchParams.delete("view");
  else url.searchParams.set("view", state.view.toLowerCase().replaceAll(" ", "-"));
  if (state.date) url.searchParams.set("date", state.date);
  else url.searchParams.delete("date");
  if (push && !portableData) history.pushState({}, "", url);
  render();
}

function renderHeader() {
  document.documentElement.dataset.theme = state.preferences.theme;
  document.querySelector(".page-heading").classList.toggle("daily-heading",state.view==="For You");
  const active = name => name === state.view ? ' aria-current="page"' : "";
  const previousNav=document.activeElement?.closest("#primary button")?.dataset.view;
  $("#primary").innerHTML = Object.entries(views).map(([name, glyph]) =>
    `<button data-view="${name}" type="button"${active(name)}>${icon(glyph, 16)}<span>${name}</span></button>`
  ).join("");
  const activeTab=$("#primary [aria-current]");
  if(activeTab) {
    const nav=$("#primary");
    if(activeTab.offsetLeft<nav.scrollLeft || activeTab.offsetLeft+activeTab.offsetWidth>nav.scrollLeft+nav.clientWidth)
      nav.scrollLeft=activeTab.offsetLeft-(nav.clientWidth-activeTab.offsetWidth)/2;
  }
  if(previousNav) [...$("#primary").querySelectorAll("button")].find(b=>b.dataset.view===previousNav)?.focus({preventScroll:true});
  for (const [id, glyph, name] of [["search-shortcut", "search", searchView], ["watchlist-shortcut", "bookmark", "Watchlist"], ["settings-shortcut", "settings", "Settings"]]) {
    const button = $("#" + id);
    button.innerHTML = icon(glyph, 20)+(id==="search-shortcut"?'<span class="search-label">Search</span>':"");
    button.classList.toggle("active", state.view === name);
    if(state.view===name) button.setAttribute("aria-current","page"); else button.removeAttribute("aria-current");
  }
  $("#date-label").innerHTML = state.view===searchView?`${icon("search",16)} <span>All available dates</span>`:`${icon("calendar", 16)} <span>${displayDate(selectedDay())}</span>`;
  $("#page-title").textContent = viewTitles[state.view];
  $("#clock").innerHTML = `<div class="clock-face">${icon("clock", 19)}<time>${localTime(state.now)}</time></div><span>Irish time</span>`;
  controls.hidden = !isSchedule()||state.view===searchView;
  if (controls.hidden) return;
  // Keep the next six dates within reach even late in the calendar week.
  const stripStart = selectedDay()>=currentDay() && selectedDay()<=shift(currentDay(),6)
    ? currentDay() : monday(selectedDay());
  const week = Array.from({length: 7}, (_, index) => {
    const day = shift(stripStart, index);
    const date = new Date(day + "T12:00:00Z");
    return `<button type="button" class="date-cell${day === selectedDay() ? " selected" : ""}" data-date="${day}" aria-pressed="${day === selectedDay()}" aria-label="${displayDate(day)}">
      <span>${day === currentDay() ? '<span class="full-day">Today</span><span class="narrow-day">'+weekday.format(date)+'</span>' : weekday.format(date)}</span><strong><span class="full-day">${shortDate.format(date)}</span><span class="narrow-day">${Number(day.slice(-2))}</span></strong>
    </button>`;
  }).join("");
  const range = n => `<button type="button" data-range="${n}" aria-pressed="${state.range === n}">${n} days</button>`;
  controls.innerHTML = `<div class="day-panel">
    <div class="date-strip"><button class="day-step" type="button" data-step="-1" aria-label="Previous day">${icon("left")}</button>
    <div class="week" aria-label="Seven days from ${displayDate(stripStart)}">${week}</div>
    <button class="day-step" type="button" data-step="1" aria-label="Next day">${icon("chevron")}</button></div>
    <div class="date-actions" aria-label="Schedule range">
      <button type="button" class="date-today" data-date="today">Today</button><button type="button" data-date="tomorrow">Tomorrow</button>
      ${state.view === "Streaming" ? "" : `<span class="action-divider"></span>${state.view==="For You"?"":`<button type="button" data-next-week>Next week</button>`}${range(7)}${range(14)}`}
    </div></div>`;
}

let decorationCache=null, aliasData=null;
const aliases=new Map();
function decorated() {
  // A previously saved secondary feed ID can now belong to a single listing.
  // Map it in memory, including restored preference backups.
  if(state.preferences.saved.length || state.preferences.hidden.length) {
    if(aliasData!==state.data) {
      aliasData=state.data;
      aliases.clear();
      for(const row of state.data?.listings??[]) for(const source of row.corroboration??[])
        if(source.id) aliases.set(source.id,row.id);
    }
    for(const key of ["saved","hidden"]) {
      const ids=state.preferences[key];
      if(ids.some(id=>aliases.has(id))) state.preferences[key]=[...new Set(ids.map(id=>aliases.get(id)??id))];
    }
  }
  // Only a changed bookmark can change its own base score. Filtering,
  // split-film projection and ranking still run against the full preference set.
  const {saved,hidden,theme,...taste}=state.preferences;
  const prefs=JSON.stringify(taste), now=state.now.valueOf();
  if(decorationCache && decorationCache.data===state.data && decorationCache.profile===state.profile && decorationCache.editorial===state.editorial && decorationCache.prefs===prefs && now>=decorationCache.now && now<decorationCache.until) {
    const cache=decorationCache;
    const changes=new Set(saved);
    for(const id of cache.saved) if(!changes.delete(id)) changes.add(id);
    if(changes.size) {
      cache.items=cache.items.map(i=>changes.has(i.id) ?
        {...i,editorial:editorialMatch(i,state.profile,state.preferences,state.editorial)} : i);
      cache.saved=[...saved];
    }
    if(changes.size || cache.hidden!==JSON.stringify(hidden)) {
      promotionCache=null;
      cache.personal=personalScreenings(cache.items,state.preferences);
      cache.filmGroups=null; cache.filmProjection=null;
      cache.hidden=JSON.stringify(hidden);
    }
    return displayItems(cache);
  }
  // No scores depend on the clock between freshness boundaries.
  let until=Infinity;
  function boundary(row) {
    const stamp=Date.parse(row.verifiedAt||row.retrievedAt);
    const cap=row.source==="verified"&&row.status==="announced"&&!row.start?336:48;
    const expiry=stamp+Math.min(cap,Math.max(1,row.maxAgeHours??36))*3600000;
    const credits=Date.parse(row.creditsVerifiedAt);
    for(const t of [stamp-5000,expiry+1,credits,credits+36*3600000+1])
      if(t>now) until=Math.min(until,t);
  }
  const matchFollow=followMatcher(state.profile,state.preferences);
  const items=filmBreaks((state.data?.listings ?? []).map(raw => {
    boundary(raw);
    for(const alt of raw.alternatives??[]) boundary(alt);
    const item = canonicalEditorialItem(currentCredits({...raw, stale: isStale(raw, state.now)}, state.now));
    const following = matchFollow(item);
    const editorial = editorialMatch(item, state.profile, state.preferences, state.editorial);
    if (item.channel && !accessAllowed(item, state.preferences)) {
      const alternative = item.alternatives?.find(offer => accessAllowed(offer, state.preferences));
      if (alternative) {
        const offer = {...item, ...alternative, stale: isStale(alternative, state.now) || item.stale, alternatives: []};
        // An alternative outlet cannot inherit episode credits without its own check.
        for (const field of ["hosts","guests","musicalGuests","performers","creditsVerifiedAt"]) delete offer[field];
        return {...offer, following, editorial:editorialMatch(offer,state.profile,state.preferences,state.editorial)};
      }
    }
    return {...item, following, editorial};
  }));
  const doubleBills=doubleBillLabels(items,state.editorial);
  const personal=personalScreenings(items,state.preferences);
  promotionCache=null;
  decorationCache={doubleBills,data:state.data,profile:state.profile,editorial:state.editorial,prefs,now,until,items,personal,saved:[...saved],hidden:JSON.stringify(hidden)};
  return displayItems(decorationCache);
}
function displayItems(cache) {
  if(state.view==="For You") {
    if(!cache.filmGroups) cache.filmGroups=dailyFilmGroups(cache.personal,state.preferences,state.now);
    if(cache.filmClock!==state.now || !cache.filmProjection) {
      const removed=suppressedDailyFilms(cache.filmGroups,state.preferences,state.now);
      const old=cache.filmProjection;
      if(!old || removed.size!==old.removed.size || [...removed].some(id=>!old.removed.has(id)))
        cache.filmProjection={removed,items:removed.size?cache.personal.filter(i=>!removed.has(i.id)):cache.personal};
      cache.filmClock=state.now;
    }
    return cache.filmProjection.items;
  }
  if(state.view===plannerView) return cache.personal;
  if(state.view==="Watchlist") return cache.items.map(i=>i.filmBreak?.first===i.id ?
    {...i,end:i.filmBreak.finish,combinedFilm:true}:i);
  return cache.items;
}

function selectedWindow(items) {
  const day = selectedDay();
  const end = shift(day, ["Streaming","For You"].includes(state.view) ? 0 : state.range - 1);
  return items.filter(item => item.date >= day && item.date <= end);
}

const searchIndex=new WeakMap();
function filterItems(items) {
  const query = normalize(state.query);
  return items.filter(item => {
    if (state.view === "Watchlist") return state.preferences.saved.includes(item.id);
    if (!accessAllowed(item, state.preferences)) return false;
    if (state.category && item.category !== state.category) return false;
    if (state.upcoming && (["cancelled", "rescheduled"].includes(item.status) ||
        elapsed(item) || item.start && Date.parse(item.start)<state.now.valueOf() && !item.end && stateOf(item,state.now)!=="On now")) return false;
    if (query && !matchesListingSearch(item, query, searchIndex)) return false;
    if (state.view === searchView) return item.category!=="Streaming" || newIrishRelease(item)&&!item.stale;
    if (state.view === "All Listings") return item.category !== "Streaming";
    if (state.view === "For You") return personalRelevant(item,state.preferences) &&
      (!state.upcoming || item.category!=="Sport" || liveSportRemaining(item,state.now));
    if (item.category !== state.view) return false;
    if (item.category === "Streaming") return newIrishRelease(item) && !item.stale;
    return true; // Category tabs browse the complete eligible schedule; For You remains curated.
  });
}

function chips(item) {
  const behaviour = timeLabel(item,state.now) || stateOf(item,state.now);
  const label = behaviour==="Older verification" ? "Check time" : behaviour || item.broadcast;
  const active = label === "On now" ? "live" : label === "Starting soon" ? "soon" : ["Cancelled", "Rescheduled", "Time TBC", "Unconfirmed"].includes(label) ? "warning" : "";
  return `<span class="category-chip ${tonal[item.category]}">${escape(item.category)}</span>`
    + (label ? `<span class="status-chip ${active}">${escape(label)}</span>` : "") + (remainingTime(item,state.now) ? `<span class="remaining-time">${escape(remainingTime(item,state.now))}</span>` : "");
}

function doubleBillLabel(item, expanded=false) {
  const pair=decorationCache?.doubleBills.get(item.id);
  if(!pair) return "";
  return expanded ? pair.order+" · "+pair.companion : pair.order;
}

function episodeLabel(item) {
  if(item.category==="Streaming" && item.releaseFormat) return item.releaseFormat;
  if(!["TV","Streaming","Soaps"].includes(item.category) || !(item.episodeNumber>0)) return "";
  return item.season>0 && item.season<1900 ? `S${item.season} E${item.episodeNumber}` : `Episode ${item.episodeNumber}`;
}
function eventTime(item) {
  if(item.category!=="Sport" || !item.fixtureStart || item.fixtureStart===item.start) return "";
  const kick=/rugby|champions cup|challenge cup|six nations|football|premier league|nfl/i.test(item.competition??"");
  return (kick?"Kick-off ":"Event ")+localTime(item.fixtureStart);
}
function viewingOptions(item) {
  const options=(item.alternatives??[]).filter(o=>o.simulcast && o.outlet && o.channel!==item.channel);
  return [item.platform??item.outlet??item.competition,...options.map(o=>{
    if(o.start!==item.start) return o.outlet+" from "+localTime(o.start);
    if(o.end && o.end!==item.end) return o.outlet+" until "+(o.endConfidence==="estimated"?"≈":"")+localTime(o.end);
    return o.outlet;
  })].filter(Boolean).join(" / ");
}
function programmeContext(item) {
  const sports={"live-event":"Live","live-labelled-event":"Live",fixture:"Fixture time",replay:"Replay",
    highlights:"Highlights",preview:"Preview",studio:"Studio",documentary:"Documentary"};
  // This text persists across clock ticks. Describe the format, never
  // an ongoing observation, when a live listing has no confirmed finish.
  const kind=sports[item.sportKind];
  const promotion=promotionLabel(item);
  return [viewingOptions(item), promotion && promotion!==stateOf(item,state.now) && promotion, episodeLabel(item), doubleBillLabel(item),
    item.category==="Films" && (item.tmdb?.year??item.editorial?.year),
    item.category==="Sport" && kind && !normalize(item.title).includes(normalize(kind)) &&
      (kind==="Live" && !item.end ? "Scheduled live" : kind),
    eventTime(item)].filter(Boolean).join(" · ");
}
function featuredPeople(item) {
  const guests=[item.guests,item.musicalGuests,item.performers].flat().filter(Boolean);
  if(guests.length) return guests.slice(0,2).join(", ")+(guests.length>2?` + ${guests.length-2} more`:"");
  return item.creditsVerifiedAt && item.hosts ? creditText(item.hosts) : "";
}

function duration(item) {
  return item.start && item.end ? Math.round((Date.parse(item.end) - Date.parse(item.start)) / 60000) : 0;
}

function creditText(value) {
  return Array.isArray(value) ? value.join(", ") : value;
}

function interruption(item) {
  const b=item.filmBreak;
  if(!b) return "";
  return item.id===b.last?`Resumes after ${b.title}`:
    `${b.title} ${localTime(b.start)}–${localTime(b.resume)} · Film resumes ${localTime(b.resume)}, ends ${localTime(b.finish)}`;
}
function followActions(item) {
  const options=contextualFollows(item);
  if(!options.length) return "";
  return '<div class="context-follows"><strong>Make it yours</strong><p>Follow interests for future recommendations. Save a broadcast separately with its bookmark.</p>'+
    options.map(({key,name})=>{
      const values=state.preferences[key]??(key==="priorityRadioStations"?state.profile.priorityRadioStations??[]:[]);
      const selected=values.some(v=>normalize(v)===normalize(name));
      const label=key==="priorityRadioStations"?(state.channels[name]?.[0]??name):name;
      return `<button type="button" class="filter-button context-follow" aria-pressed="${selected}" data-context-follow="${escape(key)}" data-follow-item="${escape(item.id)}" data-value="${escape(name)}">${selected?"Remove":"Follow"} ${escape(label)}</button>`;
    }).join("")+'</div>';
}

function details(item) {
  const fields = [];
  if (item.status === "confirmed" && item.start) {
    fields.push([item.timeKind ?? "Starts", localTime(item.start)]);
    if (item.end) fields.push([item.endConfidence === "estimated" ? "Estimated end" : "Ends", localTime(item.end)]);
  }
  if (item.filmBreak) fields.push(["News break", interruption(item)]);
  if (duration(item) && !item.combinedFilm) fields.push([item.endConfidence === "estimated" ? "Estimated duration" : "Duration", `${duration(item)} min`]);
  fields.push(["Availability", accessLabel(item) + (item.market==="GB" ? "; check your Irish provider" : "")]);
  const movie = item.tmdb ?? item.editorial;
  const categoryDetails = {
    "Provider title": item.sourceTitle || (displayTitle(item)!==item.title ? item.title : null),
    "Live check": item.ongoingVerifiedAt && localTime(item.ongoingVerifiedAt),
    "Also listed as": (item.corroboration??[]).filter(c=>c.title && c.title!==item.title).map(c=>c.title).join(" · "),
    "Double bill": doubleBillLabel(item,true),
    Episode: episodeLabel(item), "Personal fit":item.editorial?.fit ? `${item.editorial.fit.toFixed(1)} / 5` : null,
    "Source time (UTC offset)": item.originalStart,
    Competition: item.competition, "Coverage type": sportCoverageLabel(item), Participants: item.teams?.join(" · "), "Original event or air date": item.originalDate,
    "Scheduled event start": item.fixtureStart && localTime(item.fixtureStart),
    "Fixture checked": item.fixtureVerifiedAt && new Date(item.fixtureVerifiedAt).toLocaleString("en-IE",{timeZone:"Europe/Dublin"}),
    "Preliminary card": item.preliminaryStart && localTime(item.preliminaryStart),
    "Main card": item.mainCardStart && localTime(item.mainCardStart),
    "Estimated ring walk": item.ringWalkEstimate && localTime(item.ringWalkEstimate),
    "Release format": item.releaseFormat, "Episodes": item.releaseEpisodes?.map(e => e.season != null && e.number != null ? `S${e.season} E${e.number}` : e.number != null ? `Episode ${e.number}` : "Episode number unconfirmed").join(" · "), "Programme status": item.category==="Sport" && item.broadcast==="Live" && !item.end ? "Scheduled live" : item.broadcast ??
      (item.category === "Soaps" || item.following ? "New or repeat status unverified" : null),
    Year: movie?.year, Director: movie?.director, Cast: movie?.cast?.join(", "),
    "Film runtime": movie?.runtime && `${movie.runtime} min`,
    "TMDB audience rating": item.tmdb?.voteCount && item.tmdb.rating != null ? `${item.tmdb.rating} / 10 (${item.tmdb.voteCount} votes)` : null,
    "TVmaze audience rating": item.externalRating && `${item.externalRating} / 10`,
    "Irish TV and streaming options": item.irishOptions?.join(" · "),
    Host: creditText(item.hosts), Guests: creditText(item.guests), "Musical guests": creditText(item.musicalGuests),
    "Line-up checked": item.creditsVerifiedAt && shortDate.format(new Date(item.creditsVerifiedAt))+" · "+localTime(item.creditsVerifiedAt),
    Performers: creditText(item.performers), Theme: item.theme, "Schedule note": item.changeNote,
  };
  fields.push(...Object.entries(categoryDetails).filter(([, value]) => value));
  const genre = [...new Set([...(item.genres ?? []), ...(item.editorial?.genres ?? []), ...(item.tmdb?.genres ?? [])])];
  if (genre.length) fields.push(["Genres", genre.join(", ")]);
  if (item.verifiedAt) fields.push(["Last checked", `${shortDate.format(new Date(item.verifiedAt))}, ${localTime(item.verifiedAt)}`]);
  return `<div class="row-detail">
     ${item.editorial?.why ? `<p class="reason">${escape(item.editorial.why)}</p>` : ""}
     ${item.editorial?.priorViewing ? '<p class="secondary">Prior viewing may help.</p>' : ""}
     ${item.stale ? "<p class='caution'>Older verification. Check the source for any schedule changes.</p>" : ""}
     <dl>${fields.map(([name, value]) => `<div><dt>${escape(name)}</dt><dd>${escape(value)}</dd></div>`).join("")}</dl>
     ${item.alternatives?.length ? `<div class="alternatives"><strong>Alternative broadcasts</strong><ul>${item.alternatives.map(offer => `<li>${escape(localTime(offer.start))}${offer.end?"–"+(offer.endConfidence==="estimated"?"≈":"")+localTime(offer.end):""} · ${link(offer.url, offer.outlet) || escape(offer.outlet)} · ${escape(offer.access)}</li>`).join("")}</ul></div>` : ""}
     ${followActions(item)}
     <div class="details-actions">${link(item.url, sourceNames[item.source] ?? "Listing source")}
     ${playerLinks(item,state.now).map(p=>link(p.url,p.label)).join(" ")} ${link(item.tmdb?.url, "TMDB metadata")} ${link(item.rightsUrl, "Irish availability")} ${link(item.fixtureUrl,"Official fixture") } ${link(item.ongoingUrl,"Live check")}
     ${(item.corroboration ?? []).map(source => link(source.url, sourceNames[source.source] ?? "Additional source")).join(" ")}
     ${item.editorial && !state.preferences.hidden.includes(item.id) ? `<button class="text-button quiet" data-hide="${escape(item.id)}" type="button">Hide recommendation</button>` : ""}
     </div></div>`;
}

function elapsed(item) {
  return !!elapsedLabel(item,state.now);
}
function liveTiming(item) {
  return item.category!=="Streaming" && item.status==="confirmed" && item.start ?
    ` data-live-id="${escape(item.id)}"` : "";
}
// Full listings can have thousands of closed disclosures. Retain the
// exact displayed item (including alternatives) until it is opened.
const pendingDetails=new Map();
function fillDetails(element) {
  const item=pendingDetails.get(element.dataset.item);
  if(!item || !body.contains(element)) return;
  element.insertAdjacentHTML("beforeend",details(item));
  pendingDetails.delete(item.id);
}
body.addEventListener("toggle",event=>{
  if(event.target.matches("details[data-item][open]")) fillDetails(event.target);
},true);
function row(item) {
  const defer=state.view==="All Listings" && !state.openItems.has(item.id);
  if(defer) pendingDetails.set(item.id,item);
  const selected = state.preferences.saved.includes(item.id);
  const status = stateOf(item, state.now);
  const time = item.category === "Streaming" ? (item.date!==selectedDay()?shortDate.format(new Date(item.date+"T12:00:00Z")):item.stale?"Release":"New") : localTime(item.start);
  const people=featuredPeople(item);
  return `<article class="listing${status === "On now" ? " on-air" : ""}${elapsed(item) ? " elapsed-pick" : ""}" id="item-${escape(item.id)}"${liveTiming(item)}>
    <details data-item="${escape(item.id)}"${state.openItems.has(item.id) ? " open" : ""}>
      <summary>
        <div class="row-time"><time${item.start ? ` datetime="${escape(item.start)}"` : ""}>${escape(time)}</time>
        ${item.end ? `<small>${item.endConfidence === "estimated" ? "≈ " : ""}${localTime(item.end)}</small>` : item.releaseEpisodes ? `<small>${item.releaseEpisodes.length} episodes</small>` : ""}</div>
        <div class="row-main"><strong>${escape(displayTitle(item))}</strong><span class="row-outlet">${escape(programmeContext(item))}</span>${people?`<span class="row-outlet">${escape(people)}</span>`:""}${item.filmBreak?`<span class="row-outlet">${escape(interruption(item))}</span>`:""}</div>
        <div class="row-tags">${chips(item)}</div>
        <span class="row-chevron">${icon("down", 16)}</span>
      </summary>
      ${defer ? "" : details(item)}
    </details>
    <button type="button" class="save-button${selected ? " saved" : ""}" aria-label="${selected ? "Remove from" : "Save to"} watchlist, ${escape(displayTitle(item))}" aria-pressed="${selected}" data-save="${escape(item.id)}">${icon("bookmark", 18)}</button>
  </article>`;
}

// Original, decorative edition artwork. The landscape is illustrative and
// conveys no claim about a filming location, cast or broadcast rights.
function coverArt(item) {
  const stadium=item.category==="Sport" && (rugbyEditorialScope(item) || item.competition==="NFL");
  const winter=!!item.editorial?.seasonal && /^(12|01)$/.test(item.date.slice(5,7));
  const repeat=(n,draw)=>Array.from({length:n},(_,i)=>draw(i)).join("");
  const lights=(x,y,n,step)=>repeat(n,i=>`<rect x="${x+step*i}" y="${y}" width="3" height="5" fill="#ffd491"/>`);
  const house=(x,y,w,paint)=>`<g transform="translate(${x} ${y})">
    <path fill="${paint}" d="M0 0h${w}v25H0z"/><path fill="#102f3a" d="M-3 1l8-12h${w-10}l8 12zM6-16h4v11H6z"/>
    <path stroke="${winter?"#c5e3dd":"#648c85"}" stroke-width="2" d="M-2 0l7-11h${w-10}"/>
    ${lights(4,4,Math.floor(w/9),9)}${lights(4,15,Math.floor(w/10),9)}</g>`;
  const pine=(x,y,size)=>`<path transform="translate(${x} ${y}) scale(${size})" d="M0-65l-10 23 5-2-10 20 7-3-13 22h18v7h6v-7h18L9-27l7 3L5-44l6 2Z"/>`;
  const skyline=stadium ? `<path fill="#112d3b" d="M80 165L310 96l180 30 100-39v94H80Z"/>
    <path fill="#4a8f8a" d="M86 169l225-68 179 28 100-37v5L490 135l-179-28Z"/>
    ${[200,470].map(x=>`<g transform="translate(${x} 39)"><path stroke="#102a39" stroke-width="5" d="M0 20V120"/>
      <path fill="#fbe6ae" opacity=".16" d="M-21 20h42l84 117H-94Z"/>
      <path fill="#152c38" d="M-25 0h50v23h-50Z"/>${[3,10,17].map(y=>lights(-21,y,8,6)).join("")}</g>`).join("")}
    <path stroke="#ffdc98" stroke-width="4" stroke-dasharray="3 7" d="M165 155l148-38 175 28 85-30M135 170l178-34 180 22 80-30"/>
    <path fill="#509988" d="M70 177h510v65H70Z"/><path stroke="#d3edcf" fill="none" d="M150 185h440m-235-8-28 33m12-21a44 8 0 1 1-1 0Z"/>`
    : `<path fill="#163947" d="M0 168l215-37 120 18 153-40 100-3v91H0Z"/>
    <path fill="#14333d" d="M315 173v-54h4l7-47 7 47h4v29l16-10 42 17v18Z"/>
    <circle cx="326" cy="127" r="4" fill="#ffe4a3"/>${lights(322,139,2,6)}
    ${[[105,157,48,"#396065"],[164,159,31,"#b86443"],[197,146,36,"#597777"],[234,152,28,"#ca8364"],[263,154,29,"#467678"],[293,161,39,"#985543"],[340,151,35,"#c17b55"],[379,143,38,"#74968c"],[419,151,42,"#a3573d"],[467,138,39,"#68847d"]].map(a=>house(...a)).join("")}
    <path d="M0 171q160 11 300 2t280-14v81H0" fill="#295766"/>
    ${repeat(34,i=>`<path d="M${145+i*71%350} ${179+i*13%52}h${5+i*19%51}" stroke="${i%4?"#599596":"#ffbd79"}" opacity=".7"/>`)}
    <path fill="#0c2935" fill-rule="evenodd" d="M200 205q135-41 327-30v50H200Zm66 11a37 20 0 0 1 74-8Zm89-9a40 21 0 0 1 80-5Zm96-4a31 20 0 0 1 62-4Z"/>
    <path stroke="#e9c793" stroke-width="2" fill="none" d="M200 205q135-41 327-30"/>`;
  return `<svg aria-hidden="true" class="cover-art" viewBox="0 0 560 240" preserveAspectRatio="xMidYMid slice">
    <defs><linearGradient id="dusk" x2="0" y2="1"><stop stop-color="#0d2838"/><stop offset=".44" stop-color="#346272"/><stop offset=".72" stop-color="#f9aa76"/></linearGradient></defs>
    <path fill="url(#dusk)" d="M0 0h560v240H0z"/>
    <circle cx="358" cy="65" r="52" fill="#fbd9a3" opacity=".08"/><circle cx="358" cy="65" r="40" fill="#ffe0a6"/>
    ${repeat(60,i=>`<circle cx="${i*113%551}" cy="${(i*i*61+13)%109}" r="${i%5===0?1.4:.75}" fill="#f2ffe9"/>`)}
    <path fill="#709391" d="M0 122l101 3 127-59 80 46 92-26 77 19 83-45v120H0Z"/>
    <path fill="#d8e6d9" d="M165 95l63-29 51 30-45-18 5 10-17-12-19 12 4-6ZM350 101l50-15 44 11-43-5-21 7 7-5Z"/>
    <path fill="#305b65" d="M0 93l138 15 98 32 91-25 59 12 96-45 78 28v79H0Z"/>
    ${skyline}
    <g fill="#0c2731">${pine(141,185,1.35)}${pine(110,185,2.1)}${pine(170,186,.81)}${pine(542,207,2.65)}${pine(492,207,1.7)}${pine(461,203,1)}
    <path d="M0 153l142 22 65 21 137 44H0ZM335 240l137-42 88-26v68Z"/></g>
    ${winter?repeat(22,i=>`<circle cx="${542+Math.sin(i*2.35)*(6+i*1.6)}" cy="${58+i*6}" r="2" fill="#ffcd75"/>`):""}
  </svg>`;
}

// Keep untimed notices separate from confirmed picks. Full credits and
// source notes remain available through the usual programme disclosure.
function announcementSection(items, planner = false) {
  if (!items.length) return "";
  const cards = items.map(item => {
    const outlet = viewingOptions(item) || item.category;
    const timing = item.start ? localTime(item.start)+" (provisional)" : "Time to be confirmed";
    return `<button type="button" class="highlight-card edition-card edition-compact announcement-card ${tonal[item.category]}" data-open="${escape(item.id)}" data-open-date="${escape(item.date)}">
      <strong>${escape(displayTitle(item))}</strong>
      <span class="edition-context">${escape(outlet)} · ${escape(timing)}</span>
      <span class="edition-action"><span class="visually-hidden">Programme details</span>${icon("chevron",16)}</span>
    </button>`;
  }).join("");
  return `<section class="${planner ? "planner-announced" : "edition-section"}" aria-label="Announced programmes">
    <div class="edition-grid">${cards}</div></section>`;
}

function editorialCard(item, lead = false, compact = false) {
  const year = item.tmdb?.year ?? item.editorial?.year;
  const time = item.category === "Streaming" ? "New release" : localTime(item.start) + (item.end ? "–"+(item.endConfidence==="estimated"?"≈":"")+localTime(item.end) : "");
  const timing = state.view!==plannerView && item.date !== selectedDay() ? `${shortDate.format(new Date(item.start??item.date+"T12:00:00Z"))} · ${time}` : time;
  const context = [viewingOptions(item), promotionLabel(item), item.category === "Films" && year && !item.title.endsWith("("+year+")") ? year : null,
    item.category === "Sport" ? item.competition : null, item.releaseFormat ?? (item.category === "Streaming" ? (item.mediaType === "movie" ? "Film" : episodeLabel(item)) : null),
    item.category!=="Streaming" && episodeLabel(item), doubleBillLabel(item,true),
    item.combinedFilm && `${item.filmBreak.title} ${localTime(item.filmBreak.start)}–${localTime(item.filmBreak.resume)}`].filter(Boolean).join(" · ");
  const coverage = lead && item.editorial?.why?.startsWith("Coverage begins") ? "" : eventTime(item);
  const reason = item.editorial?.why ?? (item.following ? "A programme you follow." : "");
  const shortNote=featuredPeople(item) || (item.editorial?.personalCinema || item.editorial?.strandChannel
    ? reason : item.category==="Films" && item.editorial?.director ? "Dir. "+item.editorial.director : "");
  const people = [item.hosts && `Host: ${creditText(item.hosts)}`, item.guests && `Guests: ${creditText(item.guests)}`, item.musicalGuests && `Music: ${creditText(item.musicalGuests)}`, item.performers && `Performers: ${creditText(item.performers)}`].filter(Boolean).join(" · ");
  return `<button type="button" class="highlight-card edition-card ${tonal[item.category]}${lead ? " edition-lead" : ""}${compact ? " edition-compact" : ""}${elapsed(item) ? " elapsed-pick" : ""}" data-open="${escape(item.id)}" data-open-date="${escape(item.date)}"${liveTiming(item)}>
    ${lead ? coverArt(item)+'<span class="cover-label">'+(selectedDay()===currentDay()?"Today’s essential pick":"Essential pick")+'</span>' : ""}
    <span class="edition-kicker">${item.editorial?.premiumWrestling ? "Must-watch · " : seasonalClassic(item)?"Seasonal classic · ":""}${escape(item.category)} <span>${escape(timing)}<span class="edition-live-status">${timeLabel(item,state.now) ? " · "+escape([timeLabel(item,state.now),remainingTime(item,state.now)].filter(Boolean).join(" · ")) : ""}</span></span></span>
    <strong>${escape(displayTitle(item))}</strong><span class="edition-context">${escape(context)}</span>
    ${coverage ? `<span class="edition-context">${escape(coverage)}</span>` : ""}
    ${shortNote && compact ? `<span class="edition-context">${escape(shortNote)}</span>` : ""}
    ${people && !compact ? `<span class="edition-context">${escape(people)}</span>` : ""}
    ${reason && !compact ? `<span class="edition-reason">${escape(reason)}</span>` : ""}
    <span class="edition-action">${compact ? `<span class="visually-hidden">Programme details</span>` : "Programme details"} ${icon("chevron", 14)}</span></button>`;
}
const checkStatus=check=>channelCheckState(check,state.now);
const planningCoverage=day=>dayCoverage(state.data,day,state.now);
function editorialCoverageNotice(day) {
  const coverage=planningCoverage(day);
  const note=editorialCoverageNote(coverage);
  if (!note) return "";
  const detail=coverage.current ? ` <button type="button" class="text-button" data-coverage-day="${day}" aria-label="Check channels for ${escape(displayDate(day))}">Check channels ${icon("chevron",14)}</button>` : "";
  const label=coverage.current && (portableData || !navigator.onLine || state.error) ? "Some listings are missing" : note;
  return `<p class="secondary date-coverage" data-coverage-state="${coverage.state}">${escape(label)}${detail}</p>`;
}
const byTime=(a,b)=>(a.start??"~").localeCompare(b.start??"~");
function weekPlanner(items,days=state.range,start=selectedDay()) {
  const edition=weeklyEditorial(items,start,days,state.now,state.preferences);
  if(days===14) {
    const extra=new Set(items.filter(i=>i.status==="announced" && i.date>shift(start,days-1) &&
      i.date>state.data.range?.[1] && festiveDate(i.date) && i.significance>=4).map(i=>i.date));
    for(const date of [...extra].sort()) {
      const [issue]=weeklyEditorial(items,date,1,state.now,state.preferences);
      if(issue.announced.length) edition.push(issue);
    }
  }
  return `<section class="week-planner"><div class="section-caption"><h2>Plan your viewing week</h2></div>
    <p class="secondary">${edition.some(d=>festiveDate(d.date) && ["12","01"].includes(d.date.slice(5,7)))?"Christmas &amp; New Year · ":""}Broadcasts and new Irish releases. Announcements without a time are listed separately.</p>
    ${edition.map(({date,picks,announced})=>`<section class="planner-day">
      <div class="section-caption"><h3>${festiveDate(date)?festiveDate(date)+" · ":""}${escape(displayDate(date))}</h3><button type="button" data-date="${date}" class="text-button">Open day ${icon("chevron",14)}</button></div>
      ${editorialCoverageNotice(date)}
      ${picks.length ? `<div class="edition-grid">${picks.sort(byTime).map(i=>editorialCard(i,false,true)).join("")}</div>` :
        announced.length ? "" : '<p class="secondary">No timed picks from available listings.</p>'}
      ${announcementSection(announced,true)}
    </section>`).join("")}</section>`;
}
let promotionCache;
function dailyOverview(items) {
  // A date change within one clock tick uses the same weekly competition.
  if(promotionCache?.items!==items || promotionCache.now!==state.now)
    promotionCache={items,now:state.now,editions:new Map(),pool:promotionPool(items,state.now,state.preferences)};
  const {pool}=promotionCache;
  const picks=eveningEditorial(pool,selectedDay(),state.now,state.preferences,items);
  // Weekly promotion can prefer a later showing. Select each daily edition
  // independently, then keep the cover pick in its dedicated section too.
  const daily=selectedWindow(items).filter(i=>i.category!=="Streaming");
  const edition=editorialEdition(daily,selectedDay(),state.now,state.preferences,true);
  const {lead,sections}=edition;
  function include(view,title,item) {
    const section=sections.find(s=>s.title===title);
    if(!section) sections.push({view,title,items:[item]});
    else if(!section.items.some(i=>i.id===item.id)) section.items.push(item);
  }
  if(lead?.category==="Films") include("Films","Films worth watching",lead);
  if(lead && priorityDarts(lead)) include("Sport","PDC World Darts Championship",lead);
  if(lead?.category==="Sport" && ["WWE","AEW"].includes(lead.competition))
    include("Sport",premiumWrestling(lead)?"Must-watch · WWE PLEs & AEW PPVs":"WWE & AEW",lead);
  const overnight=overnightWrestling(items,selectedDay(),state.now,state.preferences);
  for(const item of overnight) include("Sport","WWE & AEW",item);
  return {...picks,pool,edition,ids:new Set([...picks.viewing,...picks.listening].map(i=>i.id))};
}
function tonightAtAGlance({viewing,listening,edition}) {
  const day = selectedDay();
  if (!viewing.length && !listening.length) return "";
  const next = shift(day,1);
  const label = item => localTime(item.start)+(item.end?"–"+(item.endConfidence==="estimated"?"≈":"")+localTime(item.end):"")+(item.date!==day?" · "+shortDate.format(new Date(item.start)):"");
  const discoveryId=editorialDiscoveries(viewing.filter(i=>!seasonalClassic(i)),state.now,new Set([edition.lead?.id]),1)[0]?.id;
  const line = item => { const shown=[timeLabel(item,state.now),remainingTime(item,state.now)].filter(Boolean).join(" · "); return `<button type="button" class="tonight-item${elapsed(item)?" elapsed-pick":""}${seasonalClassic(item)?" seasonal-classic":""}"${premiumWrestling(item)?' data-retain-premium="true"':""} data-open="${escape(item.id)}" data-open-date="${escape(item.date)}"${liveTiming(item)}><span class="tonight-time">${escape(label(item))}<small class="edition-live-status">${escape(shown)}</small></span><span class="tonight-title"><strong>${escape(displayTitle(item))}</strong><small>${escape(viewingOptions(item))}${eventTime(item)?` · <span class="event-time">${escape(eventTime(item))}</span>`:""}</small>${seasonalClassic(item) && item.id!==edition.lead?.id?`<small class="tonight-reason">Seasonal classic</small>`:item.id===discoveryId?`<small class="tonight-reason">${escape(item.editorial.why)}</small>`:""}</span>${icon("chevron",14)}</button>`; };
  const panel = (title,rows) => `<div class="tonight-panel"><h3>${escape(title)}</h3>${rows.length?rows.map(line).join(""):'<p class="tonight-empty">${title==="What to listen to" && !state.preferences.radio ? "Radio is off in Settings" : "No picks yet"}</p>'}</div>`;
  return `<section class="tonight-overview" aria-label="Daily and overnight picks"><div class="section-caption"><h2>${icon("clock",20)} ${day===currentDay()?"Today at a glance":"Day at a glance"}</h2><span class="secondary">Until 06:00 · ${shortDate.format(new Date(next+"T12:00Z"))}</span></div><div class="tonight-columns">${panel("What to watch",viewing)}${panel("What to listen to",listening)}</div></section>`;
}
function upcomingEvents(items,overview) {
  const rows=upcomingExceptional(items,selectedDay(),state.now,state.preferences,promotionCache.editions).filter(i=>!overview.ids.has(i.id));
  if (!rows.length) return "";
  return `<section class="edition-section"><div class="section-caption"><h2>Coming up this week</h2></div><div class="edition-grid">${rows.map(i=>editorialCard(i,false,true)).join("")}</div></section>`;
}
function guideShortcuts(showStreaming,hasNow) {
  return `<nav class="guide-shortcuts" aria-label="Daily guide shortcuts">
    <a href="#timeline">${icon("calendar",15)} Schedule</a>
    ${hasNow?`<a href="#schedule-now" data-jump-now>${icon("clock",15)} Jump to now</a>`:""}
    ${selectedDay()===currentDay()?'<a href="#now-next">Now &amp; Next</a>':""}
    ${showStreaming?`<a href="#streaming-releases">${icon("streaming",15)} New releases</a>`:""}
    <button type="button" data-next-week>${icon("chevron",15)} Next week</button>
  </nav>`;
}
function magazine(overview) {
  const items=selectedWindow(overview.pool);
  const {lead,sections}=overview.edition;
  const announced=items.some(i=>i.status==="announced") ?
    weeklyEditorial(items,selectedDay(),1,state.now,state.preferences)[0].announced : [];
  const scheduleNote=planningCoverage(selectedDay());
  const advance=announcementSection(announced);
  if(!lead && !sections.length && advance) return advance;
  if (!lead && !sections.length && personalStreamingReleases(items,selectedDay(),state.now,state.preferences).length) return "";
  if (!lead && !sections.length) return `<section class="edition-quiet"><h2>${scheduleNote.state==="checked"?"No personal picks for this date":"No confirmed personal picks from available listings"}</h2><p>Browse the available listings below.</p></section>`;
  // These sections are destinations even when all their cards were
  // promoted elsewhere or every broadcast has already finished.
  const keepSection=g=>["Films","News","Soaps"].includes(g.view) || g.items.some(i=>i.category==="Soaps" || i.editorial?.regularMagazine) ||
    g.items.some(i=>priorityDarts(i) || i.category==="Sport" && ["WWE","AEW"].includes(i.competition));
  const groups=[];
  for(const section of sections) {
    const dedicated=keepSection(section);
    const rows=section.items.filter(i=>{
      if(!dedicated && overview.ids.has(i.id) && (seasonalClassic(i) || !(featuredPeople(i) || i.editorial?.personalFavourite ||
          i.editorial?.newFavourite || i.editorial?.lateNightFavourite || i.editorial?.radioFavourite || state.preferences.saved.includes(i.id)))) return false;
      if(rugbyEditorialScope(i)==="Champions Cup rugby" && !rugbyHighlightPriority(i) && !i.teams?.some(team=>normalize(team)===normalize(i.following))) return false;
      return true;
    });
    if(!rows.length) continue;
    if(section.view==="Films") {
      let films=groups.find(g=>g.view==="Films");
      if(!films) groups.push(films={title:"Films worth watching",view:"Films",items:[]});
      films.items.push(...rows);
    } else if(section.view==="Soaps" || section.title==="Television highlights") {
      let television=groups.find(g=>g.title==="Television highlights");
      if(!television) groups.push(television={title:"Television highlights",view:"TV",items:[]});
      television.items.push(...rows);
    } else if(section.view==="Sport" && section.title==="Provider-labelled live sport") {
      const sport=groups.find(g=>g.title==="Live sport");
      if(sport) sport.items.push(...rows);
      else groups.push({...section,title:"Live sport",items:rows});
    } else groups.push({...section,items:rows});
  }
  const excluded=new Set([...overview.ids,...(lead?[lead.id]:[])]);
  const discoveries=editorialDiscoveries(groups.flatMap(g=>g.items),state.now,excluded,3);
  const discoveryIds=new Set(discoveries.map(i=>i.id));
  // A mixed television group must not turn a separate discovery into a
  // duplicate merely because a protected daily programme joins the group.
  const keepDiscoveryInGroup=(g,i)=>g.view==="TV" && g.title==="Television highlights"
    ? i.category==="Soaps" || i.editorial?.regularMagazine : keepSection(g);
  const remaining=groups.map(g=>({...g,items:g.items.filter(i=>!discoveryIds.has(i.id) || keepDiscoveryInGroup(g,i))})).filter(g=>g.items.length);
  // Keep the entire earlier edition, below sections that still have something to see.
  const earlier=remaining.filter(g=>!keepSection(g) && g.items.every(elapsed)).flatMap(g=>g.items);
  const showing=remaining.filter(g=>keepSection(g) || !g.items.every(elapsed));
  // Pair neighbouring short sections before a long film grid.
  for(let n=1;n<showing.length-1;n++) {
    if(showing[n].items.length>=5 && showing[n-1].items.length<5 && showing[n+1].items.length<5)
      [showing[n],showing[n+1]]=[showing[n+1],showing[n]];
  }
  if(earlier.length) showing.push({title:"Earlier on the schedule",view:"",items:earlier});
  const cards = (name, view, rows) => `<section class="edition-section"><div class="section-caption"><h2>${escape(name)}</h2>${view ? `<button type="button" data-view="${escape(view)}" class="text-button">All ${escape(view === "TV" ? "TV" : view.toLowerCase())} ${icon("chevron", 14)}</button>` : ""}</div><div class="edition-grid">${rows.sort(byTime).map(item => editorialCard(item,false,true)).join("")}</div></section>`;
  return `<div class="magazine" aria-label="Editorial selection">
    ${advance}
    ${!state.preferences.radio ? '<p class="secondary">Radio recommendations are disabled. <button type="button" class="text-button" data-view="Settings">Enable in Settings</button></p>' : ""}
    ${discoveries.length?`<section class="edition-discoveries" aria-label="Discover something different"><div class="section-caption"><h2>Discover something different</h2></div><div class="edition-grid">${discoveries.map(i=>editorialCard(i)).join("")}</div></section>`:""}
    <div class="edition-columns">${showing.map(section => cards(section.title, section.view, section.items)).join("")}</div>
  </div>`;
}

// These are external references, not ingested schedules or playback guarantees.
function toolbar(count) {
  const options = [["", "All categories"], ...categories.filter(name => state.view !== "All Listings" || name !== "Streaming").map(name => [name, name])];
  return `<div class="tools">
    <label class="search">${icon("search")}<input type="search" aria-label="Search listings" id="query" placeholder="${state.view===searchView?"Title, person, team or platform":"Search titles, people or channels"}" value="${escape(state.query)}">${!state.query ? "<kbd>/</kbd>" : ""}</label>
    ${["For You", "All Listings",searchView].includes(state.view) ? `<label class="filter"><span class="visually-hidden">Category</span><select id="category">${options.map(([value, name]) => `<option value="${value}"${state.category === value ? " selected" : ""}>${name}</option>`).join("")}</select>${icon("down", 14)}</label>` : ""}
    ${state.view !== "Streaming" ? `<button type="button" class="filter filter-button" data-upcoming aria-pressed="${state.upcoming}">${icon("clock", 16)} Now & later</button>` : ""}
    ${state.query || state.category || state.upcoming ? '<button type="button" class="filter filter-button" data-clear-filters>Clear filters</button>' : ""}
    <span class="counter">${count} ${count === 1 ? "listing" : "listings"}</span>
  </div>`;
}

function empty(iconName, heading, message, action = "") {
  return `<div class="empty-state"><span class="empty-icon">${icon(iconName, 22)}</span><h3>${heading}</h3><p>${message}</p>${action}</div>`;
}

function scheduleList(items) {
  if (!items.length) {
    if (state.query) return empty("search", "No matches", "Try another title, person or channel, or search a wider schedule.", state.view===searchView?"":`<button type="button" class="text-button" data-widen-search>Search all available dates</button>`);
    if (state.upcoming) return empty("clock", "Nothing later in this view", "Turn off Now & later to see the rest of the day.");
    const availability = state.view === "Radio" ? "Some radio schedules are incomplete." : "Check source health for channels and dates covered.";
    return empty(views[state.view] ?? "calendar", "No listings in this view", availability,
      '<button data-view="Source health" class="text-button" type="button">View source health</button>');
  }
  const days = [...new Map(items.map(item => [item.date, 0])).keys()].sort();
  return days.map(day => {
    const daily = items.filter(item => item.date === day);
    const live = state.view !== searchView && day === currentDay();
    const next = live ? daily.find(item => item.start && Date.parse(item.start) > state.now.valueOf()) : null;
    const marker = `<div class="schedule-now" id="schedule-now"><span>NOW · ${escape(localTime(state.now))}</span></div>`;
    return `<section class="listing-day">
      ${days.length > 1 || state.view === "Watchlist" || state.view===searchView ? `<h3 class="day-heading">${displayDate(day)}</h3>` : ""}
      ${sections.map((name, index) => {
        const part = daily.filter(item => period(item) === index);
        if (!part.length) return "";
        return `<div class="period"><h3><span>${name}</span><span aria-hidden="true"></span></h3>${part.map(item => (next === item ? marker : "") + row(item)).join("")}</div>`;
      }).join("")}${live && !next ? marker : ""}</section>`;
  }).join("");
}

function streaming(items, standalone = false) {
  const personal = standalone ? null : personalStreamingReleases(items,selectedDay(),state.now,state.preferences);
  const premiere=i=>/\b(?:premiere|new season|new series|season premiere)\b/.test(normalize([i.broadcast,i.releaseFormat].join(" ")));
  const list = (standalone ? groupStreamingReleases(items.filter(item => item.category === "Streaming" && item.date === selectedDay() && accessAllowed(item,state.preferences) && item.status==="confirmed" && item.market==="IE")) : personal).sort((a,b) => (b.editorial?.fit ?? 0) - (a.editorial?.fit ?? 0) || Number(premiere(b))-Number(premiere(a)) || a.title.localeCompare(b.title));
  if (!list.length && !standalone) return "";
  return `<section class="streaming-section" id="streaming-releases">
      <div class="section-caption"><h2>${icon("streaming", 20)} ${selectedDay() === currentDay() ? "New on Streaming Today" : "New on Streaming"}</h2></div>
      ${list.length ? `<div class="streaming-list">${list.map(row).join("")}</div>` :
        empty("streaming", state.query ? "No matches" : "No new releases listed for this date", state.query ? "Try another title or platform." : "Some platform schedules are incomplete.")}
    </section>`;
}

function nowNext(items) {
  const fallback=()=>{
    const {now,next}=nowAndNext(items,state.now,state.preferences);
    return content("On now",now)+content("Up next",next);
  };
  const content = (name, item) => item ? `<button class="now-item" type="button" data-open="${escape(item.id)}" data-open-date="${escape(item.date)}">
      <span class="now-label ${name === "On now" ? "now-live" : ""}"><span></span>${name}</span>
      <strong>${escape(displayTitle(item))}</strong><span class="now-meta"><span>${item.date !== currentDay() ? escape(shortDate.format(new Date(item.start))) + " · " : ""}${localTime(item.start)} · ${escape(viewingOptions(item))}</span>${remainingTime(item,state.now)?`<span class="now-remaining">${escape(remainingTime(item,state.now))}</span>`:""}</span>
    </button>` : `<div class="now-item inactive"><span class="now-label">${name}</span><span>${name === "On now" ? "No confirmed programme on now" : "No upcoming confirmed listing"}</span></div>`;
  const front=state.view==="For You"&&!state.query&&!state.category&&!state.upcoming&&selectedDay()===currentDay();
  if(front) {
    const {watch,listen}=currentPersonalChoices(items,state.now,state.preferences);
    const choice=(label,item)=>item?`<div class="current-choice"><h3>${label}</h3>${content(stateOf(item,state.now)==="On now"?"On now":"Up next",item)}</div>`:"";
    return `<section class="sidebar-card current-choices" id="now-next" aria-label="Now and next"><h2>${icon("pulse", 19)} Worth catching now</h2>${watch||listen?`<div class="current-choices-grid">${choice("Watch",watch)}${choice("Listen",listen)}</div>`:fallback()}</section>`;
  }
  return `<section class="sidebar-card" id="now-next" aria-label="Now and next"><h2>${icon("pulse", 19)} Now & Next</h2>${fallback()}</section>`;
}

function clashBox(items) {
  const pairs = viewingClashes(items, state.now, state.preferences);
  if (!pairs.length) return "";
  return `<section class="sidebar-card collision"><h2>${icon("clock", 18)} Viewing clashes</h2>
    ${pairs.map(({first, second, estimated, advice}) => {return `<p><strong>${estimated ? "Possible overlap" : localTime(second.start)}</strong><br>${escape(displayTitle(first))} and ${escape(displayTitle(second))}${advice?`<br><small>${escape(advice.reason)} ${escape(displayTitle(advice.preferred))}${advice.laterBroadcast?` · Alternative broadcast: ${escape(localTime(advice.laterBroadcast.start))} on ${escape(advice.laterBroadcast.outlet)}`:""}${advice.catchup?` · ${link(advice.catchup.url,"Irish catch-up")} (until ${escape(shortDate.format(new Date(advice.catchup.until)))} ${escape(localTime(advice.catchup.until))})`:""}</small>`:""}</p>`;}).join("")}</section>`;
}

// Render externally supplied counts only as bounded integers or an absent value.
const countText=value=>Number.isSafeInteger(value)&&value>=0?String(value):"—";
function channelCoverage() {
  const counts = freshChannelCounts(state.data?.listings ?? [],selectedDay(),state.now);
  const channels = Object.entries(state.channels);
  const rows = [...counts].sort((a, b) => b[1] - a[1]).map(([id, count]) =>
    `<div><dt>${escape(state.channels[id]?.[0] ?? id)}</dt><dd>${count}</dd></div>`).join("");
  const checks = state.data?.channelChecks?.[selectedDay()] ?? {};
  const coverage=planningCoverage(selectedDay());
  const missing = channels.filter(([id]) => !counts.has(id)).map(([, info]) => info[0]);
  const checkRows = Object.entries(checks).sort(([a],[b]) => (state.channels[a]?.[0] ?? a).localeCompare(state.channels[b]?.[0] ?? b))
    .map(([id,c]) => `<div><dt>${escape(state.channels[id]?.[0] ?? id)}</dt><dd>${escape(checkStatus(c))}${c.failureKind?" · "+escape(c.failureKind):""} · ${countText(c.rows)} programme records</dd></div>`).join("");
  return `<details id="dated-channels" class="health-row"><summary><span><strong>Channels on this date</strong>
    <small>${escape(displayDate(selectedDay()))} · ${counts.size} channels with fresh listings</small></span>${icon("down", 16)}</summary>
    <div class="row-detail"><p>${escape(coverage.message)} ${coverage.empty?escape(coverage.empty+" current checks returned no rows. "):""}A listing count is not proof of full-day coverage.</p><dl>${checkRows}</dl><h3>Fresh confirmed broadcasts by channel</h3><dl>${rows}</dl>${missing.length ? `<p>Registered channels without verified rows on this date: ${escape(missing.join(", "))}.</p>` : ""}</div></details>`;
}

function streamingCoverageReport() {
  const coverage = state.data?.streamingCoverage;
  if (!coverage?.services?.length) return "";
  const day = selectedDay();
  const counts = coverage.byDate?.[day] ?? {};
  const films = coverage.filmCandidatesByDate?.[day];
  const pending = Object.values(counts).reduce((sum,c)=>sum+(Number.isSafeInteger(c.unverifiedEpisodes)&&c.unverifiedEpisodes>=0?c.unverifiedEpisodes:0),0);
  return `<details class="health-row"><summary><span><strong>Irish streaming release coverage</strong><small>${escape(displayDate(day))} · ${countText(pending)} discovered episodes awaiting Irish confirmation</small></span>${icon("down",16)}</summary>
    <div class="row-detail"><p>Counts are evidence found, not complete platform schedules. Zero does not establish that a service has no releases. Unverified discoveries are never personal recommendations.</p>${films?`<p>${countText(films.awaitingConfirmation)} digital film candidates awaiting Irish subscription confirmation; ${countText(films.unknownPlatform)} without a named platform${films.olderEvidence?` · ${countText(films.olderEvidence)} with older evidence`:""}. Digital release dates may refer to rental or purchase.</p>`:""}
    <dl>${coverage.services.map(service=>`<div><dt>${escape(service)}</dt><dd>${countText(counts[service]?.confirmed??0)} confirmed release records · ${countText(counts[service]?.unverifiedEpisodes??0)} unverified episodes</dd></div>`).join("")}</dl></div></details>`;
}
function favouriteReport() {
  const gaps=favouriteGaps(state.data,selectedDay(),state.now,state.profile,state.preferences);
  if(!gaps.length) return "";
  return `<details class="health-row"><summary><span><strong>Favourite programmes and stations</strong>
    <small>${escape(displayDate(selectedDay()))} · gaps and access checks</small></span>${icon("down",16)}</summary>
    <div class="row-detail"><p>These are checks of monitored listings. A programme may air on other days or services.</p>
    <dl>${gaps.map(g=>`<div><dt>${escape(g.name)}${g.channel?" · "+escape(state.channels[g.channel]?.[0]??g.channel):""}</dt><dd>${escape(g.reason)}</dd></div>`).join("")}</dl></div></details>`;
}
function coverageReport() {
  const status = {ok: "Checked", empty: "Checked · no listings", partial: "Partial check", failed: "Failed", unsupported: "Unsupported"};
  const timeLabel = value => value ? `${shortDate.format(new Date(value))}, ${localTime(value)}` : "—";
  const checkedAt = state.data?.lastSuccessful;
  const age = checkedAt ? Math.max(0, Math.floor((state.now.valueOf() - Date.parse(checkedAt)) / 60000)) : null;
  return `<section class="diagnostics">
    <p class="secondary">Reader 397 · ${Object.keys(state.channels).length} registered channels · ${(state.data?.listings??[]).filter(i=>i.date===selectedDay() && isStale(i,state.now)).length} older listings on this date</p>
    <div class="health-summary">
      <div><span>Last attempt</span><strong>${timeLabel(state.data?.attemptedAt)}</strong></div>
      <div><span>Last successful check</span><strong>${timeLabel(checkedAt)}</strong></div>
      <div><span>Data age</span><strong>${age === null ? "—" : age < 60 ? age + " min" : Math.floor(age / 60) + (age < 120 ? " hr" : " hrs")}</strong></div>
      <div><span>Fresh confirmed records</span><strong>${(state.data?.listings??[]).filter(i=>i.status==="confirmed"&&i.publicationEligible!==false&&!isStale(i,state.now)).length}</strong></div>
    </div>
    ${state.data?.quality ? `<p class="secondary">Release quality: ${escape(state.data.quality.status)} · ${countText(state.data.quality.freshNetworkRows ?? 0)} fresh network-backed listings at build time. ${escape((state.data.quality.warnings ?? []).join(" "))}</p>` : ""}
    ${state.data?.metadata?.tmdb ? `<p class="secondary">TMDB metadata: ${escape(state.data.metadata.tmdb.status)} · ${countText(state.data.metadata.tmdb.enrichedListings ?? 0)} enriched listings${state.data.metadata.tmdb.reason ? ` · ${escape(state.data.metadata.tmdb.reason)}` : ""}. Schedule coverage is independent of metadata.</p>` : ""}
    ${favouriteReport()}
    ${channelCoverage()}
    ${streamingCoverageReport()}
    ${(state.data?.sources ?? []).map(source => `<details class="health-row">
      <summary><span><strong>${escape(source.name)}</strong><small>${escape(source.kind)} · ${source.candidateCount != null ? `${countText(source.candidateCount)} discovery records · Irish access requires verification` : `${countText(source.count)} listings`}</small></span><span class="status-chip ${source.status === "ok" ? "live" : "warning"}">${escape(status[source.status]??"Unknown")}</span>${icon("down", 16)}</summary>
      <div class="row-detail"><p>${escape(source.note)}</p><dl>
        <div><dt>Latest attempt</dt><dd>${timeLabel(source.lastAttempt)}</dd></div>
        <div><dt>Last successful check</dt><dd>${timeLabel(source.lastSuccess)}</dd></div>
        <div><dt>Dates checked</dt><dd>${escape(source.range?.join(" to ") ?? "—")}</dd></div>
        ${source.errors?.length ? `<div><dt>Failures</dt><dd>${escape(source.errors.join(", "))}. Previous valid data may be retained.</dd></div>` : ""}
        <div><dt>Channels</dt><dd>${escape((source.channels??[]).join(", ") || "—")}</dd></div>
        <div><dt>Competitions</dt><dd>${escape((source.competitions??[]).join(", ") || "—")}</dd></div>
      </dl>${link(source.url, "Source information")}</div></details>`).join("")}
    <details class="health-row"><summary><span><strong>Known coverage gaps</strong><small>See the relevant broadcasters for a complete schedule.</small></span>${icon("down", 16)}</summary>
      <div class="row-detail"><p>RTÉ flagship news, TG4, UK channels, Irish match rights, streaming release dates and radio coverage are incomplete. UK linear schedules are provider-dependent. Irish rights and subscriptions must be checked separately.</p>
         ${link("https://www.rte.ie/entertainment/tv-listings/", "RTÉ listings")}
         ${link("https://www.tg4.ie/en/", "TG4")}
         ${link("https://www.bbc.co.uk/iplayer/guide", "BBC schedule")}
      </div></details>
    <p class="secondary">${link("https://www.bbc.co.uk/sounds/schedules/bbc_radio_three_unwind/" + selectedDay(), "BBC Radio 3 Unwind schedule for this date")}</p>
    <p class="secondary">RNZ Concert schedules from ${link("https://www.rnz.co.nz/", "Radio New Zealand Limited")} under ${link("https://creativecommons.org/licenses/by-nd/3.0/nz/", "CC BY-ND 3.0 NZ")} and its ${link("https://www.rnz.co.nz/about/legal", "schedule adaptation terms")}.</p>
    <p class="secondary">Episode data from TVmaze under ${link("https://creativecommons.org/licenses/by-sa/4.0/", "CC BY-SA 4.0")}.</p>
  </section>`;
}

function check(label, key, value, checked) {
  return `<label class="check-row"><input type="checkbox" data-pref="${key}" value="${escape(value)}"${checked ? " checked" : ""}><span>${escape(label)}</span></label>`;
}
function settings() {
  const prefs = state.preferences;
  const section = (title, inner) => `<details class="settings-section"><summary><strong>${title}</strong>${icon("down", 16)}</summary><div class="settings-inner">${inner}</div></details>`;
  const listEditor = (key, label, values = prefs[key] ?? [], hint = "") => `<form data-taste-list="${key}"><label for="taste-${key}">${escape(label)}</label><div class="add-follow"><input id="taste-${key}" maxlength="160" required><button type="submit" class="action">Add</button></div></form>
    ${hint ? `<p class="secondary">${escape(hint)}</p>` : ""}<div class="extra-follows">${values.map(name => `<button type="button" data-remove-taste="${key}" data-value="${escape(name)}" class="filter-button" aria-label="Remove ${escape(name)}">${escape(name)} ${icon("close", 13)}</button>`).join("")}</div>`;
  const radioStations = Object.entries(state.channels).filter(([id]) => isRadioChannel(id));
  const priorityRadio = prefs.priorityRadioStations ?? state.profile.priorityRadioStations ?? [];
  const followSections = Object.entries(state.profile.follow).filter(([, groups]) => groups.length).map(([title, groups]) =>
    section(title, `<div class="settings-options">${groups.map(([name]) => check(name, "follows", name, !prefs.unfollowed.includes(name))).join("")}</div>`)
  ).join("");
  return `<div class="settings">
    <section class="settings-section display-settings">
      <h2>Display & access</h2>
      <label class="theme-label">Appearance <select id="theme"><option value="dark"${prefs.theme === "dark" ? " selected" : ""}>Dark</option><option value="light"${prefs.theme === "light" ? " selected" : ""}>Light</option></select></label>
      ${check("Show only channels and platforms I can access", "toggle", "accessOnly", prefs.accessOnly)}
      ${check("Include radio in For You", "toggle", "radio", prefs.radio)}
    </section>
    <section class="settings-section taste-summary"><h2>Your taste</h2><p class="secondary">Your explicit interests, stored on this device. Built-in recommendations still work without these.</p>
    <dl>${[["Priority follows",prefs.priorityFollows],["Other follows",prefs.extraFollows],["Films",prefs.favouriteFilms],["Television",prefs.favouriteTV],["Actors",prefs.actors],["Directors",prefs.directors],["Genres",prefs.genres??[]],["Radio stations",(prefs.priorityRadioStations??[]).map(id=>state.channels[id]?.[0]??id)]].filter(([,values])=>values.length).map(([label,values])=>`<div><dt>${escape(label)}</dt><dd>${escape(values.slice(0,8).join(" · "))}${values.length>8?" · +"+(values.length-8)+" more":""}</dd></div>`).join("")}</dl>
    <p class="secondary">Edit your interests below, or follow directly in programme details. Your viewing choices are not tracked.</p></section>
    <h2>Followed programmes, teams & competitions</h2>
    ${followSections}
    ${section("Top-priority follows", listEditor("priorityFollows", "Top-priority team, programme or competition", prefs.priorityFollows, "Verified live events matching these follows rank above ordinary sports follows."))}
    ${section("My other follows", listEditor("extraFollows", "Programme, presenter, team or competition name"))}
    <h2>Personalisation</h2>
    ${section("Preferred categories", `<div class="settings-options">${categories.map(name => check(name, "categories", name, prefs.categories.includes(name))).join("")}</div>`)}
    ${section("Favourite films", listEditor("favouriteFilms", "Film title"))}
    ${section("Favourite television", listEditor("favouriteTV", "Series title", prefs.favouriteTV, "For a particular season, enter Series title — Season 1."))}
    ${section("Favourite directors", listEditor("directors", "Director name"))}
    ${section("Favourite actors", listEditor("actors", "Actor name"))}
    ${section("Preferred genres", listEditor("genres", "Add genre or interest", prefs.genres ?? state.profile.genres, "Use genre names such as Crime, Science Fiction or Film music. Recommendations depend on available metadata."))}
    ${section("Priority radio stations", `<p class="secondary">Choose stations to prioritise when schedules are available. This does not establish Irish listening rights.</p><div class="settings-options">${radioStations.map(([id, [name]]) => check(name, "priorityRadioStations", id, priorityRadio.includes(id))).join("")}</div>`)}
    ${section("Accessible channels", `<div class="settings-options">${Object.entries(state.channels).map(([id, [name, access]]) => check(name, access === "free-to-air" ? "includedChannels" : "availableChannels", id,
      access === "free-to-air" ? !prefs.excludedChannels.includes(id) : prefs.availableChannels.includes(id))).join("")}</div>`)}
    ${section("Subscriptions", `<p class="secondary">Standard streaming subscriptions do not necessarily include live sport, cinema add-ons or pay-per-view. Select the specific packages and accessible channels you actually have.</p><div class="settings-options">${state.profile.services.map(name => check(name, "subscriptions", name, prefs.subscriptions.includes(name))).join("")}</div>`)}
    <section class="settings-section display-settings">
      <h2>Preference backup</h2><p class="secondary">Settings and saves stay in this browser. Import a taste profile to change only the supplied interests, keeping your subscriptions, accessible channels, appearance and watchlist. A full backup import replaces all settings. Export first if needed.</p>
      <div class="backup-actions"><button type="button" class="action" data-export>Export preferences</button>
      <label class="action file-label">Import taste profile <input aria-label="Import taste profile" type="file" accept=".json,application/json" id="import-taste"></label>
      <label class="action file-label">Import full backup <input aria-label="Import full backup" type="file" accept=".json,application/json" id="import"></label>
      ${prefs.hidden.length ? '<button data-restore-hidden type="button" class="text-button">Restore hidden recommendations</button>' : ""}</div>
    </section>
  </div>`;
}

function renderTMDBCredits() {
  const footer = $("#tmdb-credits");
  if (!footer) return;
  const used = state.data?.listings?.some(item => item.tmdb);
  footer.hidden = !used;
  if (!used) { footer.replaceChildren(); return; }
  if (!footer.firstChild) footer.innerHTML = `<strong>Credits</strong> <a href="https://www.themoviedb.org" target="_blank" rel="noopener noreferrer"><img src="${tmdbLogo}" alt="TMDB" width="80" style="height:auto;vertical-align:middle"></a> <span>This product uses the TMDB API but is not endorsed or certified by TMDB.</span>`;
}
let lastForYouProjection;
function render() {
  pendingDetails.clear();
  const focus=document.activeElement;
  const dateFocus=focus?.closest("#day-controls button");
  const dateKey=dateFocus && Object.keys(dateFocus.dataset)[0];
  const search=focus?.id==="query"?focus:null;
  const detail=focus?.matches("summary")?focus.closest("[data-item]")?.dataset.item:null;
  renderTMDBCredits();
  const checked=state.data?.lastSuccessful;
  const editionStatus=$("#edition-status");
  if(editionStatus) editionStatus.textContent=checked&&Number.isFinite(Date.parse(checked))?`Last successful check: ${shortDate.format(new Date(checked))}, ${localTime(checked)}`:"";
  for (const details of body.querySelectorAll("details[data-item]")) {
    if (details.open) state.openItems.add(details.dataset.item);
    else state.openItems.delete(details.dataset.item);
  }
  const openSettings = [...body.querySelectorAll(".settings-section[open] > summary")].map(summary => summary.textContent.trim());
  renderHeader();
  if(dateKey) {
    const match=[...controls.querySelectorAll("button")].find(b=>b.dataset[dateKey]===dateFocus.dataset[dateKey]);
    (match??controls.querySelector(".selected"))?.focus({preventScroll:true});
  }
  if (!state.profile) return;
  if (state.view === "Settings") {
    body.innerHTML = settings();
    for (const details of body.querySelectorAll(".settings-section")) {
      if (openSettings.includes(details.querySelector("summary")?.textContent.trim())) details.open = true;
    }
  } else if (state.view === "Source health") {
    body.innerHTML = coverageReport();
  } else {
    const all = decorated();
    if(state.view==="For You") lastForYouProjection=all;
    // The planner groups the complete range itself, without rendering a timeline.
    const searchReady=normalize(state.query).length>=2||!!state.category;
    const windowed = state.view===plannerView ? [] : state.view===searchView ? (searchReady?all:[]) : selectedWindow(all);
    const curatedView = ["For You","Soaps","News"].includes(state.view);
    // Apply preferred-broadcaster rules before search/category/upcoming
    // filters; searching for a duplicate outlet cannot resurrect it.
    const candidates = state.view==="For You" ? personalArchivePicks(curatedBroadcasts(windowed.filter(i=>!editorialReplay(i)),state.preferences,state.now),state.preferences,state.now) : curatedView ? curatedBroadcasts(windowed,state.preferences,state.now) :
      state.view === "Watchlist" ? all : windowed;
    const filtered = filterItems(candidates);
    const items = state.view === "For You" ? curatedRadioPicks(filtered, state.preferences,state.now,!state.upcoming) :
      ["Sport","Films","TV"].includes(state.view)
      ? curatedBroadcasts(filtered, state.preferences, state.now) : filtered;
    const warning = state.error ? `<div class="data-alert">${icon("info")} ${escape(state.error)}</div>` :
      !navigator.onLine ? '<div class="data-alert">Offline · showing the last snapshot on this device.</div>' : "";
    if (state.view === plannerView) {
      body.innerHTML = warning + weekPlanner(all);
    } else if (state.view === "Watchlist") {
      body.innerHTML = items.length ? scheduleList(items) : empty("bookmark", "Your watchlist is empty", "Save programmes from the schedule to find them here.");
    } else if(state.view===searchView) {
      const results=rankSearchResults(groupStreamingReleases(items),state.now),shown=results.slice(0,state.searchLimit);
      body.innerHTML=warning+`<section class="search-edition"><p class="search-intro">Search the available television, sport, radio and confirmed Irish streaming releases across all loaded dates. Results respect your access settings.</p>${toolbar(results.length)}${!searchReady?empty("search","Find something worth watching","Enter at least two characters, or choose a category."):`${results.length>shown.length?`<p class="secondary search-limit">Showing ${shown.length} of ${results.length} matches. Current and upcoming results are prioritised.</p>`:""}${scheduleList(shown)}${results.length>shown.length?`<button type="button" class="action search-more" data-search-more>Show more results</button>`:""}`}</section>`;
    } else if (state.view === "Streaming") {
      body.innerHTML = warning + toolbar(groupStreamingReleases(items).length) + streaming(items, true);
    } else if (state.view === "For You") {
      const overview=!state.query&&!state.category&&!state.upcoming?dailyOverview(all):null;
      const showStreaming = state.category === "Streaming" || !!state.query && !state.category;
      const timed = showStreaming ? groupStreamingReleases(items.filter(item => item.category !== "Streaming" ||
        item.status === "confirmed" && item.market === "IE")) : items.filter(item => item.category !== "Streaming");
      const scope=state.preferences.accessOnly ? '<button data-view="Settings" class="text-button" type="button">Access filter on · Edit channels</button>' : "";
      body.innerHTML = `${warning}${scope}${!state.query&&!state.category&&!state.upcoming?editorialCoverageNotice(selectedDay()):""}${guideShortcuts(!state.query&&!state.category&&!state.upcoming&&personalStreamingReleases(windowed,selectedDay(),state.now,state.preferences).length>0,selectedDay()===currentDay()&&timed.some(i=>i.start&&i.date===currentDay()))}${!state.query && !state.category && !state.upcoming ?
        `<div id="cover-slot">${overview.edition.lead?editorialCard(overview.edition.lead,true):""}</div><div id="tonight-slot">${tonightAtAGlance(overview)}</div>${selectedDay()===currentDay()?nowNext(all):""}${magazine(overview)}` : ""}
        ${!state.query && !state.category && !state.upcoming ? streaming(windowed)+upcomingEvents(overview.pool,overview) : ""}
        <div class="guide-grid">
          <div class="timeline" id="timeline">
            <div class="section-caption schedule-caption"><h2>${icon("calendar", 20)} Daily Schedule</h2></div>
            ${toolbar(timed.length)}${scheduleList(timed)}
          </div>
          <aside class="guide-side">${selectedDay() === currentDay() && !overview ? nowNext(all) : ""}${clashBox(timed)}</aside>
        </div>`;
    } else {
      body.innerHTML = warning + (items.some(i=>i.date===currentDay()&&i.start)?`<nav class="guide-shortcuts" aria-label="Schedule shortcuts"><a href="#schedule-now" data-jump-now>${icon("clock",15)} Jump to now</a></nav>`:"") + toolbar(items.length) + scheduleList(items) + (state.view === "Sport" ? `<section class="radio-references"><div class="section-caption"><h2>Official live wrestling schedules</h2></div><p class="secondary">Weekly live broadcasts, special events and Irish viewing options. The archive and delayed broadcasts are not live recommendations.</p><div class="radio-reference-grid"><div><strong>WWE Raw, SmackDown and NXT</strong><span>${link("https://www.wwe.com/article/wwe-upcoming-events","WWE upcoming schedule")} ${link("https://www.netflix.com/ie/title/81788927","Netflix Ireland")}</span></div><div><strong>AEW Dynamite and Collision</strong><span>${link("https://myaew.com/","MyAEW live events")} ${link("https://www.allelitewrestling.com/aew-dynamite","Dynamite schedule")} ${link("https://www.allelitewrestling.com/aew-collision","Collision schedule")}</span></div></div></section>` : "");
    }
  }
  body.setAttribute("aria-busy", "false");
  if(search && $("#query")) {
    $("#query").focus({preventScroll:true});
    $("#query").setSelectionRange(search.selectionStart,search.selectionEnd);
  } else if(detail) {
    body.querySelector(`[data-item="${CSS.escape(detail)}"] summary`)?.focus({preventScroll:true});
  }
}

function modifyList(name, entry, included) {
  const current = state.preferences[name];
  state.preferences[name] = included ? [...new Set([...current, entry])] : current.filter(value => value !== entry);
}

function expandItem(id, day) {
  const item = state.data?.listings.find(entry => entry.id === id);
  if (!item) return;
  let element = document.getElementById("item-" + id);
  if (!element) {
    const category = canonicalEditorialItem(item).category;
    navigate({date: (day ?? item.date) === currentDay() ? null : item.date, view: ["Streaming","Soaps","News"].includes(category) ? category : "All Listings",
      range: 1, category: "", query: "", upcoming: false});
    element = document.getElementById("item-" + id);
    if (!element && item.category === "Streaming") {
      const grouped = groupStreamingReleases(filterItems(selectedWindow(decorated()))).find(row => row.releaseEpisodes?.some(episode => episode.id === id));
      if (grouped) element = document.getElementById("item-" + grouped.id);
    }
  }
  if (!element) return;
  fillDetails(element.querySelector("details"));
  element.querySelector("details").open = true;
  element.querySelector("summary").focus({preventScroll: true});
  element.scrollIntoView({block: "center", behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "instant" : "smooth"});
}

document.addEventListener("click", event => {
  if (event.target.closest("[data-jump-now]")) {
    event.preventDefault();
    (body.querySelector(".schedule-now")??body.querySelector("#timeline"))?.scrollIntoView({block:"center"});
    return;
  }
  const target = event.target.closest("button, a.brand[data-view]");
  if(target?.matches("a.brand")) event.preventDefault();
  if (!target) return;
  const data = target.dataset;
  if(target.matches("a.brand")) {
    navigate({date:null,view:"For You",query:"",category:"",upcoming:false,range:1});
    window.scrollTo(0,0);
  } else if (target.id === "search-shortcut") {
    if(state.view!==searchView) navigate({view:searchView,query:state.query,category:"",upcoming:false,range:14});
    $("#query")?.focus();
  } else if (data.coverageDay) {
    navigate({date:data.coverageDay, view:"Source health", category:"", query:"", upcoming:false, range:1});
    const channels=$("#dated-channels");
    channels.open=true;
    channels.querySelector("summary").focus({preventScroll:true});
    channels.scrollIntoView({block:"start"});
  } else if (data.view) {
    navigate({view: data.view, category: "", query: "", upcoming: false, range: 1});
    if (target.closest("footer, #guide-body")) {$("#page-title").focus({preventScroll:true});$("#page-title").scrollIntoView();}
  } else if (Object.hasOwn(data,"nextWeek")) {
    navigate({view:plannerView,date:shift(monday(currentDay()),7),range:7,query:"",category:"",upcoming:false});
  } else if (data.date) {
    const date = data.date === "today" ? null : data.date === "tomorrow" ? shift(currentDay(), 1) : data.date;
    navigate({view:state.view===plannerView?"For You":state.view,date: date === currentDay() ? null : date, range: 1});
  } else if (data.step) {
    const day = shift(selectedDay(), Number(data.step));
    navigate({date: day === currentDay() ? null : day, range: state.view===plannerView?state.range:1});
  } else if (data.range) {
    if (state.view==="For You" || state.view===plannerView) navigate({view:plannerView,range:Number(data.range),query:"",category:"",upcoming:false});
    else {state.range = state.range === Number(data.range) ? 1 : Number(data.range); render();}
  } else if (Object.hasOwn(data,"widenSearch")) {
    navigate({view:searchView,range:14,category:"",upcoming:false});
    $("#query")?.focus({preventScroll:true});
  } else if(Object.hasOwn(data,"searchMore")) {
    const oldIds=new Set([...body.querySelectorAll(".listing")].map(e=>e.id));
    state.searchLimit+=150;
    render();
    [...body.querySelectorAll(".listing")].find(e=>!oldIds.has(e.id))?.querySelector("summary")?.focus();
  } else if (Object.hasOwn(data, "clearFilters")) {
    state.query = ""; state.category = ""; state.upcoming = false; state.searchLimit=150;
    render();
    $("#query")?.focus({preventScroll:true});
  } else if (Object.hasOwn(data, "upcoming")) {
    state.upcoming = !state.upcoming; state.searchLimit=150;
    render();
    $("[data-upcoming]")?.focus();
  } else if (data.open) {
    expandItem(data.open, data.openDate);
  } else if (data.save) {
    const saved = state.preferences.saved.includes(data.save);
    modifyList("saved", data.save, !saved);
    savePreferences();
    announce(saved ? "Removed from watchlist" : "Saved to watchlist");
    render();
    document.querySelector(`[data-save="${CSS.escape(data.save)}"]`)?.focus({preventScroll: true});
  } else if (data.contextFollow) {
    const item=decorated().find(i=>i.id===data.followItem);
    const option=item&&contextualFollows(item).find(o=>o.key===data.contextFollow&&o.name===data.value);
    if(!option) return;
    const {key,name}=option;
    if(key==="priorityRadioStations"&&!state.preferences[key])
      state.preferences[key]=[...(state.profile.priorityRadioStations??[])];
    const current=state.preferences[key];
    const existing=current.some(v=>normalize(v)===normalize(name));
    if(!existing&&current.length>=1000) {announce("Preference list limit reached.");return;}
    state.preferences[key]=existing?current.filter(v=>normalize(v)!==normalize(name)):[...current,name];
    if(!existing&&key==="extraFollows") state.preferences.unfollowed=state.preferences.unfollowed.filter(v=>normalize(v)!==normalize(name));
    savePreferences();
    announce(existing?"Removed from your personal follows":"Added to your personal follows");
    render();
    const row=document.getElementById("item-"+data.followItem);
    const control=[...(row?.querySelectorAll("[data-context-follow]")??[])].find(b=>b.dataset.contextFollow===key&&b.dataset.value===name);
    (control??row?.querySelector("summary")??$("#page-title"))?.focus({preventScroll:true});
  } else if (data.hide) {
    modifyList("hidden", data.hide, true);
    savePreferences();
    render();
    announce("Recommendation hidden. Restore hidden picks in Settings.");
    (document.getElementById("item-"+data.hide)?.querySelector("summary")??$("#query"))?.focus({preventScroll:true});
  } else if (editableTasteLists.includes(data.removeTaste)) {
    if (data.removeTaste === "genres" && !state.preferences.genres) state.preferences.genres = [...state.profile.genres];
    modifyList(data.removeTaste, data.value, false);
    savePreferences();
    render();
  } else if (Object.hasOwn(data, "restoreHidden")) {
    state.preferences.hidden = [];
    savePreferences();
    render();
  } else if (Object.hasOwn(data, "export")) {
    const blob = new Blob([JSON.stringify(state.preferences, null, 2)], {type: "application/json"});
    const url = URL.createObjectURL(blob);
    const anchor = Object.assign(document.createElement("a"), {href: url, download: "whats-on-today-preferences.json"});
    anchor.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  }
});

document.addEventListener("input", event => {
  if (event.target.id !== "query") return;
  const cursor = event.target.selectionStart;
  state.query = event.target.value; state.searchLimit=150;
  render();
  const search = $("#query");
  search?.focus({preventScroll: true});
  if (cursor !== null) search?.setSelectionRange(cursor, cursor);
});

document.addEventListener("change", async event => {
  const target = event.target;
  const {pref} = target.dataset;
  if (target.id === "category") {
    state.category = target.value; state.searchLimit=150;
    render();
    $("#category")?.focus();
  } else if (target.id === "theme") {
    state.preferences.theme = target.value;
    savePreferences();
    document.documentElement.dataset.theme = target.value;
  } else if (pref) {
    const {value, checked} = target;
    if (pref === "toggle") state.preferences[value] = checked;
    else if (pref === "follows") modifyList("unfollowed", value, !checked);
    else if (pref === "includedChannels") modifyList("excludedChannels", value, !checked);
    else {
      if (pref === "priorityRadioStations" && !state.preferences.priorityRadioStations) state.preferences.priorityRadioStations = [...(state.profile.priorityRadioStations ?? [])];
      modifyList(pref, value, checked);
    }
    savePreferences();
    if(pref==="priorityRadioStations") {
      const summary=body.querySelector(".taste-summary");
      const template=document.createElement("template");
      template.innerHTML=settings();
      summary.replaceWith(template.content.querySelector(".taste-summary"));
    }
  } else if (["import", "import-taste"].includes(target.id)) {
    try {
      const file = target.files[0];
      if (!file || file.size > 200000) throw new Error();
      const raw = JSON.parse(await file.text());
      const tasteOnly = target.id === "import-taste";
      state.preferences = importPreferences(raw, state.preferences, tasteOnly);
      savePreferences();
      render();
      announce(tasteOnly ? "Taste profile applied; access settings and watchlist retained" : "Preferences restored");
    } catch {
      target.value = "";
      announce("Could not import that preferences file.");
    }
  }
});

document.addEventListener("submit", event => {
  const key = event.target.dataset.tasteList;
  if (!editableTasteLists.includes(key)) return;
  event.preventDefault();
  const input = $("#taste-" + key);
  const name = input.value.trim();
  if (!name || name.length > 160) return;
  if (key === "genres" && !state.preferences.genres) state.preferences.genres = [...state.profile.genres];
  if (state.preferences[key].length >= 1000) { announce("Preference list limit reached."); return; }
  if (!state.preferences[key].some(value => normalize(value) === normalize(name))) modifyList(key, name, true);
  savePreferences();
  render();
  $("#taste-" + key)?.focus({preventScroll: true});
});

window.addEventListener("popstate", () => navigate({...readNavigation(), query: "", category: ""}, false));
document.addEventListener("keydown", event => {
  if (event.key === "/" && !event.ctrlKey && !event.metaKey && !event.altKey && !event.target.matches("input,textarea,select,[contenteditable]")) {
    event.preventDefault();
    if($("#query")) $("#query").focus(); else $("#search-shortcut").click();
  }
});

let initialScheduleBytes=null;
async function fetchJSON(name) {
  if (portableData) return portableData[name];
  const filename = name === "profile" ? "public-defaults" : name;
  const initial = globalThis.__guideInitialRequests;
  const request = initial?.get(filename);
  initial?.delete(filename);
  if (initial?.size === 0) delete globalThis.__guideInitialRequests;
  const response = await (request ?? fetch(`./data/${filename}.json`, {cache: "no-cache"}));
  if (!response.ok || response.redirected) throw new Error(`Could not load ${name}`);
  // Preserve the actual response bytes for a first-visit worker seed.
  // JSON reserialization can differ byte-for-byte from the publisher's file.
  if(name==="schedule" && typeof navigator!=="undefined" &&
      "serviceWorker" in navigator && !navigator.serviceWorker.controller)
    initialScheduleBytes=response.clone().arrayBuffer().catch(()=>null);
  return response.json();
}

let lastRefreshAttempt=0;
const refreshSchedule=singleFlight(async()=>{
  lastRefreshAttempt=Date.now();
  try {
    const firstVisit=!portableData && "serviceWorker" in navigator && !navigator.serviceWorker.controller;
    initialScheduleBytes=null;
    const data = await fetchJSON("schedule");
    const seedBytes=initialScheduleBytes;
    initialScheduleBytes=null;
    if (!acceptableSnapshot(data,state.data,new Date())) throw new Error("Invalid or older snapshot");
    // Identical immutable snapshot: retain decoration cache and data identity.
    if(!state.data||state.data.attemptedAt!==data.attemptedAt) {
      const migrated=migrateBroadcasts(state.data,data,state.preferences,new Date());
      state.data=data;
      // The first request can finish before the worker takes control. Seed
      // its validated cache from this response without a second network read.
      if(firstVisit) navigator.serviceWorker.ready.then(async registration=>{
        const bytes=await seedBytes;
        if(bytes) registration.active?.postMessage({type:"initial-schedule",bytes},[bytes]);
        else registration.active?.postMessage({type:"initial-schedule",data});
      }).catch(()=>{});
      if(migrated!==state.preferences) {
        state.preferences=migrated;
        savePreferences();
      }
    }
    state.error = "";
  } catch {
    state.error = state.data ? "Guide refresh failed. Showing the last loaded listings." : "No verified snapshot could be loaded. Source coverage is unavailable.";
  }
});

async function start() {
  try {
    const [profile, channels, editorial] = await Promise.all([
      fetchJSON("profile"), fetchJSON("channels"), fetchJSON("editorial"), refreshSchedule(),
    ]);
    state.profile = profile;
    state.channels = channels;
    state.editorial = Object.fromEntries(Object.entries(editorial).map(([title, entry]) => [normalize(title), entry]));
    render();
  } catch {
    body.innerHTML = empty("info", "Guide files are unavailable", "Reload the page to try again.");
    body.setAttribute("aria-busy", "false");
  }
}

// Update visible statuses even when a search field or button holds focus.
function updateLiveSchedule() {
  if ((!isSchedule() && state.view !== "Watchlist") || !state.data) return;
  const now=state.now.valueOf(), all=decorated();
  // When the preferred screening changes, update every personal section at
  // once, including the timeline, preserving the reader's focused control.
  if(state.view==="For You" && all!==lastForYouProjection) {renderPreservingFocus();return;}
  const byId=new Map(all.map(i=>[i.id,i]));
  for(const el of body.querySelectorAll("[data-live-id]")) {
    const item=byId.get(el.dataset.liveId);
    if(!item) continue;
    const label=timeLabel(item,state.now), finished=elapsed(item);
    el.classList.toggle("elapsed-pick",finished);
    if(el.matches(".listing")) {
      el.classList.toggle("on-air",label==="On now");
      const tags=el.querySelector(".row-tags");
      const html=chips(item);
      if(tags && tags.innerHTML!==html) tags.innerHTML=html;
    } else {
      const status=el.querySelector(".edition-live-status");
      const compact=el.matches(".tonight-item");
      if(status) { const shown=[label,remainingTime(item,state.now)].filter(Boolean).join(" · "); status.textContent=shown && !compact ? " · "+shown : shown; }
      if(compact) el.hidden=finished && el.dataset.retainPremium!=="true" && !el.contains(document.activeElement);
    }
  }
  const tonight = body.querySelector("#tonight-slot");
  const magazineEl = body.querySelector(".magazine");
  const nowNextEl = body.querySelector("[aria-label=\"Now and next\"]");
  // Refresh only the editorial panels, without interrupting an active search.
  const overview=tonight||magazineEl?dailyOverview(all):null;
  if (tonight && !tonight.contains(document.activeElement)) tonight.innerHTML = tonightAtAGlance(overview);
  const cover=body.querySelector("#cover-slot");
  if (cover && !cover.contains(document.activeElement) && !magazineEl?.contains(document.activeElement)) {
    const lead=overview.edition.lead;
    if(cover.querySelector("button")?.dataset.open!==lead?.id) {
      cover.innerHTML=lead?editorialCard(lead,true):"";
      if(magazineEl) magazineEl.outerHTML=magazine(overview);
    }
  }
  if (nowNextEl && !nowNextEl.contains(document.activeElement)) nowNextEl.outerHTML=nowNext(all);
  const marker = body.querySelector(".schedule-now");
  if (marker) {
    marker.querySelector("span").textContent = `NOW · ${localTime(state.now)}`;
    const day = marker.closest(".listing-day");
    const next = [...day.querySelectorAll(".listing")].find(el => Date.parse(el.querySelector("time")?.dateTime) > now);
    if (next) next.before(marker); else day.append(marker);
  }
}

// Preserve the same control on background renders, without changing user navigation.
// Context distinguishes repeated programme cards (cover, magazine, timeline).
function refreshFocusKey(element) {
  const section=element.closest(".edition-section, .edition-discoveries, .tonight-panel, .current-choice");
  const region=element.closest("[id]:not(button):not(a):not(input):not(select)");
  return JSON.stringify([
    element.tagName, element.id, element.getAttribute("href"),
    element.getAttribute("name"), element.getAttribute("value"),
    Object.entries(element.dataset).sort(),
    element.closest(".listing")?.id,
    section?.querySelector("h2,h3")?.textContent,
    region?.id
  ]);
}
function renderPreservingFocus() {
  const previous=document.activeElement;
  const controlSelector="button, a[href], select, input, textarea, summary";
  const active=body.contains(previous) && previous.matches(controlSelector);
  const key=active ? refreshFocusKey(previous) : null;
  render();
  if(!active || previous.isConnected || body.contains(document.activeElement)) return;
  const matches=[...body.querySelectorAll(controlSelector)].filter(e=>refreshFocusKey(e)===key);
  // Never send the reader to a different programme when the old one is gone.
  const target=matches.length===1 ? matches[0] : $("#page-title");
  target?.focus({preventScroll:true});
}

function tick() {
  const previous = currentDay();
  state.now = new Date();
  const changedDay = previous !== currentDay();
  if (changedDay || isSchedule() && !document.activeElement?.matches("input, select, summary, button")) renderPreservingFocus();
  else { $("#clock time").textContent = localTime(state.now); updateLiveSchedule(); }
  if (changedDay) refreshSchedule().then(renderPreservingFocus);
}

renderHeader();
start();
setInterval(tick, 30000);
setInterval(() => {
  if(!portableData&&!document.hidden&&navigator.onLine)
    refreshSchedule().then(renderRefresh);
}, 300000);
document.addEventListener("visibilitychange", () => {
  if (!document.hidden) {
    tick();
    if(!portableData&&navigator.onLine&&Date.now()-lastRefreshAttempt>=300000)
      refreshSchedule().then(renderRefresh);
  }
});
function renderRefresh() {
  if(state.view!=="Settings") renderPreservingFocus();
}
window.addEventListener("pageshow",event=>{if(event.persisted) tick();});
window.addEventListener("online", () => { tick(); refreshSchedule().then(renderRefresh); });
window.addEventListener("offline",renderRefresh);
if (!portableData && "serviceWorker" in navigator) {
  let hadController=!!navigator.serviceWorker.controller;
  navigator.serviceWorker.addEventListener("controllerchange",()=>{
    if (!hadController) { hadController=true; return; }
    if (document.querySelector("#guide-update")) return;
    const notice=document.createElement("button");
    notice.id="guide-update"; notice.type="button"; notice.className="text-button"; notice.textContent="Guide updated · Reload";
    notice.addEventListener("click",()=>location.reload());
    document.querySelector(".top-actions")?.prepend(notice);
  });
  navigator.serviceWorker.register("./sw.js",{type:"module",updateViaCache:"none"}).then(registration=>{
    registration.update().catch(()=>{});
    document.addEventListener("visibilitychange",()=>{
      if (!document.hidden && navigator.onLine) registration.update().catch(()=>{});
    });
  }).catch(()=>{});
}
