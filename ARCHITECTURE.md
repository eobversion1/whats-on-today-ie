# Version 100 functional and design handover

The active deployment is a static GitHub Pages guide. Python uses the standard library. The reader uses ES modules, native controls, CSS Grid and a module service worker. Production has no UI framework, tracking service, remote profile or scoring API. The downloadable edition runs the same reader with embedded data. See [operations](deploy/README.md) for deployment and recovery.

## From provider to reader

1. **Ingestion**. `guide/refresh.py` schedules source and date units. `guide/public_epg.py` controls bounded retrieval. Adapters normalise minimal evidence into `guide.model.listing`. Global/GB streaming and film discovery remain candidates. Public diagnostics contain aggregates.
2. **Identity and validation**. Source deduplication, `model.reconciled`, sports classification, credit checks, `reconciliation.amended_films`, rugby and TV matching and brief reviewed corrections run before the quality audit. Keep alternatives, corroborating IDs, source timestamps and conflicting evidence. Validate coverage against corresponding remaining dates, verify the public allowlist recursively and retain the prior output on rejection.
3. **Snapshot**. Schema 1 uses market IE, timezone Europe/Dublin, attemptedAt, range, listings and sources. Public builds include quality, channelChecks and streamingCoverage. A row has an opaque id, title, source, URL, category, local date, status, market and access. Times are offset timestamps. End confidence, channel, platform, episode and event IDs, alternative transmissions, credits and fixture evidence are optional. A broadcast start and fixtureStart can differ. The exact event must support each claim.
4. **Selection**. In `site/app.js`, decorated() applies currentCredits, canonicalEditorialItem, followMatch and editorialMatch. It prepares full rows with following and editorial fields, filmBreaks and a separate personalScreenings projection. Recalculate for a changed snapshot, profile, settings or evidence boundary. The original transmissions remain searchable. `site/logic.js` exports the pure calculations for the browser and release summary.
5. **Time**. Pass an explicit clock into selection. Use irelandDate, localTime, shift and festiveDate for civil dates. Durations use elapsed instants. Use stateOf, timeLabel and elapsedLabel across all cards and rows. Confirmed ends and independently checked completion take precedence. An estimated finish is labelled. A manual, linked live observation stays current for 15 minutes and can override an estimate. Without an end, dim after three hours. This supplies no interval to clashes or alternative screenings. Do not dim untimed releases or announcements. Keep cancellation and postponement labels. Refresh visible time state every 30 seconds, on returning to the tab and at day rollover.
6. **Preferences**. makePreferences and importPreferences validate the local key `wot-ie-preferences-v1`. Taste-only imports preserve the watchlist, hidden entries, theme and access. Preserve IDs from corroboration. migrateBroadcasts maps a vanished ID only when the old and new snapshots support one compatible successor. Unmatched IDs stay saved. There is no cross-device sync.
7. **Interaction**. The DOM adapter owns navigation, control state, focus restoration, delegated actions, storage and escaped HTML. The service worker, reader and portable builder share acceptableSnapshot. A successful first visit can seed the worker from the same response. Serial cache writes compare timestamps. A new complete shell replaces the old one. The portable edition uses its embedded snapshot and never registers a worker.
8. **Publication**. `.github/workflows/refresh.yml` serialises refreshes. The quality gate, public asset allowlist and portable build precede both publication jobs. `scripts/github_edition.mjs` uses public defaults. The old private Worker and scheduler are separate deployments.

## Presentation contracts

Keep the following outputs independent of styling. Preserve IDs when moving between representations.

| Reader surface | Existing interface and result |
| --- | --- |
| Overview | promotionPool then eveningEditorial returns viewing and listening rows into the following morning. dailyOverview adds the set of displayed IDs. |
| Essential and recommendations | editorialEdition returns lead and sections with view, title and items. A missing lead is valid. Include elapsed rows for the daily archive only. |
| Sport | liveSportEligible, liveSportRemaining, sportingPriority and curatedBroadcasts select events with separately timed alternatives. Show coverage and event times distinctly. Exclude highlights, spoilers and guesses. |
| Films and TV | filmBreaks and personalScreenings preserve the interruption and both original parts. Use displayTitle, currentCredits and editorial metadata. Keep series, seasons, remakes and region differences separate. |
| Listening | curatedRadioPicks respects named favourites, programme evidence, interests, explicit follows and a limited varied selection. |
| Streaming | personalStreamingReleases returns dated Irish releases and releaseEpisodes for grouped drops. Hide the personal section and shortcut for an empty result. |
| Planning | weeklyEditorial returns date, picks and announced per day. upcomingExceptional supplies the short preview. weekPlanner can append separately evidenced special dates. A calendar occasion supplies no programme. |
| Details and timing | details(), programmeContext(), chips(), playerLinks, accessLabel, nowAndNext and clashAdvice use the same decorated records. Keep verification and entitlement detail inside disclosures. |
| Health and bookmarks | coverageReport() uses quality, freshChannelCounts and favouriteGaps. Watchlist filters saved IDs on the full retained schedule, including combined film timing. |

## Interaction and accessibility

The shell in site/index.html provides a skip link, header shortcuts, primary navigation, date strip, main region and polite announcements. The URL carries view, date and planner range. Back and forward restore navigation. A missing date follows today. Preserve the Today shortcut, previous/next controls, 7/14-day modes, slash-to-search, filters, open-day actions and movement from a card into its schedule details. Separate the complete schedule from personal selections.

site/style.css starts with theme variables, typography and native focus rules, then navigation, grids, cards, timeline, detail and utility views, responsive rules and editorial overrides. Preserve the approved rectangular two-column overview until a separately approved design change. Keep concise labels, native buttons, details/summary keyboard behaviour, aria-pressed, live announcements, visible focus, readable dimmed text, touch targets, zoom, reduced motion and both themes. Avoid overflow at small widths. Do not replace a focused control during a clock update.

A future presentation project can replace markup, layout, styling and the DOM adapter. Retain the output contracts, local storage key, URL semantics, source attribution and tests. Coordinate HTML asset versions, module imports, service worker shell and cache name, public build list and portable HTML substitutions. Run the same real snapshot and fixed clock before and after each change.

## Version 200 reader

Favouriting a title preserves its separate seasonal evidence. A still-useful seasonal classic within six hours can lead over ordinary league fixtures. Senior priority internationals, major knockouts, premium wrestling and Munster retain precedence. The two-column overview considers up to five eligible sports candidates per ordinary section even if the lead is a film. A fully sporting shortlist can give one unprotected place to an exceptional alternative. Only an imminent seasonal classic can extend a protected five. Planner deduplication remains independent.

The illustrated cover, overview and magazine share one daily selection. All artwork is original inline SVG. No network imagery, fonts or third-party scripts. The weekly promotion pool is reused only for the same personal projection and clock object. A bookmark change recalculates affected row scores, then rebuilds the split-film projection and invalidates the pool. Filtering and final selection still apply on every render. Search text uses a WeakMap keyed by decorated records. The service worker retains the current and best validated timestamps for one serial write, eliminating redundant validation of the same cached response.

## Version 300 selection boundaries

The same catalogue and reader functions serve Pages, the portable build and the release notes. The public validator runs before the build. Decoration computes evidence on the full schedule so that a hidden or filtered programme remains searchable. A follow is a separate signal. Neither the follow flag nor a high numerical rank authorises publication.

1. Publication, freshness, status, replay and first-run checks apply before promotion. Original rows keep their source, timing and identifiers. Split screenings still need matching service, programme, day and interruption evidence.
2. Film matching strips presentation labels and a final parenthesised year. TG4 strand labels stay on screen. Reject contradictory types, years, supplied identifiers, incompatible directors and disjoint principal casts. Ambiguous titles marked `requireYear` and entries catalogued only as dated editions need a supplied year. A catalogue year or a local favourite cannot supply it.
3. `recommendationEligible:false` is an owner exclusion. `reviewRequired` is an editorial hold. The latter requires a matched ID, accepted match method, year, at least 250 votes and a TMDB average of at least 7.8 before ordinary qualification. TMDB remains off. An exact personal favourite remains direct evidence of taste for an otherwise unassessed title. A genre, follow, save or person match alone cannot do this. No service rating is converted to a personal score.
4. `personalRelevant` and `editorialEligible` apply visibility, access and category gates before ranking. `qualifiedSelection` also covers saved planner additions, announcements and streaming. Manual Watchlist uses the original rows. Episode evidence for a favourite series is evaluated independently, including current guest credits.
5. The weekly promotion pool compares eligible showings. Matched catalogue works use title and year across outlet-specific programme IDs, with stable external IDs kept distinct. A second pass covers screenings exposed by freed section slots. Imminent seasonal classics, deliberate eligible saves and the unabridged schedule keep their existing treatment. The clock drives reranking without tracking actual viewing.

Use `tests/film_comparison.mjs` with a public snapshot and fixed clock to inspect decisions. Counts include programme eligibility before daily caps. Check the actual daily titles as well.
