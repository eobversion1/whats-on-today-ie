# What's On Today Ireland

A personal viewing guide for the Republic of Ireland. Open the guide to see dated, attributable broadcasts, selected sport and editorial picks. Programme times use Europe/Dublin. Views include a chronological schedule, Now & Next, highlights, a watchlist and source health.

[Open the public daily edition](https://github.com/eobversion1/whats-on-today-ie/releases/tag/public-guide). The release includes the web-readable schedule and an offline HTML download. Viewer-specific preferences and watchlists stay on the device. Settings → Import taste profile applies selected interests without replacing device-specific access or saved items. Import full backup restores a complete preference backup.

## Run locally

Requires Python 3.12 or later and a current browser. No API credentials, package installation or database are needed for default feeds.

```sh
python -m guide.refresh
python -m http.server 3000 --bind 127.0.0.1 --directory site
```

Open [the local guide](http://127.0.0.1:3000). Set GUIDE_PRIVATE_VIRGIN=1 for personal, non-commercial use in an owner-only deployment. The first run can take a minute. Source-specific caching speeds up subsequent checks.

Supply an authorised XMLTV file through GUIDE_XMLTV_PATH and its public provenance URL through GUIDE_XMLTV_PROVENANCE. GUIDE_VERIFIED_PATH accepts a JSON array of independently sourced announcements and corrections. Each entry supplies title, category, url and dated fields. Streaming entries require day, platform, market set to IE and a separate rightsUrl. A stable episodeId or eventId identifies a correction with status set to cancelled or rescheduled. On-demand release entries have no start time.

## Personalise

Settings includes top-priority and ordinary programme/team/competition follows, favourite films and TV series, actors and directors, editable genres, priority radio stations, categories, accessible channels, subscriptions and appearance. The bookmark button saves a listing to the watchlist. Settings are local to the browser. Export preferences creates a full JSON backup. Import taste profile replaces only the supplied taste fields, retaining access settings, theme, hidden items and watchlist. Import full backup replaces the complete settings object. Keep personal backups outside the public repository. Android browsers can install the guide via the browser menu. Previously opened snapshots remain available offline with their existing verification times.

## Tests

```sh
python -m unittest discover -s tests -v
node tests/logic.test.mjs
```

The optional preference smoke test uses Playwright and Chromium with a synthetic local public build (`python tests/preferences_browser_smoke.py`; use `--publication-only` without a browser). The older optional Chromium smoke test uses Playwright and a running server. It exercises the real soaps and films present in the launch snapshot. Fixtures under tests/fixtures are synthetic and never staged into a deployment.

## Deploy independently

On every default-branch push, manual dispatch and scheduled refresh, GitHub Actions builds the public site, deploys to Pages and updates the public guide release. To enable Pages, select **Settings → Pages → Build and deployment → GitHub Actions**. The public builder packages an explicit list of assets from an independently generated public snapshot. The standalone private updater remains available for an owner-only installation.

The selected source refresh intervals range from 2.8 to 24 hours. The workflow retains successful source units across runs. Its health summary reports checked, partial, failed and unsupported feeds. Use the manual Actions trigger to force new source checks.

## Troubleshooting

- An empty or partial day may mean that a source has no dated episodes, that its horizon is shorter than 14 days, or that its check failed. Source health identifies the difference by feed.
- If an upstream source rejects requests or rate-limits them, wait for its normal update window. The guide keeps previous valid rows when available.
- If GitHub suppresses or delays schedules, use the manual workflow and inspect the repository's Actions settings. GitHub can suspend inactive scheduled workflows.
- A stale offline snapshot updates when the app reconnects and reloads successfully. Use Source health to check its timestamps.

Read [architecture](ARCHITECTURE.md), [data sources](DATA_SOURCES.md), [coverage](COVERAGE.md), and [security](SECURITY.md). TVmaze listings carry separate CC BY-SA attribution.

### Editorial edition

For You now presents a deterministic, date-aware top pick and compact category sections, with next-day highlights. Finished, stale, unconfirmed and ineligible rows do not become headline recommendations. Category tabs remain available for complete schedule browsing, independent of taste ranking. Radio reference links point to external schedules/station pages; they do not imply Irish playback availability or authorised data ingestion. The optional `tests/editorial_browser_smoke.py` exercises synthetic editorial output at desktop and mobile widths; use `--publication-only` for build checks without a browser.
