# What's On Today Ireland · Version 290.1

[Open the guide](https://eobversion1.github.io/whats-on-today-ie/) · [Download the current interactive edition](https://github.com/eobversion1/whats-on-today-ie/releases/tag/public-guide) · [Stable functional baseline](https://github.com/eobversion1/whats-on-today-ie/tree/v100)

The guide uses Irish local time. Start with the essential pick and Today at a glance. The date strip opens on the coming seven days. Open a card for programme details, viewing options and evidence. Use the date strip or the planner for future dates. Use Search for all loaded dates, All Listings for original linear transmissions and Streaming for dated Irish releases. The live guide refreshes automatically. A download contains the schedule at build time and continues to update elapsed labels offline.

Version 290 builds on Version 200, with a larger reviewed film catalogue, explicit year-specific matching, wider discovery and clearer channel recovery diagnostics. Version 200 keeps seasonal classics visible when you follow them, protects major live sport, and varies the discovery selection across films and factual features. Date-only announcements stay separate from timed picks. See the [editorial comparison and screenshots](DESIGN_EDITION_STATUS.md#version-200) and [coverage audit](COVERAGE.md#version-200-audit--13-december-2026). Existing provider permissions, refresh cadence and request limits are unchanged.

## Personalise

Settings supports priority and ordinary follows, films, TV series and seasons, actors, directors, genres, radio stations, categories, accessible channels, subscriptions and theme. Use the bookmark beside a transmission to save or remove it. Preferences stay in this browser. Export preferences before moving devices or clearing data. Import taste profile preserves device access, theme, hidden entries and watchlist. Import full backup replaces local settings. Keep backups private.

Munster and senior Ireland rugby lead the sporting hierarchy. Preserve the provincial order of Munster, Leinster, Connacht and Ulster, premium wrestling, late championship stages, international priorities and the early darts rule. A priority team follow is honoured locally. Subscription filters are opt-in. The guide never assumes a recommendation was watched. First-run favourites, verified guests, exceptional performances and strongly identified films can outrank routine schedules. Empty personal streaming sections disappear.

## Development and testing

Use a separate checkout with Python 3.12+, Node 24 and Chromium. The default local refresh uses available non-public-mode adapters. For a representative public test, copy a current permitted Pages snapshot to ignored site/data/schedule.json in an isolated checkout. Avoid unnecessary live fetches.

```sh
python -m http.server 3000 --bind 127.0.0.1 --directory site
```

Open [the local reader](http://127.0.0.1:3000). Run the following in a second shell. The browser checks use the CI Playwright version and an installed browser. Set CHROMIUM_BIN to its executable. Synthetic tests need no source credentials.

```sh
python -m unittest discover -s tests -q
node tests/logic.test.mjs
node --test tests/service_worker.test.mjs
node --check site/app.js
python tests/streaming_publication_smoke.py
python tests/tmdb_publication_smoke.py
python tests/sky_publication_smoke.py
python tests/preferences_browser_smoke.py
python tests/editorial_browser_smoke.py
```

With a fresh public snapshot, validate the publication and exercise the real desktop and mobile journey, including offline browsing.

```sh
python scripts/check_publication.py site/data/schedule.json
python scripts/build.py --public
python tests/browser_smoke.py
```

See [operations and rollback](deploy/README.md), [design handover](ARCHITECTURE.md), [coverage](COVERAGE.md), [sources and licensing](DATA_SOURCES.md), [security](SECURITY.md) and [release evidence](PHASE2_STATUS.md). TVmaze data carries separate CC BY-SA attribution.
