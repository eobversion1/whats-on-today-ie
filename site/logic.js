export const zone = "Europe/Dublin";
const dayFormatter = new Intl.DateTimeFormat("sv-SE", {
  timeZone: zone, year: "numeric", month: "2-digit", day: "2-digit",
});
const timeFormatter = new Intl.DateTimeFormat("en-IE", {
  timeZone: zone, hour: "2-digit", minute: "2-digit", hourCycle: "h23",
});
const dateFormatter = new Intl.DateTimeFormat("en-IE", {
  timeZone: zone, weekday: "long", day: "numeric", month: "long", year: "numeric",
});
export const categories = ["Sport", "Films", "Soaps", "News", "TV", "Streaming", "Radio"];

export function irelandDate(value = new Date()) {
  return dayFormatter.format(new Date(value));
}
export function localTime(value) {
  return value ? timeFormatter.format(new Date(value)) : "TBC";
}
export function displayDate(value) {
  return dateFormatter.format(new Date(value + "T12:00:00Z"));
}
export function shift(day, offset) {
  const date = new Date(day + "T12:00:00Z");
  date.setUTCDate(date.getUTCDate() + offset);
  return date.toISOString().slice(0, 10);
}
export function validDate(day) {
  if (!/^\d{4}-\d{2}-\d{2}$/.test(day ?? "")) return false;
  const parsed = new Date(day + "T12:00:00Z");
  return Number.isFinite(parsed.valueOf()) && parsed.toISOString().startsWith(day);
}
export function monday(day) {
  return shift(day, -((new Date(day + "T12:00:00Z").getUTCDay() + 6) % 7));
}
export function normalize(value = "") {
  return String(value).replaceAll("’", "'").normalize("NFD").replace(/\p{Diacritic}/gu, "").toLowerCase()
    .replace(/[^a-z0-9]+/g, " ").trim();
}

function findGroup(item, groups) {
  const searchable = [item.title, item.competition, ...(item.teams ?? [])].map(normalize);
  return groups.find(group => group.some(alias => searchable.includes(normalize(alias))))?.[0];
}

export function followMatch(item, profile, preferences) {
  const sport = item.category === "Sport";
  const lists = sport ? [profile.follow.Teams, profile.follow["Competitions and wrestling"]]
    : [profile.follow.Soaps, profile.follow.News, profile.follow.Comedy];
  const found = findGroup(item, lists.flat());
  if (found && !preferences.unfollowed.includes(found)) return found;
  return findGroup(item, preferences.extraFollows.map(name => [name]));
}

export function editorialMatch(item, profile, preferences, editorial) {
  if (["cancelled", "rescheduled"].includes(item.status)) return null;
  const title = normalize(item.title);
  const known = editorial[title];
  const favourite = [...profile.favouriteFilms, ...profile.favouriteTV, ...preferences.favouriteFilms, ...preferences.favouriteTV]
    .some(name => {
      const [series, season] = name.split(" — Season ");
      return normalize(series) === title && (!season || Number(season) === item.season);
    });
  if (favourite) return {fit: 5, why: "One of your selected favourites.", ...known};
  if (item.category === "Sport") {
    return item.significance >= 3 && item.market === "IE"
      ? {fit: 4.5, why: "A major event with an Irish viewing option."} : null;
  }
  if (item.category === "Radio") {
    const pick = Object.entries(profile.radioPicks ?? {}).find(([name]) => normalize(name) === title);
    const genres = preferences.genres ?? profile.genres;
    if (pick && genres.includes(pick[1][0])) return {why: pick[1][1]};
    if (profile.priorityRadioStations?.includes(item.channel)) {
      const match = (item.genres ?? []).find(genre => genres.some(name => normalize(name) === normalize(genre)));
      if (match) return {why: `Matches your interest in ${match} on a priority station.`};
    }
    return null;
  }
  if (item.category === "Soaps" && !known) return null;
  const genres = [...new Set([...(item.genres ?? []), ...(known?.genres ?? [])].map(normalize))];
  const wanted = preferences.genres ?? profile.genres;
  const matches = genres.filter(genre => wanted.some(name => normalize(name) === genre));
  const acclaimed = Number(item.externalRating) >= 8.2;
  const director = known?.director && [...profile.directors, ...preferences.directors].includes(known.director);
  const benefit = matches.length > 0 && (known?.reputation || acclaimed || director);
  if (!benefit) return null;

  const score = 2 + Math.min(matches.length, 2) * 0.5 + (known?.reputation ?? 1) * 0.5 +
    (director ? 0.5 : 0) + (item.broadcast === "Premiere" ? 0.5 : 0) +
    (preferences.saved.includes(item.id) ? 0.5 : 0);
  if (score < 3.5) return null;
  return { ...known, fit: Math.min(score, 5), why: known?.why ?? `Matches your interest in ${matches.join(" and ")} and has a strong TVmaze audience rating.` };
}

export function accessAllowed(item, preferences) {
  if (!preferences.accessOnly) return true;
  if (item.access === "Irish online access unverified" || item.market === "unverified" || item.access === "UK-only" || item.access === "PPV") return false;
  if (item.channel && preferences.excludedChannels.includes(item.channel)) return false;
  if (item.irishOptions?.some(option => preferences.subscriptions.includes(option))) return true;
  if (item.platform) return preferences.subscriptions.includes(item.platform) ||
    item.platform === "Sky Sports F1 / NOW" && preferences.subscriptions.includes("NOW");
  if (item.access === "provider-dependent") return preferences.availableChannels.includes(item.channel);
  if (["subscription", "additional subscription"].includes(item.access)) return preferences.availableChannels.includes(item.channel);
  return true;
}

export function stateOf(item, now) {
  if (item.status === "cancelled") return "Cancelled";
  if (item.status === "rescheduled") return "Rescheduled";
  if (item.status === "announced") return "Time TBC";
  if (item.status === "unverified") return "Unconfirmed";
  if (item.category === "Streaming") return item.broadcast || "New release";
  if (!item.start) return "Time TBC";
  const start = Date.parse(item.start);
  const end = item.end ? Date.parse(item.end) : null;
  const clock = now.valueOf();
  if (end && end <= clock) return "Finished";
  if (start <= clock && end && item.endConfidence === "confirmed") return "On now";
  if (start <= clock && end && item.endConfidence === "estimated") return "May be on";
  if (start <= clock) return "Start passed";
  return start - clock <= 30 * 60 * 1000 ? "Starting soon" : item.broadcast ?? "";
}

export function period(item) {
  if (!item.start) return 6;
  const hour = Number(localTime(item.start).slice(0, 2));
  if (hour < 6) return 0;
  if (hour < 12) return 1;
  if (hour < 17) return 2;
  if (hour < 19) return 3;
  if (hour < 22) return 4;
  return 5;
}

export function clashes(items, now) {
  const ordered = items.filter(item => item.start && item.end && item.status === "confirmed" &&
    item.category !== "Streaming" && !item.stale && Date.parse(item.end) > now.valueOf())
    .sort((a, b) => a.start.localeCompare(b.start));
  const pairs = [];
  for (const [index, first] of ordered.entries()) {
    for (const second of ordered.slice(index + 1)) {
      if (second.start >= first.end) break;
      if (first.id === second.id || first.channel && first.channel === second.channel) continue;
      pairs.push({first, second, estimated: [first, second].some(item => item.endConfidence !== "confirmed")});
    }
  }
  return pairs;
}

export function makePreferences(raw = {}) {
  const list = (key) => Array.isArray(raw?.[key]) ? [...new Set(raw[key].filter(value =>
    typeof value === "string" && value.trim() && value.length <= 160))].slice(0, 1000) : [];
  return {
    favouriteFilms: list("favouriteFilms"), favouriteTV: list("favouriteTV"), directors: list("directors"),
    theme: raw?.theme === "light" ? "light" : "dark",
    accessOnly: raw?.accessOnly === true,
    unfollowed: list("unfollowed"), extraFollows: list("extraFollows"),
    availableChannels: list("availableChannels"), excludedChannels: list("excludedChannels"),
    subscriptions: list("subscriptions"), saved: list("saved"), hidden: list("hidden"),
    genres: Array.isArray(raw?.genres) ? list("genres") : null,
    categories: Array.isArray(raw?.categories) ? list("categories").filter(value => categories.includes(value)) : categories,
    radio: raw?.radio === true,
  };
}
