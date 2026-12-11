# What's On Today Ireland — Phase 2, increment 1

Prepared 11 December 2026, locally in ChatGPT; no Codex session, GitHub write, secret access, live network refresh or production deployment was performed. Repository: `eobversion1/whats-on-today-ie`. The patch's nine existing-file preimages were verified by full Git blob hashes against commit `3b2379c2e74ff305003bca7051097c9bf7cebdc6`. Three new files are included. The patch also applied cleanly to a separate local checkout of the baseline and passed the same tests there.

## What the patch implements

- `guide/streaming.py`: global/GB TVmaze discovery using stable show/episode IDs, a deliberately narrow platform allowlist, strict market/date filtering, and a private review queue. Retains no synopsis, artwork or inferred release time. Exact independently confirmed fresh Irish episode/date/platform matches clear the queue. Discovery does not automatically promote records to Irish listings.
- `guide/refresh.py`: extends the existing source jobs and cache. Global today + seven days, GB today + tomorrow; 6h/24h TTL as appropriate. At most ten extra scheduled query units per initial full window; no recurring LLM calls. The queue is written under the existing cache directory, not `site/`. Public health shows aggregate discovery record counts, not candidate names; discovery alone cannot advance overall listing freshness.
- `guide/sources.py` and `guide/model.py`: keep the Irish web-feed requirement, preserve distinct episode identities through reconciliation, and accept optional series/episode metadata on verified announcements. Non-Irish web rows must use the discovery parser.
- `site/logic.js`, `site/app.js`, `scripts/github_edition.mjs`: same series/date/platform confirmed episode batches group into one streaming presentation card; the underlying records remain distinct. Cards use a representative existing episode listing ID for navigation and saving. Different series, dates, providers and unconfirmed statuses are not merged.
- `scripts/build.py` and `scripts/github_edition.mjs`: explicit safeguards against discovery-only rows entering public listing output. The release builder allows discovery diagnostic IDs without treating them as publishable listing sources. These changes do not replace the broader planned publication eligibility audit.
- `DATA_SOURCES.md`: source discovery, limits and decision documented.
- `tests/test_streaming_discovery.py`, `tests/logic.test.mjs`, `tests/streaming_publication_smoke.py`: synthetic regression and local publication tests.

## Test evidence

Python 3.13.5, Node 22.16.0 in the local environment; GitHub workflow uses Python 3.12 and Node 24 for code tests. Existing baseline: 18 Python and 9 JS tests passed. Patched: 29 Python and 11 JS tests passed, both JS syntax checks passed, synthetic public static build and portable release generation passed, both public builders rejected an intentionally contaminated candidate listing. `git diff --check` and clean-baseline `git apply --check` passed. Test logs are included. The initial ad hoc publication smoke assertion did not show a synthetic series because it failed the existing editorial score threshold; the permanent fixture uses two matching genres and passes without changing the existing ranking logic.

The owner's uploaded December 11 global sample contained 59 records; 43 retained across five platforms, grouped into 15 candidates. The all-country sample contained 134 records, no additional Ireland- or GB-tagged records. These sample counts describe discovery, not confirmed Irish releases. Raw sample files, private preferences and credentials are deliberately excluded.

No live external calls or browser rendering tests were performed; live API reliability and actual current Irish catalogue release verification remain outstanding. This patch does not prove any increase in published streaming coverage, which still depends on independently evidenced Irish releases. It does not integrate TMDB, Sky, BBC, RTÉ Gold or film-calendar feeds.

## Minimal integration instructions

Do not repeat the audit or reimplement the module. Inspect the current HEAD; if files have changed since the verified baseline, reconcile only relevant conflicts. Apply the patch on a review branch, run the following, and report actual output:

```sh
git apply --check /path/to/01-tvmaze-discovery.patch
git apply /path/to/01-tvmaze-discovery.patch
python -m unittest discover -s tests -v
node tests/logic.test.mjs
node --check site/app.js
node --check scripts/github_edition.mjs
python tests/streaming_publication_smoke.py
git diff --check
```

Once tested, perform one bounded live public refresh in a suitable environment and compare candidate counts, confirmed Irish listing counts and source health. Review `.cache/public/streaming-candidates.json` locally. Keep unconfirmed records out of public outputs and do not upload private cache contents or restricted datasets. The existing public workflow excludes arbitrary imported announcements; only individually corroborated permitted broadcast/release facts should enter a reviewed public announcement file. Confirm attribution and applicable TVmaze licence obligations. Do not deploy or merge without the owner's agreed approval process. No additional services or purchases are needed.

Next development increment: secure TMDB enrichment, followed by eligible source parser foundations and the broader publication safeguard work. No repeat of the endpoint discovery research is needed.
