# Public coverage · current operating policy

See the [final coverage review](#coverage-review-for-the-final-programme) and live Source health for current evidence. Earlier pilot notes below are historical. The authorised public Sky EPG and BBC radio schedules supersede several launch limitations. Dedicated Virgin and private fixture integrations remain separate.

## Dated coverage and edition identity · 13 December 2026

The public reader, weekly planner and release digest distinguish current complete service-day checks, failed and deferred checks, expired or unverified evidence, and known services without a dated check. The denominator is the union of services recorded in the snapshot's channelChecks map, not all Irish channels or providers. A successful empty check applies only to its checked service and day. Sparse or absent listings beyond the checked horizon do not establish that nothing is available. These coverage labels do not change editorial eligibility, source permissions or the data refresh budget.

The V311 artifact checked at 13:56:10 UTC contained 11,415 listings, 9,175 fresh network-backed rows, 112 stale rows and nine potential conflicts. There were 66 recorded channel checks per day through 19 December and none from 20–26 December; 19 December contained 1,297 rows, 20 December just 10. These are historical observations from the inspected artifact, not current live guarantees.

The hosted edition now publishes build-provenance.json. The offline HTML embeds buildIdentity (source commit, workflow run/attempt, generation and source-check timestamps, policy and schedule SHA-256). The external manifest and rolling release notes carry the HTML SHA-256. The rolling release tag may still point to its original creation commit; use the manifest and release notes for actual build identity. Verify the downloadable bytes against the checksum rather than treating the tag as provenance.

## V313 reconciliation review diagnostics

The V312 production artifact checked at 14:24:48 UTC had nine potential same-channel simultaneous starts. Six showed different structured season numbers; three lacked a shared structured episode/event identifier or another decisive conflict signal. The aggregate diagnostic now distinguishes season, episode, event, release-year and confirmed-end disagreements, shared identity requiring review, and insufficient identity evidence. Each remaining slot has exactly one reason, in that precedence order. A season-number mismatch may represent different numbering conventions rather than a different programme. Reusable series/programme IDs alone never establish an episode match. The counts neither confirm errors nor authorise deletions. The existing reconciliation and editorial logic remain unchanged.

The public validator accepts only the closed reason-code set and nonnegative integer counts that sum to the existing start-conflict total. No source titles, identifiers or raw payloads are added to diagnostics. Older snapshots may omit the extension.

## V314 source resilience

A provider pause or exhausted bounded request budget is a deferral, not a new source check. The cache keeps the last genuine failure and its original attempt/success timestamps when another check cannot be made. A still-current successful cache unit remains usable within its existing TTL; a cache unit beyond that TTL is marked deferred, without extending verification. Reassigned source/date keys cannot inherit another unit's rows. Recovery clears the deferral marker. No request budgets, cadence, source permissions or identity checks are expanded.

Sky Cinema Family's seven failed service-day checks in the 13–19 December V312 artifact were identity failures, not ordinary empty schedules. Do not repair them by accepting an unverified replacement service. Obtain positive directory/service identity evidence within the existing authorisation first.

# Pilot coverage

The source health view reports the actual checks, dates, source counts and known gaps for the deployed snapshot. The registry includes more channels and competitions than any active feed supplies.

- **Irish linear TV**. The private Virgin Media integration covers Virgin Media One, Two, Three and Four for eight dated days in the launch probe. TVmaze Ireland provides some RTÉ One and TG4 programmes. The December 11 edition includes all three individually verified flagship RTÉ One bulletins. Durable daily bulletin coverage and wider TG4 and RTÉ coverage require an authorised EPG.
- **UK linear TV**. TVmaze episodic coverage includes 5 News and selected BBC, ITV, Channel 4, Channel 5 and subscription entries. The Christmas pilot also records individually checked UTV soap transmissions and a BBC One NI bulletin on December 11. These stations remain provider-dependent or subscription channels in Ireland. BBC, ITV, Channel 4 and Channel 5 direct guides are excluded from automated extraction.
- **Films and documentaries**. Title-exact editorial data and genre metadata drive discovery. Film transmission coverage remains substantially narrower than the requested channel registry until an authorised film-channel EPG is available.
- **Sport**. Dated rugby and selected team fixtures come from TheSportsDB. Jolpica supplies Formula 1 race times. League Pass is shown for supported NBA fixtures where Irish rights evidence exists. Six launch-week rugby broadcasts were cross-checked against the Irish Premier Sports schedule. The December 15 Steelers broadcast includes Sky Sports NFL and Main Event, with separate coverage and kickoff instants. Other fixture times can appear with viewing access unverified. Coverage of wrestling, boxing, football, GAA and other events is incomplete.
- **Streaming**. The Ireland-scoped TVmaze web source and optional verified announcements are supported. A successful empty check applies to that feed and date. Full daily checks of major providers have yet to be established.
- **Radio**. The view and optional source-backed entries are supported. RNZ Concert supplies selected programmes automatically using licensed XML. BBC Radio 3 Unwind has individually checked December 11 listings and priority support in the XMLTV importer. UK online availability is marked unverified.
- **Schedule changes and guests**. Original and local dates, statuses, guests, rights links and alternate broadcasts are supported in the model. Availability of these fields depends on documented feeds and announcements.

The source investigation and paid feed options are in [DATA_SOURCES.md](DATA_SOURCES.md).

## Current supported public adapters and remaining gaps (Version 68 audit)

The pilot description above is historical. The public workflow now explicitly enables the owner-authorised Sky EPG, BBC Radio 3 schedules and Virgin fallback adapters, subject to identity, complete-day, source-policy and request-budget checks. This configuration is not proof every channel/date actually succeeded; consult Source Health for that snapshot. RTÉ Gold has dated manual supplements, not a standing automated full schedule. Gold Radio, RTÉ Radio 1, Lyric FM and Sky Sports Darts are included in weekly prioritisation of existing supported services. BBC Radio 3/Unwind programme schedules are distinct from Irish playback entitlement. TVmaze Irish web episodes are not a comprehensive Irish streaming release calendar; global/GB candidates and Film Calendar digital dates are non-publishable until independently confirmed. Darts, rugby and premium wrestling supplements are individually dated checks, not continuous independent event verification. Guest, performer and catch-up fields are sparse and require explicit evidence. No new source permissions or paid integrations established. Direct published-site inspection remains unavailable in the development environment.

Version 70 stability candidate preserves this coverage assessment. Release validation now includes a browser gate for code pushes; routine scheduled refreshes retain existing validation, permissions, budget and cadence. Coverage gaps are not resolved by the stability milestone.

## Version 75 field check

The live Pages overview was inspected on 12 December 2026 in desktop and mobile Chromium. BBC Radio 3, Unwind and Gold Radio UK had complete service checks for 12–18 December in the inspected snapshot. RTÉ Gold and Christmas FM remain dated supplements. A programme selection does not imply a full station schedule or listening entitlement. Official fixtures and Irish broadcaster checks are separate. Streaming counts require positive new-release evidence. New Year coverage depends on dated listings entering the rolling window.

Version 80 audits schedule coverage at build time. Incomplete channel checks include failed and deferred units. A simultaneous start may reflect alternate titles for the same broadcast. Overlap checks use confirmed ends only. Warnings require review and do not remove broadcasts. Individual guest checks can expire before airtime. Programme dates, episode identities and region still govern the listings.

## Coverage review for the final programme

Snapshot taken 12 December 2026 at 18:23:29 UTC. Counts below include dated records from the 12th onward, including repeats, simulcasts and announcements. They measure available evidence only.

- The 12th had 66 dated service checks. Sky Cinema Family failed on the 12th and 13th and TNT Sports 1 failed on the 12th. Some older slots remained. RTÉ One, RTÉ2, TG4, Virgin Media, BBC NI, BBC Four, ITV, Channel 4, 5, Film4, Talking Pictures and Sky Arts had service checks. Documentary discovery depends on the existing outlets. A check cannot establish universal coverage.
- All three flagship RTÉ bulletins, Prime Time, the six tracked soaps, The Late Late Show, Graham Norton and Saturday Night Live appeared at least once. No title match for Maher, The Daily Show or Last Week Tonight establishes neither cancellation nor a missed transmission. Check first-run evidence separately. The existing diagnostic now includes preferred soap outlets, Prime Time, flagship television and configured team groups.
- Live-event rows included eight Champions Cup, four URC, one Challenge Cup, four WWE, two AEW, two darts and two NFL listings. Provider live labels included ten NBA, eleven NFL, 39 snooker and 28 darts listings. These are transmissions, not independent fixture counts. NOW Ireland's 12 December listings supported Premier Sports 1 coverage of Leinster–Sale at 17:15 and Bristol–Munster at 19:45. Those are coverage times. An inconsistent darts channel label cannot establish a second outlet.
- Radio 3 had 83 rows over seven dates, Unwind 70 over seven, Lyric 58 over eight, UK Gold 54 over seven, RTÉ Gold 21 over five, Christmas FM seven over two and Classics none. A single verified future special can account for a whole date here.
- Of five streaming entries across the snapshot, four dated the 11th and one dated the 24th. No eligible release for the 12th was implied by global or British candidate counts.

### Disputed listings

The ITV Tonight subtitle, calendar date, episode URL and complete slot agree. TVmaze's season denotes the year, Sky's the numbered series. Retain both. The Meg had overlapping BBC One NI revisions at 23:20 and 23:30 with the same service, event, programme and duration. Prefer the fresher adjacent service-day evidence (23:20 in this replay). Keep old keys and timestamps. Leave four warnings visible pending stronger evidence.

- Traffic Cops has series 13 episode 35 versus 17.
- Darbar Festival has a numbered episode versus a year-labelled edition with no exact episode match.
- 24 Hours in Police Custody has incompatible series and episode information.
- The Dyers’ Caravan Park has series two versus a series one special, with a similar subtitle.

The existing 36-hour corrections are specific to their disputed pairs. Timing, truncated titles or a generic rugby strand alone cannot safely replace a dated check. They lapse automatically.

## Version 200 audit · 13 December 2026

Frozen public snapshot at 01:18:43 UTC, covering dates from 12 to 26 December. The 11,390 listings include 9,895 fresh network-backed records at build time. There were 78 older rows. Verification expires independently of the display date. Counts include repeats and have different denominators from the per-date service checks.

- **TV**. Of 101 registered outlets across media, 66 had planned channel checks on the 13th and 65 completed. RTÉ One, RTÉ2, RTÉ News, TG4, Virgin Media One through Four, BBC One and Two NI, BBC Four, ITV1, UTV, Channel 4, 5, Film4, Talking Pictures, Sky Arts, Sky Atlantic and seven Sky Cinema channels completed. Sky Cinema Family failed despite 13 retained records. Seven upcoming Family checks failed across 13–19 December. Recheck that service's day completeness and identity at the next authorised run. A separate unsupported adapter says nothing about another feed's coverage.
- **Unresolved starts**. Keep the four disputed episode pairs above separate. On 19 December, two Premier Sports 1 rugby slots at 17:15 and 19:30 have truncated provider titles alongside named matches. RTÉ Sport Awards at 20:05 has differing title and end evidence. Compare later programme IDs, participants, editions and explicit end times before merging. All seven warnings remain. No overlapping confirmed starts or fixture-time conflicts were reported.
- **Sport**. Across the snapshot, live-event records include eight Champions Cup, four URC, one Challenge Cup, four WWE, two AEW, two darts and two NFL rows. Provider live labels, including NBA and snooker, have a different evidence level. Check a dated broadcaster schedule and Irish rights before upgrading a fixture. TheSportsDB was unsupported and the Jolpica check was empty.
- **Listening**. BBC Radio 3 had 94 rows and Radio 3 Unwind 80, RTÉ Lyric FM 67 and Gold Radio UK 63. RTÉ Gold had 21 and Christmas FM seven, including dated supplements. No dated Christmas FM Classics grid was established. Obtain a permitted dated station schedule before extending those checks. UK schedules do not establish Irish playback.
- **Streaming**. One supported Irish release, Emily in Paris on Netflix on 24 December. No confirmed new release on the 13th. Disney+, Prime Video, Apple TV, HBO Max, NOW, Paramount+, MUBI, RTÉ Player, TG4 Player and Virgin Media Play remain incomplete. Require date, Irish territory, release type and service evidence. Do not promote foreign discovery results or transactional dates.
- **Metadata**. TMDB was disabled. Activation requires owner approval, the approved attribution asset and a credential in the existing secret store. The local editorial catalogue is selective. An undated title cannot unambiguously distinguish every remake. Check explicit years and identifiers before adding further credits.

Only 13 dated rows were available for Christmas Day. A date-only RTÉ Gold announcement can still be useful, with no inferred start or end. The absence of a full schedule is displayed separately.

## Version 290 evidence audit
The actual Version 200 public snapshot at 01:51:08Z on 13 December had 66 planned checks and 65 complete per date 13–19 December. Only one supported Irish streaming release remained (24 December); global candidates were not published. No new permissions or sources were assumed. The EPG failure taxonomy distinguishes a gap, overlap and service identity mismatch while keeping the full-day completeness gate. Failed units retain their original verified timestamps and rotate fairly within their existing priority tier. Further streaming, metadata and unsupported station coverage requires authorised, territory-specific sources or owner decisions. No claim of comprehensive coverage.

## Version 300

The comparison snapshot was built on 13 December 2026 at 02:45:44 UTC. It had 11,390 listings, including 9,837 fresh network-backed rows at build time and 77 older rows. Counts change as evidence ages. A complete channel check covers a particular civil date. A partial source, a failed channel check, an expired row and a deferred check have different meanings.

| Irish dates | Complete | Failed | Partial or deferred channel checks | Scope |
|---|---:|---:|---:|---|
| 13–19 December, each day | 65 | 1 | 0 | 455 of 462 planned checks completed across seven dates |
| 20–26 December | — | — | — | No full channel matrix in this snapshot. Individual dates, fixtures and announcements still appear. |

The Sky source was partial. For all seven dates the authorised directory failed the identity check for Irish service 4018, expected Sky Family HD. The diagnostic covers a missing or changed identity. It does not establish a replacement. Do not substitute Sky Cinema Christmas, change the ID by inference or renew the timestamps on retained rows. Recheck against the next authorised directory in the normal refresh. TNT Sports 1 had recovered by the 13th. Virgin's separate fallback, private XMLTV and the unsupported sports adapter are outside these checks. Unauthorised sources are outside the public pipeline. An empty successful query is distinct from a failed check.

All seven start conflicts remain visible. Traffic Cops and 24 Hours in Police Custody lack compatible episode evidence across sources. Darbar Festival and The Dyers’ Caravan Park also disagree on series or edition. On the 19th, Premier Sports 1 at 17:15 and 19:30 has matching intervals but truncated URC names without two verified teams. RTÉ One at 20:05 has two Sport Awards labels and only one reported finish. No inferred merges, invented ends, overlapping-start errors, fixture-time conflicts or release-evidence gaps were introduced.

| Radio service | Timed rows from 13 December | Additional date-only rows | Evidence |
|---|---:|---:|---|
| BBC Radio 3 | 83 | 0 | Seven complete checks |
| BBC Radio 3 Unwind | 70 | 0 | Separate service and seven complete checks |
| Gold Radio UK | 54 | 0 | Seven complete checks |
| RTÉ Lyric FM | 56 | 2 | Seven complete checks plus selected announcements |
| RTÉ Gold | 9 | 2 | Selected evidence only, no complete grid |
| Christmas FM | 4 | 0 | Selected evidence on the 13th only |

The previous official RTÉ Gold access restriction still bounds this review. A Christmas FM Classics stream supplies no dated schedule. No assumed weekday slots, stream-derived shows or new provider requests. See [Irish streaming checks](DATA_SOURCES.md#version-300).

## V316 editorial presentation

Operational coverage counts and routine failure caveats belong in Source Health and the release coverage section, not in daily recommendations or populated planner days. Preserve the full coverage calculation and all source-health evidence. Only dates with zero current dated channel checks receive the quiet editorial note “Limited schedule information for this date.” Empty editorial selections retain their evidence-aware wording. Search and filtered views do not show the editorial coverage note. Offline and actual refresh-error alerts are unchanged.
