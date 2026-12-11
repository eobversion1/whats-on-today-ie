# What's On Today Ireland — Phase 2, increment 3: Sky EPG offline adapter

Prepared 11 December 2026 against the locally reconstructed repository baseline `3b2379c2e74ff305003bca7051097c9bf7cebdc6`. This cumulative handoff supersedes the earlier archives and includes all three patches. No GitHub writes, production deployments, live Sky calls, access-control circumvention, or secret use occurred.

## What is delivered

- `guide/sky_services.py`: 58 curated service identity seeds based on the three manually supplied regional directory responses. Prioritises 40 ROI mappings, two distinct NI services and 16 supplementary London services. Exact SID/name/format matching; unknown, adult, renamed and non-broadcast services are excluded rather than guessed. Channel registry retains old canonical IDs and adds 18 entries (82 → 100). The separate Sky Sports Plus name avoids a normalisation collision with generic Sky Sports. The registry does not establish entitlement or current Irish access.
- `guide/sky_epg.py`: offline-only directory and programme parser, compatible with the existing listing model. Validates requested date, service identity, epoch timestamps, durations and required fields; handles Irish civil dates and DST, previous-evening/following-morning broadcasts, repeated programme IDs and stable airing identity. Adjacent date boundary duplicates are removed; conflicting same-service/start slots are rejected for review. Coverage checks report gaps and overlaps for each civil day. The parser retains descriptive metadata for offline review and handles radio records without programme UUIDs.
- Provider `new`, `hd` and title labels are retained as provider-specific evidence, not proof of premieres, HD transmission, Irish access or live competitive sport. Initial conservative sports labels separate highlights, studio and preview programming from unclassified live-labelled content. Full event identity, team extraction, Irish rights and actual fixture times remain a later increment.
- All parser rows have `source=sky-epg`, `publicationEligible=false`, `status=unverified`, `market=unverified` and `access=unverified`. There is deliberately **no network client, refresh job, environment toggle or public source registration**. The module does not fetch or publish data. Do not copy raw sample responses or parsed restricted output into the repository or public Actions artifacts.
- Publication validation improved now because future adapters introduce risk: Pages and the standalone edition share `scripts/publication_policy.json`; both reject unapproved listing sources, explicit ineligibility and missing or restricted nested alternative/corroboration provenance. Reconciliation preserves alternative source identity and ineligibility on duplicate slots. This is a technical policy gate, not a substitute for checking source rights, or a guarantee against deliberately mislabelled data.

## Evidence

Seven original saved TV/sports samples parsed into 179 rows, spanning six distinct channels, with zero gaps or overlaps within their seven requested Irish civil days. Three saved directories contained 287 ROI, 372 NI and 373 London service records; 58 selected identities were matched. RTÉ One 18 December demonstrates seven-day advance coverage on that sample, not a general horizon guarantee. All 65 Python and 12 JavaScript tests passed (77 total), including 21 new Python tests. Three synthetic publication smoke scripts passed, including rejection of top-level restricted rows, nested alternatives/corroboration, absent alternative provenance and explicitly blocked authorised-source rows. Sequential application of all three patches to a clean local baseline and repetition of tests succeeded. Logs include only aggregate metrics and synthetic test results. Sky radio parsing was tested synthetically; the seven saved schedule files reprocessed this increment were television/sport. No live network, current entitlement, browser-rendering, or production reliability claim is made. Local Python/Node versions may differ from CI. No raw third-party schedule or directory dump, credentials or private preferences are packaged.

## Apply to a development branch

Use this archive once; do not reapply already installed patches. If HEAD has changed, inspect the targeted conflicts. Do not merge automatically. The patches include the working TVmaze discovery queue and gated TMDB enrichment from increments 1–2. See their individual notes for live activation requirements.

```sh
git apply --check /path/to/01-tvmaze-discovery.patch
git apply /path/to/01-tvmaze-discovery.patch
git apply --check /path/to/02-tmdb-enrichment.patch
git apply /path/to/02-tmdb-enrichment.patch
git apply --check /path/to/03-sky-epg-offline.patch
git apply /path/to/03-sky-epg-offline.patch
python -m unittest discover -s tests -v
node tests/logic.test.mjs
node --check site/app.js
node --check scripts/github_edition.mjs
python tests/streaming_publication_smoke.py
python tests/tmdb_publication_smoke.py
python tests/sky_publication_smoke.py
git diff --check
```

Public output should remain eligible-source-only. Previously produced snapshots lacking nested alternative provenance must be regenerated from clean source units, not relabelled. Review cache migration and real CI before deployment. The existing public refresh still does not request Sky data; enabling production ingestion would require a distinct reviewed implementation and explicit source authorisation covering automated retrieval, caching, display, distribution and metadata. No extra subscriptions or purchases are proposed. TMDB remains gated by the previous increment's logo, rotated token and opt-in requirements.

## Next

Implement BBC RMS offline parsing using synthetic tests and local saved samples; then Film Release Calendar parsing. Preserve the single cumulative patch sequence. Finish source-permission decisions and improve editorial/personalisation before deploying new coverage. This work saves repeated parsing and architectural analysis; it does not solve data licensing or prove scheduled GitHub Actions operation. Keep Codex focused on reviewed integration and production verification.
