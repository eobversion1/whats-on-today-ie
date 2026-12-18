# V385 development and validation report

**18 December 2026 · Ireland · Hold for a fresh release check and explicit approval.** All changes are local. Production refreshes and deployment settings were left alone.

## What was tested

* Production V384 `ed0ddd0deacd020eb9ffde0ae53f18da44278332`, [run 50246696770](https://github.com/eobversion1/whats-on-today-ie/actions/runs/50246696770), 07:16:19 UTC. The public manifest matched the Git main revision, schedule and editorial ledger. Schedule SHA-256 `0fc016d5572da74441c535ea3b40a6eb5b7921f569fc85164292d16bd237405b`.
* Local candidate `c095330768d8cedcfdd0e32e030bb7cede863a04` on `v385-performance-stability`. The reader, layouts, preferences, rankings, cache, source permissions, TTLs, 100-request budget and workflows are unchanged. No film personalisation work or new dependencies.
* The comparison used the same Irish clock, 12:07:25 UTC. The local replay applied the dated reviews, five rechecked announcements and the 19 December service 4062 response to the captured schedule. Only checked rows received new evidence. Other provider diagnostics are inherited. This is a partial replay. A full production refresh and post-deployment checks remain outstanding. Replay SHA-256 `f4b1c56a6db4578000c37ef8a265849cdbae6b883e18426e7ffd8a0ffbd5e692`.

## The 17 incomplete checks

[17 December at 17:56](https://github.com/eobversion1/whats-on-today-ie/actions/runs/50119758887) used all 100 requests. The following 16 checks for 21 December were deferred. [The 22:08 run](https://github.com/eobversion1/whats-on-today-ie/actions/runs/50169447343) cleared all 16 using 21 requests in total. No source extension was needed.

| Group | Recovered services |
|---|---|
| TV | BBC News, Channel 4 NI, ITV2, ITV3, ITV4, UTV |
| Radio | BBC Radio 1, 2, 4 and 5 Live, Classic FM, LBC, RTÉ 2FM, RTÉ Raidió na Gaeltachta, talkSPORT, Times Radio |

**The 17th remains unresolved.** A repeat check of [Sky Cinema Greats / Favourites, 23 December](https://awk.epgsky.com/hawk/linear/schedule/20261223/4015) found zero gap and 600 seconds of overlap. Sky Cinema Preview runs 05:50–06:10 while Kindergarten Cop starts at 06:00. The next day passed. The validator still rejects the affected day. No shortening, deletion or invention of a broadcast.

**Separate new failure.** The [Irish lineup](https://awk.epgsky.com/hawk/linear/services/4104/50) and [dated schedule](https://whatsontvnow.ie/sky-cinema-thriller/2026-12-19) confirm Sky Bourne HD, 309, as the Thriller service. The parser accepts only broadcast, non-adult, HD, cinema group 6 in both fields, Ireland, exact name, number and SID 4062. It retains the original service key and access rules. The 18–20 December checks passed with 13, 12 and 12 intersecting broadcasts and no gaps or overlaps. The replay restored 11 stale Saturday starts and checked the overnight boundary row.

| December | 18 | 19 | 20 | 21 | 22 | 23 | 24 |
|---|---:|---:|---:|---:|---:|---:|---:|
| V384 complete out of 68 | 68 | 67 | 39 | 68 | 68 | 56 | 31 |
| Deferred | 0 | 0 | 29 | 0 | 0 | 11 | 37 |
| Failed | 0 | 1 | 0 | 0 | 0 | 1 | 0 |

The morning snapshot had 79 incomplete checks. The local replay has 78, including the 77 deferrals. The 17 reported checks belong to a different refresh. The operator report from `scripts/check_publication.py` lists individual outstanding service-days.

## Reconciliation and special events

The audit fell from **15 simultaneous starts to one**. Twelve pairs agreed on both boundaries. Two more had incorrect estimated finishes. [Channel 5](https://whatsontvnow.ie/channel-5/2026-12-24) corroborates 22:15 for All Creatures and [Channel 4](https://whatsontvnow.ie/channel-4/2026-12-24) corroborates 23:00 for The Last Leg. The episode descriptions or named guests match. Separately, [BBC One London](https://www.bbc.co.uk/schedules/p00fzl6p/2026/12/19) confirms Strictly S24 E25 at 18:45–21:10 instead of 18:30–21:05. Both exact numbered inputs are required. The NI transmission remains separate.

All 15 secondary records retain their IDs, source links, times, numbering and verification times in corroboration. The primary metadata stays intact. A changed input, competing slot, stale source or explicit repeat prevents consolidation. See the [dated reviews](../../guide/reconciliation_reviews.json) for each pair and reference. No confirmed overlaps, duplicate listing IDs, fixture timing errors or release evidence gaps were detected in the replay. On [TG4 at 20:00 on 22 December](https://whatsontvnow.ie/tg4/2026-12-22), the EPG and guide say Comhrá while TVmaze says 7 Lá. Keep both until corrected or independently resolved.

| Dated item | Finding and handling |
|---|---|
| [SmackDown](https://www.wheresthematch.com/live-wwe-on-tv/) | 19 December 01:00, [Netflix Ireland](https://www.netflix.com/ie/title/81788930). The preceding evening and civil date were checked. |
| [RTÉ Sport Awards](https://whatsontvnow.ie/rte-one/2026-12-19) | RTÉ One, 19 December 20:05–22:00, live TV. The original press page returned 403. The dated schedule confirms times and presenters. |
| [Collision](https://myaew.com/event-management/myaew.com/schedule.json) | 19 December 22:00, Best of Collision. Scheduled archive coverage stays out of live picks. |
| [Worlds End](https://www.allelitewrestling.com/news/aew-dynamite-collision-results-december-16-2026) | MyAEW lists the buy-in at 23:30 on 19 December. AEW confirms 19:00 ET, midnight Irish time on 20 December, for the main show. The replay caught and removed a proposed time label that broke live eligibility. The original live classification and date remain, with the preliminary time separately recorded. |
| [Raw](https://www.sescoops.com/article/wwe-raw-december-21-special-7-pm-et-start-time-washington-dc) | The announced 19:00 ET start on 21 December converts to midnight on 22 December. [Netflix Ireland](https://www.netflix.com/ie/title/81788927) lists the series. The generic guide still says 01:00. Recheck before airing. |

All five were reviewed on 18 December at 12:03:11 UTC. The 36-hour freshness window ends at 00:03:11 on 20 December. Worlds End therefore needs renewed evidence for ongoing coverage shortly after its start. Raw expires before airing. No end time or Irish playback entitlement was inferred.

## Overnight operation

There was a 7 h 19 min gap between the 22:08 and 05:28 checks. The three-hour cron did not guarantee delivery within the five-hour freshness limit. [05:28](https://github.com/eobversion1/whats-on-today-ie/actions/runs/50232415761) used 100 requests and deferred 174 units. [The 07:15 health check](https://github.com/eobversion1/whats-on-today-ie/actions/runs/50246656884) correctly detected the missing Sunday 12:30 and 19:00 darts sessions. The 07:16 recovery restored both. Stale rows fell from 2,108 to 893.

* The rollover ordering could put all cached tomorrow checks before the day-two Darts check. V385 moves one previously observed live championship unit behind today's jobs, ahead of tomorrow's interleaving. This can defer one other recheck under full load. Only a successful retrieval refreshes evidence.
* Recovery also exposed a false alarm. The ledger remembered the 19:30 Main Event join as the sole evening offer during the outage. With 19:00 coverage restored, both rendered stages grouped that join under the principal card. V385 recognises only the actual fresh alternative with matching programme ID and confirmed finish. The watchdog verifies the old outlet, source, start, end and stage. Absent, stale, moved or wrong-channel alternatives still alert. The ledger format is unchanged.
* The actual V384 ledger reproduced that false alarm. The candidate replay retained the expected protected transmissions with no missing-stage alert. Platform scheduling delays, future source failures and time-based expiry remain possible.

## Performance

All reader assets matched production byte for byte. The reader last changed in V381. Schedule volume varied from 10,253 to 11,715 listings across the five V384 builds reviewed. A single public gzip download measured 1,182,347 bytes, 529 ms to first byte and 627 ms total from this environment. It gives no historical trend. The V384 page and worker validate a large, revalidated schedule. Neither the network nor a particular code path was established as the cause of the reported slight increase. No reader optimisation was justified.

Chromium 156.0.8078.79, Playwright 1.56.0, loopback HTTP, no throttling, Dublin clock, viewport height 844, mobile touch emulation at 390. The repository's `tests/v370_benchmark.py` sampler alternated order per pair, used fresh browser contexts and measured until the populated, non-busy timeline had two animation frames. Warm reloads required a controlling worker and a cached schedule. Each section measurement includes synchronous handling and a paint opportunity.

**Median milliseconds, V384 to V385.** The control used the exact 07:16 publication in both readers, 15 pairs per viewport. The replay used the captured V384 schedule and V385 candidate schedule at the same 12:07:25 clock, seven additional pairs per viewport. The local payload fell from 9,711,896 to 9,708,710 bytes, with 10,931 to 10,916 listings.

| Viewport and action | Identical data | Candidate replay | Replay change |
|---|---:|---:|---:|
| Desktop cold | 1121.5 → 1139.0 | 1109.4 → 1089.6 | −19.8 |
| Desktop warm | 942.6 → 901.0 | 869.8 → 874.3 | +4.5 |
| Desktop date | 103.7 → 107.7 | 105.2 → 106.9 | +1.7 |
| Desktop Films | 119.3 → 114.4 | 117.9 → 113.9 | −4.0 |
| Desktop All Listings | 426.1 → 428.0 | 434.9 → 419.9 | −15.0 |
| Mobile cold | 1137.3 → 1140.0 | 1158.6 → 1143.6 | −15.0 |
| Mobile warm | 884.3 → 874.2 | 888.4 → 844.3 | −44.1 |
| Mobile date | 98.8 → 99.5 | 105.1 → 100.1 | −5.0 |
| Mobile Films | 99.8 → 104.2 | 117.2 → 112.0 | −5.2 |
| Mobile All Listings | 459.9 → 452.1 | 472.5 → 389.8 | −82.7 |

No consistent slowdown was detected. The identical-data desktop cold maximum reached 2,401.6 ms on the candidate versus 1,524.3 ms on V384, with other local work running. In the separate replay the corresponding maxima were 1,188.8 and 1,321.7 ms. [Raw samples](measurements.json) include exact two-sided paired sign-flip tests on mean differences. All replay p-values were at least 0.28. Small samples and local browser emulation cannot establish equivalence, real-device latency or a production speedup.

## Regression audit

* Python 3.12.14 and Node 24.22.3 passed all ten normal CI commands from [Development and testing](../../README.md#development-and-testing). There were 280 Python tests, 211 logic tests, 10 service-worker tests, 56 simulated refresh cycles, syntax checks, three publication smoke suites and two browser suites. Historical branch-specific Actions jobs were outside this run. The new cases failed against the earlier behavior before the fixes.
* Built and validated public Pages and portable HTML locally. The seven-day gate passed at 1280 and 390 pixels with workers blocked and enabled, including a controlled reload. The same 54 protected requirements and the same headlines survived across 18–24 December. Comparing both versions using the repository's `read_week` and `compare` helpers found identical desktop and mobile results. All 9,349 non-streaming rows in that week appeared exactly once per source ID in All Listings per viewport. The only removals were the 15 reviewed secondary IDs. Magazine and timeline lost no selections. Saturday gained The Bourne Supremacy and The Bourne Ultimatum through restored evidence. Existing selections kept their order.
* Explicit checks covered RTÉ and Channel 5 bulletins, original-outlet soaps, The One Show, no routine soap headlines, distinct live darts, replays, wrestling, film deduplication, radio, streaming, preference overrides, elapsed states, search, 7/14-day planning, details, watchlist, import/export, access settings, offline recovery and invalid/older schedule refusal. Source-backed migration checks passed at 360, 393 and 768 pixels. Switching the clock across both weekend midnights with the browser in Los Angeles exercised the Irish date, refresh request and overnight cards at both main widths. A saved secondary Strictly ID opened the 18:45 BBC One slot.
* Additional dated expectations from 16 December produced six advisories on V384 and five on the replay. Collision cleared. Strictly moved as confirmed above. Sunday BBC Four's Alan Yentob tribute at 20:00 and 5 News Weekend at 18:20 were stale in the snapshot. Separate authorised full-day probes passed for [BBC Four](https://www.bbc.co.uk/schedules/p00fzl6b/2026/12/20), [Channel 5](https://whatsontvnow.ie/channel-5/2026-12-20) and Darts. No backdating of those deferred checks. Channel 5's supplementary 19:25 time differs. Preserve the existing daily bulletin preference and source visibility.
* Two NFL expectations remain unverified for the Irish guide. [Sky's schedule](https://www.skysports.com/watch/nfl-on-sky) lists Jaguars–Texans on Sky Sports+ at 18:00 on Sunday while the received linear feed carries Ravens–Steelers. A separate Irish stream and finish were not established. Bears–Bills at 01:20 was absent from the checked Sky schedule. Neither fixture was invented or substituted.

## Release decision and rollback

**Hold deployment.** The local tests passed and no new editorial or functional loss was observed. Production still needs a fresh, accepted snapshot and a healthy independent check. Review the [78 incomplete service-days](incomplete-checks.csv), the Greats overlap, TG4 disagreement, weekend source recovery and time-sensitive events against that build. Confirm both darts sessions, renewed Fair City evidence and the genuine original soap outlets. Repeat the publication, browser and ledger checks on the actual candidate. Keep routine refreshes independent. Obtain explicit owner approval before any production action. After an approved deployment, verify the live checksum, ledger and rendered editions.

The changes are isolated on the local branch. Discarding the candidate leaves V384 intact. To reverse the implementation on a branch containing these commits, revert `c095330` and rerun the gates. For an approved production rollback follow [deployment operations](../../deploy/README.md) using the known V384 code and a freshly validated schedule. Do not publish this partial replay or restore stale timestamps.
