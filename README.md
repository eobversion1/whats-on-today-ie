# What's On Today Ireland · V364 Stability & Editorial Assurance

[Open the guide](https://eobversion1.github.io/whats-on-today-ie/) · [Download the current interactive edition](https://github.com/eobversion1/whats-on-today-ie/releases/tag/public-guide) · [Stable functional baseline](https://github.com/eobversion1/whats-on-today-ie/tree/v100)

The production refresh runs independently of feature development. The main EPG covers a rolling seven days and the fourteen-day planner also shows early announcements and supplementary listings. Later dates can be sparse. Check Source health for missing services or older evidence. Reader 363 keeps live overnight favourites visible after midnight and reserves the compact NFL shortlist for games with a personal or sporting reason. All eligible live games remain in the schedule.

The guide uses Irish local time. Start with the essential pick and Today at a glance. The date strip opens on the coming seven days. Open a card for programme details, viewing options and evidence. Use the date strip or the planner for future dates. Use Search for all loaded dates, All Listings for original linear transmissions and Streaming for dated Irish releases. The live guide refreshes automatically. A download contains the schedule at build time and continues to update elapsed labels offline.

Version 300 keeps the two-column daily edition. It checks which film is actually showing before giving it a recommendation, picks one useful future screening and makes room for concerts, opera and guest appearances. Save any listing to Watchlist even if it falls outside the editorial selection. Use Hide recommendation on a single broadcast without unfollowing the series. See the [editorial comparison and screenshots](DESIGN_EDITION_STATUS.md#version-300), [coverage audit](COVERAGE.md#version-300) and [Irish release evidence](DATA_SOURCES.md#version-300).

V344 uses weekday-aware editorial selection: news and confirmed first-run soaps rise in the personal edition, routine sport is less prominent Monday–Thursday and before Friday evening, and major events retain priority. Senior Republic of Ireland men's and women's football qualifiers receive the same protected treatment. Worth catching now offers independently selected current or imminent TV and radio options, without forced fillers.

## Minimum editorial acceptance standard — V364 (V362 owner-approved balance, locked in V363)

Owner-approved balance across Monday evening and Tuesday, 14–15 December 2026, following V362. Preserve the editorial principles, not the exact daily titles or a frozen ranking. A quiet Monday without standout listings is a minimum-quality test, not a reason to publish a sparse personal edition. All future reader changes must preserve or improve this standard.

- **For You:** retain distinct confirmed regular news bulletins from RTÉ and Channel 5 only; all other broadcasters’ news remains in All Listings, not personalised recommendations. Retain first-run soaps on preferred outlets (EastEnders on BBC One, Emmerdale and Coronation Street on ITV1), all distinct eligible live PDC World Darts Championship sessions, relevant verified WWE broadcasts, suitable films, first-run personal entertainment and selected radio. Respect explicit user preferences, access, source freshness and repeat protections. **Sports are live-only, without exceptions:** exclude all replays, delayed transmissions, highlights and archive programmes, including full-length PDC World Darts Championship replays. Preserve every distinct eligible live championship session in For You, including elapsed live broadcasts on their original transmission date; never mistake an elapsed live broadcast for a replay. Replays may remain searchable in All Listings and the Sport category.
- **Daily continuity:** preserve dedicated news, film and wrestling sections when eligible items exist, independently of overview/discovery deduplication. Per the owner’s latest instruction, merge first-run soap cards into Television highlights instead of a separate Soaps you follow section; the For You timeline and full Soaps category remain intact. Retain elapsed selections and black them out rather than remove them. Retain verified overnight wrestling on its actual civil date and relevant preceding evening.
- **Today at a glance:** a selective headline shortlist, not a quota. Only RTÉ and Channel 5 news is eligible. Ordinary first-run soaps belong in For You; an episode may qualify for the headline shortlist only when episode-specific verified evidence identifies a special or unusually newsworthy broadcast (significance 4 or higher). On weekdays prefer compelling personal viewing over routine sport, while protecting major events and late-stage darts/snooker. Routine lunchtime bulletins belong in For You and All Listings rather than the compact headline shortlist. Evening RTÉ/Channel 5 bulletins may compete for a headline. Early darts sessions need not appear here but must remain in For You. Prefer a genuinely strong same-day film such as The Bourne Supremacy or The Bridge on the River Kwai over routine filler; assess accessible prime-time cinema independently of weekly screening deduplication. Retain the independent Essential Pick and protected live sport. Prefer cinema in the spirit of Once Upon a Time in Hollywood; Arthur Christmas, Chicken Run and Ghostbusters are excluded from the compact overview unless explicitly saved. Do not treat seasonal relevance as sufficient for a headline. Chicken Run remains an eligible secondary For You film, not a lead, discovery or current-choice highlight by default. The Adventures of Sherlock Holmes belongs in All Listings rather than default personal recommendations; explicit follows, favourites and saved broadcasts remain respected.
- **No invented coverage:** never manufacture listings or label unverified episodes as first runs; explain missing source coverage separately from editorial filtering. Do not force films, streaming or radio picks without qualifying evidence.

### Mandatory editorial regression prevention — owner directive, 14 December 2026

The maintainer, not the owner, is responsible for identifying and preventing recurring editorial defects. Treat the current owner-approved editorial rules above as acceptance criteria, not discretionary ranking suggestions. Do not rely on the owner to report omissions already covered by those rules.

1. Before merging any reader, editorial, classification, source-reconciliation or rendering change, run the existing deterministic regression suite and inspect a representative, recent redistributable production schedule (prefer the actual published Pages artifact). Independently identify expected eligible and excluded programmes before inspecting the rendered results. Check both the For You magazine and timeline, Today at a glance, and preservation of non-recommended broadcasts in All Listings, at desktop and mobile widths, using the same Irish date/time and default personal preferences. Include any relevant owner preference overrides. Test ordinary weekdays as well as a representative major-event day when the change affects sporting priorities.
2. Explicitly protect the recurring problem areas: RTÉ and Channel 5 news only in personal recommendations; first-run EastEnders on BBC One, Emmerdale and Coronation Street on ITV1 in For You; ordinary soaps excluded from the overview unless verified episode-specific exceptional significance; all eligible distinct live PDC championship sessions; no sports replays; verified live WWE/AEW and elapsed original broadcasts; dedicated film and radio coverage without forced fillers. Preserve source evidence, access settings, opt-outs, blackout and deduplication semantics.
3. When a defect is reported, identify its actual stage using the published artifact and source evidence: missing source, freshness/access, classification, reconciliation, eligibility, ranking, deduplication, or rendering. Fix the root cause where possible and add a regression case reproducing the actual failure, including conflicting metadata or alternative broadcasts if relevant. Assert both positive inclusion and negative exclusions. A one-day manual listing supplement is not a permanent fix. Never manufacture a listing or infer a first-run episode merely from its usual slot.
4. Passing synthetic CI alone is insufficient to approve an editorial release. Verify the candidate against the actual representative published data before merge and compare the resulting production artifact and rendered live edition after deployment. Record the commit, snapshot date, checks performed, and any exceptions in the PR or release report, not a new dashboard. If representative data or rendered checks cannot be accessed, do not claim editorial verification or closure. Defer discretionary editorial releases until required checks are possible; report blockers plainly. Genuine source outages must be distinguished from editorial regressions, without blocking ordinary automatic data refreshes simply because a programme has not been confirmed.
5. If an already-addressed issue recurs, stop discretionary feature expansion and prioritise its root cause and test coverage. Do not treat repeated owner feedback as a substitute for quality assurance. Preserve these safeguards in future refactors and Codex instructions. Do not create scheduled ChatGPT tasks to monitor releases; execute and verify directly when working on the project.

These are mandatory maintainer acceptance requirements. Existing automated CI gates remain in force; the representative production-data review and release evidence are additional required checks, not a claim that every check is already automated.

### Release gate

The V349 quiet Monday check runs inside `python tests/editorial_browser_smoke.py` in the test and code-deployment workflows. It uses synthetic listings, the publication pipeline and the built reader at 1280 and 390 pixels. The expected programmes are listed independently in [the fixture](tests/quiet_weekday.py). A failure names the first missing stage, from source presence and reconciliation through classification, personal selection, magazine and timeline rendering. The trace runs only in tests.

For live checks, compare the public schedule with the reader at the same Irish time. Count a late join with the same confirmed finish and session identity as an alternative. Check both the channel and the start time for short bulletin titles. A provider flag of `false` on an original provider-only soap still prevents a first-run recommendation. V351 prevents a secondary provider’s false flag from overwriting an independently verified, current, same-date first-run soap on the exact same slot. The rendered weekday gate reproduces this production conflict. Keep unconfirmed transmissions available in All Listings.

Before merging reader changes, retain the V346/V347 regression cases in `tests/logic.test.mjs`, add tests for any new editorial behavior, and run the existing editorial browser and publication checks. Include a quiet weekday fixture in acceptance review: verify the rendered For You schedule and dedicated sections, elapsed states, and headline selection on desktop and mobile. Compare eligible underlying schedule rows to rendered personal selections to catch missing news, soaps, films, darts and overnight WWE; distinguish source gaps from reader regressions. Do not approve a release that regresses this baseline. After publication, verify the live build and its current editorial output where accessible; report any verification limitations explicitly. CI success alone is not proof of editorial completeness.

## V353 consolidation

V353 intentionally retains the V352 reader, cache version, ranking rules, source configuration, and styling byte-for-byte. The existing weekday browser gate now explicitly protects secondary film placement, integrated soap cards, excluded archive television and retention of original broadcasts in All Listings. The existing seven-day offline recovery rehearsal runs in development CI, not as an extra scheduled refresh. This is a deterministic rehearsal, not proof of future provider uptime. V352 is the immediate recovery baseline; see [operations and recovery](deploy/README.md#v353-recovery).

## V354 editorial writing and Essential Pick

The owner’s editorial benchmark is RTÉ Guide: concise, original, specific observations that help a reader decide what to watch or listen to, rather than a generic synopsis or invented significance. Retain the best existing notes; improve weaker notes incrementally. Never imply a verified guest, episode, fixture, result or playlist without evidence. When only a format or schedule is known, describe its appeal honestly. Protect Today’s Essential Pick as a single prominent, merit-based choice with an informative note; do not force a lead from secondary films or elapsed broadcasts. Preserve every V353 eligibility, ranking, source, visual and operational safeguard. V354 changes 20 existing catalogue notes, 10 radio notes and one live-darts note, without changing recommendation scores or source policy. Cache 3540 refreshes the editorial assets for offline readers. The immediate recovery baseline is V353 (`c5988c8c9970cac4555a1cc66cfec600025df2e7`), deployed by [run 49383763232](https://github.com/eobversion1/whats-on-today-ie/actions/runs/49383763232). Use the existing guarded recovery procedure and current data.

## V355 headline balance

Owner-approved refinement: when surplus films crowd the compact overview, preserve an eligible live evening PDC World Darts Championship session and a verified, significant special WWE broadcast (including its original next-morning Irish date) ahead of weaker film choices. Keep at least one film, protect saved and explicitly prioritised cinema, and retain the owner-reviewed film ahead of competing surplus cinema where possible (V358 supersedes the earlier Bring Them Down preference). Bob & Carol & Ted & Alice remains available in For You and All Listings; it is not banned from a quieter overview. No routine early darts or unverified/ordinary wrestling gets a new guaranteed headline. The independent Essential Pick, detailed schedule, access, freshness and replay rules remain unchanged. V354 (`b907d654089c017635e3fbb231edbdab7c204add`, [run 49388478523](https://github.com/eobversion1/whats-on-today-ie/actions/runs/49388478523)) is the immediate rollback baseline; use the normal guarded release procedure with current data. Cache 3550 keeps reader assets consistent.

## V356 reader performance

Reduce repeated Irish civil-date/time formatting and repeated ranking calculations without changing eligibility, selections or display. Absolute timestamp and calendar validity caches are bounded and memory-only; mutable Date objects and timezone-less strings are not cached. Sort scores live only within one edition at its fixed clock and preferences. Validation and the complete schedule remain intact. On the V355 production snapshot (11,347 listings, 21:02 Irish time 14 December, [run 49391815672](https://github.com/eobversion1/whats-on-today-ie/actions/runs/49391815672)), three paired local Node runs of validation, decoration, promotion and upcoming planning showed reduced CPU work. This is not a measurement of live network latency. Actual portable edition browser comparisons at 1280 and 390px retained identical ordered Essential Pick, overview, magazine and timeline IDs on 14, 16 and 18 December and identical 1,520 Monday full-listing IDs. V355 (`060967d05966ba0d37b942987a42f14966a4c390`) is the immediate rollback point. Cache 3560 updates the reader atomically via the existing service worker. Keep the existing source, privacy and freshness requirements.

## V357 faster startup

Begin the four existing revalidated public data requests during HTML parsing, before reader-module execution, and preload the versioned logic module. Consume each initial request once; subsequent refreshes use the existing network and cache rules. The portable edition removes the web-only bootstrap and module preload. The service worker overlaps cached and incoming snapshot validation, keeping freshness comparison and writes serialized. No editorial, source or preference rules change. V356 (`3787d8d789d1e331ef2fc81b8d7955628cd4850b`) is the rollback baseline. Cache 3570. This release reduces avoidable startup sequencing; live browser timing has not yet been measured.

## V358 headline film preference

When eligible screenings compete in Today at a glance, prefer Once Upon a Time in Hollywood to Bring Them Down, including when protected live championship darts and significant special wrestling require surplus cinema slots. Keep saved screenings, explicit cinema priorities, eligibility, the independent Essential Pick and the full guide intact. This is a compact-overview comparison, not a blanket exclusion of Bring Them Down. Preserve V357 startup changes; rollback commit `d729bbf3454c30bd8a587478a4d1110fa90a1389`. Cache 3580.

## V359 editorial floor

Remove the V358 two-title exception. All compact-overview film comparisons and surplus-film evictions use one ranking policy with a final quality check after sport substitutions. A modest three-point distinction for already-acclaimed films with documented eight or more Academy Award nominations is an evidence signal, not a requirement or a guaranteed place. Missing evidence is neutral; explicit preferences, personal relevance, classics, imminent screenings, eligibility and live sport protections still apply. The Essential Pick uses its independent existing policy. Test the original contention, renamed titles, input reversal, saved and hidden choices, missing awards evidence and ended screenings. For future releases, distinguish transient editorial feedback from durable preference; compare eligible alternatives before adding rules; never treat an exact-title regression fixture as proof of overall editorial quality. V358 (`f3f122d2d2ced910a0ae958705c4865b514e005b`) is rollback. Cache 3590.

## V360 weekday editorial balance

Keep confirmed, fresh original-outlet evening soap schedule rows in For You even if first-run metadata is omitted; the reader retains its unverified new/repeat label. No explicit repeat, earlier episode, daytime unmarked or wrong-outlet transmission is promoted. The stricter verified exceptional-episode headline policy is unchanged. Routine lunchtime bulletins remain in For You and All Listings, not the compact overview, unless explicitly saved or exceptional; evening RTÉ/Channel 5 bulletins remain eligible. Give qualified acclaimed prime-time films a bounded overview-only scheduling advantage, not a title exception. V359 (`2dbcf960cbabdd1b6607532fc1965205abbdc11b`) is rollback. Cache 3600. Regression fixtures cover Tuesday and alternate programme names, missing metadata, opt-outs, repeat and wrong-outlet rejection, news and cinema competition. Raw Tuesday production schedule could not be independently retrieved at change time; verify actual source rows as well as fixture results.

## V361 editorial reliability

No reader feature or visual changes. Before publishing any refreshed snapshot, inspect seven consecutive Irish dates for protected original-channel soap opportunities, live championship darts and significant verified wrestling, and check the personal-news and compact-headline rules. Report source exclusions, missing soap evidence, selected headlines and other acclaimed prime-time candidates in the workflow summary. Missing source evidence is an advisory, not permission to invent a listing or falsely declare a first run. For code releases additionally open the actual refreshed guide locally at desktop and mobile widths, navigate all seven dates and compare the rendered magazine, timeline and overview with the acceptance report. A failed invariant blocks publication. The release gate does not assert that every subjective film selection is ideal, nor that an absent source row means a programme was cancelled. V360 (`e7fb4c02b3a303d854347204245601f0f82d8b89`) is rollback. Cache 3610.

## V362 dated soap recovery

Independently verified Tuesday 15 December original-channel soap episodes (BBC One 19:30, ITV1 20:00 and 21:00, with both ITV episodes an hour long) supplement the incomplete automated source data. The daily headline shortlist may restore one qualified, same-day mainstream cinema screening from the full schedule when weekly deduplication leaves no substantial daytime or evening film. Preserve protected sport, saved picks, imminent classics and the separate Essential Pick. V361's seven-day production and browser gate remains enabled. This dated source supplement does not solve general upstream soap coverage; verify the next dates independently rather than inferring schedules. V361 (`fdb769fdb5480a6ad25aa3f36db9d4e8736268bd`) is rollback. Cache 3620.

## V363 editorial standards lock

No changes to V362 selection weights, layout, or preference defaults. Extend the existing release gate to require fresh, explicitly dated original-channel EastEnders, Emmerdale and Coronation Street evidence from the independent editorial source catalogue to survive source reconciliation, For You edition selection, timeline filtering and browser rendering. Check exact outlet and start time; do not infer a future episode from the usual weekly slot. Evidence expires, and legitimate schedule revisions require a sourced update. Report coverage gaps per soap rather than treating one soap as proof of all three. Check the entire seven-day personal edition and timeline for non-live sport and news from disallowed outlets, not just the headline shortlist. Current source completeness is not guaranteed by this gate; other gaps remain advisories pending dated verification. Keep V362 as rollback (`150f72baff25c511696d9d9196246abb1e49e462`). Cache 3630.

## V364 stability and editorial assurance

The V362 balance, V363 reader, ranking and eligibility logic, source catalogue, preferences, styling and service worker are retained byte-for-byte. The reader continues to identify itself as Reader 363; V364 is a maintenance and publication-assurance release, not a feature update. Do not invalidate the reader cache merely to advance a maintenance release number.

**Release discipline:** stop discretionary feature work while a known regression is unresolved. Preserve the existing quiet-weekday, live-event, source conflict, access, blackout, replay and offline recovery tests. A passing build is not sufficient if a confirmed programme is absent or headline quality has demonstrably declined. Compare actual daily editions against the editorial standards, not against an arbitrary number of releases. Fix and test the failing stage; retain the last successful publication if the mandatory gate fails. Do not relax the gate to obtain a successful release.

V364 separates the magazine and timeline evidence maps by date and projection so a card cannot satisfy a requirement using evidence from another projection. The dated soap contract groups evidence by Irish civil date, including summer time. The existing browser test explicitly targets What to watch, and CI records commit, source snapshot, evaluation clock, seven-day acceptance details and browser results in the deployment log and job summary. The pipeline retains failure exit status while logging. Tests cover a missing exact soap opportunity in one projection despite another passing, missing rendered cards and midnight-crossing evidence.

This does not create new source coverage or guarantee subjective editorial judgement. Independently check and supplement missing confirmed episodes where necessary; never invent future schedules. V363 (`f50d574d271d1592a93341160201fb44bfe9295c`) is the immediate rollback baseline. No reader cache change.

## Personalise

Settings supports priority and ordinary follows, films, TV series and seasons, actors, directors, genres, radio stations, categories, accessible channels, subscriptions and theme. Use the bookmark beside a transmission to save or remove it. Preferences stay in this browser. Export preferences before moving devices or clearing data. Import taste profile preserves device access, theme, hidden entries and watchlist. Import full backup replaces local settings. Keep backups private.

Munster and senior Ireland rugby lead the sporting hierarchy. Preserve the provincial order of Munster, Leinster, Connacht and Ulster, premium wrestling, late championship stages, international priorities and the early darts rule. A priority team follow is honoured locally. Subscription filters are opt-in. The guide never assumes a recommendation was watched. First-run favourites, verified guests, exceptional performances and strongly identified films can outrank routine schedules. Empty personal streaming sections disappear.

## Development and testing

Use a separate checkout with Python 3.12+, Node 24 and Chromium. The default local refresh uses available non-public-mode adapters. For a representative public test, copy a current permitted Pages snapshot to ignored site/data/schedule.json in an isolated checkout. Avoid unnecessary live fetches.

```sh
python -m http.server 3000 --bind 127.0.0.1 --directory site
```

Open [the local reader](http://127.0.0.1:3000). Run the following in a second shell. The browser checks use the CI Playwright version and an installed browser. Set CHROMIUM_BIN to its executable. Synthetic tests need no source credentials.

```sh
python -m unittest discover -s tests -q
python tests/operational_week.py
node tests/logic.test.mjs
node --test tests/service_worker.test.mjs
node --check site/app.js
python tests/streaming_publication_smoke.py
python tests/tmdb_publication_smoke.py
python tests/sky_publication_smoke.py
python tests/preferences_browser_smoke.py
python tests/editorial_browser_smoke.py
```

With a fresh public snapshot, validate the publication and exercise the real desktop and mobile journey, including offline browsing.

```sh
python scripts/check_publication.py site/data/schedule.json
python scripts/build.py --public
python tests/browser_smoke.py
python tests/migration_browser.py
```

See [operations and rollback](deploy/README.md), [design handover](ARCHITECTURE.md), [coverage](COVERAGE.md), [sources and licensing](DATA_SOURCES.md), [security](SECURITY.md) and [release evidence](PHASE2_STATUS.md). TVmaze data carries separate CC BY-SA attribution.
