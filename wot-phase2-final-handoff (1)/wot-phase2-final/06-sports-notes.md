# What's On Today Ireland — Phase 2, increment 6: Sports classification

Prepared 11 December 2026 against the reconstructed original repository baseline `3b2379c2e74ff305003bca7051097c9bf7cebdc6`. This cumulative archive supersedes increments 1–5. It contains six sequential patches, implementation notes and aggregate/synthetic verification logs. No GitHub writes, deployments, live source calls or credentials were used for this increment.

## Delivered

- `guide/sport.py`: deterministic classification of existing Sport rows, distinguishing verified live coverage listings, provider-labelled events, fixtures, highlights, previews, studio shows, documentaries, replays and uncertain events. Explicit non-match labels take priority over live labels. Unknown coverage is not automatically considered a replay. Existing rights, availability, timestamps, status, source eligibility and event identity are preserved.
- Competition-scoped exact aliases for 32 NFL and 30 NBA teams and selected rugby teams; aliases for recognised competitions. Parse explicitly paired known teams in titles, including `v`, `vs`, `@`, `at` and a narrowly constrained leading continuation of an explicitly truncated title. Do not treat incidental description mentions as participants. Existing supplied team arrays are preserved. No fuzzy cross-sport or arbitrary unknown-team identity matching.
- Shared classification runs on the eligible refresh's reconciled listings and the offline Sky parser, without enabling new data sources. The Sky parser also treats non-film programming on known sports services as sports by default. Its earlier coverageType remains available for compatibility.
- Browser matching accepts the derived aliases for Sport rows; verified followed live coverage can rank higher, while stale, unverified and secondary sports coverage does not receive the major-event editorial promotion. Coverage labels are visible in details, the schedule and GitHub release notes. The original broadcast time and separately supplied fixture time remain separate. Existing follows and watchlists continue to use existing IDs.
- 20 new Python tests and two JavaScript tests. No network-dependent test data or restricted source payloads in the patch.

## Evidence

Actual saved Sky samples: 95 rows on four sports channels, all unverified and ineligible for public publication. Classification counts: 7 live-labelled events, 29 highlights, 17 uncertain events, 16 documentaries/features, 12 studio/discussion programmes, 8 previews and 6 replays. 20 rows obtained known team pairings (18 NFL, two rugby). These are parser outputs, not independent assertions that each provider label is accurate or that each event is currently live. No new fixture times, rights or publication authorisations inferred. Same-match highlights and repeat airings retain distinct identities. Raw sample and parsed schedule are not bundled.

122 Python and 14 JavaScript unit tests passed (136 total). Syntax checks and streaming, TMDB and restricted-source publication smoke checks passed. All six patches were applied sequentially to a clean reconstructed baseline and the tests repeated successfully. Local versions and logs are included. Production CI, live refresh and browser rendering checks remain pending.

## Apply on a development branch

Use this latest cumulative package. If earlier increments are present, skip their patches. Check current HEAD and resolve conflicts deliberately; do not merge automatically.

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

## Remaining limitations

The classifier uses rule-based text evidence, not official event verification; it intentionally leaves unknown teams, ambiguous titles, unstated replay status and uncorroborated rights uncertain. It does not merge match IDs across providers or claim a kick-off from a broadcast start. Multi-competition programmes may remain without a single competition tag. The curated aliases are not exhaustive across every sport. Existing source publication restrictions, BBC/Sky/Film Calendar rights blockers and TMDB logo/rotated credential/opt-in requirements still apply. The private favourites are not embedded into public defaults. No paid sports API or extra account was introduced.

## Next

Strengthen refresh quality gates and degradation protection, then prepare private personalisation and editorial/interface changes. Continue using the same baseline and cumulative patch sequence.
