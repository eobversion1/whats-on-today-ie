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
