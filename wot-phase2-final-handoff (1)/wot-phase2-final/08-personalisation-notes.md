# What's On Today Ireland — Phase 2, increment 8: Private personalisation

Cumulative handoff against the original reconstructed repository baseline `3b2379c2e74ff305003bca7051097c9bf7cebdc6`. Supersedes increments 1–7. No GitHub writes, deployments, source network requests or credentials used for this increment.

## Delivered

- `site/logic.js`: backward-compatible preference schema, separate top-priority and ordinary follows, editable favourite actors, priority radio stations, and safe taste-only import. Taste-only import replaces explicitly supplied interest fields but retains unspecified fields, subscriptions, accessible/excluded channels, appearance, saved programmes and hidden items. Full backup import remains separate and replaces the complete settings object. Invalid typed fields and unrelated objects are rejected before mutating settings. The existing browser storage key is unchanged.
- `site/app.js`: settings editors for films, TV series, directors, actors, priority/ordinary follows, genres, and radio station priorities. Duplicate names are prevented in interactive editors using normalized text. A separate taste-profile import avoids accidental loss of existing access settings and watchlists. Radio inclusion now also governs homepage highlight and now/next selection. Hidden followed recommendations respect the hidden list in For You. Preference inputs and labels are escaped; periodic schedule refresh does not interrupt editing in Settings.
- Editorial matching separates film and TV preferences by media type and honours season-specific series favourites. Director and actor recommendations require supplied metadata; no invented cast or rating. Top-priority live sports follows score 5 versus 4.5 for ordinary live sports follows when top priorities exist. Existing sports safeguards still apply. Explicitly followed radio stations provide routine schedule relevance (fit 3), genre-matched radio programmes fit 4, and curated radio picks fit 4.3. These are engineering defaults, not user-defined numerical ratings.
- Added NBA League Pass as a generic selectable subscription option, without asserting ownership. Public defaults contain no owner's personal tastes. Added gitignore entries for the separate private profile download and standard backup filename. Public Pages and offline-edition builders retain their explicit public asset policy.
- The owner's actual private taste profile is delivered separately for browser import and **must not be attached to a public pull request, copied into public defaults, included in a patch, or committed to GitHub**. Import through Settings → Import taste profile once increment 8 is deployed. It is not necessary for Codex to read the personal file. No subscription assumptions; unspecified taste fields stay unchanged. The existing ingestion engine still needs eligible programme data: preferences cannot create missing schedules.

## Local verification

143 Python + 23 JavaScript unit tests = **166 passing unit tests**. Seven new JavaScript tests cover safe taste-only import, complete backup and legacy compatibility, invalid imports, type/season-specific favourites, exact actor/director matching, primary/secondary sports preference ranking and radio station selection. Existing streaming/TMDB/restricted-publication smoke suites and JS syntax checks passed. The new synthetic privacy check proves that a private profile marker placed in the local source tree is absent from both public Pages assets and portable edition. The separate real taste file imports successfully and all nine station IDs exist. All eight patches apply cleanly to the reconstructed original baseline; see `clean-baseline-verification.txt` for execution evidence.

Browser limitation: the new optional `tests/preferences_browser_smoke.py` was attempted but Chromium local navigation was blocked by the environment (ERR_BLOCKED_BY_ADMINISTRATOR). Browser interaction, 1280/393px visual layout and in-browser localStorage assertions therefore remain unverified. Run the test in a permitted local or Codex browser environment. The `--publication-only` branch was executed successfully.

## Apply on a development branch

Use this latest cumulative package. Skip already-applied increments. Inspect the current HEAD; do not overwrite intervening owner changes or merge automatically.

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
python tests/preferences_browser_smoke.py --publication-only
# In a permitted environment with Playwright and Chromium:
python tests/preferences_browser_smoke.py
git diff --check
```

## Remaining work

Finish editorial homepage and visual refinement. Perform actual browser rendering tests, live API and production verification, and scheduled-run checks. Sky, BBC and Film Calendar retrieval remain disabled pending permission. TMDB requires the approved original logo, rotated credential and opt-in verification. No new accounts, schedules or paid resources required. The actual personal file should stay in the owner's browser/local backup storage; do not send it to Codex or GitHub. All prior notes remain included for integration context.
