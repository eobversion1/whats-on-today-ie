# What's On Today Ireland — Phase 2, increment 5: Film Release Calendar

Prepared 11 December 2026 against the reconstructed original repository baseline `3b2379c2e74ff305003bca7051097c9bf7cebdc6`. This cumulative archive supersedes increments 1–4. It contains five sequential patches, implementation notes and aggregate/synthetic verification logs. No GitHub writes, deployments, live source calls, or credentials were used for this increment.

## Delivered

- `guide/film_calendar.py`: offline parser for the observed Irish Film Calendar ICS format. Validates the Irish calendar label, UID, film ID in the Irish detail URL, date-only DTSTART, timestamp, release type, and optional status. Handles UTF-8 line folding (including split codepoints), escaped calendar text, explicit single-day end dates and exact duplicate UIDs; rejects conflicting duplicates, recurring events, time-based dates, unsupported components and mismatched regions/identities. This is intentionally a parser for the sampled subset, not a general iCalendar implementation.
- Separate theatrical, digital and combined releases. A digital review window excludes theatrical-only events; unknown providers remain unknown. The parser reads the first description line for an explicitly named supported streaming provider but does not retain descriptions, cast, artwork or marketing copy. Date-only records never acquire a fabricated midnight broadcast time. Calendar timestamps are source metadata, not independent freshness checks.
- Exact integer `tmdbId` and `mediaType=movie` match the existing enrichment model, but the candidates themselves remain unverified and ineligible for TMDB production enrichment. Once independently verified and legally eligible, a separately prepared listing can use those IDs. No automatic promotion or merging into public schedules is implemented.
- `tests/test_film_calendar.py`: 19 synthetic tests. The shared publication smoke test now checks rejection of calendar data at top level and in nested alternatives/corroboration. `DATA_SOURCES.md` records limitations and the production exclusion.

## Actual sample and test evidence

The saved `film-calendar-IE.ics` was parsed locally: 225 unique event UIDs, 220 distinct TMDB IDs, 183 theatrical-only, 39 digital-only, three combined. The date range is 18 September 2026–1 December 2027. Nine digital-capable events are dated 11 December or later (eight strictly later); six are labelled Netflix and three have no known provider. This is not a comprehensive Irish streaming release list and is not independent confirmation of availability. Every record is blocked from public publication. The raw sample and parsed catalogue are not included.

102 Python and 12 JavaScript tests passed (114 total). Syntax checks and streaming, TMDB and restricted-source publication smoke checks passed. All five patches were applied sequentially to a clean reconstructed baseline and the tests repeated successfully. Local Python and Node versions are recorded in the verification log; production CI and browser checks remain pending.

## Apply on a development branch

Use this latest cumulative package. If earlier increments are already present, skip their patches. Check the current HEAD against the baseline and resolve conflicts deliberately; do not merge automatically.

```sh
for p in /path/to/patches/0*.patch; do
  git apply --check "$p" || exit 1
  git apply "$p" || exit 1
done
python -m unittest discover -s tests -v
node tests/logic.test.mjs
node --check site/app.js
node --check scripts/github_edition.mjs
python tests/streaming_publication_smoke.py
python tests/tmdb_publication_smoke.py
python tests/sky_publication_smoke.py
git diff --check
```

## Outstanding dependencies

Film Calendar automated retrieval, caching and redistribution rights have not been established. The digital-filtered endpoint has not been tested. There is no live job or activation toggle; do not publish or commit raw calendars or unverified candidates. A calendar's named provider is not proof of subscription access, and a generic digital release could be rental or purchase. Independent Irish platform/date evidence and authorised source handling remain required. Do not equate release date with original film year. Earlier notes preserve the Sky/BBC permissions blockers and TMDB logo/rotated credential/opt-in requirements. No additional account or paid API is needed for this offline increment.

## Next

Implement advanced sports broadcast classification using synthetic fixtures and the existing saved samples, without activating restricted providers. Then improve refresh quality gates, private personalisation, and editorial presentation.
