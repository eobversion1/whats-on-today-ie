# Functional release history

[Final programme and validation evidence](#final-functional-programme--12-december-2026) · [Operations](deploy/README.md). Earlier release notes describe their own deployment dates.

# Phase 2 consolidated release — Version 50

Version 40 was deployed successfully before this batch. Version 50 is a combined milestone at the owner's request, not a claim that every external source is integrated.

## Implemented
- Film and TV streaming discovery queues, exact identity matching and aggregate-only public diagnostics (#40).
- Two dated RTÉ Gold Christmas announcements: 24 December countdown and 25 December Pat Shortt takeover. No inferred times. Official date-only announcements can remain eligible for up to 14 days; timed listings retain their shorter freshness rules (#41/#43/#46).
- Independent EPCR fixture links and check timestamps for Munster, Leinster, Connacht and Ulster's 12–13 December matches. Broadcast evidence remains distinct (#42).
- Existing RTÉ Sport Awards presenter metadata; additional confirmed host for the announced Gold special (#44).
- Viewing clash prioritisation, exclusion of identical event/episode simulcasts, alternative broadcast suggestions when evidence exists, and explicit expiry-gated catch-up link support. No assumed catch-up rights (#45).
- Expired confirmed corrections no longer displace fresh schedule slots, and successful equivalent channel checks cannot be overwritten by failed/deferred peers (#47).
- Memoise identical decoration passes and group weekly listings once; avoid unnecessary array copies in clash processing (#48).
- Preserve all established editorial rules and add date-only significant announcements to upcoming selection (#49).
- Regression tests covering expiry, reconciliation, clash and date-only announcements (#50). Deployment and tests must be confirmed before reporting release success.

## External dependencies still open
Permanent authorised RTÉ Gold/Christmas FM full schedule feeds; independent automated fixture data; automatic platform-specific Irish subscription premiere validation; wider verified guest/performer metadata; per-title catch-up evidence. Existing manual evidence and discovery queues do not establish completeness. No paid sources, increased request budgets or new credentials used. Do not silently renew old evidence.

## Source evidence checked 11 December 2026
- RTÉ festive radio announcement: https://about.rte.ie/2026/11/30/rte-delivers-blockbuster-movies-unmissable-music-and-festive-favourites-as-homes-across-ireland-cant-wait-this-christmas/
- EPCR Champions Cup fixtures: https://www.epcrugby.com/ and https://www.epcrugby.com/champions-cup/clubs/leinster/fixtures-results
- EPCR Challenge Cup Ulster fixture: https://epcrugby.com/challenge-cup/matches/293389/season-stats
- RTÉ Sport Awards announcement: https://about.rte.ie/2026/12/02/christmas-crackers-on-rte-cant-wait/

## Follow-up — daily overview
Owner feedback on 12 December: the overview was evening-only, excluding the existing verified midday Wrestlepalooza listing. Expand the window to the full selected Irish date plus the following early morning (before 06:00), rename it Today at a glance (Day at a glance for other dates), and keep existing editorial, live-only, freshness, access and elapsed-item safeguards. No changes to source claims. Add regression checks for a midday premium live event and the visible heading; workflow verification pending.

Owner follow-up: retain a single full-width rectangular overview with subtly squared corners on desktop and mobile, not separate cards. Existing Watch/Listen columns and selection rules are unchanged. Version 53 tests and Pages deployment succeeded (runs 48958677710 and 48958677593). Align shell asset cache versions for this styling change; new workflow verification pending.

Owner reported Version 54 still did not show a rectangular two-column overview. Root cause in source: auto-fit required 290px per column, collapsing on phones, and the renderer omitted a column when empty. Use two explicit flexible columns at every width, a clearer single outer border, a vertical divider, compact stacked time/title rows within each mobile column, and honest empty-column text (entire overview still omitted if both empty). Add browser geometry assertions at desktop, 393px and 360px. Version 54 tests/deploy passed (48961285141, 48961285097); Version 55 verification pending.

Owner feedback: three darts entries crowded out rugby in Today at a glance. Repository's verified launch records already include Leinster, Munster and Ulster matches for 12 December. Fix the overview ranking (premium wrestling, then Irish provinces in Munster/Leinster/Connacht/Ulster order, then darts and other picks); cap the overview at one representative live World Darts Championship session without removing any sessions from the detailed guide. Keep all existing source/eligibility filters and chronological display. Add competing-event, replay and full-edition regression checks. Version 55 tests and Pages deployment succeeded (48961560111, 48961560072); Version 56 verification pending.

Owner refinement: in Today at a glance only, rank one eligible live World Darts Championship session ahead of Ulster but below Munster, Leinster and Connacht; premium wrestling remains first. Fixed tiers prevent fit scores from reversing the order. Include Ulster when space permits or no eligible darts exists. Detailed guide, live-only eligibility and chronological display unchanged. Added regression checks for capacity pressure and absence of darts. Version 56 tests/deploy passed (48961996723, 48961996790); Version 57 verification pending.

Owner refinement: later rounds of the world darts and world snooker championships outrank normal provincial priorities in Today at a glance (final > semi-final > quarter-final; premium wrestling still first). Recognise explicit stage/title evidence only, not calendar assumptions; unknown stages are not promoted, qualifiers/replays excluded. Late world snooker has a route into the existing major-events editorial selection; cap each championship to one overview pick. No new source or schedule claims. Added competing-event and negative regression checks. Version 57 tests/deployment passed (48963451377, 48963451449); Version 58 verification pending.

Owner refinement: Munster and senior Ireland rugby are highest priority; Champions Cup quarter-finals onward and senior national fixtures involving South Africa or New Zealand are very high. Apply to overview, edition ranking and clash advice; keep relative ordinary provincial order and early darts above Ulster in the overview. National sides use team evidence or explicit test fixture titles; domestic club geography is not sufficient. Version 58 failed tests/deploy (48966846856, 48966846882): same-time darts stages were deduplicated before priority was applied. Correct edition score before deduplication, retain negative stage tests, and add rugby priority/clash regressions. No new listings or source claims. Version 59 verification pending.

## Approved Version 70 batch — work commenced 12 December
Owner approved #60–70 consolidation (editorial rules, explicit tournament stages, radio, Irish streaming, festive programmes and named people, advance events, clashes, audit/performance/stability). Verified baseline Version 59 tests and deployment succeeded at 11:12 UTC (48967241575, 48967241511). Version 60 working increment: shared sporting priority across edition, overview and clashes; upcoming shelf prefers variety while retaining remaining sessions if space allows; earliest eligible later broadcast wins (cancelled/blocked alternatives excluded); Radio 1 included in weekly core budget without new requests; manual dated festive radio announcements for 20 December choir winners (Claudia Boyle) and 24 December Callan special (Oliver Callan). These are limited editorial facts from the official RTÉ search-index excerpts at https://www.rte.ie/radio/lyricfm/info/2023/0831/1402653-rte-lyric-fm-choirs-for-christmas-2023/ and https://about.rte.ie/2026/12/02/christmas-crackers-on-rte-cant-wait/ checked 12 December 11:45 UTC; full-page live retrieval unavailable; no inferred duration or schedule integration. Source coverage remains incomplete: no permanent RTÉ Gold/Christmas FM feed, independent automatic match verification, or Irish platform premiere confirmation; no authorisation changes. Live Pages retrieval also unavailable in this environment. Further audit and tests required before Version 70 milestone; Version 60 verification pending.

Version 60 tests (48970413403) and Pages (48970413337) succeeded for 1b49c7e6b8783978963da51271c36e9e89b17c2a, deployment completed 11:48:50 UTC. Independently checked indexed full official RTÉ announcements on 12 December: https://www.rte.ie/radio/lyricfm/info/2023/0831/1402653-rte-lyric-fm-choirs-for-christmas-2023/ (20 December winners, Claudia Boyle), and https://about.rte.ie/2026/12/02/christmas-crackers-on-rte-cant-wait/ (Callan's Christmas Eve, 09:00). Version 61: admit explicitly verified significant festive announcements to advance planning even without fit genres or complete airtime; exclude blocked, expired and opted-out records; rank by significance and show up to three. Add two limited date-only facts from the same official December 2 RTÉ announcement: Chris Rea tribute on Christmas Eve and Tony Cantwell comedy special; no invented duration. Structured QF/SF evidence is retained by the verified importer and recognised in the ranking engine; no dates inferred. Tests added. New Year announcements are outside the current rolling window and will need a fresh check nearer the date. Source integrations remain incomplete. Version 61 verification pending.

Version 61 tests and Pages passed for 680f981fcdfeb3d83d0db5c97b17424bd3d99e54 (48970811609, 48970811599; deployment 11:51:49 UTC). Version 62: fix a cross-view inconsistency: the magazine and planner accepted catalogue-only streaming entries without the positive new-release evidence required by the dedicated streaming shelf. Share the dated Irish new-release rule and reject explicit rental/purchase, trailer, replay and coming-soon labels. Exclude publication-blocked records from confirmed streaming counts and queue clearance. Synthetic tests updated to require positive premiere evidence; added cross-view negative cases. Official RTÉ search-index results reviewed again for the 20/24 December announcements; the apparent 2023 URL currently carries a dated 27 November 2026 choir announcement. No new source or coverage claims, no network-budget change. Remaining: independently verified Irish platform dates, broader radio access, full coverage/performance audit. Version 62 verification pending.

Version 62 tests and Pages passed for 50e07cd52384f5e9b6ea5a1300b9853c7536facd (48971010795, 48971010760; deployment 11:53:47 UTC). Version 63 improves audit accuracy: Source Health counts distinct fresh confirmed channel slots, including genuine alternatives on their actual Irish dates, rather than counting expired, cancelled or untimed rows as coverage. Overall confirmed count now excludes stale/blocked entries. Service worker uses cached copies of exact versioned JS/CSS only; schedule data, navigation and unversioned assets remain network-first. Added synthetic coverage and service-worker routing regression tests. No new sources, fees, requests, or inferred listings. Direct production visual inspection and source gaps remain unresolved. Version 63 verification pending.

Version 63 tests and Pages succeeded (48971236216, 48971236102; deployment 11:56:17 UTC). Owner reported darts missing in Today at a glance. Current ranking placed darts above Ulster but retained Ulster whenever space allowed; implement explicit replacement of ordinary Ulster only when a live championship darts session actually qualifies and is selected. Full schedule remains unchanged; late Champions Cup ties are exempt. Production JSON inaccessible via web retrieval, so precise missing-row cause unverified. Sky official help confirms temporary F1-to-Darts channel name (https://helpforum.sky.com/t5/Sky-TV/Sky-Sports-F1-is-changing-to-Sky-Sports-Darts/ba-p/5426618); existing Irish seed already uses the Darts identity, so do not weaken validation. Individually verified 12 December first-round session starts 12:30 and 19:00 from PDC (https://store.pdc.tv/news/2026/december/01/2026-27-paddy-power-world-darts-championship-round-one-schedule/), Sky all-ties live coverage (https://www.skysports.com/darts/news/13618783/world-darts-championship-2027-schedule-and-dates-for-luke-littler-michael-van-gerwen-beau-greaves-matches-confirmed), Irish NOW rights (https://www.nowtv.com/ie/help/article/watching-darts-with-now) and PDC broadcaster territory list (https://www.ui.pdc.tv/news/2026/december/11/where-to-watch-the-2026-27-paddy-power-world-darts-championship/), checked 12:26 UTC. Manual dated fallback marks these as event starts, no invented end or TV coverage time. Narrow verified session classifier requires matching fixture instant, evidence URL/check stamp and Irish rights; added negative and overview tests. No automated fixture integration or wider rights claimed. Version 64 verification pending; continue approved broader batch.

Version 64 tests and Pages passed for 6cef03c3a0755f2ceab29cd41c94204b80f1a611 (48974131895, 48974131946; deployment 12:28:05 UTC). Owner observed Wrestlepalooza replaced by Montpellier/Bulls. Root cause in source: the remaining-only overview removes a premium event immediately after its start if end is unknown, even though its dated verified record remains. Version 65 keeps verified eligible premium wrestling throughout the current Irish date using existing retained edition eligibility; label unknown end/finished accurately, including live DOM updates. Exclude ordinary non-provincial Champions Cup fixtures from compact overview only; confirmed knockout ties and detailed listings remain unchanged. Added regressions after start, after confirmed end, hidden/stale, darts and ordinary cup filler. No new times or catch-up claims. Version 65 verification pending; direct live visual inspection still outstanding.

Version 65 verified tests and Pages (48974732149, 48974732169; 12:34:33 UTC); owner visually approved Today at a glance and noted other highlights look busy. Version 66 leaves overview and editorial selection untouched, simplifies secondary daily and upcoming cards to compact title/time/outlet/essential context; people/recommendation rationale remain in programme details and full lead card. No listings removed. Clarify planner wording where full-channel checks are absent; absence of EPG evidence is not proof that only announcements exist. Cross-source audit: prevent expired, incompatible or blocked same-slot records donating episode identity, genres or descriptive metadata; add negative regressions. Browser smoke checks compact layout, lead and details navigation. Direct production retrieval failed again; owner visual approval covers v65 overview, not all production data. Source permissions, budget, cadence unchanged; external coverage gaps remain. Version 66 verification pending.

Version 66 Pages deployed at 12:42:01 UTC (48975435207), but test workflow 48975435272 failed in the browser smoke check because its expected planner text still referenced the superseded 'Advance announcements only' wording. Earlier compact card and overview assertions passed on desktop. Correct the obsolete assertion to match the accurate coverage disclosure; no production code changes or version bump. Reverify both workflows against corrective commit before reporting verified release.

Version 66 corrective commit f4894255fd9a4207c09b20badc0014bf78d3fb0f passed tests (48975962361) and deployment (48975962280) at 12:47:32 UTC. Version 67 adds the already authorised Sky Sports Darts service to weekly core scheduling priority under the same request cap; no new feed or guaranteed coverage. Clash advice now requires a confirmed finish before suggesting later non-overlapping broadcasts, respects access-only preferences and rejects stale/blocked offers. Only explicit verified Irish programme-specific catch-up evidence with an expiry beyond both programme ends and the present time may qualify; generic player pages never count. Added negative regressions. No production catch-up entries invented. Approved overview layout and selection untouched. Outstanding source dependencies and direct live visual inspection unchanged. Version 67 verification pending.

Version 67 tests and Pages passed for 3a341b977a953b6911d108cb079634c8523eb8f5 (48976208086, 48976208020; 12:50:27 UTC). Version 68 final coverage audit distinguishes historical pilot coverage from currently configured adapters in COVERAGE.md. Browser refreshes coalesce concurrent triggers, avoid background/offline polling, recheck after return to the foreground, reject older/rejected/invalid snapshots and preserve data identity when unchanged. Server cache cannot donate rows from mismatched source/date even on failure. Added deterministic regressions and include service-worker and JS syntax checks in the deploy gate. No overview/layout changes, new requests or source permissions. Direct live inspection, permanent RTÉ Gold, full Irish streaming confirmation and continuous independent fixture verification remain unresolved. Version 68 verification pending.

Version 68 initial workflows failed (48976727564, 48976727577). The retained-data regression fixture lacked source/day identity, which the new cache safety rule deliberately requires. Correct the synthetic fixture to represent a real matching cached unit; mismatched-source/date regression remains intact. No production change or version bump. Reverify both workflows against corrective commit before reporting verified release.

Version 68 corrective commit 42318e10649cc81a545d7165b3bb2090dfd7de44 passed tests (48977571396) and Pages (48977571435; 13:04:43 UTC). Owner reported WWE SmackDown was not dimmed. Version 69 adds explicit independently checked completion evidence without inventing an end instant. WWE archive lists the December 11 show with full results (https://www.wwe.com/shows/smackdown/archive); official full highlights and independent post-show coverage corroborate completion. Checked 12 December at 13:06:55 UTC; no outcomes, recap text or spoiler links in the editorial interface. Conflicting secondary reports about Netflix start time mean the existing dated slot has not been reverified or changed; no exact end or replay entitlement claimed. Validated completion evidence drives finished state, elapsed styling, live updates and remaining-event eligibility. Added importer and logic regressions. Current overview/ranking unchanged. Version 69 verification pending.

Version 69 tests and Pages passed for d5ff198d59b9e4a72ed83c2129f8472200afddbd (48977919688, 48977919763; deployment 13:08:26 UTC). Version 70 consolidated stability candidate: code pushes now run the existing desktop/mobile browser checks in the deployment workflow before fetching sources or publishing (scheduled data-only refresh remains lightweight); this prevents a browser test regression from being published independently of the test workflow. End-to-end synthetic regression covers a completed WWE event without a confirmed end, finished dimming in cards and timeline, no promotion to remaining-event overview, and persistence across clock updates. Added release-shell version consistency test. No editorial redesign, new paid integrations, changed source permissions or increased refresh cadence. Batch 60–69 work: shared sports priorities/stage metadata, verified dated festive announcements, strict Irish new-release gating, fresh channel counts, owner-requested darts/wrestling overview corrections, compact secondary cards, safe clash alternatives, stale/overlapping refresh protection, checked completion. Evidence is dated, not a guarantee of comprehensive service. Outstanding: permanent RTÉ Gold/Christmas FM feed, per-platform Irish premieres, wider fixture and performer/catch-up corroboration, and independent live visual inspection. Both Version 70 workflows must succeed on the same commit before milestone notification; version numbering alone does not establish source completeness.


## Approved Version 80 batch — staging started 12 December
Version 70 verified on main at 66441015f9a5f2d5448fa84df1de405863753f7d: Test the guide 48978289802 and Refresh and deploy Irish guide 48978289798 passed; deployment completed 13:12:51 UTC. Owner approved #71–80 as one production deployment, no intermediate version publication. Staging branch version-80-staging starts from this baseline. Refresh workflow push trigger is restricted to main and checks default-branch identity before contacting upstream sources; test workflow covers branch pushes. Direct Pages settings API was unavailable to the connector; the existing successful Actions Pages deployment and workflow guard support staging isolation. Direct live v70 URL retrieval was attempted and unavailable; actual production mobile/desktop inspection remains outstanding. First staged #79 improvement: aggregate warning for potential fresh confirmed same-channel identical start-time collisions, without deleting content, changing ranking or claiming a schedule error. Distinct outlets, repeats, untimed listings and stale/blocked rows excluded; no programme metadata in warning. Deterministic positive/negative tests added; staging workflow verification pending. No new sources, permissions, refreshes or production deploy. Remaining #71–78 and #80 work and external source gaps remain open; continue on this branch, recheck branch head and main before edits and final integration.

## Version 75 — consolidated release, 12 December 2026

Production baseline 66441015f9a5f2d5448fa84df1de405863753f7d passed tests 48978289802 and Pages 48978289798. The owner now requests two separate releases. Preserve ff4455367fa8e2bf49938cd8f826867e853c6804 (staging tests 48982795575) for Version 80.

- #71 Inspected actual Pages HTML, scripts and schedule at 1440×940 and 390×844 in Chromium. Both showed the two-column overview, wrestling, darts, provincial rugby and listening favourites without page overflow. Used TLS-verified Python transport for live requests because local Chromium did not trust the proxy certificate. Service workers were disabled for this inspection. The live snapshot contained four duplicate provincial pairings.
- #72 Added station-specific listening selections across the five requested stations, five individually checked Christmas FM slots, and preference for newer same-slot supplement checks. RTÉ Gold listings sources returned 403. No automatic feed or renewal. Christmas FM’s conflicting Sunday evening times were omitted.
- #73 Checked six EPCR kickoffs, including three new fixture references. Rechecked Irish Premier Sports coverage starts and package information for Leinster, Munster and Connacht. Exact fresh Irish EPG matches now corroborate the separately checked rugby listing. Four matches reconciled in the production sample. Keep conflicting records separate. Distinguish abbreviated highlights and reject impossible coverage intervals.
- #74 Require positive release evidence in personal timelines, discovery clearance and Irish counts. Reject rentals, previews and purchases across fields. Film queue clearance requires movie identity and a recognised platform. EVOKE supplies the 24 December Emily in Paris season six date and Netflix Ireland identifies the series. No inferred episode count or release time. Timed and streaming checks still expire after 36 hours and require rechecking before air or release.
- #75 Recognise dated Christmas Around Europe transmissions and additional evidence-backed Christmas and New Year specials. Preserve “New” in New Year titles. New Year itself lies beyond the current window. No annual schedule assumed.
- Local regression suite covers both publication formats, desktop/mobile, offline, Python, JS, service worker and shell version. Production verification belongs to the exact push runs. No workflow, budget, permission, cadence or layout changes.

Version 75 verified on main at 3126087f42e905ad94d2923558c76ae9556d22d5. Tests 48993638570 and deployment 48993638134 (refresh, Pages and GitHub edition) succeeded. The 15:48 UTC published snapshot contained 11,574 listings and reported partial coverage. Browser checks at 1440 and 390 pixels confirmed v75, the two-column overview, Irish fixture details and 14-day navigation. The planner could omit Christmas Around Europe on a busy day.

## Version 80 — consolidated release, 12 December 2026

Integrates the tested staging commit ff4455367fa8e2bf49938cd8f826867e853c6804 with the verified Version 75 release. The earlier staging plan above is historical. The owner approved Version 75 first and Version 80 separately.

- #76 Six confirmed Christmas FM presenter slots, the Irish Baroque Orchestra credit from the existing Messiah announcement and three exact TVmaze episode line-ups. Search by presenter, guest or performer. The separately dated credits require matching episode, title, source URL and Irish date. They expire independently after 36 hours, including offline. No blanket series line-ups or spoiler summaries.
- #77 Added film and TV credits, matched explicit film years and season preferences, improved personal actor/director reasons and made new episodes featuring selected guests eligible. No ratings invented or new metadata service enabled.
- #78 Preserve exceptional and seasonal picks in crowded planners, including the scheduled Radio 3 Christmas Around Europe programme. Prefer saved picks within equal sporting priority in the existing four-item shelf. Avoid repeating a date-only announcement when its matching confirmed broadcast arrives.
- #79 Preserve the staging same-start warning. Count overlapping confirmed intervals, incomplete checks, complete checks without fresh slots, fixture time conflicts and missing new-release evidence. Aggregate diagnostics only. The Version 75 snapshot replay showed 34 possible collisions, reduced to 31 after three more exact rugby matches. Ambiguous records remain separate.
- #80 Local regressions passed (175 Python, 96 logic, two service-worker tests, JS syntax, three publication smoke suites and two browser suites). Checked the published Version 75 sample against the new audit and publication validator, including all three episode matches. Existing workflow gates, source permissions, budgets, cadence and layout retained. Verify both main push runs and the Pages job on the release commit.

### Version 80 production verification, 12 December 2026

[Tests](https://github.com/eobversion1/whats-on-today-ie/actions/runs/48994479051) and [refresh, Pages and downloadable edition](https://github.com/eobversion1/whats-on-today-ie/actions/runs/48994479011) succeeded for 6a0557afae05c5d610908391ee9269aed997b6e4. This is the verified production baseline. This receipt is documentation on staging only.

[Live guide](https://eobversion1.github.io/whats-on-today-ie/) checked in Chromium at 1440 and 390 pixels using the same TLS-verified transport described above. Confirmed v80, both overview columns, no horizontal overflow, Munster details, presenter and guest searches, and Christmas Around Europe and Emily in Paris in the 14-day planner. The published [offline edition](https://github.com/eobversion1/whats-on-today-ie/releases/tag/public-guide) matched GitHub's SHA-256 digest and passed at 360 pixels with networking disabled. Chromium policy blocked direct file navigation, so the test supplied the unchanged HTML as a local page response.

The 15:57 UTC edition contained 11,571 records. Coverage remained partial. Sky Cinema Family checks failed for 12 and 13 December and TNT Sports 1 failed for 12 December. The audit flagged 31 possible same-channel conflicts, no additional overlapping confirmed intervals, no complete checks without fresh slots and no inconsistent fixture times or missing streaming evidence among the audited records. This does not establish completeness. Recheck dated facts before expiry, especially advance releases, sports and guests. New Year programming still requires current dated evidence.

## Version 85 consolidated release candidate · 12 December 2026

Built on the verified Version 80 production commit 6a0557afae05c5d610908391ee9269aed997b6e4 and the subsequent staging receipt c7ca323. No workflow, request limit, refresh interval, entitlement, data licence or payment changes.

### #81 · Listing accuracy

Replayed the published 15:57:23 UTC schedule at its original clock, SHA-256 2034fbd47ccb5e23aafbca56dc3a490ada26b4408efcdd020d095586d80b8e5a. Applied the new classification and reconciliation to the same input without fetching or adding records. Reran the publication policy and unchanged conflict audit.

| Frozen input | Version 80 | Version 85 |
| --- | ---: | ---: |
| Rows | 11,571 | 11,551 |
| Fresh network-backed rows | 9,217 | 9,197 |
| Potential same-channel start conflicts | 31 | 11 |
| Incomplete channel checks | 3 | 3 |
| Stale rows | 25 | 25 |
| Other overlaps, inconsistent fixture times, release evidence gaps | 0 | 0 |

All 20 retired IDs remain in source evidence. Checked Montpellier v Bulls and Racing 92 v Gloucester on the [Montpellier](https://www.epcrugby.com/champions-cup/clubs/montpellier-herault-rugby/fixtures-results) and [Racing](https://www.epcrugby.com/champions-cup/clubs/racing-92/fixtures-results) EPCR fixture pages at 16:52 UTC. Kept coverage times, kickoff times and Irish rights evidence separate. Did not renew TV verification. The frozen replay used the original identical confirmed broadcast boundaries even without the new EPCR references.

The other 18 resolved pairs include five 5 News slots, Capital’s Jingle Bell Ball, 7 Lá, Reuben, Junk and Disorderly, two separate episodes of The Read, and seven corroborated series or truncated titles. Retain the Sky outlet and timings and the other feed’s ID, title, market, verification and URL. No regional entitlement transfer. Preserve separate NI broadcasts.

Eleven flagged pairs remain. Traffic Cops, Darbar Festival, Tonight, 24 Hours in Police Custody and The Dyers’ Caravan Park have incompatible numbering. Jamie’s 20 Minute Meals, Grand Designs and National Theatre Live lack sufficient consistent identity. Two abbreviated United Rugby listings lack named teams. Countryfile and Antiques Roadshow compete for the BBC One slot on 20 December. No warning filter added.

Detected 32 film breaks in the full snapshot, requiring the same film ID, title, service, adjacent confirmed intervals and a named five-minute bulletin. Apollo 13 on ITV4 runs 18:15–19:25 and 19:30–21:00 around FYI Daily. The personal edition shows a single screening with break status. Both parts and the bulletin remain searchable.

### #82–85 · Editorial, festive, coverage and stability

- Keep the established sporting order, first-run tests and live-only safeguards. Select by priority and show each shortlist in time order. Group film recommendations, avoid repeated overview cards and late-joining darts outlets, and keep ordinary pool matches in the detailed guide. Named presenter follows require current episode credits. Actor, director and programme matches now have more specific reasons.
- Use the existing 14-day planner for the five festive dates and separate unconfirmed times. All four Christmas Eve announcements fit. Beyond the EPG range, allow only fresh, high-significance, individually verified date-only festive announcements within 28 days, without extending claimed schedule coverage. No new year inferred. Added three [ITV special presenters](https://www.tvmaze.com/episodes/3843125/capital-jingle-bell-ball-2026-12-12-2026) checked at 16:54 UTC. A scheduled artist list did not establish which performances were broadcast.
- Additional Virgin Media and UK outlets follow the core weekly checks within the same budget. Source health distinguishes absence in a checked schedule, incomplete coverage, failed checks, expired evidence and unverified access. Retain positive Irish release evidence and separate discovery from publication. RTÉ Gold access remains restricted, Christmas FM supplements remain partial and Classics lacks a confirmed programme grid. The limited platform feeds cannot establish a full Irish premiere calendar.
- Preserve the two-column rectangle, watchlist IDs, local settings, search focus and elapsed styling. Cache recommendations only to the next verification boundary. Guard offline schedule writes against invalid, rejected, older and failed responses, including across updates. No new dependencies.
- At a fixed 16:53 Irish time, Chromium on the same input measured 29 daily magazine cards down to 18 and eight IDs repeated from the overview down to the one detailed lead. Magazine height fell from 2,880 to 1,908 CSS pixels at 1440 and 4,516 to 2,885 at 390. Planner heights fell from 9,980 to 5,518 and 20,018 to 12,384 respectively. Dated announcements displayed rose from six to seven. No horizontal overflow.
- Full local gate passed with 178 Python, 100 JS logic and three service-worker tests, JS syntax, streaming/TMDB/Sky publication suites, preferences and editorial browser suites at 1280 and 393 pixels. Production verification to be recorded against the exact release commit.

### Version 85 verified production receipt · 12 December 2026

[Tests](https://github.com/eobversion1/whats-on-today-ie/actions/runs/49001667826) and [refresh, Pages and downloadable edition](https://github.com/eobversion1/whats-on-today-ie/actions/runs/49001667831) succeeded against [589e2d0dd7f9e7f78de0891e63f2e3f023993e41](https://github.com/eobversion1/whats-on-today-ie/commit/589e2d0dd7f9e7f78de0891e63f2e3f023993e41). GitHub Pages deployment 8498879817 recorded success at 17:07:32 UTC. This verification receipt is on staging only.

The [live guide](https://eobversion1.github.io/whats-on-today-ie/) served v85 and the 17:07:01 UTC publication. It contained 11,551 rows and 9,130 fresh network-backed listings with 25 stale rows, 11 potential start conflicts and three incomplete checks. Re-evaluating the frozen candidate at the publication time reproduced 9,130 with zero listing ID differences. The later clock accounts for the change. No degraded groups, other confirmed overlaps, missing release evidence or conflicting fixture starts in the audit. Coverage remains partial. Sky Cinema Family failed on 12 and 13 December and TNT Sports 1 on 12 December.

Actual Pages responses were inspected via TLS-verified transport in Chromium with service workers blocked, desktop 1440×940 and mobile emulation 390×844. Both showed the two-column rectangle without page overflow, six elapsed highlight cards, Munster details, a single Apollo 13 personal screening, both separate film segments and FYI Daily in All Listings, watchlist save and removal, date and category filters, presenter and guest searches, favourite diagnostics and a 14-day plan including four Christmas Eve announcements. A local Chromium service-worker test also passed with a migrated saved ID, invalid response, offline reload and saved theme. The [downloadable edition](https://github.com/eobversion1/whats-on-today-ie/releases/tag/public-guide) matched the GitHub asset digest and ran at 360 pixels offline, served unchanged as a local page response.

Next evidence priorities are resolution of the eleven ambiguous pairs, rechecking expiring rights and festive facts, and authorised full-day station coverage. Stop at Version 85.

## Version 90 consolidated release · 12 December 2026

Started from verified production 589e2d0dd7f9e7f78de0891e63f2e3f023993e41 plus the Version 85 staging receipt 5a5e39d. Reviewed architecture, coverage, source policy, workflows, preferences and the published edition. No new network jobs, dependencies, permissions, services, spending, schedule or request limit changes.

### Implementation

- #86 Moved access, verification and personal score information to details and diagnostics. Ordinary rows show the outlet, useful episode and guest information and event times. Preserve cancellations, TBC, estimates, expired-time caution, live indicators and completion. Removed package-based tie-breaking between equivalent outlets. The opt-in access filter still applies.
- #87 Rank new favourite episodes and dated guest line-ups. Prefer usable showings of a film and honour explicit saves. Collapse repetitive series picks in the editorial selection only. Retain all raw alternatives, sports priority rules, late-night first-run restrictions and the complete searchable guide. Fixed a Version 85 presenter-match path that could interrupt schedule rendering. No personal team or taste list was inferred.
- #88 Added 13 film entries and 11 channel-specific television selections from the published schedule. The local catalogue is editorial judgement, with no imported reviews, scores or awards. Examples include Went the Day Well?, Close Encounters of the Third Kind, Bring Them Down, All Your Faces and BBC Four’s Spielberg archive. Recognise TG4’s Scannán prefix while retaining the source title. Respect conflicting year evidence. Title-only film listings remain subject to remake ambiguity.
- #89 Refined the existing planner and festive choices, including sacred music, Dickens, Sky Arts performances, Lyric FM concerts and dated talk-show credits. Prefer evening and overnight listening, vary equally eligible Gold decade hours, and retain regular favourites. Keep seven dated announcements separate from timed picks. No additional annual dates inferred. A single personal release list uses existing Irish new-release and relevance checks and disappears on quiet days.
- #90 Preserved the two-panel overview. Moved completed groups below current selections, tightened compact cards, made large desktop film groups easier to scan and preserved keyboard focus for open details on refresh. Reuse daily candidates and skip unnecessary planner filtering. Existing caches use the new release key. Source Health remains available in the footer.

### Frozen comparison and verification

Used the 17:07:01 UTC Version 85 public schedule, SHA-256 6d347ee4c2b58406ffd4c3c5105f35f3ed801c375753f09d82458cde820ae1f6. Reapplied reconciliation and validation without refreshing feeds. Compared the two builds in Chromium at that same clock and with the public defaults.

| Measurement | 85 | 90 |
| --- | ---: | ---: |
| Rows / fresh network-backed | 11,551 / 9,130 | 11,549 / 9,128 |
| Potential same-channel conflicts | 11 | 9 |
| Incomplete checks / stale rows | 3 / 25 | 3 / 25 |
| Daily magazine cards / also in overview | 18 / 1 | 23 / 1 |
| Technical label matches in overview, editorial cards and collapsed daily listings | 20 | 0 |
| 14-day planner film cards / distinct programme IDs | 16 / 11 | 15 / 15 |
| Dated announcements | 7 | 7 |
| Magazine height at 1440 / 390 CSS pixels | 1,908 / 2,885 | 1,585 / 2,811 |
| Median warm planner / daily render, milliseconds | 294 / 447 | 269 / 407 |

The label check counts cards and summaries with access, package or verification language, excluding expanded details. The single repeat is the detailed Munster lead. The same five viewing priorities survived in the overview. Timings are local observations from five warm switches including layout, not mobile network benchmarks.

Resolved Summerfolk using the exact play and National Theatre Live episode slug, and the shortened Channel 4 Grand Designs title using the series, season, episode, slug and slot. The two source IDs remain in corroboration. Preserved distinct NI transmissions. Nine warnings remain for five inconsistent numbering pairs, Jamie’s incomplete title, two unnamed URC pairings and competing BBC One programmes. The audit was unchanged. No additional overlaps, fixture-time conflicts or release evidence gaps appeared.

Local gate passed with 179 Python, 105 JS and three service-worker tests, syntax, publication validation, all three publication suites, preferences and editorial Chromium suites at 1280 and 393 pixels. Also ran the real-snapshot desktop/mobile browser test, 1440 and 390 candidate comparisons, and a service worker with a migrated watchlist key, broken network JSON, offline reload and saved theme. Updated legacy browser expectations for the existing planner and the single streaming list.

RTÉ Gold and Christmas FM remain partial supplements. Christmas FM Classics has no reliable timed grid. New Year evidence and comprehensive Irish streaming availability remain incomplete. A dated guest check expires independently of the broadcast. Keep evidence and rights checks current without increasing source requests.

### Version 90 production verification · 12 December 2026

[Tests](https://github.com/eobversion1/whats-on-today-ie/actions/runs/49003946116) and [refresh, Pages and downloadable edition](https://github.com/eobversion1/whats-on-today-ie/actions/runs/49003946099) all succeeded for [928e882611d17edbda0250e7265e6f259419bb2f](https://github.com/eobversion1/whats-on-today-ie/commit/928e882611d17edbda0250e7265e6f259419bb2f). GitHub Pages deployment 8499179973 recorded success at 17:29:17 UTC. This receipt is documentation on staging only.

[Live guide](https://eobversion1.github.io/whats-on-today-ie/) inspected with TLS-verified Pages responses in Chromium at 1440×940 and 390×844 mobile emulation. Service workers were blocked for those inspections and tested separately. Both showed the v90 assets, two adjacent overview columns, no page overflow, Munster coverage at 19:45 and kick-off at 20:00, seven elapsed recommendations, and no technical label matches in the daily or planner samples. Confirmed details still contain access information. Checked search, category and date filters, personal and separate Apollo 13 slots, FYI Daily, saving and removing a watchlist entry, a presenter and guest search, diagnostics, four Christmas Eve announcements and the 14-day plan. The [downloadable HTML](https://github.com/eobversion1/whats-on-today-ie/releases/tag/public-guide) matched GitHub’s SHA-256 digest and ran at 360 pixels offline, served unchanged as a local page response.

The 17:28:49 UTC public snapshot had 11,549 listings, 9,123 fresh network-backed rows, 24 stale rows, nine potential start conflicts and three incomplete checks. Replaying the candidate at the later clock reproduced 9,123 with no listing ID differences. No degraded groups, conflicting fixture times or missing release evidence in the audit. Partial coverage remains for Sky Cinema Family on 12 and 13 December and TNT Sports 1 on 12 December. Prioritise stronger episode and fixture identifiers, authorised station coverage and expiring festive evidence in future work. Stop at Version 90.

## Version 92 · consolidated workstreams 91 and 92 · 12 December 2026

Started from production 928e882611d17edbda0250e7265e6f259419bb2f plus the Version 90 verification receipt 590a2ba. Reviewed the status, architecture, coverage, sources and workflows. No layout, cadence, permission, request budget, dependency or service changes.

- Confirmed schedules can qualify with unverified viewing entitlement. Access-only remains opt-in. Film outlet tiers depend on channel identity. UK-only restrictions, unknown schedules, streaming evidence, stale data and first-run gates remain separate. Provider titles remain searchable and visible in details. The Sky display strips an explicit New prefix and repeated suffix with a separate status where supported.
- Now & Next checks the previous, current and next Dublin dates, orders instants across both clock changes and requires a confirmed end for an ongoing programme. The daily timeline stays on the chosen date.
- Prime Time uses the RTÉ outlet pair, matching series, start and compatible episode data. Both ends are shown. Sports joins need event, participants or session evidence. All Listings and saved entries keep their channel records. The weekly promotion pool ranks qualifying screenings, never records viewing history and reconsiders remaining options as the clock advances. Regular favourites and new episodes retain their own slots.
- [BBC One London](https://www.bbc.co.uk/schedules/p00fzl6p/2026/12/20) lists Countryfile at 15:50–16:50 and Antiques Roadshow at 19:00 on 20 December. Only the matching disputed network pair qualifies, with a free destination and the original TVmaze evidence retained. No NI correction. [Premier Sports Ireland](https://premiersportsireland.com/) confirms Ulster v Ospreys from 19:00 on 2 and Munster v Scarlets from 19:15 on 1, both to 22:15 on 18 December. The Irish EPG matches these exact windows. No new claim about kick-off verification. The [Channel 4 special](https://www.tvmaze.com/episodes/3849297/jamies-20-minute-meals-s01-special-jamies-20-minute-christmas-meals) matches the abbreviated Jamie listing by slot and reviewed IDs. Manual matches expire after 36 hours, require fresh inputs and do not refresh underlying fixture evidence. Warnings can return if sources remain inconsistent.
- Keep Traffic Cops, Darbar Festival, Tonight, 24 Hours in Police Custody and The Dyers’ Caravan Park separate pending consistent episode evidence. No changes to the quality audit.

### Controlled comparison

Replayed the published 17:28:49 UTC Version 90 schedule (SHA-256 1658eedbdf3c0a49fac9a0fab68cc5f73127832180599d655bed588b20e307ae) with both versions at 17:50 UTC, after the manual checks. Default preferences, 12–18 December inclusive unless stated. All three consolidated source IDs remain in corroboration. The fourth change switches one timing to manual evidence.

| Measure | 90 | 92 |
|---|---:|---:|
| Rows / fresh network-backed | 11,549 / 9,104 | 11,546 / 9,100 |
| Potential same-channel conflicts | 9 | 5 |
| Incomplete checks / stale rows | 3 / 23 | 3 / 23 |
| Prime Time personal entries at 21:35 on 15 December / channels | 2 / 2 | 1 / 2 |
| Personal live World Darts rows / distinct confirmed session ends | 20 / 13 | 13 / 13 |
| Daily film picks / distinct works by programme ID or title | 53 / 38 | 39 / 39 |
| Love Actually / Adventures of Sherlock Holmes daily highlights | 5 / 3 | 1 / 1 |
| Supporting magazine cards also in overview, excluding leads | 17 | 2 |
| Daily sports picks / regular radio favourites | 40 / 37 | 40 / 37 |
| 14-day plan entries including announcements / distinct films | 105 / 15 | 105 / 15 |

Both 1440 and 390 pixel Chromium runs confirmed the overview overlap counts, original Summerfolk title in details, separate Prime Time records in All Listings, no horizontal overflow and two overview columns. Retained all previously selected film identities and TV and sports titles. Preserved the essential pick and specific extra detail for Saturday Night Live and The Graham Norton Show. No additional overlap, fixture-time or release evidence warnings.

Passed 182 Python, 113 JavaScript and three service-worker tests, app syntax, publication validation, three publication smoke suites and Chromium preferences and editorial tests including midnight rollover at 1280 and 393 pixels. Real-snapshot search, navigation, watchlist, import/export, access details and offline checks passed. Tested actual worker recovery from broken JSON, a migrated saved ID, theme persistence and offline reload. No raw schedule or private profile is committed.

### Version 92 production verification · 12 December 2026

[Tests](https://github.com/eobversion1/whats-on-today-ie/actions/runs/49007277781) and [refresh, Pages and downloadable edition](https://github.com/eobversion1/whats-on-today-ie/actions/runs/49007277764) succeeded for [b96a8eb18ce7cab8c9f18dc7d67e07f013450a20](https://github.com/eobversion1/whats-on-today-ie/commit/b96a8eb18ce7cab8c9f18dc7d67e07f013450a20). GitHub Pages deployment 8499628589 [recorded success](https://github.com/eobversion1/whats-on-today-ie/actions/runs/49007277764/job/150738809431) at 18:04:23 UTC. This receipt is documentation on staging only.

Inspected the [published guide](https://eobversion1.github.io/whats-on-today-ie/) using TLS-verified Pages responses in Chromium at 1440×940 and 390×844 mobile emulation. Both served v92 with the approved two-column layout, no page overflow and no technical label matches on the sampled collapsed listings, editorial cards or planner. Confirmed Munster coverage and kick-off, the darts channel joining at 19:45, eight elapsed cards, Prime Time with both end times and two raw listings, Summerfolk with its original title in details, the Apollo 13 news break and separate original transmissions, watchlist, search and filters, presenter and guest search, Source Health, streaming and the 14-day plan with Christmas Eve announcements. Service workers were blocked during live inspection and tested separately. The [download](https://github.com/eobversion1/whats-on-today-ie/releases/tag/public-guide) matched GitHub’s SHA-256 digest acfc3e6a2d51d06165c2b23ea5835095eb18ba25754162108f211a1a35755f8d and worked offline at 360 pixels.

The 18:01:43 UTC release snapshot had 11,547 rows, 9,069 fresh network-backed listings, 22 older rows, five same-start conflicts and one additional overlap. The live refresh changed BBC One NI and TNT Sports 2 timings relative to the controlled comparison. Two adjacent Sky service-day responses for BBC One NI carried the same The Meg event at 23:20 and 23:30 on 12 December. The 23:20 response was newer. The audit flags this separately and both source records remain. Sky Cinema Family failed on 12 and 13 December and TNT Sports 1 on 12 December. No fixture-time conflicts or release-evidence gaps were flagged. Coverage remains partial. Stop at Version 92.

## Final functional programme · 12 December 2026

### Version 93 · lifecycle

Built from b96a8eb plus the Version 92 receipt. One time calculation drives elapsed styling in all schedules, watchlists, cards and the portable edition, including the 30-second focus-preserving update and return from suspension. An unknown end dims at three elapsed hours. This is a presentation label only, never a verified finish, clash or duration. Known ends, explicit completion, cancellations and untimed dates remain distinct. A timestamped manual live observation with a public source can defer the fallback for 15 minutes. A refreshed schedule alone cannot. Archived premium events yield scarce overview positions to upcoming programmes.

Compared with Version 92 at the same 18:01:43 UTC snapshot clock (SHA-256 248b41dbe1f3e024b2903a92237bcb60180e1a037ae123f80d2877a1f99b8b0c). Of four timed records over three hours old without an end, one was previously dimmable and now all four are. Munster remains the lead. The same 39 distinct films, 40 sport selections, 13 darts sessions and 105 planner entries were counted. The unchanged data audit flags five conflicts, one overlap and three incomplete checks. Passed 183 Python, 116 JS, three worker tests, syntax, publication validation and all publication and desktop/mobile smoke suites. Tested the boundary, both Irish DST changes, New Year, current evidence and the portable guide with focus held across expiry.

[Version 93 tests](https://github.com/eobversion1/whats-on-today-ie/actions/runs/49009037843) and [publication](https://github.com/eobversion1/whats-on-today-ie/actions/runs/49009037838) passed on 3dd208112b2012d984b2e5363cf907f316f377c7. Pages success at 18:19:00 UTC. Checked the published desktop and mobile layouts, watchlist, split film, Prime Time, Summerfolk, timed sports, guest search and planner. Verified the downloadable HTML digest and offline rendering at 360 pixels.

### Version 95 · discovery and judgement

#94 Derive one of six bounded programme forms from explicit Sky descriptions on already authorised fetches. No raw description, results, new requests or new sources. Use long-form titles, outlet, runtime, first-run and episode context and tastes to discover performances, interviews, retrospective features, comedy and documentaries. A precisely identified smaller film with enough votes, rating and taste evidence can qualify. Never infer nationality from the outlet.

#95 Shared priorities for the daily edition, overview, Now & Next ties and clashes. Preserve senior rugby, interprovincial, premium wrestling and darts rules. Recognise additional knockout labels, deciding fixtures, named rivalries and explicit team follows ahead of routine league fixtures. The public team list is intentionally empty. Test priority with local preferences and preserve actual device choices. The public GitHub summary uses the daily editorial selection and no private profile.

Replayed the Version 93 publication at 18:18:27 UTC. Daily TV selections for 12–18 December rose from 18 to 23, including Chris Rea at the BBC, Wham! at the BBC, Marvin Gaye, Clint Eastwood and Country at the BBC. No loss of distinct planner titles (104 to 103 entries), film count, sports count or darts sessions. The fixed input cannot exercise new description tags, which are tested synthetically. Passed 184 Python, 121 JS and three worker tests, syntax, publication validation and all five publication/browser suites. Same coverage limitations as Version 93.

[Version 95 tests](https://github.com/eobversion1/whats-on-today-ie/actions/runs/49009586945) and [publication](https://github.com/eobversion1/whats-on-today-ie/actions/runs/49009586912) passed on ffe6628b66e5c397d84ad5c43e726ce9f23b0ccf. Pages success at 18:24:05 UTC. The published desktop, mobile, planner, guest, alternate broadcast and offline download checks passed.

### Version 98 · coverage and planning

#96 See COVERAGE.md for outlet checks, all six conflicts and the expiring manual review. Added precise dated ITV matches, overlapping Sky film revisions, alternative broadcast safeguards and coverage diagnostics. Kept all four unresolved episode warnings.

#97 Added extended classical and film score discoveries, priority for evening listening and explicit follows, stricter Irish streaming evidence and season-aware groups. See DATA_SOURCES.md for access limits.

#98 Added Gregorian Easter and Irish bank holidays, date-specific seasonal matching, uncapped eligible saved planner transmissions and unique identity migration across loaded snapshots. Ambiguous changes retain the old key. No extended schedule claim.

Version 95 frozen replay at 18:23:29 UTC reduced 11,547 rows to 11,545 with both displaced IDs retained. Fresh network rows changed from 9,060 to 9,058. Older rows remained 22. Same-start warnings fell from five to four and overlaps from one to zero. Same lead, 39 distinct films, 40 sports selections, 13 darts sessions and 103 planner entries. Passed 188 Python, 128 JS and three worker tests, syntax, publication validation and all five publication/browser suites.

[Version 98 tests](https://github.com/eobversion1/whats-on-today-ie/actions/runs/49010492737) and [publication](https://github.com/eobversion1/whats-on-today-ie/actions/runs/49010492741) passed on 576da38ca263f136a3fca8bd53f67254c7d2b0d0. Pages success at 18:33:03 UTC. Both published browser widths and the offline HTML digest and rendering passed. The snapshot had 11,545 listings, four remaining same-start warnings and no flagged overlaps.

### Version 100 · functional baseline

#99 Shared snapshot checks reject empty or malformed data before display or cache replacement. Preserve existing source budgets, cadence and job permissions. An obsolete branch or older refresh clock stops before provider work. Keep the whole offline shell through interrupted updates. Seed a first-visit cache from the existing response, migrate valid older schedules and preserve fallback data on quota failure. Escape dynamic attributes. Mark a supplied postponement distinctly. A checked live observation can supersede an estimated finish. No personal data collection, paid integration, new runtime package or visual redesign.

#100 See [architecture and design contracts](ARCHITECTURE.md), [operations and rollback](deploy/README.md), [coverage](COVERAGE.md), [security](SECURITY.md) and [sources](DATA_SOURCES.md). Public code and workflows were reviewed for private files, obvious credential patterns, dependency scope, permissions, escaping, source limits and storage. No matching credentials were found in the tracked tree. This was not a comprehensive third-party security audit.

#### Comparison with Version 92

Replayed the public 12 December snapshot at its original 18:01:43 UTC clock and public defaults. Applied the new evidence reconciliation to those records without contacting providers. Counts are for the audit, seven daily selections through the 18th and the 14-day planner. The specific snapshot hash is in the Version 93 entry. Both removed IDs remain as evidence. The test cannot establish missing broadcasts outside the feeds.

| Measure | Version 92 | Version 100 |
| --- | ---: | ---: |
| Rows | 11,547 | 11,545 |
| Fresh network rows | 9,069 | 9,067 |
| Older rows | 22 | 22 |
| Same-start warnings | 5 | 4 |
| Other overlaps | 1 | 0 |
| Incomplete checks | 3 | 3 |
| Unknown ends dimmable after three hours | 1 of 4 | 4 of 4 |
| TV selections | 18 | 23 |
| Distinct films | 39 | 39 |
| Sport selections | 40 | 40 |
| Selected darts sessions | 13 | 13 |
| Planner entries / distinct titles | 105 / 63 | 104 / 63 |

The separate identical-input check against Version 98 at 18:32:32 UTC retained the same measured lead, overview, TV and film titles, sports counts and planner entries. No private device profile was available. Synthetic follows and legacy imports exercised personal overrides.

#### Performance and acceptance

Local Chromium on the same 11,547-row input and fixed clock. One cold load to the lead element, then four warm renders after one warm-up, reported as medians in milliseconds. Heap after collection in MiB. Mobile is an emulated 390px viewport. Local timings exclude public network variability. A bounded cache of normalised names and aliases reduced repeated work.

| Build / width | Lead | 14 days | Return | Tomorrow | Today | Films filter | Search | Heap |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 92 / 1440 | 3338 | 228 | 365 | 328 | 356 | 44 | 35 | 15.3 |
| 98 / 1440 | 2743 | 275 | 395 | 383 | 419 | 44 | 38 | 15.4 |
| 100 / 1440 | 2871 | 120 | 178 | 161 | 172 | 19 | 15 | 15.7 |
| 92 / 390 | 2724 | 215 | 333 | 301 | 326 | 36 | 32 | 15.2 |
| 98 / 390 | 2481 | 290 | 435 | 420 | 433 | 40 | 39 | 15.4 |
| 100 / 390 | 1926 | 121 | 173 | 164 | 183 | 20 | 16 | 15.6 |

Passed 192 Python, 130 JS and six service worker tests, syntax checks, publication validation, both builders, three publication smoke suites and browser checks at 1440, 1280, 393 and 390 pixels. Covered DST, rollover, expiry, live sports priority, duplicate identities, split films, current credits, trailers, grouped releases, quiet and busy days, filters, keyboard navigation, button labels, touch targets, watchlist, hidden entries, theme, local imports and exports. A real Chromium worker migrated from Version 98 to Version 100, keeping the bookmarked split film offline. A separate first-visit test reconnected, accepted newer evidence and rejected malformed and older updates. Simulated rate limiting, simultaneous outages, interrupted writes and shell installation, reverse-order responses and quota failure. No deliberate production outage. Accessibility checks were targeted. No timed owner study or full assistive technology certification.

Version 100 ends the planned programme. After verification, retain the annotated v100 reference independently from the rolling public-guide release. Functional maintenance only. The visual project requires its own brief.

#### Version 100 release gate correction

The first push at 39ebce0 failed the reconnect assertion in both GitHub browsers. The gate stopped before provider refresh, Pages or download publication. Version 98 stayed live. Reproduced locally under CI's Playwright 1.56.0 by serving changed files with the same whole-second modification date. The loopback server returned HTTP 304 for the changed response. Give each fixture revision a distinct HTTP timestamp, independent of the scheduled timestamp under test. Three repeated reconnect cases received the new, older and invalid responses and passed. Repeated the full gate successfully. Production logic, test assertions, refresh cadence and permissions are unchanged by this fix.

### Version 100 production verification · 12 December 2026

[Live guide](https://eobversion1.github.io/whats-on-today-ie/) · [Production commit](https://github.com/eobversion1/whats-on-today-ie/commit/4f1159f451672b8e3892376e00ddf31c017858a4) · [Stable v100 tree](https://github.com/eobversion1/whats-on-today-ie/tree/v100) · [Current download](https://github.com/eobversion1/whats-on-today-ie/releases/tag/public-guide)

The [test job](https://github.com/eobversion1/whats-on-today-ie/actions/runs/49011815621) and [publication workflow](https://github.com/eobversion1/whats-on-today-ie/actions/runs/49011815626) completed successfully on 4f1159f451672b8e3892376e00ddf31c017858a4. Refresh, [Pages](https://github.com/eobversion1/whats-on-today-ie/actions/runs/49011815626/job/150752968711) and GitHub edition all passed. Deployment 8500265776 reported success at 18:45:46 UTC. Remote main and the peeled annotated v100 tag matched that SHA. Tag object a456213ad6701679005b394eb524231f13acd375 is separate from the rolling release.

The public index, app, logic, CSS and worker matched the commit byte for byte. Chromium inspection used actual Pages responses at 1440 × 940 and 390 × 844. Both kept the two-column overview, legible elapsed entries and separate coverage and kick-off times (19:45 and 20:00 for Bristol–Munster). No document overflow or page exceptions were observed. Confirmed film interruption, both original parts, saving and removal, guest searches, Prime Time outlet endings, original title retention, dated Christmas items and a 14-day plan including an Irish streaming release. The published download ireland-guide-49011815626-1.html matched SHA-256 0f0cc38a083e9af23b1d4574c5ce9eb8f524836f3034aa1cd8f76a9b3ed14be6 and ran offline at 360px. Live inspection isolated worker caching. Real worker migration and reconnect were tested locally. The rolling asset will be replaced by later refreshes.

The 18:45:10 UTC snapshot held 11,545 records, 9,042 fresh network-backed rows and 22 older rows. Four unresolved episode conflicts, zero flagged overlaps, three incomplete checks, zero flagged fixture-time conflicts and zero flagged release-evidence gaps. Sky Cinema Family on the 12th and 13th and TNT Sports 1 on the 12th were incomplete. Coverage remains partial. No claim of complete live sports rights, guest lists, station grids or Irish platform releases.

Functional development closed. This receipt is documentation only on the staging branch. Keep production and v100 at the verified commit.
