# What's On Today Ireland — Phase 2 final cumulative handoff

Nine prepared increments against original upstream `3b2379c2e74ff305003bca7051097c9bf7cebdc6`. Supersedes all previous handoff ZIPs. Prepared locally; no GitHub writes, deployments, live source requests or secret access during this increment. The baseline was reconstructed from existing source files, not a new full repository clone.

## Start here

Give Codex this folder and `CODEX-HANDOFF.md`. Do not send the private taste profile to Codex or GitHub. It remains a separate browser import. On an unchanged baseline, the one-step combined patch is equivalent to all nine sequential patches; both forms were independently applied to the reconstructed baseline and matched the working tree's 66 tracked files byte-for-byte. Use one approach only. If the repository has changed, check conflicts and preserve the owner's changes.

### Delivered

01. Global and UK TVmaze discovery; private verification queue; confirmed release grouping.
02. Optional TMDB enrichment and attribution, conservative matching, caching and secure build-time access.
03. Offline Sky EPG parsing, regional channel mappings and publication policy.
04. Offline BBC RMS radio parsing.
05. Offline Film Release Calendar ICS parsing.
06. Sports classification and improved team matching.
07. Refresh quality gates, accepted-reference retention and dynamic freshness.
08. Private preference editors, taste-only import and privacy checks.
09. Editorial magazine homepage, category browsing, radio reference links and visual refinement.

Read `09-editorial-notes.md` for the final increment, or numbered notes for details. `clean-baseline-verification.txt` contains actual cumulative regression and publication test results. 143 Python + 30 JavaScript = 173 unit tests passed. All five synthetic publication smoke suites and JS syntax checks passed. The browser test was attempted, but Chromium denied local navigation. Neither visual layout nor interactive browser tests are verified.

## Apply and verify on a development branch

Run in the existing repository. Inspect git status and HEAD first; do not overwrite intervening changes. Do not merge automatically. Choose the combined patch on the unmodified baseline, or missing sequential patches only if partially applied.

```sh
git apply --check /path/to/wot-phase2-final/combined/phase2-combined.patch
git apply /path/to/wot-phase2-final/combined/phase2-combined.patch
python -m unittest discover -s tests -v
node tests/logic.test.mjs
node --check site/app.js
node --check site/logic.js
node --check scripts/github_edition.mjs
python tests/streaming_publication_smoke.py
python tests/tmdb_publication_smoke.py
python tests/sky_publication_smoke.py
python tests/preferences_browser_smoke.py --publication-only
python tests/editorial_browser_smoke.py --publication-only
git diff --check
# In a permitted browser environment with Playwright and Chromium:
python tests/preferences_browser_smoke.py
python tests/editorial_browser_smoke.py
```

## Remaining integration and owner decisions

- Actual browser interaction, responsive rendering, accessibility and deployment verification are pending.
- Review and run a bounded live refresh of eligible sources; measure confirmed Irish coverage. A global candidate is not an Irish release.
- TMDB stays disabled until original approved logo at `site/tmdb-logo.png`, rotated `TMDB_READ_ACCESS_TOKEN` secret, terms review, `TMDB_METADATA_ENABLED=1` opt-in and live verification. See increment 2 notes. No key is included.
- Sky, BBC RMS and Film Release Calendar parsers are offline-only pending documented permission. Do not enable automated retrieval or redistribute restricted data. RTÉ Gold uses a reference link to IrishRadioLive, not copied schedules. No source permission was newly obtained by this phase.
- Existing GitHub Actions schedule remains unchanged; scheduled operation and quality threshold calibration need live evidence.
- No owner-specific taste profile is included. Import the separate JSON after the new website is deployed. It is not required for code integration.
- No extra paid services or credits. Use the handoff instead of rerunning exploratory research; keep a concise checkpoint if the session ends.

This completes the planned local pre-development increments, **not production deployment**. The highest-value next action is integration and bounded validation, not more source sample collection.
