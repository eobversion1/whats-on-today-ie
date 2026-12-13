# Version 140 · editorial readiness and first UX refinement
Baseline: 2c991f2ed000e3e67aebb0964a3df4bba47aa948 (100.1). Stable v100 tag unchanged.

- Rotate today’s EPG checks by last successful check; give existing Sky Arts and Sky Atlantic near-term media priority within the same request cap.
- Extend evidenced long-form discovery to Sky Atlantic; preserve existing eligibility, metadata and sporting priorities.
- Add contextual local follows in details (film, evidenced series, teams, competition, radio station), distinct from saved broadcasts.
- Search platform names and available credits; offer a wider local television/radio search on empty results.
- Show remaining time for confirmed or estimated active durations only; keep lifecycle and focus-preserving updates.
- Show an explicit local taste summary; introduce restrained serif editorial headlines and refine lead-card styling while retaining the approved two-column overview.

Not complete: comprehensive Irish streaming coverage, additional radio and wrestling feeds, TMDB activation (requires approved assets and credential), exhaustive channel/service-day audit, source permissions review, independent real-owner browser study, complete visual design and Version 200 acceptance. No new sources, credentials, spend, permissions, refresh schedules or request limits. No private taste included. Existing public defaults and storage key unchanged. Candidate must pass existing CI and publication gates before a guarded deployment.

## Version 180 · integrated editorial and interaction candidate
- Shared discovery selection elevates evidenced non-routine films and factual features without repeating lead or glance picks; one concise discovery reason may appear within the existing glance. No sporting priority changes.
- Header Search opens a dedicated local all-date cross-category search, including confirmed Irish streaming releases, with category filtering, result limit and meaningful empty states. Slash retains local search focus. No provider traffic or remote profile.
- Cohesive light paper / dark forest palette, typographic masthead, editorial section hierarchy, feature treatment, responsive discovery shelf, visible desktop search label and preserved two-column glance. No licensed imagery, font downloads or external dependencies.
- Candidate has synthetic logic and browser coverage; full independent live visual and real-owner feedback are outstanding. Version 200 is not claimed.

## Version 199 · final pre-review refinement
Owner observation: the 02:50 screening of It's a Wonderful Life on Sky Cinema Christmas, Sunday 13 December 2026, deserved precedence over routine overnight output. The daily pool formerly used a weekly best-showing selection; keep seasonal-classic opportunities per civil day, prefer an imminent overnight airing within a daily shortlist, and prioritise these above ordinary entertainment while preserving established sport hierarchy, eligibility, access and hidden controls. A representative regression covers a later same-day showing, a weekly repeat and a busy programme schedule. No new listings or invented airtimes.
- Local search prioritises fresh current/upcoming matches before historical records when paginating; show more, clear scope and explicit result dates.
- Clearer follow semantics for soaps and genuine episodic series, taste summary includes genres and station names, quiet last successful check in footer, keyboard navigation and contrast refinements.
- Design remains typographic, no unlicensed imagery or external fonts. Current tests validate synthetic desktop/mobile layouts, not an independently reviewed live visual composition.
- Version 200 remains subject to meaningful owner visual/UX review, real editorial discovery evaluation and unresolved source dependencies. Coverage remains partial. No provider permission, cost, request budget or refresh changes.

## Version 199.1 · compact overview seasonal guard
A read-only diagnostic using the actual published Version 199 snapshot (attempt 2026-12-13 01:08:48Z) at 01:15:44Z verified the 02:50 classic was eligible and selected with default preferences. Owner still reported it absent. Private device preferences and cached shell were not accessible, so the precise cause on the device is unconfirmed. Guard the imminent overnight seasonal-classic slot against crowding by locally followed sports; preserve top-tier live sports and explicit saves, retaining the usual five slots unless all are protected. Never override access filters, hidden selections, freshness or completion. Asset/cache version 1991. No source or spending changes.

## Version 200

### What changed on screen

The essential pick leads with a time, outlet, editorial reason and original illustration. The two-column rectangle remains intact. The date strip starts today within the coming week. Phone navigation shows every category, and a direct Now & Next link avoids scrolling past the schedule. The discovery shelf pairs cinema and a factual or cultural feature where the evidence supports both. Search, bookmarks, contextual follows, hiding, taste imports and full backups remain local.

| Desktop at 1440 × 1000 | Phone at 390 × 844 |
| --- | --- |
| [199.1 desktop](docs/version-200/before-1440.png) | [199.1 phone](docs/version-200/before-390.png) |
| [200 desktop](docs/version-200/after-1440.png) | [200 phone](docs/version-200/after-390.png) |

### Replaying the missing film

The 01:18:43 UTC public snapshot of 13 December 2026 contained 11,390 listings. SHA-256 `45cee80553b08259a4047b8dcbb3728a0cea84752899949c9dd2f08ce585b015`. Both versions ran locally at 01:35 Irish time. The 02:50–05:10 Sky Cinema Christmas broadcast shared its programme ID with a later ITV1 showing.

- Default 199.1 displayed It's a Wonderful Life in the overview and led with Exeter v Connacht. A synthetic favourite-film profile lost the film from the overview. The early favourite return in editorialMatch dropped the seasonal flag before weekly selection and shortlist ranking. This reproduces a cause without identifying the settings on any private device.
- In 200 the same screening led and appeared exactly once in the watch column under both profiles. It also survived a priority-sports profile. With access filtering it disappeared until that subscription channel was included. At 03:10 it showed two hours remaining. At 05:10 it left the shortlist. Following, saving, hiding and offline reload were tested separately. The weekly planner still selects one strong screening.
- Sunday also featured The Big Heat on Sky Cinema Thriller and John Le Carre: A New Life on Sky Arts. On Monday a sequence from the same arts channel crowded other interests, so the first two reviewed features now have first call and additional ones can fill spare places. On Wednesday an overnight classic crossed the civil-date boundary. Saturday the 19th retained Leinster, Connacht, one darts session, AEW Worlds End and Riverdance. Sound of Cinema appeared beside RTÉ lyric Live. On sparse dates, including the 21st and Christmas, missing full schedules remain explicit. Pat Shortt’s RTÉ Gold Christmas Day announcement has no invented time.

### Verification

Use the same permitted snapshot as ignored site/data/schedule.json in both isolated checkouts. Run the new tests/edition_comparison.py with Python, passing each site directory in turn. Its default clock reproduces the comparison above. The original snapshot is deliberately outside Git. New snapshots change the results. Synthetic tests exercise the favourite path independently of that file.

The local suite passed 193 Python, 141 logic and seven worker tests, JS syntax, three publication smoke suites, public validation, the Pages and HTML builds, preferences and editorial browser tests, live-data local smoke and the source-backed migration check. Two obsolete smoke assumptions were corrected. The home title is Your Daily Edition. Virgin Media repeats of Coronation Street belong in All Listings, with the ITV1 showing checked separately in Soaps.

Chromium checks covered both themes, 320, 390, 393, 768, 1280 and 1440 widths, short landscape, 200% zoom, keyboard operation, reduced motion and a 1991 to 2000 worker upgrade. The portable HTML was served alone over loopback and exercised disconnected. Managed Chromium blocks navigation to local file URLs. This is browser evidence only, without formal accessibility certification or a physical-device owner study.

### Performance on the frozen edition

Medians from the final interleaved comparison in local Chromium 156 (199.1, 200, 200, 199.1, 199.1, 200). Fresh contexts at 1440 × 1000, real elapsed milliseconds through guide readiness or synchronous action and layout. The clock fixes editorial decisions. Search uses “wonderful” and save toggles the first result. Heap is a single CDP used-heap sample per context after saving, sensitive to garbage collection.

| Action | 199.1 | 200 |
| --- | ---: | ---: |
| Open | 1642 | 1354 |
| Return | 2078 | 1537 |
| Tomorrow | 394 | 279 |
| Films | 110 | 102 |
| Seven-day planner | 248 | 177 |
| Search | 76 | 62 |
| Bookmark | 280 | 34 |
| Offline reload | 1500 | 1002 |
| Used JS heap, MB | 35 | 42 |

Timings fluctuate. A separate sequential run showed initial load of 1290 vs 1684 ms, return of 1877 vs 1795 ms, and save of 215 vs 29 ms. The clearest gain was avoiding full editorial recomputation on bookmark changes. Memory rose in these samples. Search keys are weakly held, and the promotion pool expires on clock or projection changes. No provider traffic was used in the comparison.

## Version 290 · content intelligence candidate
Baseline Version 200 373fe73f593d96ee75a860eb61f418266845e671. An isolated read-only GitHub Actions audit of public snapshot 2026-12-13T01:51:08Z (run 49054083202) found 9,887 fresh confirmed records in the next seven dates and 433 distinct film titles without an editorial match. This does not imply that every unclassified film deserves promotion. 34 deliberately selected film records and three channel-scoped factual features added. Stable film identity details and original editorial reasons only; no raw provider descriptions, ratings or artwork. Year-specific variants are eligible only with an explicit matching year. Reviewed modern seasonal classics retain their seasonal protection when followed. Discovery shelf prefers an additional outlet if available. A radio special in a distinct theme may fill a spare listening slot without exceeding the existing discretionary quota. Schedule gaps, overlaps and changed service identity remain failures; failure reasons use closed labels. Failed checks rotate behind unchecked peers within existing priority tiers without increasing request limits. Coverage remains incomplete; the actual-device experience and independent browser/visual review require further validation.
Selected catalogue references for historical identity: https://catalog.afi.com/Catalog/MovieDetails/23493 (Sweet Charity), https://catalog.afi.com/Film/50887-IT-CAMEFROMOUTERSPACE (It Came from Outer Space), https://catalog.afi.com/Catalog/moviedetails/50416 (Bend of the River), https://www.bfi.org.uk/film/df73de08-374a-5d60-b2ce-3ade22f0db2b/the-railway-children, https://www.paramount.com/movies/true-grit-1969 and https://www.bbfc.co.uk/release/true-grit-q29sbgvjdglvbjpwwc0ynzyxmza. Editorial judgements are authored, not imported reviews.

Review refinement: distinguish selected vintage-interest titles from major classics, protect the reviewed Arthur Christmas entry, and match the Dublin policing series by its normalised programme title. The vintage tier needs a matching genre; age alone is not a quality signal.

## Version 290.1 · film relevance correction
Feedback identified four titles from the catalogue expansion that should not be editorial recommendations: Shaun the Sheep the Movie (also listed as Shaun the Sheep Movie), The Phoenician Scheme, A Boy Called Christmas and The Steel Key. Their catalogue records remain available for identity; an explicit recommendationEligible=false exclusion is checked before any film score or favourite/seasonal/metadata boost. This changes automatic recommendations, not the underlying schedule, manual watchlist or comprehensive browsing. Vintage-interest records now need independently strong, precisely matched audience evidence plus a matching genre before the discretionary discovery route; a genre match alone no longer qualifies, including the daytime fallback. Seasonal promotion requires an established classic/acclaimed classification rather than any reviewed festive title. This is a conservative editorial safeguard, not a claim that TMDB scores are equivalent to Letterboxd ratings, and no new ratings have been retrieved. The Version 290 increase from 42 to 75 titles was an eligibility count, not proof of quality; it must not be used as a quality target. No new sources or permissions.

## Version 290.2 · Nativity editorial correction
Owner feedback: Nativity! (2009) does not meet the intended personal recommendation standard. Exclude its exact normalised film title from editorial scoring; remove its seasonal allowlist entry. Keep its schedule and watchlist availability. Regression covers alternate title formatting, mainstream and specialist channels, rating/favourite overrides, and All Listings on mobile and desktop. Sequel titles do not inherit the original's catalogue metadata; no blanket franchise exclusion is assumed. The wider film-quality audit remains outstanding.

## Version 299 · editorial precision and final pre-Codex candidate
Baseline Version 290.2 e060e2c2550ca08ca87c57c6d07669a434fe4714. Isolated actual-data audit run 49057645405 (snapshot 2026-12-13T02:31:03Z, 11,390 listings) identified 66 eligible film titles over seven dates. Arthur Christmas appeared in six successive daily previews. Explicit exclusions from 290.1/290.2 remain. Major-film prominence and broad genres no longer independently justify an automatic pick; established selected mainstream films have a reviewedMainstream flag, while borderline catalogue entries can require independently strong, identity-matched audience evidence. The daytime floor is tightened. Contradictory film years stop scoring before favourites; category exclusions cannot be bypassed by following. Current-day seasonal classics and imminent overnight opportunities are protected, but repeated future showings compete within the week. These are conservative editorial judgements and TMDB proxies, not verified Letterboxd ratings or a comprehensive ratings audit. Manual favourites and saves remain deliberate user actions, subject to explicit title exclusions for automatic recommendations. Limited public review sources: https://www.rottentomatoes.com/m/arthur_christmas and https://www.rottentomatoes.com/m/cloudy_with_a_chance_of_meatballs; third-party aggregate https://ducktracktv.com/title/tmdb/movie/22794/cloudy-with-a-chance-of-meatballs suggests review is warranted, not authoritative Letterboxd verification. No ratings are imported. No new permissions, request budgets or spending. Independent visual review, comprehensive quality calibration and authorised streaming/radio sources remain outstanding.

## Version 300

[Desktop, 1440 px](docs/version-300/edition-1440.png) · [Phone, 390 px](docs/version-300/edition-390.png) · [Discovery and sport, 1280 px](docs/version-300/discovery.png)

### Editorial comparison

The input for both readers was the public Version 299 snapshot from 13 December 2026 at 02:45:44 UTC. SHA-256 `b8a66b7fb9824e8d943cd649e5d36cdd1835caca315b05821a88ffd34d6b781c`. The comparison used public defaults and a 03:15 Irish clock on 13 December. No personal account data was used.

| 13–19 December | 299 | 300 |
|---|---:|---:|
| Eligible film titles, normalised for punctuation and case, before caps | 62 | 55 |
| Still actionable film appearances across daily editions | 62 | 51 |
| Distinct titles in those appearances | 59 | 50 |
| Arthur Christmas previews | 1 | 1 |
| It’s a Wonderful Life in the daily film selections | 2 | 2 |
| Eligible TV discoveries and exceptional programmes | 26 | 28 |
| Radio titles classified as specials | 4 | 5 |

The 02:50 Sky Cinema Christmas broadcast stayed in the overview at 02:46 and 03:10 and left it at 05:10. One later opportunity remained. The owner’s actual TG4 discovery, Scent of a Woman, was tested as a fixture. It was absent from this seven-day sample. You’ve Got Mail and Almost Famous each went from two daily appearances to one. The daily edition includes more than the five viewing slots at a glance.

All 254 starting film keys were reviewed. One duplicate Dune Part Two spelling normalised to the same entry. Four new selections brought the catalogue to 257 film keys including aliases. Every entry has a year. Twenty-nine potentially ambiguous bare titles now require independent release-year evidence, in addition to the editions already keyed by year. There are 67 classic, 123 acclaimed, 16 selectively reviewed mainstream, five conditional vintage, 40 held for review and six excluded keys covering five owner exclusions. The catalogue distinguishes an editorial judgement from an observed rating. The 3.5/5 benchmark guides selection, with priority for likely personal standouts. The personal fit displayed in details is a ranking signal. No predicted Letterboxd ratings are supplied.

- **Insufficient identity** removed undated Psycho, The Shining, The Mark of Zorro, The Untouchables and A Room with a View from these picks. This can miss a genuine classic. Jackie (2017) also remains unassigned given the original film year ambiguity.
- **Discretionary** selections Love Actually, Sleepless in Seattle, The Pursuit of Happyness, Cactus Flower, Tales of Manhattan and It Came from Outer Space lacked enough independent evidence here. Seasonal familiarity, cast or vintage alone did not justify their slots. The four Version 299 provisional decisions remain on review hold.
- **New discoveries** include Black Hawk Down on TG4, 16 December at 23:00, and She Wore a Yellow Ribbon on BBC Two NI, 19 December at 14:05. The Bourne Ultimatum rewards attention to editing and sound. Air (2023) gives a basketball audience an unusually good negotiation drama. See [evidence and coverage limits](DATA_SOURCES.md#version-300).
- **Culture and radio** gained Vivaldi’s Four Seasons and AC/DC at Donington. New Order at Alexandra Palace also met the rule but had finished by 03:15. A routine behind-the-scenes repeat lost its discovery slot. On the 19th, Opera on 3 entered the listening overview alongside Movies and Musicals and RTÉ lyric Live. Sound of Cinema remained in the guide.
- **Sports** retained the established ranking, including session and late-stage protection, live-only checks and spoiler controls. Munster led Friday and Leinster led Saturday. No content was inferred to fill the quiet 21st. Christmas Day retained Pat Shortt’s announcement with time unconfirmed.

To reproduce with a retained public snapshot, use the same path for both calls. The snapshot itself is outside version control.

```sh
node tests/film_comparison.mjs /path/to/299/site site/data/schedule.json 2026-12-13T03:15:00Z
node tests/film_comparison.mjs site site/data/schedule.json 2026-12-13T03:15:00Z
```

### Acceptance evidence

195 Python, 159 reader and seven service-worker tests passed locally. The public validator, both builds, three publication smoke suites and browser journeys passed. Existing anonymous score fixtures now need a matched ID, method, year and relevant evidence. Negative controls cover unlinked scores, no interest, conflicting identity and weak ratings. A saved unqualified film now stays solely in manual browsing and Watchlist. The planner still retains a saved ordinary television programme below the discretionary threshold. No owner exclusion can be promoted by a save.

Chromium checks covered both themes at 320, 390, 393, 768, 1280 and 1440 px plus 844 × 390 landscape, reduced motion, touch, keyboard focus, 200% browser zoom, category details, imports, radio, search, source health, weekly dates, offline reload and recovery. The two-column overview remains rectangular. Small-screen navigation gained larger vertical targets and the cover no longer repeats its seasonal note in the overview. Cache migration from 2990 to 3000 retained the schedule and preferences. Publication tests rejected nested private data, restricted provider rows, partial metadata attribution and unsafe rollback. No runtime dependency, workflow, provider permission or cadence change.

Five interleaved runs per reader on the same Chromium host and schedule used the same measured journey in `tests/edition_comparison.py`. Medians in milliseconds follow. These are development measurements, taken during calibration before the last four catalogue additions. Heap is a point sample subject to garbage collection.

| Action | 299 | 300 |
|---|---:|---:|
| Cold open | 1,672 | 1,546 |
| Returning | 2,015 | 2,051 |
| Tomorrow | 325 | 309 |
| Films | 116 | 109 |
| Seven days | 194 | 204 |
| Search | 76 | 54 |
| Save | 42 | 33 |
| Follow film | 281 | 292 |
| Reopen For You | 371 | 356 |
| Offline reload | 1,544 | 1,539 |
| JS heap, MB | 44 | 29 |

Returning visits, the planner and following were slightly slower in these runs. This sample cannot establish a general speed improvement. See [coverage](COVERAGE.md#version-300) and [rollback](deploy/README.md#version-300-rollback).


## Version 345 · competitive benchmarking and UX refinement (first increment)
- Compared What's On TV Now Ireland's public current/next listings, remaining-time cues, search and category navigation with V344. Retain the personalised editorial opening and radio/streaming coverage.
- Separate programme timing/outlet and remaining duration visually, refine current television/listening cards, make search and selected navigation clearer, and keep narrow-layout wrapping. No change to editorial selection, data eligibility, privacy or source rules.
- Increment all shell asset/cache references together. No new dependencies, source requests, credentials or refresh cadence.
- Focused first increment, not a complete comparative visual audit: AndyTV was unavailable in the public web check; JustWatch and RTÉ Guide comparisons and real-device visual acceptance remain outstanding. Existing automated browser and publication gates must pass before live publication.
