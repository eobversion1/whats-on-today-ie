# What's On Today Ireland — Phase 2, increment 2: TMDB enrichment

Prepared locally in ChatGPT, 11 December 2026. No Codex session, GitHub write, secret access, external API request, or production deployment occurred. This cumulative package includes the previous TVmaze patch; apply increment 1 first only if it is not already applied. Baseline: repository `eobversion1/whats-on-today-ie`, commit `3b2379c2e74ff305003bca7051097c9bf7cebdc6` (local reconstruction verified in increment 1). Both patches applied sequentially to a fresh exported baseline and the tests passed.

## Implementation

- `guide/tmdb.py`: optional standard-library client, fixed HTTPS API routes, bearer authorization, redirects denied, response size cap, 24-request and soft 60-second per-refresh budget, stops batch on authentication, throttling or network errors. Sanitised error diagnostics; raw response and token never intentionally stored. Cache of selected metadata only, shared across repeated listings; seven-day positive TTL, one-day no-match TTL, retention up to 30 days, cap 1,500 identities. Retained metadata retains original `checkedAt`. No recurring model calls.
- Conservative identity resolution: explicit TMDB ID or IMDb ID with title and supplied original-year cross-check, or unique exact title and independently supplied original release year. Unknown year/title-only films, ambiguous matches and mismatched remakes remain unchanged. TVmaze series carry original premiere date and IMDb ID; verified announcements may supply `mediaType`, `releaseYear`, `tmdbId` and `imdbId`. These must be independently sourced. No release date, broadcast date, rights, availability, or schedule status is inferred from metadata.
- Fields: TMDB entity URL, year, movie runtime, directors, up to five cast members, genres, rating/vote count, validated poster path, match method and metadata timestamp. No spoiler synopsis or episode metadata imported; no artwork displayed yet. TV series ratings are not episode ratings.
- Optional metadata integration into existing refresh, source-health diagnostics, details and deterministic editorial scoring. TMDB and TVmaze ratings are distinct. Metadata alone does not establish a broadcast or Irish streaming release.
- Public Actions workflow separates tests and build from the credential-bearing refresh step; persistent metadata cache is separate from site assets. Existing scheduling retained.
- Public and portable builds require an attribution PNG whenever TMDB metadata is present. Credits notice and logo support, including inline PNG in the portable edition. Tests use a synthetic stand-in, not an actual approved logo. The local PNG signature check does **not** establish that the image is an approved TMDB logo; the owner/integrator must obtain one from the official logos page. No third-party image is bundled.

## Activation — not enabled by default

1. Review the current accepted developer terms and attribution requirements: https://developer.themoviedb.org/docs/faq and https://www.themoviedb.org/about/logos-attribution . The official logo page was inaccessible from this session; no logo was downloaded. Add the unmodified approved PNG to `site/tmdb-logo.png` before enabling. Do not substitute the guide icon or synthetic fixture.
2. If not already done, rotate the previously exposed TMDB credential and replace GitHub Actions secret `TMDB_READ_ACCESS_TOKEN`. Never paste it into ChatGPT, logs or code. https://github.com/eobversion1/whats-on-today-ie/settings/secrets/actions
3. Set repository Actions variable `TMDB_METADATA_ENABLED=1` only after terms/branding and credential review. The feature stays off when unset, missing a logo, or missing a credential. For a local runner, set the corresponding environment variables securely. No new registration or purchase is required.
4. Review the two patches on a development branch. Run the tests below, then one bounded live refresh only when enabled and appropriate. Confirm actual API response status, metadata counts, correct entity matches, credits/logo and browser rendering. Do not merge or deploy without agreed approval. If there are no eligible film records, do not relax identity checks merely to increase the count. Wider TV coverage still depends on permitted sources.

## Integration commands

Run in the existing repository. If increment 1 is already installed, skip its apply steps. If HEAD differs from the baseline, check the relevant conflicts rather than repeating discovery.

```sh
git apply --check /path/to/01-tvmaze-discovery.patch
git apply /path/to/01-tvmaze-discovery.patch
git apply --check /path/to/02-tmdb-enrichment.patch
git apply /path/to/02-tmdb-enrichment.patch
python -m unittest discover -s tests -v
node tests/logic.test.mjs
node --check site/app.js
node --check scripts/github_edition.mjs
python tests/streaming_publication_smoke.py
python tests/tmdb_publication_smoke.py
git diff --check
```

## Evidence and limits

44 Python tests (29 from increment 1 plus 15 new) and 12 JavaScript tests (11 from increment 1 plus one new) passed. Both local synthetic publication smoke scripts passed, including absence-of-logo rejection, ordinary publication without TMDB, offline embedding, notice, and previous TVmaze candidate isolation. Syntax checks and `git diff --check` passed. Fresh baseline sequential patch application and repeated regression suite succeeded. Logs included. Python 3.13 and Node 22 locally; CI uses Python 3.12 and code test workflow uses Node 24. No real token, live API, actual logo rights verification, browser rendering test, or deployed enrichment verified. This is a conservative implementation foundation, not a live coverage claim. A poster path is retained for later permitted rendering. The source-health report counts actual enriched listings, not candidate titles. The logo gate checks file presence/format, not authenticity. A time budget cannot guarantee a hard whole-operation deadline during all network conditions.

Next: Sky EPG and BBC RMS parsing with synthetic fixtures, disabled pending data-use permission; film-calendar parser thereafter. Prioritise publication safety before activating any new production source. Avoid repeating source discovery, preserve working functionality and keep using the same cumulative patch sequence.
