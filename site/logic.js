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

// Listing times repeat across channels and across selection passes. Keep
// bounded, memory-only caches of immutable timestamp strings/numbers; never
// key on mutable Date objects or retain arbitrarily long supplied strings.
const dayStrings=new Map(), timeStrings=new Map(), validDays=new Map();
function cachedFormat(formatter,value,cache) {
  if(!(typeof value==="string" && value.length<=40 && /T.*(?:Z|[+-]\d\d:\d\d)$/.test(value) || typeof value==="number"))
    return formatter.format(new Date(value));
  if(cache.has(value)) return cache.get(value);
  const result=formatter.format(new Date(value));
  if(cache.size>=16384) cache.clear();
  cache.set(value,result);
  return result;
}
export function irelandDate(value = new Date()) {
  return cachedFormat(dayFormatter,value,dayStrings);
}
export function localTime(value) {
  return value ? cachedFormat(timeFormatter,value,timeStrings) : "TBC";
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
  if(typeof day==="string" && validDays.has(day)) return validDays.get(day);
  const parsed = new Date(day + "T12:00:00Z");
  const valid=Number.isFinite(parsed.valueOf()) && parsed.toISOString().startsWith(day);
  if(typeof day==="string") {
    if(validDays.size>=256) validDays.clear();
    validDays.set(day,valid);
  }
  return valid;
}
export function monday(day) {
  return shift(day, -((new Date(day + "T12:00:00Z").getUTCDay() + 6) % 7));
}
// Shared names, aliases and genres recur thousands of times per edition.
// Bound this memory-only cache and leave long strings uncached.
const normalForms=new Map();
export function normalize(value = "") {
  const text=String(value);
  if(normalForms.has(text)) return normalForms.get(text);
  const result=text.replaceAll("’", "'").normalize("NFD").replace(/\p{Diacritic}/gu, "").toLowerCase()
    .replace(/[^a-z0-9]+/g, " ").trim();
  if(text.length<=120) {
    if(normalForms.size>=16384) normalForms.clear();
    normalForms.set(text,result);
  }
  return result;
}

function searchableNames(item) {
  const aliases = item.category === "News" ? (bulletinIdentity(item)?.[1] ?? []) : [];
  return [item.title, programmeTitle(item), ...aliases, item.competition, ...(item.teams ?? []),
    ...(item.category === "Sport" ? item.sportAliases ?? [] : [])].map(normalize);
}
function findGroup(item, groups) {
  if (!groups.length) return undefined;
  const searchable = searchableNames(item);
  return groups.find(group => group.some(alias => searchable.includes(normalize(alias))))?.[0];
}

// Compile once per decoration pass. Preserve group order even when a team,
// a competition and several aliases all match the same broadcast.
export function followMatcher(profile, preferences) {
  function index(groups) {
    const aliases=new Map();
    groups.forEach((group, rank)=>{
      for(const name of group) {
        const alias=normalize(name);
        if(!aliases.has(alias)) aliases.set(alias,{rank,name:group[0]});
      }
    });
    return names=>{
      let first;
      for(const name of names) {
        const hit=aliases.get(name);
        if(hit && (!first || hit.rank<first.rank)) first=hit;
      }
      return first?.name;
    };
  }
  const priority=index((preferences.priorityFollows??[]).map(name=>[name]));
  const extra=index(preferences.extraFollows.map(name=>[name]));
  const f=profile.follow;
  const sports=index([f.Teams,f["Competitions and wrestling"]].flatMap(groups=>groups??[]));
  const other=index([f.Soaps,f.News,f.Comedy,f.TV].flatMap(groups=>groups??[]));
  return item=>{
    const names=searchableNames(item);
    const top=priority(names);
    if(top && !preferences.unfollowed.includes(top)) return top;
    const explicit=extra(names);
    if(explicit && !preferences.unfollowed.includes(explicit)) return explicit;
    const found=(item.category==="Sport"?sports:other)(names);
    return preferences.unfollowed.includes(found) ? undefined : found;
  };
}

export function followMatch(item, profile, preferences) {
  const sport = item.category === "Sport";
  const lists = sport ? [profile.follow.Teams, profile.follow["Competitions and wrestling"]]
    : [profile.follow.Soaps, profile.follow.News, profile.follow.Comedy, profile.follow.TV ?? []];
  const top = findGroup(item, (preferences.priorityFollows ?? []).map(name => [name]));
  if (top && !preferences.unfollowed.includes(top)) return top;
  const explicit = findGroup(item, preferences.extraFollows.map(name => [name]));
  if (explicit && !preferences.unfollowed.includes(explicit)) return explicit;
  for(const groups of lists) {
    const found=findGroup(item,groups??[]);
    if(found) return preferences.unfollowed.includes(found) ? undefined : found;
  }
  return undefined;
}

// Shared by personal views and the portable edition. Browsing the complete
// schedule remains possible even for non-live sport.
export function liveSportEligible(item) {
  if (item.category !== "Sport" || item.status !== "confirmed" || item.stale ||
      item.publicationEligible === false || editorialReplay(item)) return false;
  // "Live" is not sufficient for an archive channel or a delayed UK
  // wrestling premiere. Require an actual live event source for wrestling.
  if (/\b(?:wwe|aew|wrestlepalooza|smackdown|all elite wrestling)\b/.test(normalize([item.competition,item.title].join(" ")))) {
    return item.sportKind === "live-event" && item.source === "verified";
  }
  return item.sportKind === "live-event" ||
    item.sportKind === "live-labelled-event" && item.source === "sky-epg-authorised";
}
// Seasonal editorial priority: only actual eligible championship broadcasts.
function worldDartsTitle(item) {
  return [item.title,item.competition,...(item.sportAliases??[])].some(value=>
    /\b(?:world darts championship|world championship darts|darts world championship)\b/.test(normalize(value))) &&
    !/\b(?:replay|repeat|rerun|highlights?|preview|archive|darts gold|qualifying|qualifiers?|build up)\b/.test(normalize(item.title));
}
export function priorityDarts(item) {
  return liveSportEligible(item) && worldDartsTitle(item);
}
// Later rounds require an explicit stage in an eligible live listing, not a calendar guess.
export function worldSnooker(item) {
  const title=normalize(item.title), competition=normalize(item.competition);
  return liveSportEligible(item) &&
    !/\b(?:replay|repeat|rerun|highlights?|preview|archive|qualifying|qualifiers?|qualifications?)\b/.test(title) &&
    (/\b(?:world snooker championship|world championship snooker|snooker world championship)\b/.test(title+" "+competition) ||
      (/\bsnooker\b/.test(title+" "+competition) && /\bworld championship\b/.test(title+" "+competition)));
}
export function championshipStage(item) {
  if (!priorityDarts(item) && !worldSnooker(item)) return 0;
  return explicitKnockoutStage(item);
}
function explicitKnockoutStage(item) {
  const title=normalize(item.title);
  if (/\b(?:qualifying|qualifiers?|qualifications?|preview|highlights?|replay|repeat|archive|build up|road to)\b/.test(title)) return 0;
  const stage=normalize([item.stage??"",item.round??""].join(" "));
  const label=stage||title;
  if (/\b(?:qualifying|qualifiers?|qualifications?|preliminary|round robin|group stage)\b/.test(label)) return 0;
  if (/\b(?:qf|quarter final stage|round of 8|last eight)\b/.test(label)) return 1;
  if (/\b(?:sf|semi final stage|round of 4|last four)\b/.test(label)) return 2;
  if (/\b(?:title decider|championship decider|championship deciding match)\b/.test(label)) return 3;
  if (/\b(?:quarter finals?|quarterfinals?|last 8|last eight)\b/.test(label)) return 1;
  if (/\b(?:semi finals?|semifinals?|last 4|last four)\b/.test(label)) return 2;
  if (/\b(?:grand final|finals?)\b/.test(label) && !/\b(?:final session of|final frame of|final round of|final day of|final match of|last 16|last sixteen|round [1-9]|first round|second round|third round|fourth round)\b/.test(label)) return 3;
  return 0;
}
export function liveSportRemaining(item, now) {
  return liveSportEligible(item) && !isStale(item, now) && !!item.start && !completedProgramme(item,now) &&
    (Date.parse(item.start) >= now.valueOf() || observedLive(item,now) ||
      item.endConfidence === "confirmed" && Date.parse(item.end) > now.valueOf());
}

// Premium-event identity is independent of payment model: a Netflix PLE
// is still a premium event. A weekly special is not automatically a PLE.
export function premiumWrestling(item) {
  return liveSportEligible(item) && item.sportKind === "live-event" &&
    item.source === "verified" && ["WWE","AEW"].includes(item.competition) &&
    ["premium live event","pay per view","ple","ppv"].includes(normalize(item.releaseFormat));
}

// Rugby preferences apply only to personal recommendations, not the Sport tab.
export function rugbyEditorialScope(item) {
  if (item.category !== "Sport") return null;
  const competition = normalize(item.competition), title = programmeTitle(item);
  const tags = [competition,...(item.sportAliases??[]).map(normalize),...(item.genres??[]).map(normalize)].join(" ");
  const rugby = /\b(?:rugby|six nations|urc|united rugby championship|european champions cup|investec champions cup|epcr champions cup|european challenge cup|epcr challenge cup|gallagher premiership|prem rugby|top 14|super rugby|currie cup|british and irish lions)\b/.test(tags+" "+title);
  if (!rugby) return null;
  const province = /^(?:munster|leinster|ulster|connacht)(?: rugby)?$/;
  const provincial = [...(item.teams??[]),...(item.sportAliases??[])].some(team=>province.test(normalize(team))) ||
    /\b(?:munster|leinster|ulster|connacht)\b/.test(title);
  if (provincial) return "Irish rugby interest";
  if (/\b(?:european champions cup|investec champions cup|epcr champions cup|champions cup)\b/.test(competition+" "+title)) return "Champions Cup rugby";
  if ((/\b(?:six nations|rugby world cup|autumn nations series|autumn internationals|summer internationals|british and irish lions)\b/.test(competition+" "+title) || /^(?:the )?rugby championship$/.test(competition) || /^(?:the )?rugby championship\b/.test(title)) &&
      !/\b(?:under 20|u20|under 18|u18|sevens|wheelchair)\b/.test(competition+" "+title)) return "Major international rugby";
  const ireland = (item.teams??[]).some(team=>/^(?:ireland|ireland rugby|ireland rugby union)$/.test(normalize(team)));
  if (ireland && /\b(?:international|test match|test rugby)\b/.test(competition+" "+title)) return "Major international rugby";
  if (seniorTestRugby(item) && nationalRugbySide(item,["ireland","south africa","springboks","new zealand","all blacks"])) return "Major international rugby";
  return false;
}
// Rank interprovincial fixtures by the highest-priority participating province.
export function provincePriority(item) {
  if (rugbyEditorialScope(item)!=="Irish rugby interest") return 0;
  const teams=[...(item.teams??[]),...(item.sportAliases??[])].map(normalize);
  const title=programmeTitle(item);
  const order=["munster","leinster","connacht","ulster"];
  const index=order.findIndex(name=>teams.some(team=>team===name||team===name+" rugby") ||
    new RegExp("\\b"+name+"\\b").test(title));
  return index<0?0:order.length-index;
}
// Senior national sides only: never infer a national team from a club's country.
function seniorTestRugby(item) {
  if (item.category !== "Sport") return false;
  const label=normalize([item.competition,item.title,...(item.genres??[])].join(" "));
  return !/\b(?:under 20|u20|under 18|u18|under 19|u19|sevens|wheelchair|schools?|academy|rugby league)\b/.test(label) &&
    /\b(?:six nations|rugby world cup|autumn nations series|autumn internationals|summer internationals|international rugby|rugby internationals?|test match|test rugby|rugby test|rugby championship|british and irish lions)\b/.test(label);
}
function nationalRugbySide(item, names) {
  const teams=(item.teams??[]).map(normalize);
  if (teams.length) return teams.some(team=>names.some(name=>team===name||team===name+" rugby"||team===name+" rugby union"));
  const title=programmeTitle(item);
  return names.some(name=>new RegExp("\\b"+name+"\\b").test(title)) &&
    /\b(?:v|vs|versus|against)\b/.test(title);
}
export function rugbyHighlightPriority(item) {
  if (!liveSportEligible(item)) return 0;
  if (provincePriority(item)===4 || (seniorTestRugby(item) && nationalRugbySide(item,["ireland"]))) return 100;
  const cup=normalize([item.competition,item.title,...(item.sportAliases??[])].join(" "));
  if (/\b(?:european champions cup|investec champions cup|epcr champions cup)\b/.test(cup)) {
    const stage=explicitKnockoutStage(item);
    if(stage) return 80+stage;
  }
  if (seniorTestRugby(item) && nationalRugbySide(item,["south africa","springboks","new zealand","all blacks"])) return 80;
  return 0;
}
// One ranking for personal sporting recommendations, overview and clashes.
// Match senior Irish football qualification with positive competition and
// participant evidence. The rule is identical for men's and women's teams.
export function irishFootballQualifier(item) {
  if (!liveSportEligible(item) || item.market!=="IE") return false;
  const label=normalize([item.competition,item.title,item.stage,item.round,...(item.sportAliases??[])].join(" "));
  if (/\b(?:rugby|cricket|hockey|basketball|futsal|under \d+|u\d+|youth|academy|friendly|friendlies)\b/.test(label)) return false;
  if (!/\b(?:world cup|euro(?:s| \d{4})?|european championship)\b/.test(label) ||
      !/\b(?:qualifying|qualifiers?|qualification|play offs?|playoffs?)\b/.test(label)) return false;
  if (!/\b(?:fifa|uefa|football|soccer|world cup qualifier|euro qualifier|european championship qualifier|world cup qualifying|euro qualifying)\b/.test(label)) return false;
  const team=name=>/^(?:republic of ireland|ireland)(?: (?:women s|men s|women|men|wnt|mnt))?$/.test(normalize(name));
  const teams=Array.isArray(item.teams)?item.teams:[];
  if (teams.length) return teams.some(team);
  const title=programmeTitle(item);
  if (/\bnorthern ireland\b/.test(title)) return /\brepublic of ireland\b/.test(title) && /\b(?:v|vs|versus)\b/.test(title);
  return /\b(?:republic of ireland|ireland)(?: women s| men s| women| men)? (?:v|vs|versus)\b/.test(title) ||
    /\b(?:v|vs|versus) (?:republic of ireland|ireland)(?: women s| men s| women| men)?\b/.test(title);
}
function footballFinalsTournament(item) {
  if (!liveSportEligible(item)) return false;
  const label=normalize([item.competition,item.title,item.stage,item.round].join(" "));
  if (/\b(?:qualifying|qualifiers?|qualification|friendly|friendlies|under \d+|u\d+|youth|futsal|club world cup)\b/.test(label)) return false;
  return /\b(?:fifa (?:women s )?world cup|uefa (?:women s )?euro(?: \d{4})?|uefa (?:women s )?european championship|rugby world cup)\b/.test(label);
}
export function weekdayEditorial(day,time="12:00") {
  if (!validDate(day)) return false;
  const weekday=new Date(day+"T12:00:00Z").getUTCDay();
  return weekday>=1 && weekday<=4 || weekday===5 && time<"18:00";
}
export function protectedWeekdaySport(item,preferences) {
  if (!liveSportEligible(item)) return false;
  if (preferences.saved.includes(item.id) || irishFootballQualifier(item) || footballFinalsTournament(item) ||
      rugbyHighlightPriority(item)>=79 || premiumWrestling(item) || championshipStage(item)>0) return true;
  const label=normalize([item.competition,item.title,item.stage,item.round].join(" "));
  return /\b(?:nfl|super bowl)\b/.test(label) && /\b(?:playoffs?|wild card|divisional round|conference championship|super bowl)\b/.test(label) ||
    /\bnba finals\b/.test(label) ||
    /\b(?:uefa champions league|uefa europa league|uefa conference league|fa cup)\b/.test(label) && explicitKnockoutStage(item)===3;
}
export function firstRunSoap(item) {
  if (item.category!=="Soaps" || editorialReplay(item) || item.providerNewFlag===false) return false;
  return item.providerNewFlag===true || item.providerNewLabel===true ||
    /\b(?:new|premiere|first run|first airing|first broadcast)\b/.test(normalize(item.broadcast??"")) ||
    /^\s*(?:new|premiere)\s*:/i.test(item.title??"");
}
// An original-date match is positive episode evidence even when the provider
// omits its new flag. Never override an explicit repeat or a conflicting date.
export function regularSoap(item) {
  if (item.category !== "Soaps" || editorialReplay(item)) return false;
  const outlets=soapOutlets.get(programmeTitle(item));
  if (!outlets?.includes(item.channel)) return false;
  return firstRunSoap(item) || !!(item.start && validDate(item.originalDate) && item.originalDate === irelandDate(item.start));
}
// A fresh original-outlet evening soap listing remains useful when the
// schedule omits new/repeat metadata. It is not proof of a first-run episode.
// Keep the stricter regularSoap/firstRunSoap predicates for headline eligibility.
function scheduledEveningSoap(item) {
  if(item.category!=="Soaps" || item.status!=="confirmed" || !item.start ||
    editorialReplay(item) || !["sky-epg-authorised","verified","tvmaze-ie","tvmaze-gb"].includes(item.source)) return false;
  const outlets=soapOutlets.get(programmeTitle(item));
  const time=localTime(item.start);
  return !!outlets?.includes(item.channel) && time>="17:00" && time<"23:00" &&
    (!item.originalDate || item.originalDate===irelandDate(item.start));
}
// The weekday magazine is a regular personal pick only on its original outlet.
export function oneShowTitle(item) {
  return ["TV","News"].includes(item.category) &&
    /^(?:the )?one show$/.test(programmeTitle(item).replace(/^(?:premiere|repeat|replay|rerun) /,"").replace(/ (?:repeat|replay|rerun|encore)$/,""));
}
export function regularOneShow(item) {
  if(!oneShowTitle(item) || item.channel!=="bbc-one" || item.status!=="confirmed" ||
      !item.start || item.providerNewFlag===false || editorialReplay(item) ||
      /\b(?:repeat|replay|rerun|encore)\b/.test(normalize(item.title))) return false;
  const day=irelandDate(item.start);
  if(item.originalDate && validDate(item.originalDate) && item.originalDate!==day) return false;
  return item.providerNewFlag===true || item.providerNewLabel===true ||
    item.originalDate===day ||
    /\b(?:new|live|premiere|first run|first airing|first broadcast)\b/.test(normalize(item.broadcast??"")) ||
    /^\s*(?:new|live|premiere)\s*:/i.test(item.title??"");
}
function oneShowAllowed(item,preferences) {
  return !oneShowTitle(item) || regularOneShow(item) &&
    !preferences.unfollowed.some(name=>/^(?:the )?one show$/.test(normalize(name)));
}
// Personal news is restricted to the two owner-selected broadcasters.
function personalNewsAllowed(item) {
  return item.category !== "News" || ["rte-one","rte2","rte-news","5"].includes(item.channel);
}
// Significance is episode-specific verified evidence, not a series popularity score.
function headlineSoap(item) {
  return item.category === "Soaps" && (regularSoap(item) || firstRunSoap(item)) &&
    item.source === "verified" && Number(item.significance) >= 4;
}
function regularNews(item) {
  if (item.category !== "News" || !personalNewsAllowed(item) || editorialReplay(item)) return false;
  const bulletin=bulletinIdentity(item);
  return !!bulletin && bulletin[2].includes(item.channel);
}
// A default bulletin or soap can qualify without a follow, but must
// never restore a programme the reader explicitly switched off.
function regularOptOut(item,preferences) {
  if (!preferences.unfollowed?.length || !["News","Soaps"].includes(item.category)) return false;
  const bulletin=bulletinIdentity(item);
  const names=[programmeTitle(item),...(bulletin?.[1]??[])];
  if (bulletin?.[0].startsWith("five-")) names.push("5 news");
  if (bulletin?.[0].startsWith("virgin-")) names.push("virgin media news");
  return preferences.unfollowed.some(name=>names.includes(normalize(name)));
}
function regularWrestling(item) {
  return item.competition==="WWE" && !!item.following && liveSportEligible(item) &&
    /^wwe (?:raw|nxt|smackdown)(?: |$)/.test(programmeTitle(item));
}
export function dailyEditorialPriority(item,preferences,day=item.date,time=item.start?localTime(item.start):"12:00") {
  const base=editorialPriority(item,preferences);
  if (!weekdayEditorial(day,time) || preferences.saved.includes(item.id)) return base;
  if (item.category==="Sport") {
    if (protectedWeekdaySport(item,preferences)) return Math.max(base,85);
    return Math.min(base,5)+Number(item.editorial?.fit||0)/4;
  }
  if (item.category==="News" && (regularNews(item) || item.following || item.editorial?.exceptionalProgramme)) return Math.max(base,24);
  if (item.category==="Soaps" && (item.following && firstRunSoap(item) || regularSoap(item))) return Math.max(base,23);
  if (item.category==="Films" && qualifiedSelection(item)) return base+3;
  return base;
}
export function sportingPriority(item) {
  if (!liveSportEligible(item)) return 0;
  if (irishFootballQualifier(item)) return 96;
  const rugby=rugbyHighlightPriority(item), province=provincePriority(item);
  if (rugby===100) return 100;
  if (footballFinalsTournament(item)) return 88;
  if (premiumWrestling(item)) return 90;
  if (rugby>80) return 83+(rugby-80);
  const stage=championshipStage(item);
  if (stage) return 79+stage;
  if (rugby===80) return 79;
  if (province>1) return 70+province;
  if (priorityDarts(item)) return 71;
  if (province===1) return 70;
  if (protectedNFL(item) && nflOverviewRank(item)>0) return 60+nflOverviewRank(item)/10;
  if (item.editorial?.priorityTeam) return 60;
  if (item.editorial?.decider) return 55;
  return 0;
}
export function daytimeFilmWindow(item) {
  if (item.category !== "Films" || !item.start) return null;
  const day=irelandDate(item.start), time=localTime(item.start);
  const weekday=new Date(day+"T12:00:00Z").getUTCDay();
  if (time<"09:00" || time>="18:00") return null;
  return weekday===0 || weekday===6 ? "weekend" : "weekday";
}
// Event identity and positive schedule evidence, never assumed annual dates.
export function majorEvent(item) {
  if (item.status !== "confirmed" || item.publicationEligible === false || item.stale || editorialReplay(item)) return null;
  const title = programmeTitle(item), competition = normalize(item.competition);
  if (/\b(?:highlights?|preview|countdown|review|recap|archive|documentary|behind the scenes|classic|replay|repeat)\b/.test(title)) return null;
  if (item.category === "Sport" && liveSportEligible(item)) {
    if (irishFootballQualifier(item)) return "Republic of Ireland football qualifier";
    if (footballFinalsTournament(item)) return "Major international tournament";
    if (worldSnooker(item) && championshipStage(item)) return "World Snooker Championship knockout stage";
    const rugbyScope=rugbyEditorialScope(item);
    if (rugbyHighlightPriority(item)>0 && rugbyScope===false) return "Major international rugby";
    if (rugbyScope!==null) return rugbyScope || null;
    if (competition === "six nations" || /\b(?:six nations|super bowl|nba finals|royal rumble|wrestlemania|cheltenham festival|24 hours of le mans|le mans 24 hours|indianapolis 500|indy 500)\b/.test(title)) return "Major sporting occasion";
    if (["formula 1","f1","motogp"].includes(competition) && /\b(?:grand prix|race|qualifying|sprint)\b/.test(title) && !/\b(?:practice|paddock|talk)\b/.test(title)) return "Major motorsport session";
    if (/\b(?:grand prix|f1 race|formula 1 race|motogp race)\b/.test(title) && /\b(?:formula 1|f1|motogp)\b/.test(title)) return "Major motorsport session";
    const rugby = ["six nations","united rugby championship","european champions cup","european challenge cup","rugby world cup"].includes(competition);
    if (rugby && (item.teams??[]).some(team=>["ireland","munster","leinster","ulster","connacht","ireland rugby","munster rugby","leinster rugby","ulster rugby","connacht rugby"].includes(normalize(team)))) return "Irish rugby interest";
    if (item.source === "verified" && Number(item.significance)>=4 && (item.teams??[]).some(team=>["ireland","republic of ireland","team ireland"].includes(normalize(team)))) return "Major Irish sporting interest";
  }
  if (item.category === "TV" && item.start &&
      (/^(?:the )?(?:oscars|academy awards|bafta film awards|bafta television awards|golden globe awards|golden globes|primetime emmy awards|emmy awards|eurovision song contest)(?: \d{4})?(?: grand final| final| semi final(?: [12])?| ceremony)?$/.test(title)) &&
      (/\b(?:new|live|premiere|first run)\b/.test(normalize(item.broadcast)) || item.providerNewFlag===true || item.providerNewLabel===true || /^\s*(?:live|new)\b/i.test(item.title))) return "Major cultural occasion";
  return null;
}
export function seasonalPick(item, curated = null) {
  const day = item.date ?? (item.start ? irelandDate(item.start) : "");
  if (!validDate(day) || editorialReplay(item)) return false;
  if (day.slice(5)<"12-01" && day.slice(5)>"01-06") {
    const occasion=festiveDate(day);
    if (!occasion || !["TV","Radio"].includes(item.category) ||
        !(item.source==="verified" && Number(item.significance)>=4 ||
          item.status==="confirmed" && item.start && (item.providerNewFlag || item.providerNewLabel ||
          /\b(?:new|live|premiere|first run)\b/.test(normalize(item.broadcast))))) return false;
    const match=occasion.startsWith("Easter") ? /\beaster\b/ :
      occasion==="St Patrick’s Day" ? /\bst patrick s day\b/ : /\bbank holiday\b/;
    return match.test(programmeTitle(item)) && /\b(?:concert|special|festival|parade|gala|performance)\b/.test(programmeTitle(item));
  }
  const title = item.category==="Films" ? programmeTitle({...item,title:item.title.replace(/\s+\((?:18|19|20)\d{2}\)\s*$/,"")}).replace(item.channel==="tg4"?/^scannan /:/(?!)/,"") : programmeTitle(item);
  const knownFilm = /^(?:white christmas|scrooge|the bishop s wife|the shop around the corner|meet me in st louis|it s a wonderful life|the muppet christmas carol|the nightmare before christmas|national lampoon s christmas vacation|home alone(?: 2 lost in new york)?|miracle on 34th street|a christmas carol|the polar express|elf|love actually|the snowman|arthur christmas|a boy called christmas)$/.test(title);
  if (item.category === "Films") return knownFilm && !!curated && curated.recommendationEligible!==false &&
    (["classic","acclaimed"].includes(curated.filmTier) || curated.modernClassic===true);
  if (!["TV","Radio"].includes(item.category)) return false;
  // Named radio strands can have several dated instalments. The schedule
  // establishes an airing only, with no first-run or playback claim.
  if (item.category === "Radio" && item.channel === "bbc-radio-3" &&
      item.source === "bbc-rms-authorised" && item.status === "confirmed" && item.start &&
      /^(?:christmas around europe|a festival of nine lessons and carols|new year s day concert from vienna)$/.test(title)) return true;
  if (item.category==="TV" && item.start && item.status==="confirmed" &&
      (item.providerNewLabel===true || normalize(item.broadcast)==="new") &&
      /^(?:capital s jingle bell ball \d{4}|capital jingle bell ball|my life at christmas with anita rani|the great festive bake off|the festive pottery throw down)$/.test(title)) return true;
  return /\b(?:new year s eve (?:concert|fireworks|special)|(?:jools holland s |jools )?annual hootenanny|new year s day concert from vienna|christmas eve special|christmas day special|christmas special|carols from king s|festival of nine lessons and carols|christmas eve concert|christmas day concert|new year s day concert|vienna new year s concert|christmas carol concert)\b/.test(title) &&
    (item.source==="verified" && Number(item.significance)>=3 || item.providerNewFlag===true || item.providerNewLabel===true || /\b(?:new|live|premiere|first run)\b/.test(normalize(item.broadcast)));
}
// Mainstream TV merits a broader blockbuster selection than
// the specialist film channels. Keep UK reception labelled provider-dependent.
const mainstreamFilmChannels = new Set(["rte-one","rte2","tg4","vm-one","vm-two","vm-three","vm-four",
  "bbc-one","bbc-one-ni","bbc-two","bbc-two-ni","bbc-four","itv1","utv","itv2","itv3","itv4","channel-4","channel-4-ni","5"]);
export function filmOutletTier(item) {
  return mainstreamFilmChannels.has(item.channel) ? "mainstream" : "specialist";
}

// Distinguish a specific long-form broadcast from a series or a short promo.
// These are subject matches, not first-run, critic or award claims.
export function discoverProgramme(item,wanted) {
  if(!["TV","News"].includes(item.category) || item.status!=="confirmed" || !item.start ||
     item.stale || item.publicationEligible===false || editorialReplay(item) ||
     !["sky-epg-authorised","tvmaze-ie","tvmaze-gb","verified"].includes(item.source) ||
     !(mainstreamFilmChannels.has(item.channel) || ["sky-arts","bbc-news","sky-documentaries","sky-atlantic","talking-pictures"].includes(item.channel))) return null;
  const title=programmeTitle(item), form=item.programmeForm;
  const minutes=(Date.parse(item.end)-Date.parse(item.start))/60000;
  if(!(minutes>=40 && minutes<=240) || /(?:\.{3}|…)$/.test(item.title) ||
     /\b(?:preview|trailer|highlights|countdown|round up|daily|breakfast|catch up|omnibus|rerun|best bits|news bulletin)\b/.test(title)) return null;
  const likes=re=>wanted.some(g=>re.test(normalize(g)));
  const arts=["sky-arts","bbc-four","bbc-two","bbc-two-ni","rte-one","rte2","tg4"].includes(item.channel);
  const music=likes(/music|orchestral|oldies|classic hits/);
  const docs=likes(/documentary|history|politics|current affairs/);
  const newShow=item.providerNewFlag!==false && (item.providerNewFlag || item.providerNewLabel ||
    /\b(?:new|premiere|first run|live)\b/.test(normalize(item.broadcast)));
  const single=!item.episodeNumber && !item.season;
  const genres=(item.genres??[]).map(normalize);
  // Named performers with a venue, or an ensemble and a work, provide
  // a subject without implying that this transmission is live.
  if(music && arts && single && minutes>=60 && (
      /^.+ live (?:at|from|in) (?:the )?(?:[a-z0-9]+ ){0,5}[a-z0-9]+$/.test(title) && /:\s*live (?:at|in|from) /i.test(item.title) ||
      /\b(?:academy of ancient music|chamber orchestra|string quartet|royal opera house|royal ballet) .+/.test(title)))
    return "An extended performance selection from the arts schedule.";
  if(docs && arts && minutes>=50 && (single || newShow) &&
      /^(?:talking pictures|the films of|a portrait of|the art of cinema|the story of cinema) .+/.test(title))
    return "A long-form portrait or retrospective for your documentary interests.";
  if(music && arts && (single || newShow || form==="concert") &&
      (form==="concert" || /\b(?:in concert|symphony orchestra|philharmonic|film scores?|concert from|anniversary show|at the bbc|behind the legend|live at montreux|classic albums|sacred arias|requiem from)\b/.test(title)) &&
      !/^(?:at the bbc|in concert|anniversary show)$/.test(title))
    return "An extended music or performance selection.";
  if(docs && (single || newShow) && (form==="interview" ||
     /^(?:the big interview|in conversation with|the newsnight interview) .+/.test(title)))
    return "A long-form interview for your current affairs interests.";
  if(docs && (single || newShow || form==="retrospective") &&
     ((form==="behind the scenes" && newShow || form==="retrospective") ||
      /\b(?:the making of|behind the scenes of|a history of|years of|a life in|in (?:his|her|their) own words)\b/.test(title) ||
      (form==="documentary" || genres.includes("documentary")) &&
      (newShow || genres.some(g=>["history","politics","music"].includes(g)))))
    return "A special feature for your documentary and history interests.";
  if(likes(/comedy/) && (single || newShow) && (form==="stand-up" || /\bstand up (?:comedy )?special\b/.test(title)))
    return "A stand-up special for your comedy interests.";
  return null;
}

// Give new, evidenced one-offs a route into the existing editorial sections.
export function exceptionalProgramme(item, genres, wanted, curated) {
  if (!["TV","News"].includes(item.category) || item.status!=="confirmed" || !item.start ||
      item.stale || item.publicationEligible===false || editorialReplay(item) ||
      item.providerNewFlag===false || /(?:plus-?1|\+1)$/.test(item.channel??"") ||
      /\+\s*1\s*(?:hd)?$/i.test(item.outlet??"")) return null;
  const title=programmeTitle(item), broadcast=normalize(item.broadcast);
  if (!(/\b(?:new|premiere|first run|first airing|first broadcast|live)\b/.test(broadcast) ||
        item.providerNewFlag===true || item.providerNewLabel===true ||
        /^\s*(?:new|live|premiere)\s*:/i.test(item.title??""))) return null;
  const interests=genres.filter(g=>wanted.some(w=>normalize(w)===g));
  const documented=item.source==="verified" && Number(item.significance)>=4;
  const strong=Number(curated?.reputation)>=3 || Number(item.tmdb?.voteCount)>=100 && Number(item.tmdb?.rating)>=7.8;
  const context=!!(item.theme || item.guests || item.performers || item.musicalGuests);
  if (item.category==="TV" && interests.some(g=>["documentary","history","film history","music documentary","sport documentary"].includes(g)) &&
      (documented||strong)) return "Noteworthy new documentary";
  if (documented && context && /\b(?:concert|recital|orchestra|proms|music special|retrospective)\b/.test(title) &&
      wanted.some(w=>/music|oldies|classic hits/.test(normalize(w)))) return "Special music programme";
  if (documented && context && /\b(?:interview|in conversation|documentary|investigation|special report)\b/.test(title) &&
      (interests.length || item.category==="News")) return "Exceptional interview or special";
  return null;
}
// Do not let a cached episode keep an expired guest list, or show it on a
// different broadcast. Manual credits otherwise age with their own listing.
const creditFields = ["hosts","guests","musicalGuests","performers"];
export function currentCredits(item, now) {
  if (!creditFields.some(field=>item[field])) return item;
  const age = now.valueOf()-Date.parse(item.creditsVerifiedAt);
  const eligible = !isStale(item, now) && item.publicationEligible!==false &&
    ["confirmed","announced"].includes(item.status) &&
    (!item.creditsVerifiedAt || (age>=0 && age<=36*3600000));
  const result={...item};
  for (const field of creditFields) {
    const names = eligible ? [item[field]].flat().filter(name=>typeof name==="string" && name.trim()) : [];
    if (names.length) result[field]=[...new Set(names)];
    else delete result[field];
  }
  if (!eligible) delete result.creditsVerifiedAt;
  return result;
}

function filmTitle(item) {
  // A strand or presentation label is not part of the work's identity.
  const title=programmeTitle(item).replace(/^(?:premiere|film premiere) /,"");
  const work=item.channel==="tg4" ? title.replace(/^(?:scannan|an western) /,"") : title;
  return work.replace(/^(?:a |the )?shaun the sheep (?:the )?movie$/,"shaun the sheep movie");
}

function isFilm(item) {
  return item.category==="Films" || item.category==="Streaming" && (item.mediaType??item.tmdb?.mediaType)==="movie";
}

// Titles catalogued only as dated editions need a date even for a
// bare-title favourite. Cache the index with its immutable catalogue.
const datedTitles=new WeakMap();
function needsEdition(title,editorial) {
  if(!datedTitles.has(editorial)) {
    const names=new Set();
    for(const [key,entry] of Object.entries(editorial)) {
      if(entry.category==="Films" && entry.year && key.endsWith(" "+entry.year))
        names.add(key.slice(0,-5));
    }
    datedTitles.set(editorial,names);
  }
  return datedTitles.get(editorial).has(title);
}

function qualifiedSelection(item) {
  if(item.category!=="Films" && item.category!=="Streaming") return true;
  return Number(item.editorial?.fit)>=3.5 && item.editorial.recommendationEligible!==false;
}

// Owner film editorial survey, rounds 1–12, 17 December 2026.
// Explicit ratings are recommendation preferences, not schedule/source evidence.
// Retain title, release year and round for auditability and safe future updates.
// Keep inline so the portable edition and reader use the same local dataset.
export const filmSurveyRecords = Object.freeze([
  Object.freeze(["One Battle After Another",2025,"B",1]),
  Object.freeze(["Sinners",2025,"B",1]),
  Object.freeze(["No Country for Old Men",2007,"B",1]),
  Object.freeze(["The Bourne Ultimatum",2007,"B",1]),
  Object.freeze(["Terminator 2: Judgment Day",1991,"B",1]),
  Object.freeze(["Indiana Jones and the Last Crusade",1989,"B",1]),
  Object.freeze(["Mad Max",1979,"B",1]),
  Object.freeze(["Mission: Impossible – Ghost Protocol",2011,"B",1]),
  Object.freeze(["Spider-Man 2",2004,"B",1]),
  Object.freeze(["Sleepless in Seattle",1993,"B",1]),
  Object.freeze(["Ghostbusters",1984,"C",1]),
  Object.freeze(["Rocketman",2019,"C",1]),
  Object.freeze(["The Phoenician Scheme",2025,"C",1]),
  Object.freeze(["Almost Famous",2000,"C",1]),
  Object.freeze(["District 9",2009,"C",1]),
  Object.freeze(["Superbad",2007,"C",1]),
  Object.freeze(["Mickey 17",2025,"C",1]),
  Object.freeze(["The Accountant",2016,"C",1]),
  Object.freeze(["Stillwater",2021,"C",1]),
  Object.freeze(["Coach Carter",2005,"C",1]),
  Object.freeze(["I Saw the TV Glow",2024,"C",1]),
  Object.freeze(["The Mummy",1999,"C",1]),
  Object.freeze(["Air",2023,"C",1]),
  Object.freeze(["Polite Society",2023,"C",1]),
  Object.freeze(["Meet the Parents",2000,"C",1]),
  Object.freeze(["Deep Impact",1998,"C",1]),
  Object.freeze(["Terms of Endearment",1983,"C",1]),
  Object.freeze(["Arthur Christmas",2011,"D",1]),
  Object.freeze(["Black Bag",2025,"D",1]),
  Object.freeze(["Free Guy",2021,"D",1]),
  Object.freeze(["The Bridge on the River Kwai",1957,"A",2]),
  Object.freeze(["Die Hard",1988,"B",2]),
  Object.freeze(["Home Alone",1990,"B",2]),
  Object.freeze(["Dog Day Afternoon",1975,"B",2]),
  Object.freeze(["The Bourne Supremacy",2004,"B",2]),
  Object.freeze(["Snatch",2000,"B",2]),
  Object.freeze(["Spider-Man",2002,"B",2]),
  Object.freeze(["Mission: Impossible – Rogue Nation",2015,"B",2]),
  Object.freeze(["Indiana Jones and the Temple of Doom",1984,"B",2]),
  Object.freeze(["A Foreign Affair",1948,"B",2]),
  Object.freeze(["Along Came a Spider",2001,"B",2]),
  Object.freeze(["Hellboy II: The Golden Army",2008,"B",2]),
  Object.freeze(["American Gangster",2007,"C",2]),
  Object.freeze(["Harvey",1950,"C",2]),
  Object.freeze(["The Da Vinci Code",2006,"C",2]),
  Object.freeze(["Mrs Doubtfire",1993,"C",2]),
  Object.freeze(["The Girl on the Train",2016,"C",2]),
  Object.freeze(["Drive-Away Dolls",2024,"C",2]),
  Object.freeze(["Home Alone 2: Lost in New York",1992,"C",2]),
  Object.freeze(["Youth",2015,"C",2]),
  Object.freeze(["Fast & Furious 6",2013,"C",2]),
  Object.freeze(["Aquaman",2018,"C",2]),
  Object.freeze(["Violent Night",2022,"C",2]),
  Object.freeze(["Stagecoach",1966,"C",2]),
  Object.freeze(["Knight and Day",2010,"C",2]),
  Object.freeze(["The Invitation",2022,"C",2]),
  Object.freeze(["Lurker",2025,"C",2]),
  Object.freeze(["The Grinch",2018,"C",2]),
  Object.freeze(["RocknRolla",2008,"D",2]),
  Object.freeze(["Angels & Demons",2009,"D",2]),
  Object.freeze(["A Clockwork Orange",1971,"A",3]),
  Object.freeze(["Heat",1995,"B",3]),
  Object.freeze(["Arrival",2016,"B",3]),
  Object.freeze(["The Untouchables",1987,"B",3]),
  Object.freeze(["Titanic",1997,"B",3]),
  Object.freeze(["Men in Black",1997,"B",3]),
  Object.freeze(["Mission: Impossible – Fallout",2018,"B",3]),
  Object.freeze(["Chicago",2002,"B",3]),
  Object.freeze(["Legends of the Fall",1994,"B",3]),
  Object.freeze(["Mad Max Beyond Thunderdome",1985,"B",3]),
  Object.freeze(["Trance",2013,"B",3]),
  Object.freeze(["The Mark of Zorro",1940,"B",3]),
  Object.freeze(["Batman Forever",1995,"B",3]),
  Object.freeze(["Winchester '73",1950,"C",3]),
  Object.freeze(["Bohemian Rhapsody",2018,"C",3]),
  Object.freeze(["Escape to Victory",1981,"C",3]),
  Object.freeze(["Safe House",2012,"C",3]),
  Object.freeze(["21 Jump Street",2012,"C",3]),
  Object.freeze(["22 Jump Street",2014,"C",3]),
  Object.freeze(["Babe",1995,"C",3]),
  Object.freeze(["Lee",2023,"C",3]),
  Object.freeze(["Glass",2019,"C",3]),
  Object.freeze(["Crash Dive",1943,"C",3]),
  Object.freeze(["Happiest Season",2020,"C",3]),
  Object.freeze(["How to Have Sex",2023,"C",3]),
  Object.freeze(["Ron's Gone Wrong",2021,"C",3]),
  Object.freeze(["Venom",2018,"C",3]),
  Object.freeze(["xXx",2002,"C",3]),
  Object.freeze(["The Addams Family",1991,"C",3]),
  Object.freeze(["Revolver",2005,"C",3]),
  Object.freeze(["Raiders of the Lost Ark",1981,"A",4]),
  Object.freeze(["Batman",1989,"A",4]),
  Object.freeze(["Batman Returns",1992,"A",4]),
  Object.freeze(["Jaws",1975,"B",4]),
  Object.freeze(["The Green Mile",1999,"B",4]),
  Object.freeze(["Django Unchained",2012,"B",4]),
  Object.freeze(["Cool Hand Luke",1967,"B",4]),
  Object.freeze(["Scarface",1983,"B",4]),
  Object.freeze(["The Bourne Identity",2002,"B",4]),
  Object.freeze(["Cast Away",2000,"B",4]),
  Object.freeze(["The Caine Mutiny",1954,"B",4]),
  Object.freeze(["First Blood",1982,"B",4]),
  Object.freeze(["Enter the Dragon",1973,"B",4]),
  Object.freeze(["The Bodyguard",1992,"B",4]),
  Object.freeze(["Robin Hood: Prince of Thieves",1991,"B",4]),
  Object.freeze(["For Whom the Bell Tolls",1943,"B",4]),
  Object.freeze(["Detroit",2017,"B",4]),
  Object.freeze(["Rambo: First Blood Part II",1985,"B",4]),
  Object.freeze(["A Room with a View",1985,"B",4]),
  Object.freeze(["Robin and Marian",1976,"B",4]),
  Object.freeze(["Red Dragon",2002,"C",4]),
  Object.freeze(["Sherlock Holmes",2009,"C",4]),
  Object.freeze(["Weapons",2025,"C",4]),
  Object.freeze(["The Equalizer",2014,"C",4]),
  Object.freeze(["Heretic",2024,"C",4]),
  Object.freeze(["Better Man",2024,"C",4]),
  Object.freeze(["Mr. & Mrs. Smith",2005,"C",4]),
  Object.freeze(["Jackie",2016,"C",4]),
  Object.freeze(["Prey",2022,"C",4]),
  Object.freeze(["Pearl",2022,"C",4]),
  Object.freeze(["Blade Runner 2049",2017,"A",5]),
  Object.freeze(["Total Recall",1990,"A",5]),
  Object.freeze(["Braveheart",1995,"A",5]),
  Object.freeze(["Predator",1987,"B",5]),
  Object.freeze(["Tombstone",1993,"B",5]),
  Object.freeze(["Public Enemies",2009,"B",5]),
  Object.freeze(["The Mission",1986,"B",5]),
  Object.freeze(["Three Billboards Outside Ebbing, Missouri",2017,"B",5]),
  Object.freeze(["Leave Her to Heaven",1945,"B",5]),
  Object.freeze(["Dawn of the Planet of the Apes",2014,"B",5]),
  Object.freeze(["War for the Planet of the Apes",2017,"B",5]),
  Object.freeze(["Attack the Block",2011,"B",5]),
  Object.freeze(["Bone Tomahawk",2015,"B",5]),
  Object.freeze(["The Creator",2023,"B",5]),
  Object.freeze(["Slow West",2015,"B",5]),
  Object.freeze(["A Quiet Place Part II",2020,"B",5]),
  Object.freeze(["Bugonia",2025,"B",5]),
  Object.freeze(["Wicked: For Good",2025,"B",5]),
  Object.freeze(["Pig",2021,"C",5]),
  Object.freeze(["Talk to Me",2022,"C",5]),
  Object.freeze(["Venom: Let There Be Carnage",2021,"C",5]),
  Object.freeze(["Calm with Horses",2019,"C",5]),
  Object.freeze(["Anna",2019,"C",5]),
  Object.freeze(["Cocaine Bear",2023,"C",5]),
  Object.freeze(["I.S.S.",2023,"C",5]),
  Object.freeze(["Beast",2022,"C",5]),
  Object.freeze(["Inferno",2016,"C",5]),
  Object.freeze(["Sherlock Holmes: A Game of Shadows",2011,"C",5]),
  Object.freeze(["Ghostbusters II",1989,"C",5]),
  Object.freeze(["Star Trek Generations",1994,"C",5]),
  Object.freeze(["Goodfellas",1990,"B",6]),
  Object.freeze(["Catch Me If You Can",2002,"B",6]),
  Object.freeze(["Philadelphia",1993,"B",6]),
  Object.freeze(["True Grit",2010,"C",6]),
  Object.freeze(["The Hunt for Red October",1990,"C",6]),
  Object.freeze(["The Quiet Girl",2022,"C",6]),
  Object.freeze(["The Perfect Storm",2000,"C",6]),
  Object.freeze(["The Florida Project",2017,"C",6]),
  Object.freeze(["Clear and Present Danger",1994,"C",6]),
  Object.freeze(["Molly's Game",2017,"C",6]),
  Object.freeze(["Dreamgirls",2006,"C",6]),
  Object.freeze(["Entrapment",1999,"C",6]),
  Object.freeze(["Shaft",2000,"C",6]),
  Object.freeze(["Murder by Numbers",2002,"C",6]),
  Object.freeze(["The Bank Job",2008,"C",6]),
  Object.freeze(["Kingsman: The Golden Circle",2017,"C",6]),
  Object.freeze(["The Incredible Shrinking Man",1957,"C",6]),
  Object.freeze(["Gunman's Walk",1958,"C",6]),
  Object.freeze(["The Virginian",1946,"C",6]),
  Object.freeze(["Missing",2023,"C",6]),
  Object.freeze(["Drop",2025,"C",6]),
  Object.freeze(["Blitz",2011,"C",6]),
  Object.freeze(["Caught Stealing",2025,"C",6]),
  Object.freeze(["Materialists",2025,"C",6]),
  Object.freeze(["I Swear",2025,"C",6]),
  Object.freeze(["A Big Bold Beautiful Journey",2025,"C",6]),
  Object.freeze(["How to Make a Killing",2026,"C",6]),
  Object.freeze(["King Ivory",2024,"C",6]),
  Object.freeze(["Barron's Cove",2024,"C",6]),
  Object.freeze(["Downton Abbey: The Grand Finale",2025,"U",6]),
  Object.freeze(["Knives Out",2019,"B",7]),
  Object.freeze(["The Holdovers",2023,"B",7]),
  Object.freeze(["Rise of the Planet of the Apes",2011,"B",7]),
  Object.freeze(["Shaun of the Dead",2004,"B",7]),
  Object.freeze(["Anora",2024,"B",7]),
  Object.freeze(["T2 Trainspotting",2017,"B",7]),
  Object.freeze(["The Last Duel",2021,"C",7]),
  Object.freeze(["Big Trouble in Little China",1986,"C",7]),
  Object.freeze(["Hamnet",2025,"C",7]),
  Object.freeze(["Nobody",2021,"C",7]),
  Object.freeze(["Everything Everywhere All at Once",2022,"C",7]),
  Object.freeze(["Alita: Battle Angel",2019,"C",7]),
  Object.freeze(["The Menu",2022,"C",7]),
  Object.freeze(["May December",2023,"C",7]),
  Object.freeze(["Wrath of Man",2021,"C",7]),
  Object.freeze(["The Fury",1978,"C",7]),
  Object.freeze(["Nope",2022,"C",7]),
  Object.freeze(["Gran Turismo",2023,"C",7]),
  Object.freeze(["The King's Man",2021,"C",7]),
  Object.freeze(["Mrs Harris Goes to Paris",2022,"C",7]),
  Object.freeze(["All of Us Strangers",2023,"C",7]),
  Object.freeze(["Plane",2023,"C",7]),
  Object.freeze(["The First Omen",2024,"C",7]),
  Object.freeze(["Valentine's Day",2010,"C",7]),
  Object.freeze(["Black Dog",2024,"C",7]),
  Object.freeze(["American Star",2024,"C",7]),
  Object.freeze(["The Cut",2024,"C",7]),
  Object.freeze(["All We Imagine as Light",2024,"C",7]),
  Object.freeze(["Die Hard 2",1990,"D",7]),
  Object.freeze(["Boyz n the Hood",1991,"U",7]),
  Object.freeze(["Singin' in the Rain",1952,"A",8]),
  Object.freeze(["Stand by Me",1986,"B",8]),
  Object.freeze(["The Lost Boys",1987,"B",8]),
  Object.freeze(["Basic Instinct",1992,"B",8]),
  Object.freeze(["Kindergarten Cop",1990,"B",8]),
  Object.freeze(["My Girl",1991,"B",8]),
  Object.freeze(["See No Evil, Hear No Evil",1989,"B",8]),
  Object.freeze(["Notting Hill",1999,"C",8]),
  Object.freeze(["The Wedding Singer",1998,"C",8]),
  Object.freeze(["Indiana Jones and the Kingdom of the Crystal Skull",2008,"C",8]),
  Object.freeze(["Sixteen Candles",1984,"C",8]),
  Object.freeze(["All That Heaven Allows",1955,"C",8]),
  Object.freeze(["Escape from Pretoria",2020,"C",8]),
  Object.freeze(["The First Wives Club",1996,"C",8]),
  Object.freeze(["Weird Science",1985,"C",8]),
  Object.freeze(["Kingpin",1996,"C",8]),
  Object.freeze(["Roxanne",1987,"C",8]),
  Object.freeze(["Look Who's Talking",1989,"C",8]),
  Object.freeze(["The Brady Bunch Movie",1995,"C",8]),
  Object.freeze(["Shazam!",2019,"C",8]),
  Object.freeze(["Evil Dead",2013,"C",8]),
  Object.freeze(["A Christmas Carol",1984,"C",8]),
  Object.freeze(["The Warrior",2001,"C",8]),
  Object.freeze(["The Last Tree",2019,"C",8]),
  Object.freeze(["Love Me",2024,"C",8]),
  Object.freeze(["The Choral",2025,"C",8]),
  Object.freeze(["They Will Kill You",2026,"C",8]),
  Object.freeze(["New Life",2023,"C",8]),
  Object.freeze(["The Amazing Spider-Man",2012,"D",8]),
  Object.freeze(["The Amazing Spider-Man 2",2014,"D",8]),
  Object.freeze(["The Shining",1980,"B",9]),
  Object.freeze(["Dirty Harry",1971,"B",9]),
  Object.freeze(["The Hunger Games",2012,"B",9]),
  Object.freeze(["The Hunger Games: Catching Fire",2013,"B",9]),
  Object.freeze(["28 Years Later",2025,"B",9]),
  Object.freeze(["Zoolander",2001,"B",9]),
  Object.freeze(["28 Years Later: The Bone Temple",2026,"C",9]),
  Object.freeze(["The Holiday",2006,"C",9]),
  Object.freeze(["Meet the Fockers",2004,"C",9]),
  Object.freeze(["The Personal History of David Copperfield",2019,"C",9]),
  Object.freeze(["Magnificent Obsession",1954,"C",9]),
  Object.freeze(["Monkey Business",1952,"C",9]),
  Object.freeze(["The Golden Compass",2007,"C",9]),
  Object.freeze(["Uncharted",2022,"C",9]),
  Object.freeze(["Daredevil",2003,"C",9]),
  Object.freeze(["Ghostbusters",2016,"C",9]),
  Object.freeze(["Fast & Furious 7",2015,"C",9]),
  Object.freeze(["We're the Millers",2013,"C",9]),
  Object.freeze(["Last Christmas",2019,"C",9]),
  Object.freeze(["Lake Placid",1999,"C",9]),
  Object.freeze(["Johnny Mnemonic",1995,"C",9]),
  Object.freeze(["Critters",1986,"C",9]),
  Object.freeze(["Black Phone 2",2025,"C",9]),
  Object.freeze(["The Major and the Minor",1942,"C",9]),
  Object.freeze(["The Missionary",1982,"C",9]),
  Object.freeze(["The Story of Robin Hood and His Merrie Men",1952,"C",9]),
  Object.freeze(["Rosaline",2022,"C",9]),
  Object.freeze(["Olympus Has Fallen",2013,"D",9]),
  Object.freeze(["Twelve O'Clock High",1949,"D",9]),
  Object.freeze(["The Gunfighter",1950,"D",9]),
  Object.freeze(["Smokey and the Bandit",1977,"C",10]),
  Object.freeze(["Scrooged",1988,"C",10]),
  Object.freeze(["Kong: Skull Island",2017,"C",10]),
  Object.freeze(["The Scorpion King",2002,"C",10]),
  Object.freeze(["White House Down",2013,"C",10]),
  Object.freeze(["Shenandoah",1965,"C",10]),
  Object.freeze(["The Spoilers",1942,"C",10]),
  Object.freeze(["The Last Wagon",1956,"C",10]),
  Object.freeze(["The Card Counter",2021,"C",10]),
  Object.freeze(["It Should Happen to You",1954,"C",10]),
  Object.freeze(["Voyage to the Bottom of the Sea",1961,"C",10]),
  Object.freeze(["Earth vs. the Flying Saucers",1956,"C",10]),
  Object.freeze(["How the Grinch Stole Christmas",2000,"C",10]),
  Object.freeze(["Borat Subsequent Moviefilm",2020,"C",10]),
  Object.freeze(["Little Fockers",2010,"C",10]),
  Object.freeze(["Next Goal Wins",2023,"C",10]),
  Object.freeze(["The Actors",2003,"C",10]),
  Object.freeze(["The Art of Racing in the Rain",2019,"C",10]),
  Object.freeze(["Butcher's Crossing",2022,"C",10]),
  Object.freeze(["Catch Me Daddy",2014,"C",10]),
  Object.freeze(["Fisherman's Friends: One and All",2022,"C",10]),
  Object.freeze(["Legion",2010,"C",10]),
  Object.freeze(["Black Christmas",2019,"C",10]),
  Object.freeze(["Almost Christmas",2016,"C",10]),
  Object.freeze(["Genie",2023,"C",10]),
  Object.freeze(["California Schemin'",2025,"C",10]),
  Object.freeze(["Zoolander 2",2016,"D",10]),
  Object.freeze(["Transformers: Dark of the Moon",2011,"D",10]),
  Object.freeze(["Transformers: Age of Extinction",2014,"D",10]),
  Object.freeze(["Transporter 3",2008,"D",10]),
  Object.freeze(["Lethal Weapon",1987,"B",11]),
  Object.freeze(["Lethal Weapon 2",1989,"B",11]),
  Object.freeze(["Demolition Man",1993,"B",11]),
  Object.freeze(["Days of Thunder",1990,"B",11]),
  Object.freeze(["Bad Boys",1995,"B",11]),
  Object.freeze(["Gremlins 2: The New Batch",1990,"B",11]),
  Object.freeze(["Jurassic Park III",2001,"B",11]),
  Object.freeze(["Anastasia",1997,"B",11]),
  Object.freeze(["First Knight",1995,"C",11]),
  Object.freeze(["High Plains Drifter",1973,"C",11]),
  Object.freeze(["About Last Night",1986,"C",11]),
  Object.freeze(["The Wiz",1978,"C",11]),
  Object.freeze(["Paulie",1998,"C",11]),
  Object.freeze(["Jack Frost",1998,"C",11]),
  Object.freeze(["The Mummy: Tomb of the Dragon Emperor",2008,"C",11]),
  Object.freeze(["It Came from Outer Space",1953,"C",11]),
  Object.freeze(["The Lost World",1960,"C",11]),
  Object.freeze(["They Rode West",1954,"C",11]),
  Object.freeze(["Battleship",2012,"C",11]),
  Object.freeze(["Taxi",2004,"C",11]),
  Object.freeze(["Paul",2011,"C",11]),
  Object.freeze(["Dad's Army",1971,"C",11]),
  Object.freeze(["She's Out of My League",2010,"C",11]),
  Object.freeze(["Instant Family",2018,"C",11]),
  Object.freeze(["Coming 2 America",2021,"C",11]),
  Object.freeze(["Boxing Day",2021,"C",11]),
  Object.freeze(["Mother's Pride",2026,"C",11]),
  Object.freeze(["Practical Magic 2",2026,"C",11]),
  Object.freeze(["Transformers: Revenge of the Fallen",2009,"D",11]),
  Object.freeze(["Bride Wars",2009,"D",11]),
  Object.freeze(["12 Years a Slave",2013,"A",12]),
  Object.freeze(["Speed",1994,"B",12]),
  Object.freeze(["The Martian",2015,"B",12]),
  Object.freeze(["Ad Astra",2019,"B",12]),
  Object.freeze(["Last Night in Soho",2021,"B",12]),
  Object.freeze(["Fury",2014,"B",12]),
  Object.freeze(["Withnail and I",1987,"B",12]),
  Object.freeze(["Under the Skin",2013,"B",12]),
  Object.freeze(["Love Actually",2003,"B",12]),
  Object.freeze(["Talladega Nights: The Ballad of Ricky Bobby",2006,"B",12]),
  Object.freeze(["Sexy Beast",2000,"C",12]),
  Object.freeze(["The Mechanic",2011,"C",12]),
  Object.freeze(["Peppermint",2018,"C",12]),
  Object.freeze(["Can You Ever Forgive Me?",2018,"C",12]),
  Object.freeze(["My Stepmother Is an Alien",1988,"C",12]),
  Object.freeze(["How to Talk to Girls at Parties",2017,"C",12]),
  Object.freeze(["Midway",2019,"C",12]),
  Object.freeze(["Hustlers",2019,"C",12]),
  Object.freeze(["Queenpins",2021,"C",12]),
  Object.freeze(["The Beast",2023,"C",12]),
  Object.freeze(["We're All Going to the World's Fair",2021,"C",12]),
  Object.freeze(["The Second Act",2024,"C",12]),
  Object.freeze(["Deerskin",2019,"C",12]),
  Object.freeze(["Death to Smoochy",2002,"C",12]),
  Object.freeze(["Addams Family Values",1993,"C",12]),
  Object.freeze(["Paddington",2014,"C",12]),
  Object.freeze(["Paddington 2",2017,"C",12]),
  Object.freeze(["Casper",1995,"C",12]),
  Object.freeze(["Bumblebee",2018,"D",12]),
  Object.freeze(["Transformers: The Last Knight",2017,"D",12]),
]);
const filmSurveyIndex = new Map(filmSurveyRecords.map(([title,year,rating])=>[normalize(title)+"|"+year,rating]));
export function surveyFilmRating(item) {
  if(item.category!=="Films" || (item.mediaType??item.tmdb?.mediaType??"movie")!=="movie" ||
      item.tmdb?.mediaType && item.tmdb.mediaType!=="movie" || /(?:\.{3}|…)/.test(item.title??"") ||
      item.tmdbId && item.tmdb?.id && String(item.tmdbId)!==String(item.tmdb.id) ||
      item.imdbId && item.tmdb?.imdbId && item.imdbId!==item.tmdb.imdbId) return null;
  const suffix=/\s+\(((?:18|19|20)\d{2})\)\s*$/.exec(item.title??"");
  const years=[item.releaseYear,item.tmdb?.year,suffix?.[1]].filter(v=>v!=null&&v!=="")
    .map(v=>Number(/^(\d{4})(?:-|$)/.exec(String(v))?.[1]));
  if(!years.length || years.some(y=>!Number.isInteger(y)||y!==years[0])) return null;
  const title=filmTitle(suffix?{...item,title:item.title.slice(0,suffix.index)}:item);
  return filmSurveyIndex.get(title+"|"+years[0])??null;
}

export function editorialMatch(item, profile, preferences, editorial) {
  const survey=surveyFilmRating(item);
  // A D rating is a default editorial exclusion, not removal from the schedule.
  if(survey==="D") return null;
  const result=baseEditorialMatch(item,profile,preferences,editorial,survey);
  if(!result || !survey || survey==="U") return result;
  if(survey==="C") {
    // Existing eligible cinema remains available for context; do not create
    // eligibility from a C, and do not promote it to a default headline.
    if(preferences.saved.includes(item.id)) return {...result,surveyRating:survey};
    return {...result,surveyRating:survey,fit:Math.min(Number(result.fit),3.6),
      filmClassic:false,modernClassic:false,personalCinema:false,personalFavourite:false,
      seasonal:false,overviewPriority:false,discovery:false,exceptionalProgramme:undefined,
      forYouOnly:true};
  }
  return {...result,surveyRating:survey,fit:Math.max(Number(result.fit),survey==="A"?5:4.3)};
}

function baseEditorialMatch(item, profile, preferences, editorial, survey=null) {
  if (["cancelled", "rescheduled"].includes(item.status) || editorialReplay(item) || !lateNightFirstRunAllowed(item)) return null;
  if(item.publicationEligible===false || item.stale || !oneShowAllowed(item,preferences)) return null;
  if(regularOneShow(item)) return {fit:4.1,regularMagazine:true,
    forYouOnly:!(item.source==="verified" && Number(item.significance)>=4),
    why:"A new edition of the BBC’s early-evening magazine."};
  const metadata = item.tmdb;
  const mediaType = item.mediaType ?? metadata?.mediaType ?? (item.category === "Films" ? "movie" : item.category === "TV" ? "tv" : null);
  if (item.category==="Films" && mediaType!=="movie" || item.category==="TV" && mediaType!=="tv" ||
      metadata?.mediaType && metadata.mediaType!==mediaType) return null;
  if (mediaType==="movie" && (!isFilm(item) || /(?:\.{3}|…)/.test(item.title) ||
      item.tmdbId && metadata?.id && String(item.tmdbId)!==String(metadata.id) ||
      item.imdbId && metadata?.imdbId && item.imdbId!==metadata.imdbId)) return null;
  // Only an explicit parenthesised year disambiguates a film title. Preserve
  // numeric titles and sequels such as 1917 and Blade Runner 2049.
  const movieTitle = mediaType==="movie" || item.category==="Streaming" && !mediaType;
  const datedFilm = movieTitle && /\s+\(((?:18|19|20)\d{2})\)\s*$/.exec(item.title);
  const title = movieTitle ? filmTitle(datedFilm ? {channel:item.channel,title:item.title.slice(0,datedFilm.index)} : item) : programmeTitle(item);
  const years = (metadata?.year || item.releaseYear || datedFilm) ?
    [metadata?.year,item.releaseYear,datedFilm?.[1]]
      .map(value=>Number(/^(\d{4})(?:-|$)/.exec(value)?.[1])).filter(Number.isFinite) : [];
  const actualYear = years[0];
  const conflictingYears = years.some(y=>y!==actualYear);
  const catalogueEntry = conflictingYears ? null : (actualYear && editorial[normalize(title+" "+actualYear)] || editorial[title]);
  const compatible = !catalogueEntry?.category ||
    (mediaType==="movie" ? catalogueEntry.category==="Films" : mediaType==="tv" ? catalogueEntry.category==="TV" : catalogueEntry.category===item.category);
  const curated = compatible && catalogueEntry && (!catalogueEntry.strandChannel || catalogueEntry.strandChannel===item.channel) && (!catalogueEntry.year || years.every(y=>Number(catalogueEntry.year)===y)) ? catalogueEntry : null;
  // Explicit editorial exclusions precede every recommendation score.
  // Retain original schedule records for browsing, search and manual saves.
  if (movieTitle && [editorial[title],catalogueEntry].some(entry=>
      entry?.category==="Films" && entry.recommendationEligible===false)) return null;
  if(mediaType==="movie") {
    if(conflictingYears || !actualYear && (catalogueEntry?.requireYear || !catalogueEntry && needsEdition(title,editorial)) ||
        catalogueEntry?.category==="Films" && !curated) return null;
    // Do not mix the credits of two adaptations, even when both share a year.
    if(curated?.director && metadata?.director && !curated.director.split(", ").some(name=>
        metadata.director.split(", ").some(other=>normalize(other)===normalize(name)))) return null;
    if(curated?.cast?.length && metadata?.cast?.length>=3 &&
        !curated.cast.some(name=>metadata.cast.some(other=>normalize(other)===normalize(name)))) return null;
  }
  const identified=mediaType==="movie" && Number.isInteger(metadata?.id) && metadata.id>0 && !!actualYear &&
    ["exact-title-year","tmdb-id","imdb-id"].includes(metadata.matchMethod);
  const rating=identified ? Number(metadata.rating) : 0, votes=identified ? Number(metadata.voteCount) : 0;
  if(identified && (!Number.isFinite(rating) || rating>10 || rating<0 || !Number.isInteger(votes) || votes<0)) return null;
  const audienceQuality = votes>=250 && rating>=7.4;
  if(mediaType==="movie" && (curated?.reviewRequired || curated?.filmTier==="vintage") &&
      !(audienceQuality && rating>=7.8)) return null;
  const known = metadata ? {...metadata, ...curated} : curated;
  const favourites = mediaType === "movie" ? [...profile.favouriteFilms, ...preferences.favouriteFilms]
    : mediaType === "tv" ? [...profile.favouriteTV, ...preferences.favouriteTV] : [];
  const favourite = favourites
    .some(name => {
      const [series, season] = name.split(" — Season ");
      const film = mediaType==="movie" && /^(.+?)\s+\((\d{4})\)$/.exec(series);
      if (film) return normalize(film[1])===title && !!actualYear && years.every(y=>y===Number(film[2]));
      return normalize(series) === title && (!season || Number(season) === item.season);
    });
  const firstRun=item.providerNewFlag!==false && (item.providerNewLabel===true || item.providerNewFlag===true ||
    /\b(?:new|premiere|first run|first airing|first broadcast)\b/.test(normalize(item.broadcast??"")));
  // A local favourite adds affinity without erasing independently established
  // occasion and film evidence used by the daily and weekly selectors.
  const seasonal = seasonalPick(item,curated) && !curated?.reviewRequired;
  if (favourite) {
    // Evaluate a followed series once without title affinity so that episode
    // evidence (guests, premieres and special events) survives the follow.
    const evidence = mediaType==="tv" ? editorialMatch(item,{...profile,favouriteTV:[]},{...preferences,favouriteTV:[]},editorial) : null;
    return {...known,...evidence, seasonal:seasonal||!!evidence?.seasonal, fit:5, personalFavourite:true,
      newFavourite:mediaType==="tv" && firstRun, filmClassic:mediaType==="movie" && curated?.filmTier==="classic",
      why:evidence?.why ?? (mediaType==="movie" && curated?.why ? curated.why :
        mediaType==="tv" && firstRun ? "New from a series you follow." : "One of your favourites.")};
  }
  // Explicit late-night favourites do not depend on critic ratings or genre metadata.
  const comedy = ["TV","Streaming"].includes(item.category) && item.mediaType !== "movie" &&
    findGroup(item, profile.follow.Comedy ?? []);
  if (comedy && !preferences.unfollowed.includes(comedy) &&
      ["Real Time with Bill Maher","The Daily Show","Last Week Tonight with John Oliver","Saturday Night Live","Saturday Night Live UK"].includes(comedy)) {
    const priority = comedy === "Saturday Night Live UK";
    return {...known,fit:priority ? 5 : 4.8,lateNightFavourite:comedy,prioritySNLUK:priority,
      why:priority ? "Priority personal pick: Saturday Night Live UK." : "One of your regular late-night comedy and satire favourites."};
  }
  // A dated broadcaster announcement is not a timed listing. Preserve
  // notable festive specials even before a complete schedule is available.
  if (item.status==="announced" && item.source==="verified" && !item.start &&
      ["TV","Radio"].includes(item.category) && item.publicationEligible!==false &&
      Number(item.significance)>=4 && validDate(item.date) &&
      (item.date.slice(5)>="12-01" || item.date.slice(5)<="01-06") &&
      /\b(?:christmas|new year s|new year|festive|messiah|carols?)\b/.test(normalize([item.title,item.theme].join(" "))))
    return {fit:4.7,seasonal:true,why:item.theme||"Notable dated festive announcement; airtime to be checked."};
  // An individually reviewed broadcast can be a discovery without being a premiere.
  // Never infer a new episode or an appearance from a series title.
  if(item.category==="TV" && item.status==="confirmed" && item.start && !item.stale &&
      item.publicationEligible!==false && curated?.strandChannel && item.source==="sky-epg-authorised" &&
      curated.genres.some(g=>(preferences.genres??profile.genres).some(w=>normalize(w)===normalize(g)))) {
    return {...curated,fit:4.6,exceptionalProgramme:"Editorial selection",why:curated.why};
  }
  const event = majorEvent(item);
  if (event && item.category !== "Sport") return {...known,fit:4.9,majorEvent:event,why:event+" with confirmed schedule evidence."};
  if (seasonal && item.category === "TV") return {...known,fit:4.8,seasonal:true,why:"A notable seasonal programme."};
  if (["TV","Radio"].includes(item.category) && item.start && item.status==="confirmed" &&
      !item.stale && item.publicationEligible!==false && (item.source==="verified" || item.creditsVerifiedAt)) {
    const followed=[...(preferences.priorityFollows??[]),...preferences.extraFollows]
      .filter(n=>!preferences.unfollowed.includes(n)).map(normalize);
    const host=[item.hosts].flat().find(n=>n && followed.includes(normalize(n)));
    if(host) return {...known,fit:4.7,why:`Presented by ${host}, whom you follow.`,radioTheme:"Followed presenter"};
  }
  const flagship = flagshipTV(item);
  if (flagship && item.channel === "rte-one" && item.start && localTime(item.start) >= "19:00" &&
      !/\b(?:repeat|replay)\b/.test(normalize(item.broadcast)) && followMatch(item,profile,preferences)) {
    return {fit:4.7,regularMagazine:item.source==="verified"&&Number(item.significance)>=4&&item.broadcast==="Live",
      why:item.theme || (flagship === "late-late" ? "Flagship Irish Friday-night entertainment." : "Annual celebration of Irish sporting achievement.")};
  }
  if (item.category === "Sport") {
    if (!liveSportEligible(item) || rugbyEditorialScope(item) === false) return null;
    const followed = followMatch(item, profile, preferences);
    if (priorityDarts(item)) return {fit:5,why:"Live championship darts: an easy event to dip into, with each match carrying its own stakes in the tournament.",priorityDarts:true};
    if (["WWE","AEW"].includes(item.competition) && followed) {
      if (premiumWrestling(item)) return {fit:5,why:`A premium ${item.competition} event on your wrestling list.`,premiumWrestling:true};
      return {fit:item.significance>=4?5:4.2,why:`Live ${item.competition} action.`};
    }
    if (event) {
      const province=(item.teams??[]).find(t=>/^(munster|leinster|connacht|ulster)( rugby)?$/.test(normalize(t)));
      const why=province && item.fixtureStart && item.timeKind==="Coverage starts" && item.fixtureStart!==item.start
        ? `Coverage begins ${localTime(item.start)} for ${province}’s ${localTime(item.fixtureStart)} kick-off.` : event+".";
      return {fit:5,majorEvent:event,why};
    }
    if(followed && ["NBA","NFL"].includes(item.competition) && item.teams?.length===2) {
      const match=normalize(followed);
      const priorityTeam=match!==normalize(item.competition) &&
        [...item.teams,...(item.sportAliases??[])].some(n=>normalize(n)===match);
      const decider=/\b(?:game 7|conference championship|conference finals|super bowl|nba finals|title decider)\b/.test(normalize([item.stage,item.round,item.title].join(" ")));
      const rivalry=[["boston celtics","los angeles lakers"],["green bay packers","chicago bears"],
        ["philadelphia eagles","dallas cowboys"],["pittsburgh steelers","baltimore ravens"],
        ["san francisco 49ers","seattle seahawks"]].some(pair=>pair.every(n=>item.teams.map(normalize).includes(n)));
      return {fit:priorityTeam?5:decider?4.9:rivalry?4.5:4,priorityTeam,decider,rivalry,
        why:priorityTeam?`You follow ${followed}.`:decider?"A decisive game in a competition you follow.":rivalry?"A rivalry game in a competition you follow.":`You follow ${followed}.`};
    }
    if (item.sportKind === "live-labelled-event" && followed) {
      const primary = !!findGroup(item, (preferences.priorityFollows ?? []).map(name => [name]));
      return {fit: primary ? 4.8 : 4.2, why: `You follow ${followed}.`};
    }
    if (item.sportKind === "live-event" && followMatch(item, profile, preferences)) {
      const top = preferences.priorityFollows ?? [];
      const preferred = top.length === 0 || !!findGroup(item, top.map(name => [name]));
      return {fit: preferred ? 5 : 4.5, why: `You follow ${followed}.`};
    }
    return item.significance >= 3 && item.market === "IE"
      ? {fit: 4.5, why: "A major event with an Irish viewing option."} : null;
  }
  if (item.category === "Radio") {
    const genres = preferences.genres ?? profile.genres;
    const wants = genre => genres.some(name => normalize(name) === normalize(genre)) ||
      genre === "Oldies" && genres.some(name => /^(?:classic hits|oldies|classic rock|60s|70s|80s|90s)$/.test(normalize(name)));
    const pick = Object.entries(profile.radioPicks ?? {}).find(([name, value]) => {
      const radioTitle = value[2]?.includes("rte-gold") && normalize(name) === "gold nightcap" ? title.replace(/^gold night cap\b/, "gold nightcap") : title;
      const match = normalize(name) === radioTitle || value[3] === "prefix" && radioTitle.startsWith(normalize(name) + " ");
      return match && (!Array.isArray(value[2]) || value[2].includes(item.channel));
    });
    // Named favourites are an explicit programme preference, independent
    // of general genre settings or the discretionary discovery quota.
    if (pick && pick[1][4] === "always" && !preferences.unfollowed.includes(pick[0]))
      return {fit:4.8,why:pick[1][1],radioTheme:pick[1][0],radioFavourite:true,radioKey:normalize(pick[0])};
    if (seasonal) return {fit:4.8,seasonal:true,radioSpecial:true,radioTheme:"Seasonal music",why:"A notable seasonal radio special."};
    // Selected festive shows with actual dated schedule evidence, not an
    // inferred round-the-clock schedule or a generic station recommendation.
    const festiveDay=item.date??(item.start?irelandDate(item.start):"");
    const festiveStation=(preferences.priorityRadioStations??profile.priorityRadioStations??[]).includes("christmas-fm");
    if (festiveStation && item.channel==="christmas-fm" && item.source==="verified" && item.status==="confirmed" &&
        validDate(festiveDay) && (festiveDay.slice(5)>="12-01" || festiveDay.slice(5)<="01-06") &&
        /^(?:jingle bell rock|holly jolly christmas|sunday sleigh ride|sunday morning christmas cracker|winter wonderland|christmas brunch(?: live from .+)?|the best christmas party ever)$/.test(title))
      return {fit:3.9,radioTheme:"Seasonal music",radioKey:title,why:"A dated festive listening option."};
    if (item.source === "verified" && item.significance >= 4 && (item.theme || item.performers) &&
        (item.genres ?? []).some(wants)) return {fit:4.9,why:item.theme || "A special performance in a genre you follow.",radioTheme:(item.genres ?? []).find(wants),radioSpecial:true};
    if (pick && pick[1][4]==="opera" && wants(pick[1][0]) && !preferences.unfollowed.includes(pick[0]) &&
        item.status==="confirmed" && Date.parse(item.end)-Date.parse(item.start)>=90*60000)
      return {fit:4.8,why:pick[1][1],radioTheme:"Opera",radioKey:normalize(pick[0]),radioSpecial:true};
    if (pick && wants(pick[1][0]) && !preferences.unfollowed.includes(pick[0]) &&
        ["Sound of Cinema","RTÉ lyric Live","Friday Night is Music Night"].includes(pick[0]))
      return {fit:4.7,why:pick[1][1],radioTheme:pick[1][0],radioKey:normalize(pick[0]),radioSpecial:true};
    if (!pick && ["bbc-radio-3","bbc-radio-3-unwind","rte-lyric","classic-fm"].includes(item.channel) &&
        item.status==="confirmed" && item.start && Date.parse(item.end)-Date.parse(item.start)>=45*60000 &&
        !editorialReplay(item) && !preferences.unfollowed.some(n=>normalize(n)===title)) {
      const theme=/\b(?:film scores?|film music|movie soundtracks?|screen music|music for the screen|cinema(?:tic)? soundtracks?|music from the movies)\b/.test(title) ? "Film music" :
        /\b(?:symphony orchestra|philharmonic|orchestral concert|opera gala|opera on 3|metropolitan opera|proms concert|chamber recital|piano recital|choral concert)\b/.test(title) ? "Classical music" : null;
      if(theme && wants(theme)) return {fit:4.6,radioTheme:theme,radioSpecial:true,radioKey:title,
        why:"An extended "+theme.toLowerCase()+" programme on a classical station."};
    }
    if (pick && wants(pick[1][0]) && !preferences.unfollowed.includes(pick[0])) return {fit: pick[1][4] === "routine" ? 3.6 : pick[1][4] === "opera" ? 4.6 : 4.3, why: pick[1][1], radioTheme: pick[1][0], radioRoutine:pick[1][4] === "routine",radioKey:normalize(pick[0])};
    const priority = preferences.priorityRadioStations ?? profile.priorityRadioStations ?? [];
    const match = (item.genres ?? []).find(genre => wants(genre));
    if (priority.includes(item.channel) && match) return {fit: 4, why: `Matches your interest in ${match} on a priority station.`, radioTheme: match};
    // A station preference is not a recommendation for its entire schedule.
    // Generic breakfast, continuous music and unclassified DJ slots belong
    // in the complete Radio view unless the listener explicitly follows them.
    if (followMatch(item, profile, preferences)) return {fit: 4, why: "A radio programme you follow.", radioTheme: "Followed programme"};
    return null;
  }
  if (item.category === "Soaps" && !known) return null;
  const genres = [...new Set([...(item.genres ?? []), ...(known?.genres ?? []), ...(metadata?.genres ?? [])].map(normalize))];
  const wanted = preferences.genres ?? profile.genres;
  const matches = genres.filter(genre => wanted.some(name => normalize(name) === genre));
  // A named guest is evidence for that episode only, never a series follow.
  if (item.category==="TV" && item.status==="confirmed" && item.start && !item.stale &&
      item.publicationEligible!==false && (item.source==="verified" || item.creditsVerifiedAt) &&
      item.providerNewFlag!==false && /\b(?:new|live|premiere|first run)\b/.test(normalize(item.broadcast))) {
    const guests=[item.guests,item.musicalGuests,item.performers,item.hosts].flat().filter(Boolean);
    const guest=guests.find(person=>(preferences.actors??[]).some(name=>normalize(name)===normalize(person)));
    if (guest) return {...known,fit:4.7,exceptionalProgramme:"Selected guest",why:`${guest} is in the confirmed line-up and matches your actor preferences.`};
  }
  const exceptional=exceptionalProgramme(item,genres,wanted,curated);
  if (exceptional) return {...known,fit:4.7,exceptionalProgramme:exceptional,why:item.theme||curated?.why||exceptional+"."};
  const discovery=discoverProgramme(item,wanted);
  if(discovery) return {fit:4.35,discovery:true,why:discovery};
  const tmdbAcclaimed = Number(metadata?.voteCount) >= 100 && Number(metadata?.rating) >= 8.0;
  const acclaimed = Number(item.externalRating) >= 8.2 || tmdbAcclaimed;
  const director = known?.director && [...profile.directors, ...preferences.directors].some(name => known.director.split(", ").some(d => normalize(d) === normalize(name)));
  const actor = (Array.isArray(known?.cast) ? known.cast : []).find(actor => (preferences.actors ?? []).some(name => normalize(name) === normalize(actor)));
  if (mediaType==="movie") {
    const outlet = filmOutletTier(item), tier = curated?.filmTier;
    const surveyFallback = (survey==="A" || survey==="B") && actualYear &&
      item.status==="confirmed" && item.start
      ? {...known,year:actualYear,fit:survey==="A"?5:4.3,filmOutlet:outlet,
        why:curated?.why??(survey==="A"?"Highly rated in your film preference survey.":"Positively rated in your film preference survey.")}
      : null;
    // Explicit owner feedback: an occasional seasonal film remains a
    // detailed mainstream-channel option, not a daily pay-TV repetition.
    // The full schedule, explicit favourites and saves are unaffected.
    if (curated?.occasionalSeasonal && !preferences.saved.includes(item.id))
      return seasonal && outlet==="mainstream" ? {...known,fit:3.6,filmOutlet:outlet,forYouOnly:true,why:curated.why} : null;
    if(curated?.secondaryRecommendation) return {...known,fit:3.8,filmOutlet:outlet,why:curated.why};
    const relevance = matches.length>0 || director || actor;
    // New films may have a dated Irish editorial verification before votes accumulate.
    const verifiedRelease = newIrishRelease(item) && item.source==="verified" && Number(item.significance)>=4 && matches.length;
    if (verifiedRelease) return {...known,fit:4.7,why:"A new Irish release in a genre you follow."};
    if (!tier && !curated?.modernClassic && !identified) return surveyFallback;
    if (tier==="vintage") return matches.length && curated.why
      ? {...known,fit:4.35,discovery:true,filmOutlet:outlet,why:curated.why} : null;
    if (!tier && !relevance) return surveyFallback;
    if (!item.channel && !tier) {
      if (!audienceQuality) return null;
      return {...known,fit:director ? 4.1 : actor ? 3.8 : 4.4,why:director ? "A favourite director, "+known.director+"." :
        actor ? "Features "+actor+", one of your favourite actors." : "Strong TMDB audience reception in a genre you follow."};
    }
    const classic = tier === "classic" || (Number(actualYear) >= 1900 && Number(actualYear) <= 1979 && votes >= 250 && rating >= 7.8);
    if (classic || seasonal && curated?.modernClassic) return {...known,fit:4.9,filmClassic:classic,seasonal,filmOutlet:outlet,
      personalCinema:!!(director||actor),
      why:director ? `Directed by ${known.director}${actor?" with "+actor:""}.` :
        actor ? `Features ${actor}, one of your favourite actors.` : seasonal && classic ? curated?.why ?? "A celebrated seasonal classic, worth catching even at an unusual hour." : curated?.why ?? "An established classic with strong audience reception."};
    if ((director || actor) && (tier==="acclaimed" || curated?.reviewedMainstream || audienceQuality)) return {...known,fit:director && actor ? 4.9 : director ? 4.7 : 4.5,filmOutlet:outlet,personalCinema:true,seasonal,
      why:director ? `Directed by ${known.director}${actor ? " with "+actor : ""}.` : `Features ${actor}, one of your favourite actors.`};
    const strong = tier === "acclaimed" || votes >= 250 && rating >= 7.8;
    const major = strong || tier==="major" && curated?.reviewedMainstream===true || audienceQuality && relevance;
    // Specialist channels need affirmative quality evidence, not just
    // duration, a genre match or the existence of an EPG row.
    const strongPersonal = votes >= 250 && rating >= 7.5 && matches.length > 0;
    const enduringModern = Number(actualYear) >= 1980 && Number(actualYear) <= Number((item.date ?? "").slice(0,4))-15 && votes >= 1000 && rating >= 8.0;
    if (enduringModern || curated?.modernClassic) return {...known,fit:4.8,filmOutlet:outlet,modernClassic:true,why:curated?.why??"A well-established modern classic with strong audience reception."};
    if (outlet === "mainstream" && major) return {...known,fit:strong?4.7:4.3,filmOutlet:outlet,seasonal,
      why:curated?.why ?? "A major film on a main television channel."};
    if (outlet === "specialist" && (strong || strongPersonal)) return {...known,fit:strong?4.6:4.1,filmOutlet:outlet,seasonal,
      why:curated?.why ?? "A strong film recommendation based on available audience metadata."};
    // Give well-received, precisely identified smaller films a route in.
    // The outlet is never used to guess country of origin or language.
    if(identified && matches.length && votes>=100 && rating>=7.4)
      return {...known,fit:4.25,discovery:true,filmOutlet:outlet,why:"A well-rated film matching your "+matches[0]+" interests."};
    const daytime=daytimeFilmWindow(item);
    const weekend=daytime==="weekend";
    const sufficient = curated?.reviewedMainstream===true ||
      (relevance && votes >= (weekend?100:200) && rating >= (weekend?7.2:7.5));
    const specialistSufficient = (matches.length>0 || curated?.reviewedMainstream===true) && sufficient;
    if (daytime && (outlet==="mainstream"?sufficient:specialistSufficient)) return {...known,
      fit:weekend?3.9:3.6,filmOutlet:outlet,daytimeFilm:true,
      why:weekend?"A worthwhile weekend daytime film.":"A worthwhile daytime film."};
    return surveyFallback;
  }
  // New Irish streaming releases with explicit editorial significance can
  // qualify before audience ratings accumulate. Never infer significance.
  if (newIrishRelease(item) &&
      item.source === "verified" && item.rightsUrl && Number(item.significance) >= 4 &&
      matches.length && /\b(?:new|premiere|first run)\b/.test(normalize(item.broadcast))) {
    return {...known,fit:4.7,why:"A new release in a genre you follow."};
  }
  if(item.category==="TV" && item.status==="confirmed" && item.start &&
      findGroup(item,[...preferences.extraFollows,...(preferences.priorityFollows??[])].filter(n=>!preferences.unfollowed.includes(n)).map(n=>[n])))
    return {...known,fit:4.6,why:"A programme you explicitly follow."};
  if (item.category==="TV" && firstRun && item.status==="confirmed" && item.start && !item.stale &&
      item.publicationEligible!==false && item.creditsVerifiedAt && item.episodeId &&
      title==="the graham norton show" && matches.includes("comedy") && item.guests?.length && item.hosts?.length)
    return {...known,fit:4.8,exceptionalProgramme:"Talk show",why:`${item.hosts[0]} welcomes ${item.guests.slice(0,2).join(" and ")}.`};
  const benefit = matches.length > 0 && (known?.reputation || acclaimed || director || actor);
  if (!benefit && !director && !actor) return null;

  const score = 2 + Math.min(matches.length, 2) * 0.5 + (known?.reputation ?? (tmdbAcclaimed ? 2 : 1)) * 0.5 +
    (director ? 0.5 : 0) + (actor ? 0.5 : 0) + (item.broadcast === "Premiere" ? 0.5 : 0) +
    (preferences.saved.includes(item.id) ? 0.5 : 0);
  const fit = Math.max(score, director && actor ? 4.7 : director ? 4.1 : actor ? 3.8 : 0);
  if (fit < 3.5) return null;
  const why = director ? `A favourite director, ${known.director}${actor ? ", with "+actor : ""}.` : actor ? `Features ${actor}, one of your favourite actors.`
    : known?.why ?? `Matches your interest in ${matches.join(" and ")}${tmdbAcclaimed ? " and has a strong TMDB audience rating" : Number(item.externalRating) >= 8.2 ? " and has a strong TVmaze audience rating" : ""}.`;
  return {...known, fit: Math.min(fit, 5), why};
}

// Following a league is not a request for every repeat or studio programme.
export function personalRelevant(item, preferences) {
  if (!oneShowAllowed(item,preferences) || !personalArchiveAllowed(item,preferences) || !personalNewsAllowed(item) || regularOptOut(item,preferences) || preferences.hidden.includes(item.id) || !preferences.categories.includes(item.category) ||
      item.category === "Radio" && !preferences.radio ||
      item.publicationEligible === false || item.status !== "confirmed" || item.stale || editorialReplay(item) || !lateNightFirstRunAllowed(item)) return false;
  if (!qualifiedSelection(item) || !accessAllowed(item,preferences) || item.access==="UK-only" ||
      item.category === "Streaming" && !newIrishRelease(item)) return false;
  if (regularNews(item) || regularSoap(item) || scheduledEveningSoap(item) || regularOneShow(item)) return true;
  if (item.category === "Sport") return ["IE","GB"].includes(item.market) && liveSportEligible(item) &&
    rugbyEditorialScope(item)!==false && (irishFootballQualifier(item) || footballFinalsTournament(item) || protectedNFL(item) || protectedDarts(item) || regularWrestling(item) || Number(item.editorial?.fit) >= 3.5);
  if (item.category === "Radio" || item.category === "Films") return Number(item.editorial?.fit) >= 3.5;
  return !!(item.following || item.editorial);
}

// Small, diverse daily listening selections. Use only actual dated rows,
// never invent a programme from a station's name or a generic schedule.
export function curatedRadioPicks(items, preferences, now, retainElapsed = false) {
  const others = items.filter(item => item.category !== "Radio");
  if (!preferences.radio) return others;
  const eligible = items.filter(item => item.category === "Radio" &&
    personalRelevant(item, preferences) && accessAllowed(item, preferences) && !isStale(item, now) &&
    item.start && (retainElapsed || Date.parse(item.start) >= now.valueOf() ||
      item.endConfidence === "confirmed" && Date.parse(item.end) > now.valueOf()));
  const dates = [...new Set(eligible.map(item => item.date))];
  const picks = [];
  for (const date of dates) {
    const ranked = eligible.filter(item => item.date === date).sort((a,b) => {
      const score = item => Number(item.editorial?.fit) + (item.following ? 1 : 0) + (item.editorial?.radioSpecial ? .6 : 0) +
        (item.channel === "rte-lyric" ? .2 : 0) +
        (item.editorial?.radioTheme === "Film music" ? .15 : 0) +
        (localTime(item.start)>="18:00" || localTime(item.start)<"06:00" ? .55 : 0);
      const remaining = x => Date.parse(x.start) >= now.valueOf() || x.endConfidence === "confirmed" && Date.parse(x.end)>now.valueOf();
      return Number(remaining(b))-Number(remaining(a)) || score(b)-score(a) || a.start.localeCompare(b.start) || a.id.localeCompare(b.id);
    });
    const stations = new Set(), themes = new Set(), seen = new Set();
    // Select named favourites first, one actual broadcast per programme
    // identity per date. A favourite on Lyric FM does not rule out opera
    // or a special concert on the same station later in the day.
    const keyOf = item => item.editorial?.radioKey ?? programmeTitle(item);
    // Rotate equally strong recurring slots across the listening week.
    // Favourites, specials and explicitly followed shows keep their priority.
    const weekday=new Date(date+"T12:00:00Z").getUTCDay();
    const goldHours=["60s at 6","70s at 7","80s at 8"];
    const rotation=ranked.filter(i=>i.channel==="gold" && !i.following && !i.editorial?.radioFavourite &&
      goldHours.includes(keyOf(i)) && !completedProgramme(i,now));
    if(rotation.length>1) {
      const first=ranked.indexOf(rotation[0]);
      const choice=rotation[weekday%rotation.length];
      ranked.splice(ranked.indexOf(choice),1);
      ranked.splice(first,0,choice);
    }
    for (const item of ranked.filter(i=>i.editorial?.radioFavourite || i.following)) {
      const key=keyOf(item);
      if (seen.has(key)) continue;
      seen.add(key); picks.push(item);
    }
    let count=0;
    for (const item of ranked) {
      if (item.editorial?.radioRoutine || item.editorial?.radioFavourite) continue;
      const title=keyOf(item), theme=item.editorial?.radioTheme ?? "Other";
      if (seen.has(title) || stations.has(item.channel) || themes.has(theme)) continue;
      seen.add(title); stations.add(item.channel); themes.add(theme);
      picks.push(item);
      if (++count === 3) break;
    }
    // If diverse outlets leave a spare place, a different evidenced special
    // on an already represented station is more useful than a generic block.
    for (const item of ranked) {
      if(count>=3) break;
      if(!item.editorial?.radioSpecial || item.editorial?.radioRoutine || item.editorial?.radioFavourite) continue;
      const title=keyOf(item),theme=item.editorial.radioTheme??"Other";
      if(seen.has(title)||themes.has(theme))continue;
      seen.add(title);themes.add(theme);picks.push(item);count++;
    }
  }
  return [...others,...picks].sort((a,b)=>(a.start ?? a.date).localeCompare(b.start ?? b.date) || a.id.localeCompare(b.id));
}

export function accessLabel(item) {
  if (item.market==="unverified") return "Irish viewing unverified";
  if (item.access==="PPV") return "Pay-per-view";
  if (item.access==="additional subscription") {
    const channel=item.channel??"";
    if (/^sky-cinema/.test(channel)) return "Cinema add-on";
    if (/^(sky-sports|tnt-sports|premier-sports)/.test(channel) || item.category==="Sport") return "Sports subscription / add-on";
    return "Additional subscription";
  }
  if (item.access==="subscription") return "Subscription";
  if (item.access==="free-to-air") return "Free-to-air";
  if (item.access==="online radio") return "Online radio";
  if (item.access==="provider-dependent") return "Check TV provider";
  return item.access??"Access not established";
}
// Main-guide labels communicate actual package requirements; uncertainty
// remains in expanded details and never changes the access eligibility gate.
export function compactAccessLabel(item) {
  if (item.market === "unverified") return "";
  return ["subscription","additional subscription","PPV"].includes(item.access) ? accessLabel(item) : "";
}
// Official player entry points, not episode-level catch-up guarantees.
const officialPlayers = {
  "rte-one":["RTÉ Player","https://www.rte.ie/player/"],
  "rte2":["RTÉ Player","https://www.rte.ie/player/"],
  "rte-news":["RTÉ Player","https://www.rte.ie/player/"],
  "rte-one-plus-1":["RTÉ Player","https://www.rte.ie/player/"],
  "tg4":["TG4 Player","https://www.tg4.ie/en/player/"],
  "vm-one":["Virgin Media Play","https://www.virginmediatelevision.ie/"],
  "vm-two":["Virgin Media Play","https://www.virginmediatelevision.ie/"],
  "vm-three":["Virgin Media Play","https://www.virginmediatelevision.ie/"],
  "vm-four":["Virgin Media Play","https://www.virginmediatelevision.ie/"],
  "rte-gold":["RTÉ Gold","https://www.rte.ie/radio/gold/"],
  "rte-radio-1":["RTÉ Radio 1","https://www.rte.ie/radio/radio1/"],
  "rte-lyric":["RTÉ Lyric FM","https://www.rte.ie/radio/lyricfm/"],
  "rte-radio-2fm":["RTÉ Listen","https://www.rte.ie/radio/"],
  "rte-radio-rnag":["RTÉ Listen","https://www.rte.ie/radio/"],
  "gold":["Gold Radio","https://www.globalplayer.com/live/gold/uk/"],
  "christmas-fm":["Christmas FM","https://play.christmasfm.com/"],
  "christmas-fm-classics":["Christmas FM Classics","https://play.christmasfm.com/classics/"],
  "christmas-fm-classical":["Christmas FM Classical","https://play.christmasfm.com/play-christmas-fm-classical/"],
};
export function playerLinks(item,now) {
  if (item.status!=="confirmed") return [];
  const ended=!!item.end && item.endConfidence==="confirmed" && Date.parse(item.end)<=now.valueOf();
  const result=[];
  // A programme URL need not prove playback or territorial rights.
  if (item.watchUrl && (item.market==="IE" || item.channel==="gold"))
    result.push({url:item.watchUrl,label:item.category==="Streaming"?"Open title on "+item.platform:"Programme or station page"});
  if (ended && item.market==="IE" && item.source==="verified" && !isStale(item,now) && item.catchupUrl && Date.parse(item.catchupUntil)>now.valueOf())
    result.push({url:item.catchupUrl,label:"Open verified catch-up"});
  const player=officialPlayers[item.channel];
  if (player && (item.market==="IE" || item.channel==="gold")) {
    if (!result.some(x=>x.url===player[1]))
      result.push({url:player[1],label:"Open "+player[0]});
    if (ended && item.channel==="gold")
      result.push({url:"https://www.globalplayer.com/catchup/gold/uk/",label:"Browse Gold Radio catch-up"});
  }
  return result;
}
export function accessAllowed(item, preferences) {
  if (!preferences.accessOnly) return true;
  if (!item.access || item.access === "unverified" || item.access === "Irish online access unverified" || item.market === "unverified" || item.access === "UK-only" || item.access === "PPV") return false;
  if (item.channel && preferences.excludedChannels.includes(item.channel)) return false;
  if (item.irishOptions?.some(option => preferences.subscriptions.includes(option))) return true;
  if (item.platform) return preferences.subscriptions.includes(item.platform) ||
    item.platform === "Sky Sports F1 / NOW" && preferences.subscriptions.includes("NOW");
  if (item.access === "provider-dependent") return preferences.availableChannels.includes(item.channel);
  if (["subscription", "additional subscription"].includes(item.access)) return preferences.availableChannels.includes(item.channel);
  return true;
}

// A retained or offline edition must age even when no new build is available.
export function isStale(item, now) {
  if (item.stale === true) return true;
  if (!("verifiedAt" in item) && !("retrievedAt" in item)) return false;
  const stamp = Date.parse(item.verifiedAt || item.retrievedAt);
  const age = now.valueOf() - stamp;
  const ceiling = item.source==="verified" && item.status==="announced" && !item.start ? 336 : 48;
  const maxHours = Math.min(ceiling, Math.max(1, item.maxAgeHours ?? 36));
  return !Number.isFinite(age) || age < -5000 || age > maxHours * 3600000;
}

// Both the reader and the service worker check the same snapshot before use.
// Publication policy and the rolling coverage comparison run upstream.
const states=new Set(["confirmed","announced","unverified","rescheduled","cancelled"]);
// A schedule repeats the same source check and slot times many times.
const validTimes=new Set();
function timestamp(value) {
  if(validTimes.has(value)) return true;
  if(typeof value!=="string" || !/T.*(?:Z|[+-]\d\d:\d\d)$/.test(value) || !Number.isFinite(Date.parse(value))) return false;
  if(value.length<=40) {
    if(validTimes.size>=16384) validTimes.clear();
    validTimes.add(value);
  }
  return true;
}
const textField=value=>typeof value==="string" && value.trim().length>0;
const lists=["genres","teams","sportAliases","hosts","guests","performers","musicalGuests","irishOptions"];
const stringList=value=>Array.isArray(value)&&value.every(textField);
const record=value=>!!value&&typeof value==="object"&&!Array.isArray(value);
const optionalTime=(value)=>value==null||timestamp(value);
const evidenceFlags=["stale","publicationEligible","providerNewFlag","providerNewLabel"];
const evidenceTimes=["start","end","fixtureStart","creditsVerifiedAt","verifiedAt","retrievedAt","completionVerifiedAt","ongoingVerifiedAt","preliminaryStart","mainCardStart","ringWalkEstimate","catchupUntil","fixtureVerifiedAt"];
const evidenceChildren=["alternatives","corroboration"];
function readableEvidence(row,depth=0) {
  if(!record(row)||depth>8||!textField(row.source)) return false;
  for(const k of lists) if(row[k]!=null&&!stringList(row[k])) return false;
  // Malformed freshness or eligibility flags must not replace a usable
  // offline snapshot, including via nested alternative broadcasts.
  if(row.maxAgeHours!=null && (!Number.isFinite(row.maxAgeHours) || row.maxAgeHours<=0)) return false;
  for(const k of evidenceFlags) if(row[k]!=null && typeof row[k]!=="boolean") return false;
  for(const k of evidenceTimes) if(!optionalTime(row[k])) return false;
  if(row.tmdb!=null&&(!record(row.tmdb)||["cast","genres"].some(k=>row.tmdb[k]!=null&&!stringList(row.tmdb[k]))||
      row.tmdb.director!=null&&typeof row.tmdb.director!=="string")) return false;
  if(row.releaseEpisodes!=null&&(!Array.isArray(row.releaseEpisodes)||!row.releaseEpisodes.every(record))) return false;
  for(const k of evidenceChildren) {
    const children=row[k];
    if(children==null) continue;
    if(!Array.isArray(children)||!children.every(child=>readableEvidence(child,depth+1))) return false;
  }
  return true;
}
const validCount=value=>Number.isSafeInteger(value)&&value>=0;
const optionalCount=value=>value==null||validCount(value);
const countFields=(value,keys)=>record(value)&&keys.every(key=>optionalCount(value[key]));
const datedMap=(value,check)=>value==null||record(value)&&Object.entries(value).every(([day,entry])=>validDate(day)&&check(entry));
function readableSource(s) {
  return record(s)&&textField(s.id)&&["ok","empty","partial","failed","unsupported"].includes(s.status)&&
    countFields(s,["count","candidateCount"])&&
    ["errors","channels","competitions","range"].every(k=>s[k]==null||stringList(s[k]))&&
    ["lastAttempt","lastSuccess"].every(k=>optionalTime(s[k]));
}
function readableDiagnostics(data) {
  const quality=data.quality, meta=data.metadata, streaming=data.streamingCoverage;
  if(quality!=null&&(!countFields(quality,["freshNetworkRows","staleRows"])||
      !["partial","accepted"].includes(quality.status)||
      quality.warnings!=null&&!stringList(quality.warnings))) return false;
  if(meta!=null&&(!record(meta)||meta.tmdb!=null&&!countFields(meta.tmdb,["enrichedListings"]))) return false;
  if(!datedMap(data.channelChecks,checks=>record(checks)&&Object.values(checks).every(check=>
      countFields(check,["rows"])&&["complete","failed","deferred"].includes(check.status)&&
      optionalTime(check.checkedAt)&&(check.maxAgeHours==null||
        Number.isFinite(check.maxAgeHours)&&check.maxAgeHours>0)))) return false;
  if(streaming!=null&&(!record(streaming)||
      streaming.services!=null&&!stringList(streaming.services)||
      !datedMap(streaming.byDate,day=>record(day)&&Object.values(day).every(c=>countFields(c,["confirmed","unverifiedEpisodes"])))||
      !datedMap(streaming.filmCandidatesByDate,c=>countFields(c,["awaitingConfirmation","unknownPlatform","olderEvidence"])))) return false;
  return true;
}
export function acceptableSnapshot(candidate,current,now) {
  if(!candidate || candidate.schemaVersion!==1 || candidate.market!=="IE" || candidate.timezone!==zone ||
      !Array.isArray(candidate.listings) || !candidate.listings.length ||
      !Array.isArray(candidate.sources) || !candidate.sources.length ||
      !candidate.sources.every(readableSource) ||
      !optionalTime(candidate.lastSuccessful) ||
      !readableDiagnostics(candidate) ||
      !Array.isArray(candidate.range) || candidate.range.length!==2 ||
      !candidate.range.every(validDate) || candidate.range[0]>candidate.range[1] ||
      !timestamp(candidate.attemptedAt)) return false;
  const stamp=Date.parse(candidate.attemptedAt), previous=Date.parse(current?.attemptedAt);
  if(!Number.isFinite(now.valueOf()) || stamp>now.valueOf()+300000 || stamp<previous) return false;
  const ids=new Set(),dates=new Set();
  for(const row of candidate.listings) {
    if(!textField(row?.id) || ids.has(row.id) || !textField(row.title) || !textField(row.source) ||
        !categories.includes(row.category) || !states.has(row.status) ||
        typeof row.date!=="string" || !dates.has(row.date) && !validDate(row.date) ||
        row.date<candidate.range[0] || row.date>candidate.range[1] &&
          !(row.status==="announced" && row.source==="verified" && !row.start && festiveDate(row.date) &&
            [4,5].includes(row.significance) && row.date<=shift(irelandDate(stamp),28)) ||
        !timestamp(row.verifiedAt || row.retrievedAt) ||
        row.start!=null && (!timestamp(row.start) || irelandDate(row.start)!==row.date) ||
        row.end!=null && (!timestamp(row.end) || !row.start || Date.parse(row.end)<=Date.parse(row.start)) ||
        row.category==="Streaming" && (row.start || !textField(row.platform) || row.market!=="IE") ||
        row.category!=="Streaming" && row.status==="confirmed" && !row.start ||
        !readableEvidence(row)) return false;
    ids.add(row.id);
    dates.add(row.date);
  }
  return true;
}

// Only migrate a disappearing identity to a single compatible transmission.
// Keep unmatched IDs for older editions and temporary gaps.
export function migrateBroadcasts(previous,next,prefs,now) {
  const keys=["saved","hidden"], wanted=new Set(keys.flatMap(k=>prefs[k]));
  if(!previous || !wanted.size) return prefs;
  const missing=new Map(previous.listings.filter(i=>wanted.has(i.id)).map(i=>[i.id,i]));
  for(const row of next.listings) missing.delete(row.id);
  const changes=new Map();
  for(const [id,old] of missing) {
    const matches=next.listings.filter(i=>i.category===old.category && i.market===old.market &&
      i.status==="confirmed" && i.start && !isStale(i,now) && !editorialReplay(i) &&
      !["episodeId","season","episodeNumber","releaseYear","eventId"].some(k=>old[k] && i[k] && old[k]!==i[k]) &&
      (old.eventId && old.eventId===i.eventId && old.competition===i.competition ||
       old.date===i.date && old.channel && old.channel===i.channel &&
        (old.skyEventId && old.skyEventId===i.skyEventId && old.programmeId && old.programmeId===i.programmeId ||
         old.status==="announced" && old.source==="verified" && !old.start && programmeTitle(i)===programmeTitle(old))));
    if(matches.length===1) changes.set(id,matches[0].id);
  }
  if(!changes.size) return prefs;
  const result={...prefs};
  for(const k of keys) result[k]=[...new Set(prefs[k].map(id=>changes.get(id)??id))];
  return result;
}

// Coalesce concurrent refresh triggers; clear the pending promise on either outcome.
export function singleFlight(load) {
  let pending=null;
  return (...args)=>{
    if(!pending) pending=Promise.resolve().then(()=>load(...args)).finally(()=>{pending=null;});
    return pending;
  };
}
// A dated channel check is stronger evidence than the presence of listings.
// Missing or invalid verification cannot support a claim of complete coverage.
export function channelCheckState(check, now) {
  if (!check || !["complete","failed","deferred"].includes(check.status)) return "unverified";
  if (check.status !== "complete") return check.status;
  if (!Number.isFinite(Date.parse(check.checkedAt)) || !Number.isFinite(check.maxAgeHours) || check.maxAgeHours <= 0)
    return "unverified";
  return isStale({...check,verifiedAt:check.checkedAt},now) ? "expired" : "complete";
}

export function dayCoverage(data, day, now) {
  const dates = data?.channelChecks ?? {};
  const known = new Set(Object.values(dates).flatMap(checks => Object.keys(checks ?? {})));
  const checks = Object.values(dates[day] ?? {});
  const summary = {planned:known.size, recorded:checks.length, current:0, failed:0,
    deferred:0, expired:0, unverified:0, empty:0, notChecked:known.size-checks.length};
  for (const check of checks) {
    const status = channelCheckState(check,now);
    if (status === "complete") {
      summary.current++;
      if (check.rows === 0) summary.empty++;
    } else summary[status]++;
  }
  const state = !summary.recorded ? "unavailable" : summary.current < summary.planned ? "partial" : "checked";
  const details = [[summary.failed,"failed"],[summary.deferred,"deferred"],[summary.expired,"expired"],
    [summary.unverified,"unverified"],[summary.notChecked,"without a dated check"]]
    .filter(([count])=>count).map(([count,label])=>count+" "+label).join(", ");
  const message = state === "unavailable" ? "Full channel schedule not established for this date. Picks may be missing." :
    state === "partial" ? "Channel coverage is partial: "+summary.current+" of "+summary.planned+
      " known service checks current"+(details?" ("+details+")":"")+". Picks may be missing." :
      summary.current+" dated service checks current; other outlets may be incomplete.";
  return {...summary,state,message};
}

// Operational counts belong in Source health, not the editorial reading flow.
// A quiet note is reserved for dates without any current dated channel checks.
export function editorialCoverageNote(coverage) {
  return coverage.current === 0 ? "Limited schedule information for this date." : "";
}

// Count fresh confirmed transmissions, including their alternative outlets.
export function freshChannelCounts(items, day, now) {
  const slots=new Map();
  for(const item of items) {
    if(item.status!=="confirmed" || item.publicationEligible===false) continue;
    for(const offer of [item,...(item.alternatives??[])]) {
      const row={...item,...offer};
      if(!row.channel || !row.start || row.status!=="confirmed" || row.publicationEligible===false ||
          isStale(row,now) || irelandDate(row.start)!==day) continue;
      const key=JSON.stringify([row.start,row.episodeId||row.eventId||normalize(row.title)]);
      if(!slots.has(row.channel)) slots.set(row.channel,new Set());
      slots.get(row.channel).add(key);
    }
  }
  return new Map([...slots].map(([channel,rows])=>[channel,rows.size]));
}
// A checked completion is evidence that the event has finished, not a
// claimed broadcast end time. Do not apply it to future/other episodes.
export function completedProgramme(item,now) {
  if(item.category==="Streaming" || item.status!=="confirmed") return false;
  return checkedCompletion(item,now) || Date.parse(item.end)<=now.valueOf() &&
    (item.endConfidence!=="estimated" || !observedLive(item,now));
}
function checkedCompletion(item,now) {
  const clock=now.valueOf(), start=Date.parse(item.start), checked=Date.parse(item.completionVerifiedAt);
  return (item.source==="verified"&&typeof item.completionUrl==="string"&&item.completionUrl.startsWith("https://")&&
      Number.isFinite(start)&&Number.isFinite(checked)&&checked>start&&checked<=clock);
}
// An explicit live observation is short-lived. A fresh schedule or a "Live"
// label alone is never evidence that a broadcast is still in progress.
export function observedLive(item,now) {
  const checked=Date.parse(item.ongoingVerifiedAt);
  return item.source==="verified" && item.status==="confirmed" && item.category!=="Streaming" &&
    /^https:\/\//.test(item.ongoingUrl??"") && checked>=Date.parse(item.start) &&
    now.valueOf()>=checked && now.valueOf()-checked<15*60000 && !isStale(item,now) &&
    !checkedCompletion(item,now) && (!item.end || item.endConfidence==="estimated" || Date.parse(item.end)>now.valueOf());
}

// Presentation only. Never write an end or infer an interval for clashes.
export function elapsedLabel(item,now) {
  if(completedProgramme(item,now)) return item.endConfidence==="estimated" &&
    !checkedCompletion(item,now) ? "Estimated end passed" : "Finished";
  if(item.category==="Streaming" || item.status!=="confirmed" || item.end || !item.start ||
     observedLive(item,now)) return "";
  return now.valueOf()-Date.parse(item.start)>=3*3600000 ? "3h passed · end unknown" : "";
}
export function timeLabel(item,now) {
  const elapsed=elapsedLabel(item,now);
  if(elapsed) return elapsed;
  const status=stateOf(item,now);
  return status==="Start passed" ? "End time unknown" :
    ["On now","May be on","News break"].includes(status) ? status : "";
}
export function stateOf(item, now) {
  if (item.status === "cancelled") return "Cancelled";
  if (item.status === "rescheduled") return item.postponed===true ? "Postponed" : "Rescheduled";
  if (item.status === "announced") return "Time TBC";
  if (item.status === "unverified") return "Unconfirmed";
  if (isStale(item, now)) return "Older verification";
  if (item.combinedFilm && Date.parse(item.filmBreak.start)<=now.valueOf() &&
      now.valueOf()<Date.parse(item.filmBreak.resume)) return "News break";
  if (item.category === "Streaming") return item.broadcast || "New release";
  if (!item.start) return "Time TBC";
  const start = Date.parse(item.start);
  const end = item.end ? Date.parse(item.end) : null;
  const clock = now.valueOf();
  const elapsed=elapsedLabel(item,now);
  if(elapsed) return elapsed;
  if(observedLive(item,now)) return "On now";
  if (start <= clock && end && item.endConfidence === "confirmed") return "On now";
  if (start <= clock && end && item.endConfidence === "estimated") return "May be on";
  if (start <= clock) return "Start passed";
  return start - clock <= 30 * 60 * 1000 ? "Starting soon" : item.broadcast ?? "";
}

// Remaining time is supplementary, never a new live-state or end-time estimate.
export function remainingTime(item, now) {
  const status=stateOf(item,now);
  if (!["On now","May be on"].includes(status) || !item.end ||
      !["confirmed","estimated"].includes(item.endConfidence)) return "";
  const minutes=Math.ceil((Date.parse(item.end)-now.valueOf())/60000);
  if (!Number.isFinite(minutes) || minutes<=0) return "";
  const h=Math.floor(minutes/60), m=minutes%60;
  return (item.endConfidence==="estimated"?"≈ ":"")+
    (h?h+"h"+(m?" "+m+"m":""):m+" min")+" left";
}

// Only explicit user actions create local follows. Fixture titles are never follows.
export function contextualFollows(item) {
  const options=[];
  const add=(key,name)=> {
    if(typeof name==="string" && name.trim() && name.length<=160 &&
       !options.some(o=>o.key===key && normalize(o.name)===normalize(name)))
      options.push({key,name:name.trim()});
  };
  if(item.category==="Sport") {
    for(const team of item.teams??[]) add("extraFollows",team);
    add("extraFollows",item.competition);
  } else if(item.category==="Films" || item.mediaType==="movie") {
    const title=displayTitle(item).replace(/^(?:New|Live):\s*/i,"").replace(item.channel==="tg4"?/^(?:Scannán|An Western):\s*/i:/(?!)/,"").replace(/\s+\((?:18|19|20)\d{2}\)\s*$/,"");
    const year=item.tmdb?.year??item.releaseYear??item.editorial?.year??/\(((?:18|19|20)\d{2})\)\s*$/.exec(item.title)?.[1];
    // Use an explicit year only if it can match the underlying listing on repeat.
    const dated=!!(item.tmdb?.year||item.releaseYear||/\(((?:18|19|20)\d{2})\)\s*$/.test(item.title));
    add("favouriteFilms",title+(dated&&/^(?:18|19|20)\d{2}$/.test(String(year))?" ("+year+")":""));
  } else if(item.category==="Soaps") {
    add("extraFollows",displayTitle(item).replace(/^(?:New|Live):\s*/i,""));
  } else if(["TV","Streaming"].includes(item.category) &&
             (item.seriesId||item.season||item.episodeNumber)) {
    add("favouriteTV",displayTitle(item).replace(/^(?:New|Live):\s*/i,""));
  } else if(item.category==="Radio" && isRadioChannel(item.channel)) {
    add("priorityRadioStations",item.channel);
  }
  return options;
}

export function editorialDiscoveries(items, now, excluded=new Set(), limit=3) {
  if(limit<=0) return [];
  const candidates=items.filter(item=>{
    const e=item.editorial??{};
    return !excluded.has(item.id)&&item.publicationEligible!==false&&item.status==="confirmed"&&
      !isStale(item,now)&&!elapsedLabel(item,now)&&!editorialReplay(item)&&!item.following&&
      !e.personalFavourite&&!e.secondaryRecommendation&&Number(e.fit)>=4.35&&typeof e.why==="string"&&!!e.why.trim()&&
      (["TV","News"].includes(item.category)&&(e.discovery||e.exceptionalProgramme)||
       item.category==="Films"&&(e.discovery||e.filmClassic||e.modernClassic||e.filmTier==="acclaimed"));
  }).sort((a,b)=>Number(seasonalClassic(b))-Number(seasonalClassic(a))||Number(b.editorial.fit)-Number(a.editorial.fit)||(a.start??"").localeCompare(b.start??"")||a.id.localeCompare(b.id));
  // Keep the strongest story first, then offer a different form when
  // available. Every candidate has already cleared the same quality floor.
  const result=[],titles=new Set(),outlets=new Set();
  const first=candidates[0];
  const contrast=limit>1 && candidates.find(i=>(i.category==="Films")!==(first.category==="Films"));
  const ordered=contrast ? [first,contrast,...candidates.slice(1)] : candidates;
  const add=item=>{
    const key=item.category==="Films"?(selectionKey(item,true)??normalize(displayTitle(item))):normalize(displayTitle(item));
    if(titles.has(key)) return;
    titles.add(key);outlets.add(item.channel??item.platform??"");result.push(item);
  };
  for(const item of ordered) {
    if(result.length>=limit) break;
    if(result.length>=2 && outlets.has(item.channel??item.platform??"")) continue;
    add(item);
  }
  // Diversity is a preference, not a reason to leave a strong shelf empty.
  for(const item of ordered) {if(result.length>=limit) break;add(item);}
  return result;
}

export function rankSearchResults(items,now) {
  const tier=i=>i.status==="confirmed"&&!isStale(i,now)&&!elapsedLabel(i,now)&&
    (i.category==="Streaming"?i.date>=irelandDate(now):!!i.start&&
      (Date.parse(i.start)>=now.valueOf()||["On now","May be on","News break"].includes(stateOf(i,now))))?0:1;
  return [...items].sort((a,b)=>tier(a)-tier(b)||a.date.localeCompare(b.date)||
    (a.start??"~").localeCompare(b.start??"~")||a.id.localeCompare(b.id));
}

export function matchesListingSearch(item, query, index) {
  // The reader supplies a WeakMap keyed by the immutable decorated row.
  const text=index?.get(item) ?? normalize([item.title,item.sourceTitle,item.outlet,item.platform,item.competition,
    ...(item.alternatives??[]).map(c=>c.outlet),...(item.corroboration??[]).map(c=>c.title),
    item.hosts,item.guests,item.musicalGuests,item.performers,item.editorial?.director,item.tmdb?.director,
    ...(item.editorial?.cast??[]),...(item.tmdb?.cast??[]),...(item.teams??[]),...(item.sportAliases??[])].join(" "));
  index?.set(item,text);
  return text.includes(normalize(query));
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
    item.category !== "Streaming" && !isStale(item, now) && !completedProgramme(item,now) && Date.parse(item.end) > now.valueOf())
    .sort((a, b) => a.start.localeCompare(b.start));
  const pairs = [];
  for (const [index, first] of ordered.entries()) {
    for (let j=index+1;j<ordered.length;j++) {
      const second=ordered[j];
      if (second.start >= first.end) break;
      if (first.id === second.id || first.channel && first.channel === second.channel ||
          ["eventId","episodeId","programmeId"].some(k=>first[k] && first[k]===second[k])) continue;
      pairs.push({first, second, estimated: [first, second].some(item => item.endConfidence !== "confirmed")});
    }
  }
  return pairs;
}

export function clashAdvice(first,second,now,preferences=makePreferences()) {
  const score=i=>editorialPriority(i,preferences);
  const a=score(first), b=score(second);
  if (a===b) return null;
  const preferred=a>b?first:second, other=a>b?second:first;
  const finish=preferred.endConfidence==="confirmed" ? Date.parse(preferred.end) : NaN;
  const laterBroadcast=(other.alternatives??[]).filter(alt=>alt.start &&
    Number.isFinite(finish) && Date.parse(alt.start)>=Math.max(finish,now.valueOf()) &&
    !isStale({...other,...alt},now) && (!alt.status||alt.status==="confirmed") &&
    alt.publicationEligible!==false && accessAllowed({...other,...alt},preferences))
    .sort((a,b)=>a.start.localeCompare(b.start))[0]??null;
  // A programme-specific, checked Irish catch-up link is not a generic player.
  // Never promise future catch-up when the end or available window is unknown.
  const catchup=Number.isFinite(finish)&&other.endConfidence==="confirmed"&&other.end &&
    other.source==="verified"&&other.market==="IE"&&other.status==="confirmed"&&
    other.publicationEligible!==false&&!isStale(other,now)&&accessAllowed(other,preferences)&&
    typeof other.catchupUrl==="string"&&other.catchupUrl.startsWith("https://")&&
    Date.parse(other.catchupUntil)>Math.max(finish,Date.parse(other.end),now.valueOf())
    ? {url:other.catchupUrl,until:other.catchupUntil} : null;
  return {preferred,other,reason:liveSportEligible(preferred)?"Prioritise the live event.":"Higher personal viewing priority.",laterBroadcast,catchup};
}
export function makePreferences(raw = {}) {
  const list = (key) => Array.isArray(raw?.[key]) ? [...new Set(raw[key].filter(value =>
    typeof value === "string" && value.trim() && value.length <= 160).map(value => value.trim()))].slice(0, 1000) : [];
  return {
    favouriteFilms: list("favouriteFilms"), favouriteTV: list("favouriteTV"), directors: list("directors"), actors: list("actors"),
    priorityRadioStations: Array.isArray(raw?.priorityRadioStations) ? list("priorityRadioStations").filter(isRadioChannel) : null,
    theme: raw?.theme === "light" ? "light" : "dark",
    accessOnly: raw?.accessOnly === true,
    unfollowed: list("unfollowed"), extraFollows: list("extraFollows"), priorityFollows: list("priorityFollows"),
    availableChannels: list("availableChannels"), excludedChannels: list("excludedChannels"),
    subscriptions: list("subscriptions"), saved: list("saved"), hidden: list("hidden"),
    genres: Array.isArray(raw?.genres) ? list("genres") : null,
    categories: Array.isArray(raw?.categories) ? list("categories").filter(value => categories.includes(value)) : categories,
    radio: raw?.radio !== false,
  };
}

export function isRadioChannel(id) {
  return typeof id === "string" && (/^(bbc-radio-|rte-radio-|christmas-fm(?:-|$))/.test(id) ||
    ["rte-lyric", "rte-gold", "gold", "classic-fm", "talksport", "lbc", "times-radio", "rnz-concert"].includes(id));
}

// A taste profile changes only explicitly supplied taste fields, not access,
// watchlists, hidden items, subscriptions or appearance. Old backups stay valid.
export const tasteFields = ["favouriteFilms", "favouriteTV", "directors", "actors", "extraFollows",
  "unfollowed", "genres", "categories", "priorityRadioStations", "priorityFollows", "radio"];
export const editableTasteLists = ["favouriteFilms", "favouriteTV", "directors", "actors", "extraFollows", "priorityFollows", "genres"];
export function importPreferences(raw, current, tasteOnly = false) {
  if (!raw || typeof raw !== "object" || Array.isArray(raw)) throw Error("Invalid preferences object");
  const keys = tasteOnly ? tasteFields : Object.keys(makePreferences());
  const supplied = keys.filter(key => Object.hasOwn(raw, key));
  if (!supplied.length) throw Error("No supported preference fields");
  const defaults = makePreferences();
  for (const key of supplied) {
    const value = raw[key];
    const nullable = ["genres", "priorityRadioStations"].includes(key);
    if (Array.isArray(defaults[key]) || nullable) {
      if (!(nullable && value === null) && (!Array.isArray(value) || value.length > 1000 ||
          value.some(entry => typeof entry !== "string" || !entry.trim() || entry.length > 160))) throw Error("Invalid preference list");
    } else if (typeof defaults[key] === "boolean" && typeof value !== "boolean") throw Error("Invalid preference flag");
    else if (key === "theme" && !["dark", "light"].includes(value)) throw Error("Invalid theme");
  }
  if (!tasteOnly) return makePreferences(raw);
  return makePreferences({...current, ...Object.fromEntries(supplied.map(key => [key, raw[key]]))});
}

// Group only confirmed episodes with an explicit series identity. Do not merge
// unrelated remakes, different platforms, dates, or unconfirmed/cancelled rows.
export function groupStreamingReleases(items) {
  const groups = new Map(), result = [];
  for (const item of items) {
    if (item.category !== "Streaming" || item.status !== "confirmed" ||
        !item.seriesId || !item.episodeId) { result.push(item); continue; }
    const groupKey = JSON.stringify([item.date, item.platform, item.seriesId, item.season]);
    if (!groups.has(groupKey)) groups.set(groupKey, new Map());
    groups.get(groupKey).set(item.episodeId, item);
  }
  for (const group of groups.values()) {
    const episodes = [...group.values()].sort((a, b) => (a.season ?? 0) - (b.season ?? 0) ||
      (a.episodeNumber ?? 0) - (b.episodeNumber ?? 0) || a.episodeId.localeCompare(b.episodeId));
    const first = episodes[0];
    if (episodes.length === 1) { result.push(first); continue; }
    result.push({...first, releaseFormat: `${episodes.length} episodes released`, releaseEpisodes: episodes.map(item => ({
      id: item.id, episodeId: item.episodeId, season: item.season, number: item.episodeNumber, url: item.url
    }))});
  }
  return result.sort((a,b) => a.date.localeCompare(b.date) || (a.start ?? "~").localeCompare(b.start ?? "~") || a.title.localeCompare(b.title));
}

const sportKinds = {"live-event": "Live event (verified listing)", "live-labelled-event": "Live-labelled event (not independently verified)",
  fixture: "Fixture or race time", highlights: "Highlights", replay: "Replay", studio: "Studio / discussion",
  preview: "Preview", documentary: "Documentary / feature", "event-unverified": "Event coverage — live status unverified", other: "Unclassified sports programme"};

export function sportCoverageLabel(item) {
  return item.category === "Sport" && Object.hasOwn(sportKinds, item.sportKind) ? sportKinds[item.sportKind] : "";
}

// A magazine-style edition is a selection of existing eligible listings, not a
// second ingestion pipeline. Explicit category browsing remains independent.
// Curated listings are not a full channel grid. Preserve the underlying
// broadcasts for All Listings and Watchlist, but select one useful outlet.
// Coronation Street is intentionally ITV1-only in editorial/soap views.
// For other soaps prefer the originating outlet when it is present that day.
const soapOutlets = new Map([
  ["coronation street", ["itv1"]],
  ["emmerdale", ["itv1", "utv"]],
  ["eastenders", ["bbc-one"]],
  ["fair city", ["rte-one"]],
  ["ros na run", ["tg4"]],
]);

// Named, once-per-day flagship bulletins have the same editorial identity
// across simulcast outlets and schedule sources. Keep rolling news, regional
// programmes and differently named bulletins separate.
const dailyBulletins = [
  ["rte-one-news", ["rte news one o clock","rte news one o clock and weather","one o clock news"], ["rte-one","rte-news"]],
  ["rte-six-one", ["rte news six one","six one news","rte news six one and weather","rte news six one news"], ["rte-one","rte-news"]],
  ["rte-nine-news", ["rte news nine o clock","rte news nine o clock and weather","nine o clock news"], ["rte-one","rte-news"]],
  ["bbc-one-news", ["bbc news at one","bbc news at one including bbc newsline"], ["bbc-one-ni","bbc-one","bbc-news"]],
  ["bbc-six-news", ["bbc news at six","bbc news at 6"], ["bbc-one-ni","bbc-one","bbc-news"]],
  ["bbc-ten-news", ["bbc news at ten","bbc news at 10"], ["bbc-one-ni","bbc-one","bbc-news"]],
  ["itv-lunchtime-news", ["itv lunchtime news","itv news at lunchtime","itv news lunchtime"], ["itv1","utv"]],
  ["itv-evening-news", ["itv evening news","itv news evening","itv news at 6 30"], ["itv1","utv"]],
  ["itv-ten-news", ["itv news at ten","itv news at 10","itv news ten"], ["itv1","utv"]],
  ["virgin-12:30", ["virgin media news at 12 30","virgin media news at 12","virgin media news at 12 30pm"], ["vm-one"]],
  ["virgin-17:30", ["virgin media news at 5 30","virgin media news at 5 30pm","virgin media news at five thirty","the 5 30"], ["vm-one"]],
  ["virgin-19:00", ["virgin media news at 7"], ["vm-one"]],
  ["tg4-nuacht", ["nuacht tg4","nuacht"], ["tg4"]],
  ["channel-four-news", ["channel 4 news"], ["channel-4","channel-4-ni"]],
  ["five-weekend", ["5 news weekend"], ["5"]],
  ["five-lunchtime", ["5 news at lunchtime"], ["5"]],
  ["five-at-five", ["5 news at 5","5 news at five","5 news with dan walker"], ["5"]],
];
// Presentation only. Catalogue matching, search and evidence retain the raw title.
export function displayTitle(item) {
  if(item.source!=="sky-epg-authorised" || !/^New:\s+\S/.test(item.title)) return item.title;
  return item.title.replace(/^New:\s+/,"").replace(/:\s+New$/,"");
}

export function promotionLabel(item) {
  if(item.source!=="sky-epg-authorised" || item.providerNewFlag===false || editorialReplay(item)) return "";
  if(item.broadcast==="Premiere") return "Premiere";
  return displayTitle(item)!==item.title || /^New:\s+/.test(item.sourceTitle) || item.providerNewLabel || item.broadcast==="New" ? "New" : "";
}

const programmeNames=new Map();
function programmeTitle(item) {
  const title=normalize(item.title);
  if(programmeNames.has(title)) return programmeNames.get(title);
  const name=title.replace(/^(?:(?:new (?!year\b)|live ))+/, "");
  if(title.length<=120) {
    if(programmeNames.size>=16384) programmeNames.clear();
    programmeNames.set(title,name);
  }
  return name;
}
// Require positive first-run evidence for the five late-night favourites.
const firstRunComedyTitles = new Set([
  "real time with bill maher","real time with bill maher us",
  "the daily show","the daily show with jon stewart","the daily show with trevor noah",
  "last week tonight with john oliver","last week tonight",
  "saturday night live","saturday night live us","saturday night live usa","snl","snl us",
  "saturday night live uk","snl uk","saturday night live united kingdom"
]);
export function lateNightFirstRunAllowed(item) {
  if (!["TV","Streaming"].includes(item.category)) return true;
  const title = programmeTitle(item).replace(/^(?:repeat|replay|rerun|premiere) /,"")
    .replace(/ (?:repeat|replay|rerun|encore)$/,"");
  if (!firstRunComedyTitles.has(title)) return true;
  const label = normalize(item.broadcast ?? "");
  if (/\b(?:repeat|repeated|replay|rerun|re run|encore|rebroadcast|re broadcast)\b/.test(label) ||
      /\b(?:repeat|replay|rerun|encore)\b/.test(normalize(item.title)) ||
      /(?:plus-?1|\+1)$/.test(item.channel ?? "") ||
      /\+\s*1\s*(?:hd)?$/i.test(item.outlet ?? "")) return false;
  if (item.providerNewFlag === false) return false;
  const newLabel = /\b(?:new|premiere|first run|first airing|first broadcast|new episode)\b/.test(label) ||
    item.providerNewFlag === true || item.providerNewLabel === true ||
    /^\s*(?:new|premiere)\s*:/i.test(item.title ?? "");
  // A US premiere date can precede the first Irish/UK airing.
  // Never infer a repeat from originalDate alone, or a premiere from a weekday.
  return newLabel && (item.category !== "Streaming" || item.market === "IE");
}
// A repeat broadcast is not a new editorial opportunity. Do not infer this
// merely from the age of a film or the original release year.
export function editorialReplay(item) {
  if (item.category === "Streaming") return false;
  // Cached schedules may predate the current classifier. A live label
  // cannot override contradictory coverage evidence. Elapsed time is unrelated.
  if (item.category === "Sport" || item.sportKind) {
    const coverage=normalize([item.title,item.broadcast,item.releaseFormat,item.sportKind].join(" "));
    if (/\b(?:replays?|repeats?|repeated|rerun|re run|rebroadcast|re broadcast|encore|delayed|as live|recorded|archive[ds]?|darts gold|highlights?|hlighlights?|hlts|netbusters|reload|urc in 60|recap|preview|countdown)\b/.test(coverage)) return true;
  }
  const broadcast = normalize(item.broadcast ?? "");
  if (/\b(?:repeat|repeated|replay|rerun|re run|encore|rebroadcast|re broadcast)\b/.test(broadcast)) return true;
  const title = String(item.title ?? "");
  if (/^\s*(?:repeat|replay|rerun|rebroadcast)\s*[:–—-]/i.test(title) ||
      /[([]\s*(?:repeat|replay|rerun|rebroadcast)\s*[)\]]\s*$/i.test(title)) return true;
  // Soap repeats can lack a textual repeat label. Respect explicit provider
  // flags, earlier episode dates and omnibus/timeshift evidence. Unmarked
  // daytime airings of the regular evening soaps are not personal highlights.
  const soapTitle = programmeTitle(item).replace(/^(?:premiere|repeat|replay|rerun) /,"")
    .replace(/ (?:repeat|replay|rerun|omnibus|encore)$/,"");
  const knownSoap = soapOutlets.has(soapTitle) || soapTitle === "hollyoaks";
  if (item.category === "Soaps" || (item.category === "TV" && knownSoap)) {
    if (item.providerNewFlag === false || /\b(?:omnibus|repeat|replay|rerun|encore|catch up)\b/.test(normalize(title)) ||
        /(?:plus-?1|\+1)$/.test(item.channel ?? "") || /\+\s*1\s*(?:hd)?$/i.test(item.outlet ?? "")) return true;
    const explicitlyNew = item.providerNewFlag === true || item.providerNewLabel === true ||
      /\b(?:new|premiere|first run|first airing|first broadcast)\b/.test(broadcast) || /^\s*(?:new|premiere)\s*:/i.test(title);
    const day = item.start ? irelandDate(item.start) : item.date;
    if (!explicitlyNew && day && validDate(day) && item.originalDate && validDate(item.originalDate) && item.originalDate < day) return true;
    if (!explicitlyNew && knownSoap && item.start && localTime(item.start) < "17:00") return true;
  }
  // The regular Late Late Show premieres on Friday. An unmarked airing
  // on another day is not promoted unless its source explicitly says new/live.
  // Named specials retain their existing eligibility on exceptional dates.
  if (item.category === "TV" && ["the late late show","late late show"].includes(programmeTitle(item))) {
    const day = item.start ? irelandDate(item.start) : item.date;
    const explicitlyNew = /\b(?:new|live|premiere|first run)\b/.test(broadcast) || /^\s*(?:new|live)\s*:/i.test(title);
    if (!explicitlyNew && day && validDate(day)) {
      if (item.originalDate && validDate(item.originalDate) && item.originalDate < day) return true;
      return new Date(day + "T12:00:00Z").getUTCDay() !== 5;
    }
  }
  return false;
}
function flagshipTV(item) {
  if (item.category !== "TV") return null;
  const title = programmeTitle(item);
  if (["the late late show","late late show","the late late show christmas special","late late show christmas special","the late late toy show"].includes(title)) return "late-late";
  if (/^(?:the )?rte sports? awards(?: \d{4})?$/.test(title)) return "sport-awards";
  return null;
}
const bbcBulletinSlots=new Map([["13:00","bbc-one-news"],["18:00","bbc-six-news"],["22:00","bbc-ten-news"]]);
const virginBulletinSlots=new Map([["12:30","news at 12 30"],["17:30","news at 5 30"],["19:00","news at 7"]]);
function bulletinIdentity(item) {
  if (!["TV","News","Soaps"].includes(item.category)) return null;
  const title=programmeTitle(item);
  // Some feeds omit the hour or broadcaster. Match only a known slot on
  // the original outlet, never rolling BBC News or a regional opt-out.
  if (["bbc news","bbc news and weather"].includes(title) &&
      ["bbc-one","bbc-one-ni"].includes(item.channel) && item.start) {
    const id=bbcBulletinSlots.get(localTime(item.start));
    return dailyBulletins.find(([name])=>name===id);
  }
  if (item.channel==="vm-one" && item.start && title===virginBulletinSlots.get(localTime(item.start)))
    return dailyBulletins.find(([name])=>name===("virgin-"+localTime(item.start)));
  // The presenter-branded title is the 17:00 bulletin only on its original outlet.
  if(title==="5 news with dan walker" && (item.channel!=="5" || !item.start || localTime(item.start)!=="17:00")) return null;
  return dailyBulletins.find(([, aliases]) => aliases.includes(title));
}
function dailyBulletin(item) {
  if (item.status !== "confirmed" || !item.start) return null;
  return bulletinIdentity(item);
}
// Source titles can have New: prefixes or a generic EPG category. Do not
// let either bypass the user's broadcaster or live-only editorial rules.
export function canonicalEditorialItem(item) {
  if (item.category==="TV" && item.sportKind) return {...item,category:"Sport"};
  if (["TV","News","Soaps"].includes(item.category)) {
    if (oneShowTitle(item)) return item.category==="TV" ? item : {...item,category:"TV"};
    if (soapOutlets.has(programmeTitle(item))) return item.category==="Soaps" ? item : {...item, category:"Soaps"};
    if (bulletinIdentity(item)) return item.category==="News" ? item : {...item, category:"News"};
  }
  return item;
}

// This archive series is not a default personal recommendation. A deliberate
// follow, favourite or saved transmission remains an explicit override.
function personalArchiveAllowed(item,preferences) {
  return item.category!=="TV" || !["the adventures of sherlock holmes","adventures of sherlock holmes"].includes(programmeTitle(item)) ||
    !!item.following || !!item.editorial?.personalFavourite || preferences.saved.includes(item.id);
}
// Preserve all original transmissions outside personal editorial selection.
export function personalArchivePicks(items,preferences,now) {
  const other=[],groups=new Map();
  for(const item of items) {
    if(item.category!=="TV" || !["the adventures of sherlock holmes","adventures of sherlock holmes"].includes(programmeTitle(item))) {other.push(item);continue;}
    if(!personalArchiveAllowed(item,preferences) || item.status!=="confirmed" || !item.start || isStale(item,now) || !accessAllowed(item,preferences) || preferences.hidden.includes(item.id) || editorialReplay(item)) continue;
    const rank=x=>[Date.parse(x.start)>=now.valueOf() || x.endConfidence==="confirmed"&&Date.parse(x.end)>now.valueOf()?0:1,
      preferences.saved.includes(x.id)?0:1,x.editorial?.newFavourite?0:1,x.channel==="vm-four"?0:x.market==="IE"?1:2,Date.parse(x.start)];
    const old=groups.get(item.date),r=rank(item),o=old?rank(old):null;
    if(!old || r.some((v,i)=>v<o[i]&&r.slice(0,i).every((n,j)=>n===o[j]))) groups.set(item.date,item);
  }
  return [...other,...groups.values()].sort((a,b)=>(a.start??a.date).localeCompare(b.start??b.date)||a.id.localeCompare(b.id));
}
// Personal streaming recommendations belong only to their actual release date.
// Positive local release evidence is required consistently in every editorial view.
function validRightsUrl(value) {
  try {
    const url=new URL(value);
    return url.protocol==="https:" && !!url.hostname && !url.username && !url.password;
  } catch { return false; }
}
export function newIrishRelease(item) {
  const label=normalize(item.broadcast??"");
  return item.category==="Streaming" && validDate(item.date) && !item.stale && item.market==="IE" &&
    typeof item.platform==="string" && !!item.platform.trim() &&
    item.status==="confirmed" && item.publicationEligible!==false &&
    (item.source!=="verified" || validRightsUrl(item.rightsUrl)) &&
    ["verified","tvmaze-web-ie"].includes(item.source) &&
    !/\b(?:repeat|replay|rerun|catalogue|catalog|teaser|sneak peek|rental|rent|purchase|buy|trailer|preview|leaving|coming soon|pre order|tvod|pay per view|ppv|promo|promotional|announcement|announced|uk only|gb only|global only|to own|for sale)\b/.test(normalize([label,item.releaseFormat,item.access].join(" "))) &&
    /\b(?:new|premiere|first run|first airing|first broadcast)\b/.test(label);
}
export function personalStreamingReleases(items,day,now,preferences) {
  return groupStreamingReleases(items.filter(i=>i.date===day&&newIrishRelease(i)&&
      !isStale(i,now)&&personalRelevant(i,preferences)&&accessAllowed(i,preferences)));
}
export function curatedBroadcasts(items, preferences, now) {
  const soapName = programmeTitle;
  const eligible = item => !preferences.hidden.includes(item.id) && accessAllowed(item, preferences);
  const expanded = [];
  for (const raw of items) {
    const item = canonicalEditorialItem(raw);
    const bulletin = bulletinIdentity(item);
    // RTÉ's flagship bulletins are RTÉ One only, even when a simulcast is
    // present or the principal outlet is missing. Do not invent a broadcast.
    if (bulletin?.[0].startsWith("rte-")) {
      const options = [item, ...(item.alternatives ?? []).map(alt => ({
        ...item, ...alt, alternatives: [], date: alt.start ? irelandDate(alt.start) : item.date
      }))];
      const preferred = options.find(x => x.channel === "rte-one" && eligible(x) && !isStale(x, now));
      if (preferred) expanded.push({...preferred, alternatives: []});
      continue;
    }
    if (item.category !== "Soaps" || !soapOutlets.has(soapName(item))) {
      if (eligible(item)) expanded.push(item);
      continue;
    }
    const name = soapName(item), outlets = soapOutlets.get(name);
    // The alternate broadcast is sourced, not an invented channel rename.
    const options = [item, ...(item.alternatives ?? []).map(alt => ({
      ...item, ...alt, alternatives: [], date: alt.start ? irelandDate(alt.start) : item.date
    }))];
    const available = options.filter(x => eligible(x));
    const preferred = outlets.map(ch => available.find(x => x.channel === ch && !isStale(x, now))).find(Boolean);
    if (preferred) expanded.push({...preferred, alternatives: []});
    else if (!["coronation street","eastenders","fair city"].includes(name) && eligible(item)) expanded.push(item);
    // Do not substitute a different broadcaster for the explicit ITV1 rule.
  }
  // A conflicting numbering scheme is not an identity match. The raw rows
  // remain searchable; curated views offer one current viewing opportunity
  // for an exact same-channel, same-title slot, without copying metadata.
  const officialSlots = new Map();
  const slotKey = item => JSON.stringify([item.channel,item.start,item.category,soapName(item)]);
  const numberConflict = (a,b) => ["season","episodeNumber"].some(field=>
    Number.isInteger(a[field]) && Number.isInteger(b[field]) &&
    a[field]>0 && b[field]>0 && a[field]!==b[field]);
  const currentLinear = item => ["TV","News","Soaps"].includes(item.category) &&
    item.channel && item.start && item.status==="confirmed" &&
    item.publicationEligible!==false && !isStale(item,now);
  for (const item of expanded) {
    if(item.source!=="sky-epg-authorised" || !currentLinear(item)) continue;
    const k=slotKey(item);
    const bucket=officialSlots.get(k)??[];
    bucket.push(item);
    officialSlots.set(k,bucket);
  }
  const disputedSupplements = new Set(expanded.filter(item=>
    ["tvmaze-ie","tvmaze-gb"].includes(item.source) && currentLinear(item) &&
    !preferences.saved.includes(item.id) &&
    (officialSlots.get(slotKey(item))??[]).some(row=>numberConflict(row,item))).map(item=>item.id));
  const preferredByDay = new Map();
  for (const item of expanded) {
    const outlets = item.category === "Soaps" && soapOutlets.get(soapName(item));
    if (!outlets || isStale(item, now)) continue;
    const rank = outlets.indexOf(item.channel);
    if (rank < 0) continue;
    const key = item.date + "|" + soapName(item);
    preferredByDay.set(key, Math.min(preferredByDay.get(key) ?? Infinity, rank));
  }
  const selected = new Map(), other = [];
  // A UK network feed and its NI regional counterpart can describe the
  // same programme with different provider IDs and incomplete episode data.
  const regionGroups = [["bbc-one-ni","bbc-one"],["bbc-two-ni","bbc-two"],["channel-4","channel-4-ni"],["itv1","utv"]];
  const regionalPair = (a,b) => a.channel !== b.channel && regionGroups.some(g=>g.includes(a.channel)&&g.includes(b.channel));
  const preferredRegion = (a,b) => {
    // The owner follows the original BBC One network slot, not a regional duplicate.
    if(oneShowTitle(a)&&oneShowTitle(b)&&[a.channel,b.channel].includes("bbc-one"))
      return Number(b.channel==="bbc-one")-Number(a.channel==="bbc-one");
    const group=regionGroups.find(g=>g.includes(a.channel)&&g.includes(b.channel));
    return group ? group.indexOf(a.channel)-group.indexOf(b.channel) : 0;
  };
  const idConflict = (a,b,field) => {
    const x=a[field],y=b[field];
    if (!x || !y || x===y) return false;
    // IDs from independent data providers do not share an identity space.
    const namespace = value => String(value).includes(":") ? String(value).split(":")[0] : null;
    return !namespace(x) || !namespace(y) || namespace(x)===namespace(y);
  };
  const knownConflict = (a,b,field) => a[field]!=null && b[field]!=null && String(a[field])!==String(b[field]);
  const sourceRank = item => item.source === "verified" ? 0 :
    item.source === "sky-epg-authorised" || item.source === "bbc-rms-authorised" ? 1 :
    item.source === "tvmaze-ie" ? 2 : 3;
  const better = (a,b) => {
    const score = x => [isStale(x, now) ? 1 : 0, x.status === "confirmed" ? 0 : 1,
      sourceRank(x), x.market === "IE" ? 0 : 1];
    const ar = score(a), br = score(b);
    for (let i=0;i<ar.length;i++) if (ar[i] !== br[i]) return ar[i] < br[i];
    return a.id.localeCompare(b.id) < 0;
  };
  // Derived viewing options never replace the underlying searchable rows.
  function combine(primary, secondary) {
    if(isStale(secondary,now) || secondary.status!=="confirmed" || secondary.publicationEligible===false ||
       editorialReplay(secondary) || primary.id===secondary.id) return primary;
    const {alternatives=[], ...offer}=secondary;
    const choices=[...(primary.alternatives??[]),{...offer,simulcast:true},...alternatives];
    const seen=new Set([primary.channel+"|"+primary.start]);
    return {...primary,alternatives:choices.filter(x=>{
      const key=x.channel+"|"+x.start;
      if(seen.has(key)) return false;
      seen.add(key);
      return true;
    })};
  }
  const news = new Map(), remaining = [], flagships = new Map();
  for (const item of expanded) {
    if (disputedSupplements.has(item.id)) continue;
    const flagship = flagshipTV(item);
    if (flagship) {
      if (item.channel !== "rte-one" || !item.start || localTime(item.start) < "19:00" ||
          editorialReplay(item) || item.status !== "confirmed") continue;
      const key=item.date+"|"+flagship;
      const old=flagships.get(key);
      if (!old || better(item,old)) flagships.set(key,item);
      continue;
    }
    const bulletin = dailyBulletin(item);
    if (!bulletin) { remaining.push(item); continue; }
    const [name,,outlets] = bulletin;
    if (!outlets.includes(item.channel)) continue;
    const k = item.date + "|" + name;
    const old = news.get(k);
    // Prefer a main bulletin over a preceding overnight edition (e.g. Nuacht).
    const rank = x => [Number(isStale(x, now)), Number(localTime(x.start)<"06:00"),
      outlets.indexOf(x.channel), sourceRank(x)];
    const prefer = (a,b) => {
      const ar = rank(a), br = rank(b);
      for (let i=0;i<ar.length;i++) if (ar[i] !== br[i]) return ar[i] < br[i];
      return better(a,b);
    };
    if (!old || prefer(item, old)) news.set(k,item);
  }
  other.push(...news.values(),...flagships.values());
  // Separate fixtures require independent identity, even with identical titles.
  // A later join needs the same confirmed finish and a shared session key.
  const liveGroups = [], rest = [];
  const participants = x => x.teams?.length>=2 ? x.teams.map(normalize).sort().join("|") : "";
  function sameLive(a,b) {
    // RedZone is a separate viewing opportunity, even if a feed reuses a game ID.
    if (redZoneSession(a)!==redZoneSession(b)) return false;
    // TG4 and Premier use different series IDs and studio segments for
    // the same URC match. Require the exact ordered pairing and two long,
    // substantially overlapping Irish coverage windows. Keep both timings.
    const urcPair = a.competition==="United Rugby Championship" && b.competition===a.competition &&
      [a,b].some(i=>i.channel==="tg4") && [a,b].some(i=>["premier-sports-1","premier-sports-2"].includes(i.channel)) &&
      [a,b].every(i=>i.market==="IE" && i.teams?.length===2 && i.endConfidence==="confirmed" &&
        ["verified","sky-epg-authorised"].includes(i.source) && !i.episodeId && !i.episodeNumber) &&
      a.teams.every((name,index)=>normalize(name) && normalize(name)===normalize(b.teams[index])) &&
      Math.abs(Date.parse(a.start)-Date.parse(b.start))<=30*60000 &&
      Math.min(Date.parse(a.end),Date.parse(b.end))-Math.max(Date.parse(a.start),Date.parse(b.start))>=90*60000;
    const stageA=explicitKnockoutStage(a),stageB=explicitKnockoutStage(b);
    if(stageA && stageB && stageA!==stageB || knownConflict(a,b,"competition") ||
       a.date!==b.date || knownConflict(a,b,"eventId") || knownConflict(a,b,"fixtureStart") ||
       idConflict(a,b,"episodeId") || (!urcPair && idConflict(a,b,"seriesId")) ||
       (participants(a) && participants(b) && participants(a)!==participants(b)) ||
       (a.episodeNumber && b.episodeNumber && a.episodeNumber!==b.episodeNumber)) return false;
    if(urcPair) return true;
    const difference=Math.abs(Date.parse(a.start)-Date.parse(b.start));
    if(a.end && Date.parse(a.end)<=Date.parse(b.start) || b.end && Date.parse(b.end)<=Date.parse(a.start)) return false;
    // The named RedZone broadcast can appear on multiple Sky outlets with
    // unrelated provider IDs. Match only a corroborating, exact coverage slot;
    // conflicting explicit event IDs and different sessions remain distinct.
    const redZoneOutlets=["sky-sports-mix","sky-sports-nfl","sky-sports-main-event"];
    if(redZoneSession(a) && redZoneSession(b) && protectedNFL(a) && protectedNFL(b) &&
       a.channel!==b.channel && redZoneOutlets.includes(a.channel) && redZoneOutlets.includes(b.channel) &&
       difference===0 && a.end && a.end===b.end &&
       a.endConfidence==="confirmed" && b.endConfidence==="confirmed") return true;
    const fixture=a.eventId && a.eventId===b.eventId ||
      participants(a) && participants(a)===participants(b) && a.competition && a.competition===b.competition;
    // A provider can join late. Without a shared event key or kick-off, require
    // matching confirmed finishes for staggered coverage of the same pairing.
    if(fixture && difference<=45*60000 && (!difference || a.eventId && a.eventId===b.eventId ||
        a.fixtureStart && a.fixtureStart===b.fixtureStart || a.end && a.end===b.end &&
        a.endConfidence==="confirmed" && b.endConfidence==="confirmed")) return true;
    const session=a.programmeId && a.programmeId===b.programmeId ||
      priorityDarts(a) && priorityDarts(b) && a.seriesId && a.seriesId===b.seriesId &&
      a.episodeNumber>0 && a.episodeNumber===b.episodeNumber;
    return a.channel!==b.channel && (fixture || session) && (!difference ||
      a.end && a.end===b.end && a.endConfidence==="confirmed" && b.endConfidence==="confirmed");
  }
  for(const item of remaining) {
    if(!liveSportEligible(item) || !item.start || isStale(item,now)) {
      rest.push(item); continue;
    }
    const matches=liveGroups.filter(group=>group.every(x=>sameLive(x,item)));
    if(matches.length===1) matches[0].push(item);
    else liveGroups.push([item]);
  }
  for(const group of liveGroups) {
    const [main,...offers]=group.sort((a,b)=>
      Number(stateOf(b,now)==="On now")-Number(stateOf(a,now)==="On now") || sourceRank(a)-sourceRank(b) ||
      Date.parse(a.start)-Date.parse(b.start) || Number(b.channel==="sky-sports-darts")-Number(a.channel==="sky-sports-darts") ||
      a.id.localeCompare(b.id));
    other.push(offers.reduce(combine,main));
  }
  // Reconcile regional simulcasts before generic identity-based dedup.
  // Limit to confirmed exact title/start/category matches, preserve
  // different known episodes or years, and never rename a channel.
  const regional = new Map(), ungrouped=[];
  for (const item of rest) {
    const group=regionGroups.find(g=>g.includes(item.channel));
    if (!group || !["TV","Films","News"].includes(item.category) || item.status!=="confirmed" || !item.start) {
      ungrouped.push(item); continue;
    }
    const key=JSON.stringify([group[0],item.date,item.start,item.category,soapName(item)]);
    const bucket=regional.get(key)??[];
    const same=bucket.filter(x=>regionalPair(item,x) &&
      // A shared regional title alone is insufficient, particularly for local news.
      (item.programmeId && item.programmeId===x.programmeId || item.episodeId && item.episodeId===x.episodeId ||
       item.category==="TV" && item.end===x.end && item.end &&
        (item.episodeId && x.programmeId || x.episodeId && item.programmeId)) &&
      !idConflict(item,x,"seriesId") &&
      !["season","episodeNumber","episodeTitle"].some(field=>knownConflict(item,x,field)) &&
      !["episodeId","programmeId"].some(field=>idConflict(item,x,field)) &&
      !( (item.tmdb?.year??item.releaseYear) && (x.tmdb?.year??x.releaseYear) &&
         Number(item.tmdb?.year??item.releaseYear)!==Number(x.tmdb?.year??x.releaseYear)));
    if (same.length===1) {
      const old=same[0];
      const rank=x=>Number(isStale(x,now));
      if(rank(item)<rank(old) || rank(item)===rank(old) &&
        (preferredRegion(item,old)<0 || preferredRegion(item,old)===0&&better(item,old)))
        bucket[bucket.indexOf(old)]=combine(item,old);
      else bucket[bucket.indexOf(old)]=combine(old,item);
    } else bucket.push(item);
    regional.set(key,bucket);
  }
  for (const item of [...ungrouped,...[...regional.values()].flat()]) {
    if (item.category === "Soaps") {
      const outlets = soapOutlets.get(soapName(item));
      const best = preferredByDay.get(item.date + "|" + soapName(item));
      if (outlets && best != null && outlets.indexOf(item.channel) !== best) continue;
    }
    if (!item.start || !["Films","TV","Soaps","Sport","News"].includes(item.category) ||
        ["cancelled","rescheduled"].includes(item.status)) {
      other.push(item);
      continue;
    }
    const knownSoap = item.category === "Soaps" && soapOutlets.has(soapName(item));
    const key = JSON.stringify([item.date,item.start,item.category,soapName(item),knownSoap?item.channel:null]);
    const bucket = selected.get(key) ?? [];
    const same = old => {
      if(old.id===item.id || knownSoap) return true;
      if(old.status!=="confirmed" || item.status!=="confirmed" || item.category==="Sport" ||
         ["episodeId","seriesId","eventId"].some(k=>idConflict(item,old,k)) ||
         ["season","episodeNumber","episodeTitle"].some(k=>item[k] && old[k] && knownConflict(item,old,k))) return false;
      const year=x=>String(x.tmdb?.year??x.releaseYear??x.editorial?.year??"").slice(0,4);
      if(year(old) && year(item) && year(old)!==year(item)) return false;
      // RTÉ News uses a different programme ID and zero as an unknown episode.
      if(item.category==="News" && soapName(item)==="prime time" && item.seriesId && item.seriesId===old.seriesId &&
         [item.channel,old.channel].sort().join("|")==="rte-news|rte-one" && item.market==="IE" && old.market==="IE" &&
         item.end && old.end && Math.abs(Date.parse(item.end)-Date.parse(old.end))<=5*60000) return true;
      return !idConflict(item,old,"programmeId") && (
        item.episodeId && item.episodeId===old.episodeId || item.programmeId && item.programmeId===old.programmeId ||
        item.seriesId && item.seriesId===old.seriesId && item.season && item.season===old.season &&
          item.episodeNumber>0 && item.episodeNumber===old.episodeNumber);
    };
    const matches=bucket.filter(same);
    if(matches.length===1) {
      const old=matches[0];
      const preferOne=item.category==="News" && soapName(item)==="prime time" && item.channel!==old.channel &&
        isStale(item,now)===isStale(old,now);
      bucket[bucket.indexOf(old)]=(preferOne ? item.channel==="rte-one" : better(item,old)) ?
        combine(item,old) : combine(old,item);
    } else if(!matches.some(old=>old.id===item.id)) bucket.push(item);
    selected.set(key,bucket);
  }
  return [...other,...[...selected.values()].flat()].sort((a,b) =>
    (a.start ?? a.date).localeCompare(b.start ?? b.date) || a.id.localeCompare(b.id));
}

// Read across Irish civil dates but compare instants, including both autumn 01:30s.
export function nowAndNext(items,now,preferences) {
  const day=irelandDate(now), first=shift(day,-1), last=shift(day,1), clock=now.valueOf();
  const window=items.filter(i=>i.date>=first && i.date<=last && i.start && i.category!=="Streaming" &&
    (["IE","GB"].includes(i.market) || i.category==="Radio" && i.access==="online radio") &&
    i.access!=="UK-only" && !i.editorial?.radioRoutine && personalRelevant(i,preferences) &&
    accessAllowed(i,preferences) && !isStale(i,now) && !completedProgramme(i,now) &&
    (i.category!=="Sport" || liveSportRemaining(i,now)) &&
    (Date.parse(i.start)>clock || stateOf(i,now)==="On now"));
  const rows=curatedBroadcasts(window,preferences,now);
  const rank=(a,b)=>dailyEditorialPriority(b,preferences,day,localTime(now))-dailyEditorialPriority(a,preferences,day,localTime(now)) ||
    Number(preferences.saved.includes(b.id))-Number(preferences.saved.includes(a.id)) ||
    (b.editorial?.fit??0)-(a.editorial?.fit??0);
  return {
    now:rows.filter(i=>stateOf(i,now)==="On now").sort(rank)[0],
    next:rows.filter(i=>Date.parse(i.start)>clock).sort((a,b)=>Date.parse(a.start)-Date.parse(b.start)||rank(a,b))[0]
  };
}

// A small current-day sampler makes TV and radio independently discoverable.
// Keep the original civil date, confirmed end, access and freshness checks.
export function currentPersonalChoices(items,now,preferences) {
  const day=irelandDate(now), clock=now.valueOf(), first=shift(day,-1), last=shift(day,1);
  const rows=curatedBroadcasts(items.filter(i=>i.date>=first && i.date<=last &&
    i.category!=="Streaming" && i.start && Date.parse(i.start)<=clock+90*60000 && editorialEligible(i,i.date,now,preferences) &&
    personalRelevant(i,preferences) && !completedProgramme(i,now) &&
    (i.category!=="Soaps" || firstRunSoap(i) || regularSoap(i)) &&
    (stateOf(i,now)==="On now" || Date.parse(i.start)>clock && Date.parse(i.start)<=clock+90*60000)),preferences,now)
    .filter(i=>editorialEligible(i,i.date,now,preferences) && personalRelevant(i,preferences));
  const rank=(a,b)=>dailyEditorialPriority(b,preferences,day,localTime(now))-dailyEditorialPriority(a,preferences,day,localTime(now)) ||
    a.start.localeCompare(b.start) || a.id.localeCompare(b.id);
  const choose=radio=>{
    const candidates=rows.filter(i=>(i.category==="Radio")===radio && (!i.editorial?.secondaryRecommendation || preferences.saved.includes(i.id)));
    return candidates.filter(i=>stateOf(i,now)==="On now").sort(rank)[0] ??
      candidates.filter(i=>Date.parse(i.start)>clock).sort((a,b)=>Date.parse(a.start)-Date.parse(b.start)||rank(a,b))[0];
  };
  return {watch:choose(false),listen:choose(true)};
}

// Only editorial selections compete for one slot. All Listings, category
// schedules, saved broadcasts and episode-level evidence stay independent.
function selectionKey(item,weekly) {
  const e=item.editorial??{};
  if(item.category==="Films") {
    const year=item.tmdb?.year??item.releaseYear?.toString().slice(0,4)??e.year;
    // Outlet-specific programme IDs can differ for the same work. Use
    // catalogue identity only after compatibility has been established.
    if(e.filmTier && year && !item.imdbId && !item.tmdb?.id) {
      const title=e.sameFilmAs || item.title.replace(/\s+\((?:18|19|20)\d{2}\)\s*$/,"");
      return JSON.stringify(["catalogue",filmTitle({title,channel:item.channel}),Number(year)]);
    }
    const film=item.tmdb?.id || item.imdbId || item.programmeId;
    if(film || year) return JSON.stringify(["film",film||programmeTitle(item),year??null]);
  }
  if(item.category==="TV" && !regularOneShow(item) && !e.newFavourite && !e.lateNightFavourite && !e.majorEvent) {
    if(!e.personalFavourite && !e.exceptionalProgramme && !e.seasonal && !item.following && !item.providerNewFlag && !item.providerNewLabel &&
        item.seriesId && !item.guests && !item.performers && !/\b(?:new|premiere|first run|first airing|first broadcast)\b/.test(normalize(item.broadcast)))
      return JSON.stringify(["series",item.seriesId,weekly ? null : item.season]);
    if(weekly && (item.episodeId || item.programmeId) && !item.guests && !item.performers)
      return JSON.stringify(["episode",item.episodeId||item.programmeId,item.season,item.episodeNumber,item.episodeTitle]);
  }
  if(weekly && item.category==="Radio" && e.radioKey && !e.radioFavourite && !e.radioSpecial && !item.following)
    return JSON.stringify(["radio",item.channel,e.radioKey]);
  return null;
}
export function seasonalClassic(item) {
  return item.category==="Films"&&!!item.editorial?.seasonal&&!!(item.editorial?.filmClassic||item.editorial?.modernClassic);
}
// Between an ordinary provincial fixture (73) and a major international
// (79), only while this opportunity is close enough to act on.
// Seasonal relevance alone is not headline-classic protection. Preserve
// acclaimed or explicitly favourite seasonal cinema without inflating
// familiar, lower-tier festive titles above stronger films.
function headlineSeasonalClassic(item) {
  const e=item.editorial??{};
  return seasonalClassic(item) && (e.filmClassic || e.personalFavourite || ["classic","acclaimed"].includes(e.filmTier) || Number(e.reputation)>=3);
}
function imminentClassic(item,now) {
  const wait=Date.parse(item.start)-now.valueOf();
  return headlineSeasonalClassic(item) && !elapsedLabel(item,now) &&
    (stateOf(item,now)==="On now" || wait>=0 && wait<=6*3600000);
}
function showingRank(i,now,preferences,weekly=false) {
    const time=localTime(i.start);
    const finished=!!elapsedLabel(i,now);
    const underway=Date.parse(i.start)<now.valueOf();
    // A seasonal classic airing overnight soon is a real opportunity.
    const nearOvernight=!weekly && time<"06:00" && imminentClassic(i,now);
    return [Number(!finished),Number(preferences.saved.includes(i.id)),Number(nearOvernight),Number(!!i.editorial?.newFavourite),
      Number(!underway),Number(i.broadcast==="Premiere" || i.providerNewFlag===true),
      Number(!!i.editorial?.personalFavourite),Number(i.editorial?.fit)||0,Number(weekly && !!festiveDate(i.date) && !!i.editorial?.seasonal),
      Number(time>="17:00"&&time<"23:30"),Number(time>="08:00"),Number(i.market==="IE"),-Date.parse(i.start)];
}
function bestShowings(rows,now,preferences,weekly=false) {
  const best=new Map();
  const rank=i=>showingRank(i,now,preferences,weekly);
  for(const item of rows) {
    const key=selectionKey(item,weekly);
    if(!key) continue;
    const old=best.get(key);
    if(!old) {best.set(key,item);continue;}
    const current=rank(item), previous=rank(old);
    const diff=current.findIndex((v,i)=>v!==previous[i]);
    if(diff>=0 && current[diff]>previous[diff]) best.set(key,item);
  }
  return rows.filter(item=>{
    const key=selectionKey(item,weekly);
    return !key || best.get(key)===item || preferences.saved.includes(item.id) && !completedProgramme(item,now);
  });
}

// One preferred screening of a proven film work per Irish civil day.
// Build the small set of competing groups once per decorated snapshot and
// preference change. Re-evaluate the winners as the reader's clock moves.
export function dailyFilmGroups(items,preferences,now) {
  const groups=new Map();
  for(const item of items) {
    if(item.category!=="Films" || !item.start || !personalRelevant(item,preferences) ||
        !editorialEligible(item,item.date,now,preferences,true)) continue;
    const suffix=/\s+\(((?:18|19|20)\d{2})\)\s*$/.exec(item.title);
    const years=[item.releaseYear,item.tmdb?.year,suffix?.[1],item.editorial?.year]
      .map(value=>Number(/^(\d{4})(?:-|$)/.exec(value)?.[1])).filter(Number.isFinite);
    if(years.some(y=>y!==years[0])) continue;
    const title=item.editorial?.sameFilmAs || (suffix?item.title.slice(0,suffix.index):item.title);
    // Title alone is insufficient. Prefer an evidenced work/year, otherwise
    // use a provider or external content ID, never a shared series ID.
    const identity=years.length ? ["work",filmTitle({title,channel:item.channel}),years[0]] :
      item.tmdb?.id ? ["tmdb",String(item.tmdb.id)] :
      item.imdbId || item.tmdb?.imdbId ? ["imdb",item.imdbId||item.tmdb.imdbId] :
      item.programmeId ? ["provider",item.programmeId] : null;
    if(!identity) continue;
    const k=JSON.stringify([item.date,...identity]);
    if(!groups.has(k)) groups.set(k,[]);
    groups.get(k).push(item);
  }
  return [...groups.values()].filter(rows=>{
    if(rows.length<2) return false;
    // A genuine identity disagreement defeats title/year grouping. Do not
    // let a third row without IDs bridge two different films.
    for(const ids of [rows.map(i=>i.tmdb?.id??i.tmdbId),rows.map(i=>i.imdbId??i.tmdb?.imdbId)]) {
      if(new Set(ids.filter(Boolean).map(String)).size>1) return false;
    }
    const directors=rows.map(i=>i.tmdb?.director).filter(Boolean).map(normalize);
    return new Set(directors).size<=1;
  });
}
export function suppressedDailyFilms(groups,preferences,now) {
  const suppressed=new Set();
  for(const group of groups) {
    let best=null, bestRank=null;
    for(const item of group) {
      const rank=showingRank(item,now,preferences);
      const diff=bestRank?rank.findIndex((v,i)=>v!==bestRank[i]):-1;
      if(!best||diff>=0&&rank[diff]>bestRank[diff]||diff<0&&item.id<best.id) {
        best=item;bestRank=rank;
      }
    }
    for(const item of group) if(item!==best) suppressed.add(item.id);
  }
  return suppressed;
}
export function preferredDailyFilms(items,preferences,now) {
  const suppressed=suppressedDailyFilms(dailyFilmGroups(items,preferences,now),preferences,now);
  return suppressed.size?items.filter(i=>!suppressed.has(i.id)):items;
}

// Only choose between actual eligible highlights. Recompute as screenings
// finish or preferences change. The timeline and watchlist never use this pool.
export function promotionPool(items,now,preferences) {
  const today=irelandDate(now), second=shift(today,7), end=shift(today,14);
  const byDay=new Map(), weeks=[[],[]];
  for(const item of items) {
    if(!personalArchiveAllowed(item,preferences) || item.date<today || item.date>=end || !item.start || !item.editorial && !item.following) continue;
    if(!byDay.has(item.date)) byDay.set(item.date,[]);
    byDay.get(item.date).push(item);
  }
  for(const [date,rows] of byDay) {
    const {lead,sections}=editorialEdition(rows,date,now,preferences,true);
    const picks=[lead,...sections.flatMap(s=>s.items)];
    weeks[Number(date>=second)].push(...picks.filter(i=>i && selectionKey(i,true) &&
      (Date.parse(i.start)>=now.valueOf() || i.endConfidence==="confirmed" && Date.parse(i.end)>now.valueOf())));
  }
  // A freed section slot may expose a second screening that was originally
  // below both daily caps. Choose once among those fallbacks too.
  const choices=weeks.map(rows=>new Map(bestShowings(rows,now,preferences,true).map(i=>[selectionKey(i,true),i])));
  const reserves=[[],[]];
  for(const [date,rows] of byDay) {
    const week=Number(date>=second);
    for(const row of rows) if(row.category==="Films" && row.editorial && !choices[week].has(selectionKey(row,true)) &&
        editorialEligible(row,date,now,preferences)) reserves[week].push(row);
  }
  reserves.forEach((rows,week)=>{
    for(const row of bestShowings(rows,now,preferences,true)) {
      const key=selectionKey(row,true);
      if(key) choices[week].set(key,row);
    }
  });
  return items.filter(i=>{
    if(!personalArchiveAllowed(i,preferences)) return false;
    if(i.date<today || i.date>=end || !i.start || !i.editorial || preferences.saved.includes(i.id) ||
        completedProgramme(i,now)) return true;
    // Today and the next overnight window remain actionable. Later daily
    // previews share the weekly best showing instead of repeating a film.
    if(seasonalClassic(i) && (i.date===today || i.date===shift(today,1) && localTime(i.start)<"06:00" || imminentClassic(i,now))) return true;
    const winner=choices[Number(i.date>=second)].get(selectionKey(i,true));
    return !winner || winner.date===i.date && winner.start===i.start;
  });
}

// Shared ordering for shortlists, overview, planning and clash advice.
// Eligibility is decided separately. Payment and provider are not weights.
export function editorialPriority(item,preferences) {
  const e=item.editorial??{}, fit=Number(e.fit)||0;
  const sport=sportingPriority(item);
  if(sport) return sport;
  const special=headlineSeasonalClassic(item)?30:e.prioritySNLUK?20:e.majorEvent?14:e.newFavourite?9:e.exceptionalProgramme?7:
    e.personalFavourite || e.personalCinema?6:e.lateNightFavourite || e.radioSpecial?5:
    e.radioFavourite?4:e.seasonal?3:e.discovery?1:0;
  const live=liveSportEligible(item);
  const explicit=item.following && [...preferences.priorityFollows,...preferences.extraFollows].includes(item.following);
  const bonus=live ? (e.rivalry?3:item.sportKind==="live-event"?1.5:0) : 0;
  const filmQuality=item.category==="Films"?(e.surveyRating==="A"?12:
    e.surveyRating==="B"?Math.max(5,e.filmClassic?8:0):
    e.surveyRating==="C"&&!preferences.saved.includes(item.id)?0:
    e.filmClassic?8:e.filmTier==="acclaimed"?4:e.modernClassic?1:0):0;
  return fit + special + filmQuality + bonus + (preferences.saved.includes(item.id)?10:0) +
    (explicit ? (live ? 8 : 5) : 0) + (item.broadcast==="Premiere" ? .25 : 0);
}

// The same editorial quality score is used for film comparisons and the
// general shortlist. Saved screenings and convenience resolve film choices.
function compareEditorialFilms(a,b,preferences) {
  const prime=i=>Number(localTime(i.start)>="19:00" && localTime(i.start)<"23:30");
  return Number(preferences.saved.includes(b.id))-Number(preferences.saved.includes(a.id)) ||
    editorialPriority(b,preferences)-editorialPriority(a,preferences) ||
    Number(!!b.editorial?.personalFavourite)-Number(!!a.editorial?.personalFavourite) ||
    Number(b.editorial?.fit||0)-Number(a.editorial?.fit||0) || prime(b)-prime(a) ||
    (a.start??"~").localeCompare(b.start??"~") || a.id.localeCompare(b.id);
}

function editorialEligible(item,day,now,preferences,retainElapsed=false) {
  const clock=now.valueOf();
  return item.date === day && oneShowAllowed(item,preferences) && personalArchiveAllowed(item,preferences) && personalNewsAllowed(item) && !regularOptOut(item,preferences) && qualifiedSelection(item) && item.publicationEligible !== false && item.status === "confirmed" && !editorialReplay(item) && lateNightFirstRunAllowed(item) &&
    (item.category !== "Sport" || (rugbyEditorialScope(item)!==false && (retainElapsed ? liveSportEligible(item) : liveSportRemaining(item, now)))) &&
    !isStale(item, now) && !preferences.hidden.includes(item.id) && accessAllowed(item, preferences) &&
    preferences.categories.includes(item.category) &&
    (item.category !== "Radio" || preferences.radio) &&
    (["IE", "GB"].includes(item.market) || (item.category === "Radio" && item.access === "online radio")) &&
    item.access !== "UK-only" &&
    (item.category === "Streaming" ? newIrishRelease(item) : !!item.start &&
      (retainElapsed || !elapsedLabel(item,now) && (Date.parse(item.start)>=clock || stateOf(item,now)==="On now")));
}

function redZoneSession(item) {
  return item.category==="Sport" && /\bred\s*zone\b/.test(normalize(item.title));
}
function sportSessionKey(item) {
  const identity=redZoneSession(item) ? "redzone" :
    item.teams?.length>=2 ? item.teams.map(normalize).sort() : normalize(item.title);
  return JSON.stringify(["live-sport-session",item.date,item.start,item.eventId??null,identity]);
}
function protectedNFL(item) {
  return item.category === "Sport" && liveSportEligible(item) && (/\bnfl\b|\bred\s*zone\b/.test(normalize([item.competition,item.title].filter(Boolean).join(" "))));
}
function nflOverviewRank(item) {
  // RedZone is a multi-game session, not a fixture involving a named team.
  if(redZoneSession(item)) return 20;
  const name=normalize([item.title,item.following,...(Array.isArray(item.teams)?item.teams:[])].filter(Boolean).join(" "));
  return /\b(?:philadelphia eagles|eagles)\b/.test(name)?50:/\b(?:pittsburgh steelers|steelers)\b/.test(name)?40:/\b(?:san francisco 49ers|49ers)\b/.test(name)?30:0;
}
// Full NFL coverage remains in the schedule. The compact overview and
// lead require a personal or competition reason beyond league membership.
function headlineNFL(item,preferences) {
  return nflOverviewRank(item)>0 || item.editorial?.priorityTeam || item.editorial?.majorEvent ||
    item.editorial?.decider || item.editorial?.rivalry || preferences.saved.includes(item.id) ||
    /\b(?:wild card|divisional round|conference championship|super bowl)\b/.test(
      normalize([item.title,item.stage,item.round].join(" ")));
}
function protectedDarts(item) {
  return item.category === "Sport" && liveSportEligible(item) && (priorityDarts(item) || /\bdarts\b/.test(normalize([item.competition,item.title].filter(Boolean).join(" "))));
}

export function editorialEdition(items, day, now, preferences, retainElapsed = false, forOverview = false) {
  const clock=now.valueOf();
  const eligible = item => editorialEligible(item,day,now,preferences,retainElapsed);
  const fit = item => Number(item.editorial?.fit) || 0;
  const live = item => item.category === "Sport" && item.sportKind === "live-event" && item.market === "IE" && !!(item.channel || item.platform);
  const followedSchedule = item => liveSportEligible(item) && item.sportKind === "live-labelled-event" && !!item.following;
  const wrestling = item => regularWrestling(item) || item.category === "Sport" && ["WWE","AEW"].includes(item.competition) &&
    item.following && fit(item) >= 3.5 && ["verified","sky-epg-authorised"].includes(item.source);
  const premium = item => wrestling(item) && premiumWrestling(item);
  const weekday=weekdayEditorial(day,day===irelandDate(now)?localTime(now):"12:00");
  // Sorting may compare a candidate many times. Its score is constant
  // for this edition's fixed clock and preferences, not across editions.
  const scores=new WeakMap();
  const score = item => {
    if(!scores.has(item)) scores.set(item,elapsedLabel(item,now) ? -100+fit(item) :
      imminentClassic(item,now) ? 76 : dailyEditorialPriority(item,preferences,day));
    return scores.get(item);
  };
  const candidates = groupStreamingReleases(curatedRadioPicks(personalArchivePicks(curatedBroadcasts(items.filter(item=>item.date===day).map(canonicalEditorialItem).filter(eligible), preferences, now),preferences,now),preferences,now,retainElapsed)).sort((a,b) => score(b)-score(a) ||
    (a.start ?? "~").localeCompare(b.start ?? "~") || a.id.localeCompare(b.id));
  const today = bestShowings(candidates,now,preferences).filter(item=>item.date===day);
  const used = new Set();
  // These slots have already been reconciled. A shared series/programme
  // identifier is not proof that two different transmissions are the same.
  const contentKey = item => regularNews(item) || regularSoap(item) || wrestling(item) ?
    JSON.stringify([item.category,item.id]) : protectedNFL(item) || protectedDarts(item) ? sportSessionKey(item) : item.editorial?.lateNightFavourite ? JSON.stringify(["late-night-favourite",item.editorial.lateNightFavourite,item.date]) : JSON.stringify([item.category, item.category === "Streaming" ? [item.platform, item.date, item.season] : "",
    item.category === "Streaming" ? item.seriesId || item.tmdb?.id || normalize(item.title) :
      item.eventId || item.episodeId || (item.programmeId ? [item.programmeId,item.season,item.episodeNumber,item.episodeTitle] : item.id)]);
  function pick(rows, count) {
    const result = [];
    for (const item of rows) {
      const key = contentKey(item);
      if (used.has(key)) continue;
      used.add(key);
      result.push(item);
      if (result.length === count) break;
    }
    return result;
  }
  const recommended = item => irishFootballQualifier(item) || footballFinalsTournament(item) || protectedNFL(item) && nflOverviewRank(item)>0 || protectedDarts(item) || fit(item) >= 3.5 && (item.category !== "Sport" || live(item) || item.editorial?.priorityTeam || item.editorial?.decider || !!item.editorial?.majorEvent);
  const stillUseful = item => item.category==="Streaming" || !elapsedLabel(item,now) &&
    (Date.parse(item.start)>=clock || stateOf(item,now)==="On now");
  const lead = pick(today.filter(item => stillUseful(item) && recommended(item) &&
    overviewFilmAllowed(item,preferences) &&
    (!item.editorial?.forYouOnly || preferences.saved.includes(item.id)) &&
    (!protectedNFL(item) || headlineNFL(item,preferences)) &&
    (!weekdayEditorial(day,localTime(item.start)) || item.category!=="Sport" || protectedWeekdaySport(item,preferences)) &&
    !(rugbyEditorialScope(item)==="Champions Cup rugby" && !rugbyHighlightPriority(item)) && !["News", "Soaps", "Radio"].includes(item.category)), 1)[0] ??
    pick(today.filter(item => stillUseful(item) && item.category === "Radio" && recommended(item)),1)[0] ?? null;
  const weekend=[0,6].includes(new Date(day+"T12:00:00Z").getUTCDay());
  const definitions = [
    ["Sport", "Republic of Ireland football", item => irishFootballQualifier(item), Number.MAX_SAFE_INTEGER],
    ["Sport", "Must-watch · WWE PLEs & AEW PPVs", item => premium(item), Number.MAX_SAFE_INTEGER],
    ["Sport", "PDC World Darts Championship", item => priorityDarts(item), Number.MAX_SAFE_INTEGER],
    ["Sport", "Other live darts", item => protectedDarts(item) && !priorityDarts(item), Number.MAX_SAFE_INTEGER],
    ["Sport", "Live NFL & RedZone", item => protectedNFL(item), Number.MAX_SAFE_INTEGER],
    ["", "Major events", item => !!item.editorial?.majorEvent, 5],
    ["", "Seasonal highlights", item => item.category!=="Films" && !!item.editorial?.seasonal, 4],
    ["TV", "Late-night comedy & satire", item => !!item.editorial?.lateNightFavourite, Number.MAX_SAFE_INTEGER],
    ["Sport", "WWE & AEW", item => wrestling(item) && !premium(item), 5],
    ["Sport", "Selected live rugby", item => !!rugbyEditorialScope(item) && recommended(item), Number.MAX_SAFE_INTEGER],
    ["Sport", "Live sport", item => live(item) && !wrestling(item) && (recommended(item) || item.following), 4],
    ["Sport", "Provider-labelled live sport", item => followedSchedule(item) && !wrestling(item), 4],
    ["Streaming", "New streaming releases for you", item => item.category === "Streaming" && recommended(item), 5],
    ["Films", "Owner-reviewed overview films", item => forOverview && item.category === "Films" && item.editorial?.overviewPriority === true && recommended(item), Number.MAX_SAFE_INTEGER],
    ["Films", "Classic & vintage cinema", item => item.category === "Films" && item.editorial?.filmClassic && recommended(item), Number.MAX_SAFE_INTEGER],
    ["Films", "Secondary films", item => item.category === "Films" && item.editorial?.secondaryRecommendation && recommended(item), Number.MAX_SAFE_INTEGER],
    ["Films", "Modern classics", item => item.category === "Films" && item.editorial?.modernClassic && recommended(item), 4],
    ["Films", "Major films on main TV channels", item => item.category === "Films" && !item.editorial?.filmClassic && !item.editorial?.daytimeFilm && filmOutletTier(item) === "mainstream" && recommended(item), weekend?8:5],
    ["Films", "Selected Film4, Sky Cinema & specialist films", item => item.category === "Films" && !item.editorial?.filmClassic && !item.editorial?.daytimeFilm && filmOutletTier(item) === "specialist" && recommended(item), weekend?5:3],
    ["Films", weekend?"Weekend daytime movies":"Daytime movies", item => !!item.editorial?.daytimeFilm && recommended(item), weekend?8:4],
    ["TV", "Television highlights", item => regularOneShow(item) || !forOverview&&item.category==="TV"&&item.editorial?.regularMagazine, Number.MAX_SAFE_INTEGER],
    ["TV", "Television highlights", item => item.category === "TV" && !regularOneShow(item) && recommended(item), 3],
    ["Radio", "Your regular favourites", item => item.category === "Radio" && item.editorial?.radioFavourite, Number.MAX_SAFE_INTEGER],
    ["Radio", "Listening highlights", item => item.category === "Radio" && !item.editorial?.radioFavourite && fit(item) >= 3.5, 3],
    ["News", "Regular news bulletins", item => regularNews(item), Number.MAX_SAFE_INTEGER],
    ["News", "News & current affairs", item => item.category === "News" && !regularNews(item) && (item.following || item.editorial?.exceptionalProgramme), 3],
    ["Soaps", "Soaps you follow", item => item.category === "Soaps" && (item.following || regularSoap(item) || scheduledEveningSoap(item)), Number.MAX_SAFE_INTEGER],
  ];
  if(weekday) {
    // Put regular weekday viewing first without hiding any sporting section.
    const order=([view,title])=>title==="Republic of Ireland football"||title.startsWith("Must-watch")?0:view==="News"?1:view==="Soaps"?2:view==="Films"?3:view==="TV"||view==="Radio"?4:5;
    definitions.sort((a,b)=>order(a)-order(b));
  }
  const sections = definitions.map(([view, title, predicate, count]) => ({view, title,
    // A non-sport lead must not shrink the five-place overview's eligible
    // sports pool to the four-place magazine section before protection runs.
    items: pick(today.filter(predicate).filter(item=>!weekday || view!=="Soaps" || firstRunSoap(item) || regularSoap(item) || scheduledEveningSoap(item)), forOverview && view==="Sport" ? Math.max(5,count) : count)})).filter(section => section.items.length);
  // Multi-day recommendations are rendered only by the separate planner.
  return {lead, sections, upcoming:[], upcomingPremium:[]};
}

// A weekly WWE or AEW broadcast after midnight belongs to the previous viewing
// evening as well as its real civil date. Keep the actual date and time.
export function overnightWrestling(items,day,now,preferences) {
  const next=shift(day,1);
  const rows=items.filter(i=>i.date===next && i.start && localTime(i.start)<"06:00" &&
    (regularWrestling(i) || i.competition==="AEW" && i.following && i.broadcast==="Live" &&
      liveSportEligible(i) && /^aew (?:dynamite|collision)(?: |$)/.test(programmeTitle(i))) &&
    !premiumWrestling(i));
  const edition=editorialEdition(rows,next,now,preferences,true);
  return [edition.lead,...edition.sections.flatMap(s=>s.items)].filter(Boolean);
}

function advanceSpecial(item) {
  return item.editorial?.radioSpecial || item.editorial?.seasonal && item.category==="TV" ||
    item.source==="verified" && item.category==="TV" && Number(item.significance)>=4 &&
    flagshipTV(item)==="sport-awards" && normalize(item.broadcast)==="live";
}

 // Multi-day planning uses the same daily editorial rules, not a second feed.
export function weeklyEditorial(items, start, days, now, preferences, editions=null) {
  const today=irelandDate(now), byDay=new Map();
  for(const item of items){if(!byDay.has(item.date))byDay.set(item.date,[]);byDay.get(item.date).push(item);}
  const filmOptions=[];
  const plan=Array.from({length:days},(_,offset)=>{
    const date=shift(start,offset),daily=byDay.get(date)??[];
    const edition=editions?.get(date) ?? editorialEdition(daily.filter(i=>
      (i.category!=="News" || i.editorial?.exceptionalProgramme || i.editorial?.majorEvent) &&
      (rugbyEditorialScope(i)!=="Champions Cup rugby" || rugbyHighlightPriority(i) ||
        i.teams?.some(team=>normalize(team)===normalize(i.following))) &&
      (date!==today || i.category==="Streaming" || !i.start || Date.parse(i.start)>=now.valueOf() || stateOf(i,now)==="On now")),date,now,preferences);
    editions?.set(date,edition);
    filmOptions.push(...[edition.lead,...edition.sections.flatMap(s=>s.items)]
      .filter(i=>i?.category==="Films" && (i.editorial?.fit>=4.5 || i.editorial?.filmClassic)));
    const rows=[...(edition.lead?[edition.lead]:[]), ...edition.sections.flatMap(s=>s.items.slice(0,1))];
    const allPicks=rows.concat(edition.sections.flatMap(s=>s.items));
    const premiumRows=allPicks.filter(i=>premiumWrestling(i) || protectedDarts(i) || protectedNFL(i) && nflOverviewRank(i)>0 || i.editorial?.majorEvent);
    // Retain one eligible NFL game even on a busy day without a preferred
    // team or RedZone. Never let section caps erase that viewing opportunity.
    if(!premiumRows.some(protectedNFL)) {
      const fallback=allPicks.filter(protectedNFL).sort((a,b)=>editorialPriority(b,preferences)-editorialPriority(a,preferences) ||
        a.start.localeCompare(b.start) || a.id.localeCompare(b.id))[0];
      if(fallback) premiumRows.push(fallback);
    }
    const seen=new Set();
    const picks=premiumRows.filter(i=>i.date===date&&!seen.has(i.id)&&seen.add(i.id));
    for (const row of rows) {
      if (picks.length >= 5) break;
      if (row.date!==date || row.editorial?.radioFavourite || seen.has(row.id)) continue;
      seen.add(row.id);
      picks.push(row);
    }
    // Keep eligible one-offs even when a busy day fills the ordinary shortlist.
    const favourites=[edition.lead,...edition.sections.flatMap(s=>s.items)].filter(i=>i && (
      i.editorial?.radioFavourite || i.editorial?.filmClassic || i.editorial?.lateNightFavourite ||
      preferences.saved.includes(i.id) || i.editorial?.priorityTeam || i.editorial?.decider || i.editorial?.exceptionalProgramme || i.editorial?.newFavourite || i.editorial?.personalCinema || advanceSpecial(i) || i.category==="Streaming"));
    picks.push(...favourites.filter(i=>i.date===date&&!seen.has(i.id)&&seen.add(i.id)));
    // A save can bypass a section cap. Film eligibility still applies.
    for(const row of daily) if(preferences.saved.includes(row.id) && !seen.has(row.id) &&
        editorialEligible(row,date,now,preferences) && !picks.some(i=>i.alternatives?.some(x=>x.id===row.id) ||
        i.releaseEpisodes?.some(x=>x.id===row.id))) {
      seen.add(row.id);
      picks.push(row);
    }
    // Official dated announcements are separate and do not pretend to have
    // confirmed airtimes or qualify as live sport.
    const announced=daily.filter(i=>qualifiedSelection(i) && i.source==="verified" && i.status==="announced" &&
      !daily.some(x=>i.channel && x.channel===i.channel && x.category===i.category && x.status==="confirmed" &&
        x.start && !editorialReplay(x) && x.publicationEligible!==false && !isStale(x,now) && programmeTitle(x)===programmeTitle(i) &&
        (!x.episodeId || !i.episodeId || x.episodeId===i.episodeId)) &&
      ["TV","Radio","Films"].includes(i.category) && !editorialReplay(i) && lateNightFirstRunAllowed(i) && !preferences.hidden.includes(i.id) &&
      preferences.categories.includes(i.category) && (i.category!=="Radio"||preferences.radio) &&
      accessAllowed(i,preferences) && !isStale(i,now) && (i.following || Number(i.editorial?.fit)>=3.5))
      .filter(i=>i.publicationEligible!==false && (!i.start || Date.parse(i.start)>=now.valueOf()))
      .sort((a,b)=>(Number(b.significance)||0)-(Number(a.significance)||0)||(Number(b.editorial?.fit)||0)-(Number(a.editorial?.fit)||0)||a.id.localeCompare(b.id))
      .filter((i,index)=>index<3 || preferences.saved.includes(i.id) || festiveDate(date) && Number(i.significance)>=4);
    return {date,picks,announced};
  });
  // Choose from all strong screenings, even when the most useful one was
  // crowded out of that day's summary. Preserve every distinct classic.
  const selected=plan.flatMap(d=>d.picks);
  const films=new Set(selected.filter(i=>i.category==="Films").map(i=>selectionKey(i,true)).filter(Boolean));
  const retained=new Set(bestShowings([...new Set([...selected,...filmOptions])],now,preferences,true));
  for(const day of plan) {
    day.picks=day.picks.filter(i=>retained.has(i));
    const options=filmOptions.filter(i=>i.date===day.date && retained.has(i) && !day.picks.includes(i));
    day.picks.push(...options.filter(i=>films.has(selectionKey(i,true))));
    if(!day.picks.some(i=>i.category==="Films") && options.length)
      day.picks.push(options.sort((a,b)=>compareEditorialFilms(a,b,preferences))[0]);
  }
  return plan;
}


// The daily overview preserves the actual Irish civil date of every listing.
// Include daytime highlights and the following early morning, without moving listings.
// Explicit owner feedback is specific to the compact headline shortlist,
// not a ban on the films in the detailed guide or an override of a bookmark.
function overviewFilmAllowed(item,preferences) {
  if(item.category!=="Films" || preferences.saved.includes(item.id)) return true;
  const title=filmTitle(item).replace(/ (?:19|20)\d{2}$/,"");
  const e=item.editorial??{};
  if(e.surveyRating==="C" || e.surveyRating==="D") return false;
  if(e.seasonal && !headlineSeasonalClassic(item) && !e.personalFavourite && !e.personalCinema &&
     !e.overviewPriority && e.filmTier!=="acclaimed") return false;
  return !["arthur christmas","chicken run","ghostbusters"].includes(title);
}
export function eveningEditorial(items, day, now, preferences, dailyCandidates=items) {
  const next = shift(day, 1);
  const window = items.filter(item => {
    if (!item.start || item.category === "Streaming" || item.date && item.date!==day && item.date!==next) return false;
    const startDay = irelandDate(item.start), startTime = localTime(item.start);
    if (startDay === next) return startTime < "06:00";
    return startDay === day;
  });
  const picks = [day,next].flatMap(date => {
    const edition = editorialEdition(window,date,now,preferences,false,true);
    return [edition.lead,...edition.sections.flatMap(section=>section.items)].filter(Boolean);
  }).filter(item => item.start && (Date.parse(item.start)>=now.valueOf() || stateOf(item,now)==="On now"));
  // Keep the day's premium wrestling on the compact overview even after
  // kickoff. A missing end is not proof of completion or ongoing coverage.
  // Reuse edition eligibility (freshness, access, hidden items, live-only).
  if(day===irelandDate(now)){
    const premiumEdition=editorialEdition(window.filter(i=>premiumWrestling(i)&&i.date===day),day,now,preferences,true);
    const retained=[premiumEdition.lead,...premiumEdition.sections.flatMap(section=>section.items)].filter(Boolean);
    const included=new Set(picks.map(i=>i.id));
    picks.push(...retained.filter(i=>!included.has(i.id)));
  }
  // Keep the original civil date for an in-progress favourite crossing
  // midnight. One nearby ambient slot is useful at bedtime, not all day.
  const current=day===irelandDate(now), clock=localTime(now);
  const overnight=current && clock<"06:00";
  const prior=shift(day,-1);
  if(overnight) picks.push(...items.filter(i=>i.category==="Radio" && i.date===prior &&
    i.editorial?.radioFavourite && stateOf(i,now)==="On now" && editorialEligible(i,prior,now,preferences)));
  if(current && (overnight || clock>="21:00") && (preferences.priorityRadioStations??["bbc-radio-3-unwind"]).includes("bbc-radio-3-unwind")) {
    const calm=items.filter(i=>i.category==="Radio" && i.channel==="bbc-radio-3-unwind" &&
      i.editorial?.radioRoutine && i.editorial.radioTheme==="Ambient music" &&
      (i.date===day || i.date===(overnight?prior:next)) && (localTime(i.start)>="21:00" || localTime(i.start)<"06:00") &&
      Date.parse(i.start)<=now.valueOf()+3*3600000 && editorialEligible(i,i.date,now,preferences) &&
      personalRelevant(i,preferences)).sort((a,b)=>a.start.localeCompare(b.start))[0];
    if(calm && !picks.some(i=>i.id===calm.id)) picks.push(calm);
  }
  // Owner-reviewed cinema preferences affect only this compact overview.
  const overviewFilm=item=>item.category==="Films" && item.editorial?.overviewPriority===true;
  // Documented major awards recognition is a modest distinction between
  // already-qualified acclaimed films, not an automatic headline or a title exception.
  const filmDistinction=item=>item.category==="Films" && item.editorial?.filmTier==="acclaimed" &&
    Number.isInteger(item.editorial?.academyAwardNominations) && item.editorial.academyAwardNominations>=8 &&
    /^https:\/\/www\.oscars\.org\/oscars\/ceremonies\/\d{4}$/.test(item.editorial?.academyAwardsSource??"") ? 3 : 0;
  // Prime-time acclaimed cinema is more actionable than a routine daytime
  // slot; keep the bonus bounded and do not change the independent cover pick.
  const primeCinema=i=>i.category==="Films" && i.editorial?.filmTier==="acclaimed" && i.date===day &&
    localTime(i.start)>="19:00" && localTime(i.start)<"23:00" ? 4 : 0;
  const priority=item=>dailyEditorialPriority(item,preferences,day)+(overviewFilm(item)?12:0)+filmDistinction(item)+primeCinema(item);
  const ranked = picks.sort((a,b)=>Number(!!elapsedLabel(a,now))-Number(!!elapsedLabel(b,now))||priority(b)-priority(a)||a.start.localeCompare(b.start)||a.id.localeCompare(b.id));
  const select = (rows, limit, key) => {
    const seen = new Set();
    return rows.filter(item => !seen.has(key(item)) && seen.add(key(item))).slice(0,limit)
      .sort((a,b)=>a.start.localeCompare(b.start)||a.id.localeCompare(b.id));
  };
  // Regular first-run soaps belong in the daily edition, not the headline shortlist.
  // Only a verified exceptional episode may compete for a headline.
  const weekdayPick=i=>i.date===day && weekdayEditorial(day,localTime(i.start));
  const watch=ranked.filter(i=>overviewFilmAllowed(i,preferences) && i.category!=="Radio" &&
    (i.category!=="Soaps" || headlineSoap(i)) &&
    personalNewsAllowed(i) && (i.category!=="News" || i.editorial?.exceptionalProgramme ||
      preferences.saved.includes(i.id) || weekdayPick(i) && regularNews(i) && localTime(i.start)>="17:00") &&
    (i.category!=="Sport" || !weekdayPick(i) || protectedWeekdaySport(i,preferences) ||
      i.editorial?.priorityTeam || i.editorial?.majorEvent || regularWrestling(i)) &&
    (!i.editorial?.forYouOnly || preferences.saved.includes(i.id)) &&
    (!protectedNFL(i) || headlineNFL(i,preferences)) &&
    // Ordinary non-provincial Champions Cup matches belong in the detailed
    // guide, not as filler in the compact overview. Knockout ties still qualify.
    !(rugbyEditorialScope(i)==="Champions Cup rugby" && !rugbyHighlightPriority(i)));
  const key=i=>regularNews(i)?"overview:bulletin":i.category==="Soaps"?"overview:soap":
    priorityDarts(i)?"overview:pdc-world-championship":worldSnooker(i)?"overview:world-snooker-championship":protectedNFL(i)?sportSessionKey(i):i.category==="Films"?selectionKey(i,true)??i.id:i.eventId??i.id;
  // A run of catalogue features from one station can crowd out every
  // other choice. Keep the two strongest first and fill spare places later.
  const stations=new Map(), first=[], reserve=[];
  for(const item of watch) {
    const feature=item.category==="TV" && item.editorial?.strandChannel &&
      !item.following && !preferences.saved.includes(item.id);
    const count=stations.get(item.channel)??0;
    if(feature) stations.set(item.channel,count+1);
    (feature && count>=2 ? reserve : first).push(item);
  }
  // The compact overview is an editorial shortlist, not a quota of arts features.
  const overviewFeature=i=>i.category==="TV" && i.editorial?.strandChannel && !i.following && !preferences.saved.includes(i.id) && !i.editorial?.personalFavourite && !i.editorial?.newFavourite && !i.editorial?.majorEvent;
  const varied=[...first.filter(i=>!overviewFeature(i)),...reserve.filter(i=>!overviewFeature(i)),...first.filter(overviewFeature),...reserve.filter(overviewFeature)];
  let viewing=select(varied,5,key);
  // Owner explicitly prefers one championship darts session instead of an
  // ordinary Ulster fixture in this compact overview, even if both would fit.
  // Never suppress a late Champions Cup tie or a higher-priority fixture.
  if(viewing.some(priorityDarts) && viewing.some(i=>provincePriority(i)===1&&!rugbyHighlightPriority(i)))
    viewing=select(varied.filter(i=>provincePriority(i)!==1||rugbyHighlightPriority(i)>0),5,key);
  // One editorial opening on a sports-heavy day. Only an imminent
  // seasonal classic may extend a full set of protected picks.
  const imminent=watch.filter(i=>imminentClassic(i,now)).sort((a,b)=>a.start.localeCompare(b.start))[0];
  const alternative=imminent ?? (viewing.length===5 && viewing.every(i=>i.category==="Sport")
    ? watch.find(i=>!overviewFeature(i) && (i.editorial?.filmClassic || i.editorial?.modernClassic ||
        i.editorial?.filmTier==="acclaimed" || i.editorial?.exceptionalProgramme))
    : null);
  if(alternative && !viewing.some(i=>key(i)===key(alternative))) {
    const replaceable=viewing.filter(i=>!protectedWeekdaySport(i,preferences)&&sportingPriority(i)<79&&!preferences.saved.includes(i.id))
      .sort((a,b)=>priority(a)-priority(b)||b.start.localeCompare(a.start))[0];
    if(viewing.length<5 || replaceable || imminent) {
      if(viewing.length>=5 && replaceable) viewing=viewing.filter(i=>i.id!==replaceable.id);
      viewing=[...viewing,alternative].sort((a,b)=>a.start.localeCompare(b.start)||a.id.localeCompare(b.id));
    }
  }
  const nfl=watch.filter(protectedNFL).sort((a,b)=>nflOverviewRank(b)-nflOverviewRank(a)||priority(b)-priority(a))[0];
  if(nfl && !viewing.some(i=>i.id===nfl.id)) {
    const weaker=viewing.filter(i=>protectedNFL(i)&&!preferences.saved.includes(i.id)&&nflOverviewRank(i)<nflOverviewRank(nfl)).sort((a,b)=>nflOverviewRank(a)-nflOverviewRank(b))[0];
    if(weaker) viewing=viewing.map(i=>i.id===weaker.id?nfl:i);
  }
  const compareFilms=(a,b)=>Number(preferences.saved.includes(b.id))-Number(preferences.saved.includes(a.id)) ||
    Number(overviewFilm(b))-Number(overviewFilm(a)) ||
    (editorialPriority(b,preferences)+filmDistinction(b)+primeCinema(b))-(editorialPriority(a,preferences)+filmDistinction(a)+primeCinema(a)) ||
    compareEditorialFilms(a,b,preferences);
  const film=watch.filter(i=>i.category==="Films").sort(compareFilms)[0];
  const currentFilm=viewing.filter(i=>i.category==="Films"&&!imminentClassic(i,now)&&!preferences.saved.includes(i.id)).sort((a,b)=>compareFilms(b,a))[0];
  if(film && currentFilm && !viewing.some(i=>key(i)===key(film)) && compareFilms(film,currentFilm)<0) viewing=viewing.map(i=>i.id===currentFilm.id?film:i);
  // Reserve one place per available priority sport after other editorial substitutions.
  for (const predicate of [protectedNFL, protectedDarts]) {
    if (viewing.some(predicate)) continue;
    const candidate = predicate===protectedNFL ? nfl : watch.find(predicate);
    if (!candidate || weekdayEditorial(day,localTime(candidate.start)) && !protectedWeekdaySport(candidate,preferences)) continue;
    const replaceable = viewing.filter(i=>!protectedNFL(i)&&!protectedDarts(i)&&!premiumWrestling(i)&&!protectedWeekdaySport(i,preferences)&&!imminentClassic(i,now)&&sportingPriority(i)<79&&!preferences.saved.includes(i.id))
      .sort((a,b)=>priority(a)-priority(b)||b.start.localeCompare(a.start))[0];
    if (viewing.length>=5 && replaceable) viewing=viewing.filter(i=>i.id!==replaceable.id);
    viewing.push(candidate);
  }
  // A film-heavy weekday shortlist must not crowd out a live evening
  // championship session or a verified, significant special WWE broadcast.
  // Reuse the eligible ranked pool (including next-morning wrestling), and
  // only trade surplus film slots: preserve ordinary quiet weekdays, explicit
  // cinema priorities, saved choices and the independent Essential Pick.
  const specialWWE=i=>regularWrestling(i) && i.source==="verified" &&
    !!i.eventId && Number(i.significance)>=4;
  const eveningDarts=i=>priorityDarts(i) && i.date===day && localTime(i.start)>="18:00";
  const surplusCinema=viewing.filter(i=>i.category==="Films").length>1;
  if(surplusCinema) {
    for(const predicate of [eveningDarts,specialWWE]) {
      if(viewing.some(predicate===eveningDarts?priorityDarts:predicate)) continue;
      const candidate=ranked.find(predicate);
      if(!candidate) continue;
      const films=viewing.filter(i=>i.category==="Films");
      const replaceable=films.filter(i=>!preferences.saved.includes(i.id)&&!imminentClassic(i,now)&&!overviewFilm(i))
        .sort((a,b)=>compareFilms(b,a))[0];
      if(viewing.length<5) viewing.push(candidate);
      else if(films.length>1&&replaceable) viewing=viewing.map(i=>i.id===replaceable.id?candidate:i);
    }
  }
  // Recheck the film slots after all cross-category substitutions. The same
  // comparator must govern both admission and eviction; do not restore a weak
  // title because of a previous day’s feedback. Never displace a saved or
  // imminent screening, or change the number of film slots.
  const remainingFilms=watch.filter(i=>i.category==="Films").sort(compareFilms);
  for(const candidate of remainingFilms) {
    if(viewing.some(i=>key(i)===key(candidate))) continue;
    const weakest=viewing.filter(i=>i.category==="Films"&&!preferences.saved.includes(i.id)&&!imminentClassic(i,now))
      .sort((a,b)=>compareFilms(b,a))[0];
    if(!weakest || compareFilms(candidate,weakest)>=0) break;
    viewing=viewing.map(i=>i.id===weakest.id?candidate:i);
  }
  // A weekly recommendation can prefer a different screening, but the
  // daily cover should not omit all accessible, substantial same-day cinema.
  // Consult the full daily schedule only for this one fallback; no title rule.
  const substantialCinema=i=>i.category==="Films" && i.date===day && i.start &&
    localTime(i.start)>="12:00" && localTime(i.start)<"23:30" &&
    (i.editorial?.filmClassic || i.editorial?.filmTier==="acclaimed" || i.editorial?.personalFavourite) &&
    (filmOutletTier(i)==="mainstream" || i.channel==="film4") && overviewFilmAllowed(i,preferences) &&
    (!i.editorial?.forYouOnly || preferences.saved.includes(i.id));
  if(!viewing.some(substantialCinema)) {
    const cinema=bestShowings(dailyCandidates.filter(i=>substantialCinema(i) &&
      editorialEligible(i,day,now,preferences)),now,preferences).sort(compareFilms)[0];
    if(cinema && !viewing.some(i=>key(i)===key(cinema))) {
      const replaceable=viewing.filter(i=>!preferences.saved.includes(i.id)&&!imminentClassic(i,now)&&
        !overviewFilm(i)&&!protectedNFL(i)&&!protectedDarts(i)&&!premiumWrestling(i)&&
        !protectedWeekdaySport(i,preferences)&&!specialWWE(i)&&sportingPriority(i)<79 &&
        (i.category==="Films" || overviewFeature(i) || regularNews(i)&&!i.editorial?.exceptionalProgramme))
        .sort((a,b)=>priority(a)-priority(b)||b.start.localeCompare(a.start))[0];
      if(viewing.length<5) viewing.push(cinema);
      else if(replaceable) viewing=viewing.map(i=>i.id===replaceable.id?cinema:i);
    }
  }
  viewing.sort((a,b)=>a.start.localeCompare(b.start)||a.id.localeCompare(b.id));
  const listening=ranked.filter(i=>i.category==="Radio");
  // Saved choices and still-playing late favourites outrank tomorrow's
  // daytime programmes. Preserve the same five-place limit and time order.
  const listenRank=i=>preferences.saved.includes(i.id) || i.following ? 4 :
    (i.editorial?.radioFavourite && (localTime(i.start)>="20:00" || stateOf(i,now)==="On now")) ? 3 :
    i.editorial?.radioRoutine && i.editorial.radioTheme==="Ambient music" ? 2 : 1;
  listening.sort((a,b)=>listenRank(b)-listenRank(a));
  return {
    viewing,
    listening:select(listening,5,i=>i.editorial?.radioKey??JSON.stringify([i.channel,programmeTitle(i)]))
  };
}

export function upcomingExceptional(items, day, now, preferences, editions=null) {
  const days = weeklyEditorial(items,shift(day,1),7,now,preferences,editions);
  const rows = days.flatMap(d=>d.picks)
    .filter(i=>premiumWrestling(i)||priorityDarts(i)||i.editorial?.majorEvent||i.editorial?.prioritySNLUK||i.editorial?.newFavourite||i.editorial?.exceptionalProgramme||advanceSpecial(i));
  const announced=days.flatMap(d=>d.announced).filter(i=>Number(i.significance)>=4);
  const seen=new Set();
  const ranked=[...rows,...announced].sort((a,b)=>sportingPriority(b)-sportingPriority(a) ||
    Number(preferences.saved.includes(b.id))-Number(preferences.saved.includes(a.id)) ||
    a.date.localeCompare(b.date) || (a.start??"").localeCompare(b.start??"") || a.id.localeCompare(b.id));
  const distinct=ranked.filter(i=>{
    const key=i.eventId||JSON.stringify([i.date,priorityDarts(i)||worldSnooker(i)?["championship-session",i.competition,i.start]:i.editorial?.lateNightFavourite||(rugbyEditorialScope(i)?programmeTitle(i):i.competition||i.title)]);
    if(seen.has(key)) return false;
    seen.add(key);return true;
  });
  const primary=[], extra=[], championships=new Set();
  for(const item of distinct){
    const key=priorityDarts(item)?"darts":worldSnooker(item)?"snooker":null;
    if(key&&championships.has(key)) extra.push(item);
    else {primary.push(item);if(key)championships.add(key);}
  }
  return [...primary,...extra].slice(0,4).sort((a,b)=>a.date.localeCompare(b.date)||(a.start??"").localeCompare(b.start??"")||a.id.localeCompare(b.id));
}

// Annotation leaves every original EPG row and timing available to browse.
export function filmBreaks(items) {
  const channels=new Map(), notes=new Map();
  for(const item of items) {
    if(!item.channel || !item.start || item.source!=="sky-epg-authorised") continue;
    if(!channels.has(item.channel)) channels.set(item.channel,[]);
    channels.get(item.channel).push(item);
  }
  for(const rows of channels.values()) {
    if(!rows.some(i=>i.category==="Films")) continue;
    rows.sort((a,b)=>a.start.localeCompare(b.start));
    for(let i=1;i<rows.length-1;i++) {
      const first=rows[i-1], news=rows[i], last=rows[i+1];
      if(first.category!=="Films" || last.category!=="Films" || !first.programmeId ||
          first.programmeId!==last.programmeId || first.title!==last.title || first.id===last.id ||
          first.end!==news.start || news.end!==last.start || Date.parse(news.end)-Date.parse(news.start)!==300000 ||
          !["FYI Daily","Entertainment News on 5"].includes(news.title) ||
          [first,news,last].some(r=>r.status!=="confirmed" || r.endConfidence!=="confirmed" || r.stale ||
            r.publicationEligible===false || r.date!==first.date || r.skyServiceId!==first.skyServiceId ||
            r.access!==first.access || r.market!==first.market || !(Date.parse(r.end)>Date.parse(r.start))) ||
          ["releaseYear","episodeId","imdbId"].some(k=>first[k] && last[k] && first[k]!==last[k]) ||
          ["year","id"].some(k=>first.tmdb?.[k] && last.tmdb?.[k] && first.tmdb[k]!==last.tmdb[k])) continue;
      const note={first:first.id,last:last.id,title:news.title,start:news.start,resume:last.start,finish:last.end};
      notes.set(first.id,note);
      notes.set(last.id,note);
    }
  }
  return items.map(i=>notes.has(i.id)?{...i,filmBreak:notes.get(i.id)}:i);
}

export function personalScreenings(items,preferences) {
  return items.flatMap(item=>{
    const b=item.filmBreak;
    if(!b) return [item];
    if(item.id===b.last || preferences.hidden.includes(b.last)) return [];
    return [{...item,end:b.finish,combinedFilm:true}];
  });
}

export function festiveDate(day) {
  if(!validDate(day)) return;
  const [year,month,date]=day.split("-").map(Number);
  const weekday=new Date(day+"T12:00Z").getUTCDay();
  if(month===2 && year>=2023) {
    const friday=new Date(Date.UTC(year,1,1)).getUTCDay()===5;
    if(friday?date===1:weekday===1 && date<=7) return "St Brigid’s Day bank holiday";
  }
  if(weekday===1 && ([5,6,8].includes(month) && date<=7 || month===10 && date>=25)) return "Bank holiday";
  if(month===3 && date===17) return "St Patrick’s Day";
  if(month===3 || month===4) {
    // Gregorian Easter. Same algorithm and boundary fixtures as guide.quality.occasion.
    const div=Math.floor,a=year%19,b=div(year/100),c=year%100;
    const g=div((b-div((b+8)/25)+1)/3),h=(19*a+b-div(b/4)-g+15)%30;
    const offset=(32+2*(b%4)+2*div(c/4)-h-c%4)%7;
    const n=h+offset-7*div((a+11*h+22*offset)/451)+114;
    const sunday=new Date(Date.UTC(year,div(n/31)-1,n%31+1)).toISOString().slice(0,10);
    if(day===sunday) return "Easter Sunday";
    if(day===shift(sunday,1)) return "Easter Monday";
  }
  return {"12-24":"Christmas Eve","12-25":"Christmas Day","12-26":"St Stephen’s Day",
    "12-31":"New Year’s Eve","01-01":"New Year’s Day"}[day.slice(5)];
}

// Only a dated, complete and still-current channel check supports a negative
// observation. Missing network data can never establish unavailability.
export function favouriteGaps(data,day,now,profile,prefs) {
  const items=(data?.listings??[]).filter(i=>i.date===day && i.status==="confirmed" && i.publicationEligible!==false);
  const checks=data?.channelChecks?.[day]??{}, gaps=[];
  const excluded=id=>prefs.accessOnly && prefs.excludedChannels.includes(id);
  function check(name,channel,match,firstRun=false) {
    if(prefs.unfollowed.includes(name)||excluded(channel)) return;
    const rows=items.filter(i=>(!channel||i.channel===channel)&&match(i) && (i.category!=="Streaming" || newIrishRelease(i)));
    const current=rows.filter(i=>!isStale(i,now));
    const eligible=current.filter(i=>!firstRun||lateNightFirstRunAllowed(i)&&!editorialReplay(i));
    const source=checks[channel];
    let reason;
    if(eligible.length) {
      if(eligible.some(i=>accessAllowed(i,{...prefs,accessOnly:true}) && i.access!=="unverified")) return;
      reason="Viewing or listening entitlement unverified";
    } else if(current.length) reason="No verified first run in the checked listings";
    else if(source?.status==="failed") reason="Channel check failed";
    else if(rows.length || source?.checkedAt && isStale({...source,verifiedAt:source.checkedAt},now))
      reason="Verification expired";
    else if(source?.status==="complete" && source.checkedAt && source.rows>0 &&
      items.some(i=>i.channel===channel && i.start && !isStale(i,now)))
      reason="Absent from this channel’s checked schedule";
    else reason="Incomplete coverage";
    gaps.push({name,channel,reason});
  }
  if(prefs.categories.includes("News")) for(const [,names,[channel]] of dailyBulletins.slice(0,3)) {
    const group=profile.follow.News.find(g=>names.includes(normalize(g[0])));
    if(group) check(group[0],channel,i=>names.includes(programmeTitle(i)));
  }
  if(prefs.categories.includes("Soaps")) for(const group of profile.follow.Soaps??[]) {
    const outlet=soapOutlets.get(normalize(group[0]))?.[0];
    check(group[0],outlet==="bbc-one"?"bbc-one-ni":outlet??null,i=>!!findGroup(i,[group]));
  }
  if(prefs.categories.includes("News")) check("Prime Time","rte-one",i=>programmeTitle(i)==="prime time");
  if(prefs.categories.includes("Sport")) for(const group of profile.follow.Teams??[])
    check(group[0],null,i=>liveSportEligible(i) && !!findGroup(i,[group]));
  if(prefs.categories.includes("TV")) {
    check("The Graham Norton Show","bbc-one-ni",i=>programmeTitle(i)==="the graham norton show",true);
    for(const group of profile.follow.TV??[]) check(group[0],"rte-one",i=>!!findGroup(i,[group]),true);
    for(const group of profile.follow.Comedy)
      check(group[0],null,i=>["TV","Streaming"].includes(i.category)&&!!findGroup(i,[group]),true);
    for(const title of prefs.favouriteTV) {
      const [series,season]=title.split(" — Season ");
      check(title,null,i=>["TV","Streaming"].includes(i.category) && programmeTitle(i)===normalize(series)
        && (!season || Number(season)===i.season),true);
    }
  }
  if(prefs.radio && prefs.categories.includes("Radio")) {
    for(const [name,[,,channels,kind,freq]] of Object.entries(profile.radioPicks??{})) {
      if(freq!=="always" || channels?.length!==1) continue;
      check(name,channels[0],i=>{
        const title=programmeTitle(i).replace(/^gold night cap\b/,"gold nightcap");
        return title===normalize(name)||kind==="prefix"&&title.startsWith(normalize(name)+" ");
      });
    }
    for(const station of prefs.priorityRadioStations??profile.priorityRadioStations??[])
      if(station.startsWith("christmas-fm") && (day.slice(5)>="11-01"||day.slice(5)<="01-06"))
        check("Dated programmes",station,i=>!!i.start);
  }
  return gaps;
}
