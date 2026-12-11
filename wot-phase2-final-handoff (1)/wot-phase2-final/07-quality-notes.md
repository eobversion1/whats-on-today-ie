# What's On Today Ireland — Phase 2, increment 7: Refresh quality and degradation protection

Cumulative handoff prepared against the original reconstructed repository baseline `3b2379c2e74ff305003bca7051097c9bf7cebdc6`. Supersedes increments 1–6. No GitHub writes, deployments, network source requests, paid APIs or credentials were used for this increment.

## Delivered

- `guide/quality.py` evaluates the release before publication. Empty, stale-only, discovery-only, manual-announcement-only and ended-only editions fail the freshness floor. Confirmed ongoing overnight broadcasts count. It separately validates schema, unique IDs, local dates, ranges, statuses, durations and future snapshot timestamps.
- Near-term degradation checks compare remaining broadcasts for the **same dates**, today and tomorrow, against a distribution-scoped accepted reference. They disregard already elapsed broadcasts and the intentionally excluded sources. Reject at least 75% loss of four or more expected rows or loss of at least two thirds of three or more channels when a relevant feed has failed, or established linear/radio coverage collapses. Successful empty sports/streaming responses alone do not trigger this degradation rule. The thresholds are conservative initial engineering defaults, not user-defined service-level targets.
- `guide/refresh.py` rejects a materially degraded release before metadata enrichment, cache replacement or schedule publication. Rejected releases leave the accepted schedule, unit cache and coverage reference unchanged. A subsequent healthy refresh recovers normally. A fresh CI runner without an existing schedule still rejects a bad refresh and does not create an output file. The existing workflow stops on nonzero exit, thereby preventing the dependent Pages and GitHub release jobs from running. The reference cache is restored through the existing GitHub Actions cache; it records accepted builds, not independent confirmation that Pages actually deployed successfully.
- Upgrade path: seed the reference using eligible prior source units and their original success time when no reference file exists. Public/private references cannot be mixed. The comparison expires after 36 hours, with a warning; the absolute freshness floor remains active. A valid but sparse initial release may pass. This avoids indefinite lockout, but cannot guarantee comprehensive coverage or catch every gradual degradation.
- Source rows retain real verification timestamps; failed or over-age rows do not satisfy freshness. Network row age limits are based on twice the source TTL, bounded to 12–48 hours (legacy units default to 36 hours). Manual announcements require their own explicit verification timestamp and are stale after 36 hours. A freshly reloaded static announcement does not renew its verification. The local browser recalculates age and suppresses stale live/now and highlight states even when the previous edition remains offline or retained. Freshness header uses actual remaining fresh network row verification, not a recently checked empty feed.
- Publication validation shares the quality module, while Pages and portable-edition builders reject an explicitly failed quality result. Source-eligibility guards from increments 1–6 remain in place. Source-health and GitHub release notes expose quality and warning information. The quality-reference file is not a public asset and contains timing, category, source and channel information only, not programme titles/descriptions or credentials.

## Verified locally

143 Python + 16 JavaScript unit tests = **159 passing tests**. 21 new Python and two new JavaScript tests cover freshness, malformed timestamps, expired airings, partial outages, same-date comparison, channel loss, quiet sport/streaming checks, cache distribution boundaries, expired reference, recovery and browser-age calculation. The synthetic rejection/recovery test preserves the exact prior output, reference and unit cache bytes and simulates a fresh runner without an output file. All three publication smoke suites and JS syntax checks passed. An additional smoke case verifies rejection of an explicit failed quality result by the validator and both builders. All seven patches applied in sequence to a clean reconstructed baseline; 64 tracked file contents matched the development tree. See `clean-baseline-verification.txt` for executable evidence.

## Apply on a development branch

Use this latest cumulative package. Skip already-applied increments. Inspect the current HEAD; do not overwrite intervening user changes or merge automatically.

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

## Remaining limitations and next steps

No production CI run, scheduled-run verification, live data retrieval or full browser rendering was performed. The reference depends on the availability of the prior accepted build's cache; a cache miss or expired reference reduces protection to the absolute freshness floor plus warnings. Same-date category/channel thresholds can miss small or gradual losses and can reject a legitimate major linear schedule correction; calibrate against actual authorised feed behaviour. A retained edition must not be interpreted as a fresh deployment. Quality does not prove upstream timestamps or programme availability correct, and the gate cannot create missing source coverage. The earlier Sky/BBC/Film Calendar rights blockers and TMDB approved logo, rotated credential and opt-in requirements remain. The next increment should prepare a private, importable preference configuration and improve its local editability; then improve the editorial homepage and visual presentation. No new schedules or expenditure are required.
