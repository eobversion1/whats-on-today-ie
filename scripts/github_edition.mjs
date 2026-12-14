import {mkdir, readFile, writeFile} from "node:fs/promises";
import path from "node:path";
import {buildIdentity, editionManifest} from "./build_identity.mjs";
import {execFileSync} from "node:child_process";
import {fileURLToPath} from "node:url";
import {acceptableSnapshot, displayTitle, promotionLabel, filmBreaks, personalScreenings, currentCredits, canonicalEditorialItem,
  displayDate, editorialMatch, followMatch, irelandDate, isStale, localTime, editorialEdition, promotionPool,
  makePreferences, normalize, dayCoverage, editorialCoverageNote, shift} from "../site/logic.js";

const [site, output, asset, repo] = process.argv.slice(2);
if (!site || !output || !/^ireland-guide-\d+-\d+\.html$/.test(asset) || !/^[\w.-]+\/[\w.-]+$/.test(repo)) {
  throw Error("Expected source directory, destination directory, versioned asset name and owner/repository");
}
const read = file => readFile(path.join(site, file), "utf8");
const guide = {};
for (const name of ["schedule", "profile", "channels", "editorial"]) {
  const filename = name === "profile" ? "public-defaults" : name;
  guide[name] = JSON.parse(await read("data/" + filename + ".json"));
}
const {listings, sources, attemptedAt} = guide.schedule;
const identity = buildIdentity({env: process.env, attemptedAt, generatedAt: new Date().toISOString(),
  policyBytes: await readFile(new URL("./publication_policy.json", import.meta.url)),
  scheduleBytes: await readFile(path.join(site, "data/schedule.json"))});
// Both editions identify the same validated snapshot; the portable file cannot contain its own hash.
guide.buildIdentity = identity;
// The GitHub edition is generated from feeds permitted for this distribution only.
execFileSync("python", [fileURLToPath(new URL("./publication_policy.py", import.meta.url)),
  path.join(site, "data/schedule.json")], {stdio: "inherit"});
if (!acceptableSnapshot(guide.schedule,null,new Date(attemptedAt))) throw Error("Unreadable snapshot. Keep the previous deployment.");
const releaseURL = 'https://github.com/' + repo + '/releases/tag/public-guide';
const assetURL = 'https://github.com/' + repo + '/releases/download/public-guide/' + asset;
const embed = JSON.stringify(guide).replaceAll("<", "\\u003c");
const logicURL = "data:text/javascript;base64," + Buffer.from(await read("logic.js")).toString("base64");
let module = (await read("app.js")).replace(/from "\.\/logic\.js(?:\?v=\d+)?"/, 'from "' + logicURL + '"');
const hasTMDB = listings.some(item => item.tmdb);
if (hasTMDB) {
  const logo = await readFile(path.join(site, "tmdb-logo.png"));
  if (logo.length > 512 * 1024 || !logo.subarray(0, 8).equals(Buffer.from([137,80,78,71,13,10,26,10]))) throw Error("TMDB attribution logo missing or invalid");
  module = module.replace('const tmdbLogo = "./tmdb-logo.png";', 'const tmdbLogo = "data:image/png;base64,' + logo.toString("base64") + '";');
}
const iconURL = "data:image/svg+xml;base64," + Buffer.from(await read("icon.svg")).toString("base64");
const style = await read("style.css");
const html = (await read("index.html"))
  .replace('href="./icon.svg"', 'href="' + iconURL + '"')
  .replace('<link rel="manifest" href="./manifest.webmanifest">', "")
  .replace(/<link rel="modulepreload" href="\.\/logic\.js\?v=\d+">/, "")
  .replace(/<script id="guide-bootstrap">[\s\S]*?<\/script>/, "")
  .replace(/<link rel="stylesheet" href="\.\/style\.css(?:\?v=\d+)?">/, () => '<style>' + style + '</style>')
  .replace(/<script type="module" src="\.\/app\.js(?:\?v=\d+)?"><\/script>/, () =>
    '<script type="application/json" id="embedded-guide">' + embed + '</script>\n<script type="module">' + module + '</script>')
  .replace('class="brand" href="./"', 'class="brand" href="#" data-view="For You"')
  .replace('<div class="footer-links">', '<div class="footer-links"><a href="' + releaseURL + '">Latest GitHub edition</a>');
await mkdir(output, {recursive: true});
await writeFile(path.join(output, asset), html);
const manifest = editionManifest(identity, asset, html);
await writeFile(path.join(site, "build-provenance.json"), JSON.stringify(manifest, null, 2) + "\n");

const editorial = Object.fromEntries(Object.entries(guide.editorial).map(([name, value]) => [normalize(name), value]));
const prefs = makePreferences();
const day = irelandDate(attemptedAt);
const esc = text => String(text ?? "").replace(/[&<>"'\[\]_*@`~|\\]/g, c => '&#' + c.codePointAt(0) + ';');
function link(url, label) {
  const target = new URL(url);
  if (target.protocol !== "https:" || target.username || target.password) throw Error("Invalid source URL");
  return '<a href="' + target.href.replaceAll("&", "&amp;").replaceAll('"', "&quot;") + '">' + esc(label) + '</a>';
}
function row(item) {
  const time = item.start ? localTime(item.start) : item.category === "Streaming" ? "Release" : "Time TBC";
  const details = [item.outlet ?? "Channel TBC", promotionLabel(item), item.timeKind, item.releaseFormat,
    item.filmBreak && item.filmBreak.title+" "+localTime(item.filmBreak.start)+" · resumes "+localTime(item.filmBreak.resume),
    item.fixtureStart && item.fixtureStart!==item.start && "event " + localTime(item.fixtureStart),
    ...(item.alternatives ?? []).map(alt => alt.outlet + " " + localTime(alt.start)),
    item.stale && "Check time",
    ["cancelled", "rescheduled"].includes(item.status) && item.status];
  return "- **" + time + "** " + link(item.url, displayTitle(item)) + " · " + details.filter(Boolean).map(esc).join(" · ");
}
const lines = [
  "Checked " + displayDate(day) + " at " + localTime(attemptedAt) + " Irish time. All times use Europe/Dublin.",
  ...(identity.sourceCommit ? ["Source commit: `" + identity.sourceCommit + "` · workflow run `" + identity.workflowRunId + "` (attempt " + identity.workflowRunAttempt + ")."] : []),
  "Generated: " + identity.generatedAt + " · source check: " + identity.sourceCheckedAt + ".",
  "Publication policy SHA-256: `" + identity.publicationPolicySha256 + "`.",
  "Download SHA-256 (`" + asset + "`): `" + manifest.downloadableEdition.sha256 + "`.",
  "[Download the interactive guide](" + assetURL + ") for search, filters, settings, radio and all " + listings.length +
    " listings. Open the downloaded HTML file in a browser. This release page carries the latest edition.",
];
const dateSet = new Set([day, ...listings.filter(i => i.date >= day).map(i => i.date)]);
// A date without any rows still belongs in the guide's stated planning window.
for (let date = day > guide.schedule.range[0] ? day : guide.schedule.range[0], n=0;
     date <= guide.schedule.range[1] && n < 31; date=shift(date,1), n++) dateSet.add(date);
const dates = [...dateSet].sort();
const clock=new Date(attemptedAt);
const broadcasts=listings.map(raw=>{
  const i=canonicalEditorialItem(currentCredits({...raw,stale:isStale(raw,clock)},clock));
  return {...i,following:followMatch(i,guide.profile,prefs),editorial:editorialMatch(i,guide.profile,prefs,editorial)};
});
const pool=promotionPool(personalScreenings(filmBreaks(broadcasts),prefs),clock,prefs);
for (const date of dates) {
  const {lead,sections}=editorialEdition(pool.filter(i=>i.date===date),date,clock,prefs);
  const personal=[lead,...sections.flatMap(s=>s.items)].filter(Boolean);
  const body = [];
  for (const [heading, check] of [
    ["", i => !["Streaming", "Radio"].includes(i.category)],
    ["New on streaming", i => i.category === "Streaming"],
    ["Radio", i => i.category === "Radio"],
  ]) {
    const rows = personal.filter(check).sort((a,b) => (a.start ?? "~").localeCompare(b.start ?? "~"));
    if (rows.length) body.push(...(heading ? ["**" + heading + "**", ""] : []), ...rows.map(row), "");
  }
  const coverage = dayCoverage(guide.schedule,date,clock);
  if (!body.length) body.push(coverage.state==="checked" ?
    "No personal picks for this date." : "No confirmed personal picks from available listings.");
  const coverageNote = editorialCoverageNote(coverage);
  if (coverageNote) body.unshift(esc(coverageNote),"");
  const heading = displayDate(date);
  const section = date === day ? "## " + heading + "\n\n" + body.join("\n") :
    "<details><summary>" + heading + "</summary>\n\n" + body.join("\n") + "\n\n</details>";
  if (lines.join("\n\n").length + section.length > 110000) {
    lines.push("The remaining dates are in the interactive download."); break;
  }
  lines.push(section);
}
lines.push("**Coverage**",
  ...(guide.schedule.quality ? ["Release quality: " + esc(guide.schedule.quality.status) + " · " + guide.schedule.quality.freshNetworkRows + " fresh network-backed listings at build time. " + esc((guide.schedule.quality.warnings ?? []).join(" "))] : []),
  ...dates.map(date => "- " + displayDate(date) + " · " + esc(dayCoverage(guide.schedule,date,clock).message)),
  sources.map(s => "- " + esc(s.name) + " · " + esc(s.status) + " · " + (s.candidateCount != null ? s.candidateCount + " discovery records (not proof of Irish access)" : s.count + " rows")).join("\n"),
  "Irish streaming coverage is partial. [TVmaze](https://www.tvmaze.com/) episode data uses [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). " +
  "Concert schedules from [Radio New Zealand Limited](https://www.rnz.co.nz/) use [CC BY-ND 3.0 NZ](https://creativecommons.org/licenses/by-nd/3.0/nz/) and its [adaptation terms](https://www.rnz.co.nz/about/legal).");
if (hasTMDB) lines.push("Metadata from [TMDB](https://www.themoviedb.org). This product uses the TMDB API but is not endorsed or certified by TMDB. See Credits in the interactive guide.");
await writeFile(path.join(output, "notes.md"), lines.join("\n\n") + "\n");
