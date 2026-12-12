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
