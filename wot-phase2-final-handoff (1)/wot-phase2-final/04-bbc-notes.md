# What's On Today Ireland — Phase 2, increment 4: BBC RMS offline adapter

Prepared 11 December 2026 against the reconstructed repository baseline `3b2379c2e74ff305003bca7051097c9bf7cebdc6`. This archive supersedes increments 1–3 and contains four sequential patches and implementation notes. No GitHub writes, live BBC requests, credentials, or deployment were required.

## Delivered

- `guide/bbc_rms.py`: offline parser for the two tested service IDs `bbc_radio_three` and `bbc_radio_three_unwind`, mapped to the existing `bbc-radio-3` and `bbc-radio-3-unwind` registry IDs. Validates broadcast identity, station, explicit offset timestamps, top-level duration and requested-day overlap. Preserves boundary broadcasts, distinct repeat airings, optional titles and descriptions, content URN, container ID and provider image template. Deduplicates adjacent-date copies and rejects conflicting same-station/start records. Coverage reports missing and overlapping seconds across Irish civil days, including 23- and 25-hour DST days.
- Optional nested playable metadata is separated from broadcast timing and broadcast service. Null playable items do not suppress a programme. A nested release date or availability window is not evidence of Irish streaming rights. No playback links or downloadable media are retained. No image fetch is implemented. No provider text or raw payloads are bundled in the archive.
- `supported_day` checks the observed inclusive -30/+7 day request window. The caller supplies the reference date. It does not retrieve schedules or promise coverage. The payload has no explicit requested-day field; bounded date checks and coverage reporting help identify invalid responses, but a partly matching response still requires separate freshness/coverage validation in a future authorised fetcher.
- All rows are explicitly `publicationEligible=false`, `status=unverified`, `market=unverified`, and `access=unverified`. The source is not registered in the production refresh or public allowlist. No toggle exists to enable it. Extend the existing shared publication smoke test to cover BBC rows, nested corroboration and nested alternatives.
- `tests/test_bbc_rms.py`: 18 new synthetic regression tests. Existing publication validation is preserved. `DATA_SOURCES.md` records observed limits and unresolved rights.

## Evidence

The two local saved samples were actually parsed, without fetching their source again. Radio 3: 12 broadcasts, 7 without playable items, one mismatch between broadcast and playback duration. Radio 3 Unwind: 11 broadcasts, 1 without a playable item, one programme originally associated with a different BBC service. Both cover 25 continuous hours including adjacent-day boundary programming and both report zero gaps and overlaps for 11 December 2026. All 23 retained broadcast records remain offline-only. This is sample validation, not live API or rights verification.

83 Python tests and 12 JavaScript tests passed (95 total), along with syntax checks and the streaming, TMDB and restricted-source synthetic publication smoke scripts. The four patches were applied sequentially to a clean local reconstruction of the original baseline and the tests repeated successfully. Local Python 3.13 and Node 22 differ from the repository's CI configuration; production and browser testing remain pending. Logs are aggregate and synthetic only.

## Apply to a development branch

Use the latest cumulative archive. If earlier increments are already installed, do not reapply them. If HEAD differs from the original baseline, inspect any targeted conflicts. Do not merge automatically.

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

Earlier notes retain the TVmaze discovery activation, TMDB rotated credential/logo/opt-in requirements, Sky mapping decisions and publication-policy safeguards. BBC automated access, caching, artwork use and public display permissions have not been established. Do not activate production ingestion or publish restricted schedules. Even if authorised, implement a separately reviewed fetcher and appropriate source health/rights validation. Radio 3 Unwind remains distinct from Radio 3; other BBC stations have not been tested or mapped here. Do not assume domestic BBC playback availability in Ireland. Continue with existing lawful listings and station reference links until the rights dependency is resolved.

## Next

Implement the Film Release Calendar ICS parser using the saved Irish feed, with exact TMDB identity, all-day release dates, provider uncertainty and no public activation pending permission. Then work on sports classification, refresh quality gates, personalisation and editorial presentation. No additional registrations or spending are required for these offline tasks.
