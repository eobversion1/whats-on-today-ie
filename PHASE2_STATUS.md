# Phase 2 status — Version 40

Baseline: Version 39, 743cc83576fed31ff877947db248d13192bf1fe4 (tests and deployment passed).

## Completed in this change
- Connect already-enabled Film Calendar discovery to a local, identity-deduplicated film review queue. Only aggregate counts enter public data. Regional dates are not subscription premieres. No extra network requests, credentials, or API expenditure.
- Preserve TV episode review queue separately. No automatic promotion of candidates.
- Add broadcaster-announced RTÉ Sport Awards hosts (RTÉ announcement dated 2 December 2026). Existing schedule time and verification timestamp unchanged.
- Regression test for local film queue, exact Irish confirmation matching, and public data isolation.

## Remaining roadmap
- 40: Automated platform-specific Irish subscription premiere confirmation remains open. TMDB non-commercial API can support availability discovery, but current availability is not proof of release-day availability; rights/date evidence still required.
- 41: Permanent RTÉ Gold and priority radio schedule source remains open. RTÉ Gold official player exists; no authorised dated programme feed established here. Do not equate live stream with schedule access.
- 42: Independent fixture verification needs reliable fixture and broadcaster evidence; manual corrections are not permanent coverage.
- 43: Seasonal programming: RTÉ's 30 Nov and 2 Dec announcements identify relevant Christmas specials; confirm dates, times and channels before publishing as timed listings.
- 44: Awards hosts added; broader verified metadata coverage remains incomplete.
- 45: Viewing clashes and verified catch-up availability.
- 46: Exceptional forthcoming events and advance announcements.
- 47: Cross-source completeness and accuracy review.
- 48: Loading and performance optimisation.
- 49: Editorial calibration.
- 50: Stable milestone following substantive completion and regression/deployment verification, not merely incrementing version numbers.

Research references: https://filmcalendar.app/ ; https://developer.themoviedb.org/docs/faq ; https://www.rte.ie/radio/gold/ ; https://about.rte.ie/2026/12/02/christmas-crackers-on-rte-cant-wait/ ; https://about.rte.ie/2026/11/30/rte-delivers-blockbuster-movies-unmissable-music-and-festive-favourites-as-homes-across-ireland-cant-wait-this-christmas/ .
