# V370 source integrity and performance assessment

**16 December 2026 · Hold release · [Production remains on Reader 369](https://eobversion1.github.io/whats-on-today-ie/)**

The [candidate](https://github.com/eobversion1/whats-on-today-ie/commit/5961bc7dd58c8cb87efcfb3369a97ee8427effb9) makes date navigation faster and restores missing editorial selections. Two acceptance checks failed. The historical Greats live regression lacks sufficient data, and an independent comparison still flags two Sunday NFL fixtures. No merge, V370 deployment, shared rehearsal cache write or change to the production schedule cadence took place.

## Comparison

The timing rows compare V369 and the final V370 reader in [one paired run](https://github.com/eobversion1/whats-on-today-ie/actions/runs/49799759080). All timings are milliseconds. Source rows distinguish identical inputs from separate refreshes. The live comparison is [V369 recovery](https://github.com/eobversion1/whats-on-today-ie/actions/runs/49796521586) versus [V370 rehearsal](https://github.com/eobversion1/whats-on-today-ie/actions/runs/49799034978).

| Dimension | V369 baseline | V370 candidate | Change | Evidence |
|---|---:|---:|---|---|
| Start conflicts on identical source rows | 29 | 27 | −2 (−6.9%) | [Original publication](https://github.com/eobversion1/whats-on-today-ie/actions/runs/49677517119), two corroborated episodes |
| Start conflicts on recovery data | 31 | 28 replayed, 30 refreshed | −3 on identical rows | Different feeds after recovery, 30 remain reportable |
| Current checks on 16–22 Dec | 436/476 | 473/476 | +37, 91.6% → 99.4% | Same starting public cache, different request times |
| Network-backed / older remaining listings | 8,735 / 685 | 9,471 / 24 | +736 / −661 | At each snapshot clock, including partial coverage |
| Priority programme checks with findings | 23 of 72 | 6 replayed, 2 refreshed | 17 fewer on replay, 4 more resolved after refresh | Exact observations, including negative checks and disputes |
| Schedule bytes, benchmark | 10,339,864 | 10,339,864 | 0% | Identical file, 11,708 listings |
| Schedule bytes, recovery | 10,263,992 | 10,386,930 | +122,938 (+1.2%) | 11,639 → 11,748 listings, different daily inputs |
| Actual compressed transfer | 1,234,914 bytes gzip | Unpublished | No CDN comparison | Browser Resource Timing and gzip response headers |
| Local gzip level 6, recovery | 1,180,350 bytes | 1,196,728 bytes | +16,378 (+1.4%) | Controlled compression, different daily inputs |
| 1280 cold load | 710.3 | 656.3 | -54.0 (-7.6%) | 7/7 faster · max 719.1 → 687.4 |
| 1280 warm reload | 566.8 | 510.3 | -56.5 (-10.0%) | 7/7 faster · max 585.2 → 533.3 |
| 1280 date switch | 134.0 | 72.7 | -61.3 (-45.7%) | 7/7 faster · max 141.0 → 82.9 |
| 1280 Films | 68.2 | 57.8 | -10.4 (-15.2%) | 5/7 faster · max 71.9 → 73.5 |
| 1280 All Listings | 414.9 | 264.5 | -150.4 (-36.2%) | 7/7 faster · max 440.5 → 309.2 |
| 390 cold load | 709.9 | 662.0 | -47.9 (-6.7%) | 7/7 faster · max 736.5 → 688.6 |
| 390 warm reload | 554.2 | 496.7 | -57.5 (-10.4%) | 7/7 faster · max 571.3 → 513.4 |
| 390 date switch | 125.8 | 74.0 | -51.8 (-41.2%) | 7/7 faster · max 131.7 → 81.9 |
| 390 Films | 62.3 | 60.7 | -1.6 (-2.6%) | 5/7 faster · max 69.7 → 73.1 |
| 390 All Listings | 388.8 | 258.9 | -129.9 (-33.4%) | 7/7 faster · max 452.3 → 290.3 |
| Operational resilience | Production watchdog triggered a recovery, 32 deferred | Two forced rehearsals, 0 deferred | Same 100-request ceiling | [Health](https://github.com/eobversion1/whats-on-today-ie/actions/runs/49796487826), [first](https://github.com/eobversion1/whats-on-today-ie/actions/runs/49797636924) and [second](https://github.com/eobversion1/whats-on-today-ie/actions/runs/49799034978) rehearsal |
| Editorial consistency | Original soaps and weekend news missing, weekly AEW evening gap | 13 original soaps, both weekend bulletins, corrected carryover | No lost personal selection in replay | Seven dates, both widths, detailed below |
| Regression testing | Protected V369 and earlier release references | Standard CI passes, two acceptance failures | Release blocked | [Candidate CI](https://github.com/eobversion1/whats-on-today-ie/actions/runs/49799759080) and local evidence below |
| Production verification | Reader 369, cache 3690, checksum matched | Reader 370, cache 3700 tested locally | No production change to reader | [V369 Pages workflow](https://github.com/eobversion1/whats-on-today-ie/actions/runs/49796521586) |

### What changed in the data

* **Same inputs.** At 23:50:02 GMT on 15 December, the published reference had 10 season, 2 episode and 17 insufficient-identity conflicts, one overlapping start, seven incomplete checks, 8,687 network-backed and nine older rows. Replaying only reconciliation gives 10 / 2 / 15. The other audit issues remain. The [07:23 publication](https://github.com/eobversion1/whats-on-today-ie/actions/runs/49743313213) moved from 33 to 30 and the 12:28 recovery from 31 to 28 under the same test. The changed rows are *Dynamo Vs Houdini* simulcasts, with two dates in the earlier window and three in the later window. Each keeps the Irish Sky row and the TVmaze identity, source and previous ID as evidence.
* **Identity.** A named episode requires the exact series and subject, positive Sky new flag, compatible provider identifiers, matching season and episode, dated original and matching transmission boundaries. The cross-market exception is confined to the registered Irish Sky One service 3082 with a matching GB episode URL, explicit new label and exact title. No credits or Irish rights are inferred across markets. Saved and hidden IDs can follow the existing corroboration mapping. A trial rule lost a seasonal *My Life at Christmas with Anita Rani* selection. Requiring positive provider evidence prevented that loss.
* **Unresolved.** The new seven-day data has 10 season, 3 episode and 17 insufficient-identity conflicts, zero overlapping starts. *Countdown* 2026×248 versus 94×123 suggests distinct numbering conventions. *Strictly* on Saturday has matching episode numbers but 21:05 versus 21:10 finishes. [BBC One](https://www.bbc.co.uk/schedules/p00fzl6p/2026/12/19) supports 21:10. TG4 has *Comhrá* versus *7 Lá* at 20:00 Tuesday. A matching start cannot settle those cases. Shortened or alternate titles without adequate identifiers remain separate.
* **Recovery.** Forced refresh previously rechecked still-current near-term units ahead of overdue ones. V370 processes due and failed checks first, preserving priorities within the queue. No new retry loop, permission, endpoint, TTL, budget, directory exception or relaxed coverage test. Both branch rehearsals restored only the same pre-recovery public cache from run 49743313213. The temporary branch-only rehearsal steps were removed after use. The production recovery and the second rehearsal started 14 minutes apart, so upstream repairs can also affect the difference.

| December | 16 | 17 | 18 | 19 | 20 | 21 | 22 |
|---|---:|---:|---:|---:|---:|---:|---:|
| V369 recovery, out of 68 | 67 | 36 | 68 | 68 | 65 | 65 | 67 |
| V370, both rehearsals | 67 | 68 | 68 | 68 | 67 | 67 | 68 |

A paced directory and eight-day/service probe confirmed Sky Main Event and NFL had recovered on the sampled days. Mix 4090 lacked one second at 06:00 on 16 December. Golf 3049 lacked 18:00–20:00 on 20 December and 12:30–14:30 on 21 December. The parser correctly rejected discontinuous coverage. No missing broadcast was manufactured. Counts describe registered checks, with no assurance of total market coverage.

## Seven-day editorial evidence

The [independent acceptance script](../../tests/v370_acceptance.py) uses a [separate dated checklist](../../tests/dated_priorities.py) outside the refresh. It covers 57 timed programme observations, 14 fixtures and RedZone. These are selected checks of varying scope, including listings-only and exclusion tests. Two flags against the same weekend bulletin count as one affected slot. The shortlist is not a census of Irish television.

I opened the published V369 guide locally at 12:36:06 GMT and compared it with a replay using the same inputs plus exact dated corrections. Then I served the final reader with the unmodified schedule from the second branch rehearsal at 12:42:18. Both widths produced identical ordered IDs within each test. Each date had one Essential Pick, five viewing and five listening headlines. Counts below are **magazine placements including cover / timeline / non-streaming All Listings**. A cover can also have its own section card.

| Dec | Published V369 | V370 replay | Fresh V370 | Fresh Essential Pick |
|---|---:|---:|---:|---|
| 16 | 33 / 43 / 1480 | 35 / 44 / 1480 | 35 / 44 / 1484 | A Fistful of Dollars |
| 17 | 29 / 28 / 1497 | 30 / 29 / 1497 | 34 / 43 / 1495 | It's a Wonderful Life |
| 18 | 36 / 42 / 1473 | 39 / 44 / 1473 | 39 / 44 / 1473 | Live United Rugby Championship: Munster v Scarlets |
| 19 | 28 / 36 / 1352 | 30 / 38 / 1353 | 30 / 38 / 1353 | Live United Rugby Championship: Leinster v Glasgow Warriors |
| 20 | 33 / 35 / 1331 | 35 / 37 / 1330 | 37 / 39 / 1363 | AEW Worlds End |
| 21 | 28 / 30 / 1424 | 32 / 33 / 1423 | 33 / 34 / 1467 | It's A Wonderful Life |
| 22 | 25 / 28 / 1463 | 29 / 32 / 1463 | 29 / 32 / 1494 | It's a Wonderful Life |

All Listings matched the complete multiset of non-streaming IDs per date. A disclosure and its actual source link were checked on every day. The replay retained every prior magazine and timeline selection. Relative order of shared timeline, headline and full-list IDs was unchanged. Wednesday’s magazine regrouped around the restored selections. Sunday’s lead changed from darts to Worlds End, keeping darts in the magazine. Worlds End displaced *She Wore a Yellow Ribbon* and *Planes, Trains & Automobiles* from the Saturday and Sunday headline lists respectively. The refreshed Thursday slate also changed with restored source coverage. The separate identical-input film comparison returned byte-identical reports including 50 eligible film titles, culture, radio and daily choices.

### Dated verification and exceptions

* **Original soaps.** The [BBC Monday guide](https://www.bbc.co.uk/schedules/p00fzl6p/2026/12/21) confirms EastEnders at 19:30 on BBC One. [ITV](https://www.itv.com/watch/tv-guide/2026-12-21) confirms Emmerdale at 20:00 (1/8694/10722) and Coronation Street at 20:30 (1/0694/12007). All three provider rows carried false new flags. The three appeared in the corrected personal editions and timeline, outside the headlines. The secondary source IDs and conflicting flags survive on the corrected records. [EastEnders](https://tvradar.uk/eastenders), [Emmerdale](https://tvradar.uk/emmerdale) and [Coronation Street](https://tvradar.uk/coronation-street) episode indexes supported the first-run checks. The eight additions cover ITV on 18, 21 and 22 plus EastEnders on 21 and 22. Tuesday’s ITV pair moves to 19:30 and 20:00. BBC dates 16 and 17 needed fresh checks after earlier evidence expired. The existing [RTÉ guide](https://www.rte.ie/tv/programmes/fair-city/2026/1215/925991-episode-guide/) supports Fair City on 17, 18 and 20. No Monday Fair City original was established. No cancellation was inferred.
* **News.** Checked [RTÉ One](https://whatsontvnow.ie/rte-one) at 13:00, 18:01 and 21:00 on 16–17 and [Channel 5](https://tvradar.uk/channel-5-tv-guide) at 12:30 and 17:00. Thursday lunchtime had stale evidence until recovery. The named weekend bulletins at 18:40 and 18:20 were present as TV but missing from personal news. Corrected recognition is limited to Channel 5 and retains opt-outs. Conflicting timings stay in All Listings. On 21–22, Sky gives lunch at 13:30 while TVmaze gives 12:45 and a separate 18:55 bulletin. No routine 17:00 airing was inferred. The rendered week had only RTÉ and Channel 5 personal news and no routine lunch headline.
* **Sport.** [Darts](https://www.wheresthematch.com/live-darts-on-tv/) confirmed 14 sessions at 12:30 and 19:00 across 16–22. All 14 full starts appeared in both personal projections. Late joins with common finishes remained available. [Provincial rugby](https://www.wheresthematch.com/live-rugby-union-on-tv/) was checked against coverage windows for Ulster and Munster on Friday at 19:45, Leinster on Saturday at 17:30 and Connacht at 19:45. Sunday’s 17:30 RedZone showing was present on Mix and Football and in the personal shortlist. Its timing rests on the provider feeds. Recovery restored Browns–Giants, Broncos–Raiders and Lions–Vikings. The exercise kept verified kick-offs distinct from channel coverage starts.
* **Two unresolved NFL checks.** The [NFL schedule](https://www.nfl.com/schedules/2026/REG15/) establishes both fixtures. [Where’s the Match](https://www.wheresthematch.com/nfl-on-tv/) lists Bears–Bills on Sky Sports NFL at 01:20 GMT on 20 December. [Sky’s own schedule](https://www.skysports.com/watch/nfl-on-sky) omits it and Irish service 4022 carries Seahawks–Eagles until 01:30 followed by highlights. Sky also lists Jaguars–Texans on Sky Sports+ at 18:00. The Irish linear Plus feed carries Ravens–Steelers then. A separate simultaneous stream is plausible but its Irish availability and exact access were not established. Neither game was inserted. These findings do not establish non-transmission. They keep the independent release check red even though the normal publication gate is green.
* **Wrestling.** The [dated WWE preview](https://www.wwe.com/shows/wwenxt/2026-12-15) and [Netflix Ireland](https://www.netflix.com/ie/title/81788953) support NXT on 16 at 01:00. [SmackDown](https://www.netflix.com/ie/title/81788930) is on 19 at 01:00. [Netflix Ireland’s Raw stream](https://www.netflix.com/ie/title/81788927) gives midnight on 22, ahead of a [third-party](https://www.wheresthematch.com/live-wwe-on-tv/) 01:00 listing. [MyAEW](https://myaew.com/) showed the combined Dynamite / Collision stream at 01:00 on 17, separate scheduled Collision at 22:00 on 19 and Worlds End at midnight on 20. The candidate repairs Wednesday evening’s missing Dynamite card. SmackDown, Worlds End and Raw were also visible the previous evening. NXT’s preceding evening falls outside this window. Scheduled Collision and delayed Worlds Collide stayed outside live recommendations. The source contract now checks live event ID, competition, platform and UTC instant independently of surviving input rows, and flags expired evidence for review.
* **Entertainment and culture.** The [BBC](https://www.bbc.co.uk/schedules/p00fzl6p/2026/12/17) supports the displaced festive One Show edition. The One Show was present on 16–18. [Graham Norton](https://tvradar.uk/the-graham-norton-show) S34E13 on Friday at 22:40 and Monday’s 00:50 repeat were distinct in All Listings. Friday had a negative Sky flag. No guest or preference override was added. Sky One’s Monday 02:30 SNL had positive provider evidence and appeared in both projections, without independent second-source confirmation. Also checked the BBC One Strictly final, [Dickens](https://www.bbc.co.uk/schedules/p00fzl6b/2026/12/16), [Alan Yentob](https://www.bbc.co.uk/schedules/p00fzl6b/2026/12/20), [Friday Night is Music Night](https://www.bbc.co.uk/schedules/p00fzl8t/2026/12/18) and [Opera on 3](https://www.bbc.co.uk/schedules/p00fzl8t/2026/12/19). Arthur Christmas had one mainstream Channel 4 magazine placement on Sunday, no headline. No change to film weights or Essential Pick writing.

## Performance evidence

The original [benchmark](https://github.com/eobversion1/whats-on-today-ie/actions/runs/49790433005) recorded desktop 656.6 / 496.1 / 193.6 and mobile viewport 655.9 / 496.2 / 197.5 for cold / warm / date. It used driver timing. All percentage comparisons here use the new paired harness within a single run.

[Raw measurements](measurements.json) include seven samples per metric and width, alternating reader order. Chromium used loopback uncompressed HTTP, a new context per cold start, a warm reload in that context, Dublin civil time frozen at the publication timestamp, a native performance clock, and 1280×844 and 390×844 viewports. Browser timing ends after a non-empty timeline and two animation frames, or two frames after the button click with the new projection checked. Navigation uses the first unselected date, then Films, then All Listings. The benchmark checks the commit, schedule digest and identical channels, defaults and editorial catalogue. The principal comparison blocks workers. No WAN simulation or physical mobile device was used. Maxima describe seven observations, with too little evidence for a reliable p95.

Three previous same-run comparisons ([one](https://github.com/eobversion1/whats-on-today-ie/actions/runs/49796920798), [two](https://github.com/eobversion1/whats-on-today-ie/actions/runs/49797635345), [three](https://github.com/eobversion1/whats-on-today-ie/actions/runs/49799035392)) showed about 40–45% lower date times and 28–36% lower All Listings times. Warm reload gains were about 8–13%. Cold gains varied from 2–10%. Runner speed varied considerably. The small final mobile Films median difference and the slightly higher Films maxima on both widths fall within the observed variation. The clearest improvements are date navigation and All Listings.

### Worker and CPU stress

[Run 49799035392](https://github.com/eobversion1/whats-on-today-ie/actions/runs/49799035392) used the same optimisations before the final AEW evening correction. It enabled the worker and 2× CDP CPU slowdown together. Warm navigation required an active controller and a cached schedule. Each warm navigation still performs network revalidation and schedule validation. This combined test cannot isolate worker overhead.

| Measurement | V369 ms | V370 ms | Change | Paired observations |
|---|---:|---:|---:|---|
| 1280 cold load | 2001.2 | 1859.2 | -142.0 (-7.1%) | 6/7 faster · max 2089.3 → 2099.6 |
| 1280 warm reload | 2219.5 | 2029.1 | -190.4 (-8.6%) | 7/7 faster · max 2367.5 → 2082.8 |
| 1280 date switch | 359.7 | 207.4 | -152.3 (-42.3%) | 7/7 faster · max 401.6 → 230.2 |
| 1280 Films | 159.5 | 122.5 | -37.0 (-23.2%) | 5/7 faster · max 181.4 → 187.6 |
| 1280 All Listings | 1303.3 | 768.5 | -534.8 (-41.0%) | 7/7 faster · max 1335.1 → 792.2 |
| 390 cold load | 2046.4 | 1912.1 | -134.3 (-6.6%) | 7/7 faster · max 2142.2 → 1953.0 |
| 390 warm reload | 2262.7 | 2065.8 | -196.9 (-8.7%) | 7/7 faster · max 2344.6 → 2093.8 |
| 390 date switch | 364.2 | 217.8 | -146.4 (-40.2%) | 7/7 faster · max 383.8 → 229.2 |
| 390 Films | 166.2 | 153.1 | -13.1 (-7.9%) | 5/7 faster · max 199.7 → 198.7 |
| 390 All Listings | 1271.6 | 776.1 | -495.5 (-39.0%) | 7/7 faster · max 1325.8 → 805.5 |

### Why navigation improved

A pre-change local V369 CPU profile showed 775 ms of 1,627 ms render time in decoration, including 388 ms in editorial matching and 172 ms in follow matching. Date navigation spent 199 of 399 ms in weekly edition calculations, with 107 ms in broadcast curation. All Listings spent 498 of 1,157 ms generating details, including 352 ms in URL validation. These are inclusive samples from a slower, instrumented machine and overlap.

In a separate instrumented cold trace of the reference, the module started at 1,995 ms while the uncompressed schedule request ran from 748 to 3,326 ms. The body was available as text at 4,624 ms. JSON parsing took 159 ms, validation 581 ms, then 7 ms to render entry. Preparation including canonicalisation and scoring took 1,454 ms, overview 646 ms, remaining markup and preparation about 1,304 ms and body HTML assignment 40 ms. That trace had host contention and split text decoding from JSON parsing. Its warm request still transferred the full schedule. It does not measure isolated cache I/O, layout or paint. CPU attribution and checksum-verified payloads informed the changes. Only the paired browser measurements above support speed claims.

The reader indexes follows once per decoration, bounds caches of validated timestamps and normalised titles, reuses weekly results for the same items and clock, avoids an unused now/next pass and builds closed All Listings detail panels on demand. A freshness boundary used 3,630,000 instead of 3,600,000 milliseconds per hour and was corrected. Order, scoring, styling, search data, all dates and the full source payload remain available. On Pages the recovered schedule transferred at about 12% of its decoded size. No inference about universal network performance follows from this ratio.

## Regression, operations and decision

| Check | Result and scope |
|---|---|
| [Final candidate CI](https://github.com/eobversion1/whats-on-today-ie/actions/runs/49799759080) | Passed 249 Python, 204 reader logic, eight service-worker tests, JS syntax, 56 simulated refresh cycles, streaming, metadata and Sky publication tests, responsive preference and editorial suites. Quiet Monday, blackout, date rollover, simultaneous refreshes, failed feeds, rejected publication, retries, interrupted shell installation, stale/invalid responses, reverse-order writes and quota failures are included across the suites. |
| Real-snapshot browser exercises | On the first rehearsal, browser smoke, category migration at 360/393/768 and edition comparison passed. They exercised navigation, search, details, 7/14-day planning, saves, import/export, preferences, access filters and offline reload. The final reader also passed the real seven-day publication browser gate, exact All Listings and responsive checks at 1280 and 390. No CSS change. No physical-device or pixel-perfect certification. |
| Historical release tests | V366 real snapshot, V367 production snapshot, V368 dated wrestling and V369 production snapshot passed at their respective release revisions against the original reference artifacts. These tests pin release-specific assets. They are separate from the V370 reader comparisons. |
| **Historical Greats live regression** | **Failed.** At the V368 revision 1916f3b, service 4015 still identified as Favourites HD. The live 15 December re-fetch yielded six rows and a 48,900-second gap. The unchanged parser raised ScheduleGapError. The [archived V368 schedule](https://github.com/eobversion1/whats-on-today-ie/actions/runs/49672521648) has 13 rows, a 1,200-second leading gap and Raiders at 21:45. This documents the earlier coverage but cannot make the fresh probe pass. |
| **Independent dated comparison** | **Failed on both widths.** Bears–Bills and Jaguars–Texans remain unverified in the Irish guide. No missing personal card was attributable to ranking for those fixtures. The refreshed input lacks matching transmissions. |
| Real production incident | At over five hours of age, I invoked the existing health workflow once. It reported degraded status and triggered the successful V369 recovery on main. The recovered public schedule passed the health assessment. I inspected the live guide on both widths across seven days, including headline content, magazine and timeline presence, width and Source health. Both returned Reader 369, 101 registered channels, no page exceptions and the exact recovery digest. This demonstrates the watchdog dispatch path. It does not demonstrate autonomous cron triggering, a production outage injection or V370 deployment. |
| Worker rollback rehearsal | On one Chromium origin at 390 px, switched the V369 site to V370 and back, including offline reloads. Both retained the same watchlist ID and the newer 12:42:18 schedule even when V369 served the older file. Initial attempts with copied historical file modification times failed to surface the return update, and one attempt reloaded the Source health route while waiting for the timeline. Serving changed files with fresh modification times and explicitly reopening the guide passed both transitions. |

### Audit trail and rollback

| Artifact | Schedule SHA-256 |
|---|---|
| [Benchmark reference](https://github.com/eobversion1/whats-on-today-ie/actions/runs/49677517119) | `79ba52f5c5e3bd48d429482daf92f2855f53862559323f290778ca6993da0d6d` |
| [Morning production](https://github.com/eobversion1/whats-on-today-ie/actions/runs/49743313213) | `46432ae65fc8883b730ab157c20a45cede737e16b32468a173058e96070b620f` |
| [Recovered production](https://github.com/eobversion1/whats-on-today-ie/actions/runs/49796521586) | `fdb3e73f03de9de2c9d195e20ede22aa0bc4f350075db9df23f33476bd870765` |
| [First rehearsal](https://github.com/eobversion1/whats-on-today-ie/actions/runs/49797636924) | `801c55b2c15688233b433e7ab8d0c896018087687479b4a879b16da9f02be2b1` |
| [Final source rehearsal](https://github.com/eobversion1/whats-on-today-ie/actions/runs/49799034978) | `716d6685c16355ae038015ca2bacc96818cbaebb3fc8115d136e23a7f5de4d3d` |

The rehearsal artifacts had one-day retention. The second used b6213de. For final acceptance I substituted only the reader logic from 5961bc7, retaining the exact schedule. At publication the rehearsal reported 9,471 fresh network-backed rows. A later validation counted 9,467 as programme windows elapsed. The report uses the publication clock for comparisons.

To reproduce while the artifacts remain available, run the following from the candidate checkout with Chromium and Playwright installed. Use extracted, checksum-verified public artifacts. The replay uses the 16 December evidence window only. The last command exits unsuccessfully for the two recorded discrepancies.

```sh
python tests/v370_benchmark.py "$V369_REFERENCE" "$CANDIDATE_WITH_REFERENCE_SCHEDULE"
python tests/v370_acceptance.py "$V369_RECOVERY"
python tests/v370_acceptance.py --fresh "$FINAL_READER_WITH_REHEARSAL_SCHEDULE" 716d6685c16355ae038015ca2bacc96818cbaebb3fc8115d136e23a7f5de4d3d
```

**Release decision.** Gates 2–6 have supporting evidence. The seven-day and functional comparisons support continuity for the tested selections. Gate 1 remains failed, and complete independent sign-off on the week is withheld. Gates 9 and 10 are supported by the rollback rehearsal and this record. Keep V369 live. Preserve the Greats failure until the original test can be satisfied with adequate source evidence. Resolve the two NFL outlet questions against dated Irish rights and scheduling evidence, then repeat the release checks against the current week. The dated corrections expire under normal freshness rules. Do not copy their timestamps forward.

The protected rollback point is [3242c9c515c822412debe089a629266758b2936b](https://github.com/eobversion1/whats-on-today-ie/commit/3242c9c515c822412debe089a629266758b2936b). If a later V370 publication must be reverted, revert its reviewed changes on a new branch from current main, preserve subsequent source restrictions and fixes, run the [guarded release procedure](../../deploy/README.md) with a fresh schedule and verify the restored reader, worker, saved IDs and public checksum. Avoid resetting main or publishing a historical schedule.

## Owner-directed consolidation decision — 16 December 2026

The owner subsequently requested consolidation and deployment of the existing V370 candidate, followed by a stop to discretionary development. This supersedes the earlier hold recommendation **only for the two explicitly recorded source-evidence limitations**: the incomplete historical Greats provider response at the V368 revision, and the two NFL fixtures without confirmed Irish transmission evidence. The original failed checks and their evidence above remain part of the permanent record; they are not reclassified as passed. Neither was identified as a V370 reader regression in the comparative assessment. No invented transmission, relaxed parser, false freshness claim, source permission change, or weakened automated publication gate is authorised.

The candidate's standard CI and paired performance comparison passed in run 49799759080. The release is authorised for consolidation with these known limitations, subject to the existing main-branch production validation, fresh schedule build and deployment checksum checks. Do not claim production success until those checks complete. Preserve rollback to V369 (3242c9c515c822412debe089a629266758b2936b). Freeze discretionary feature, editorial and performance development after this release; normal automated refresh and necessary defect remediation remain permitted. The earlier assessment is a historical pre-release record, not a claim that the release is already live.
