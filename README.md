# What's On Today Ireland

A personal viewing guide for the Republic of Ireland. Open the guide to see dated, attributable broadcasts, selected sport and editorial picks. Programme times use Europe/Dublin. Views include a chronological schedule, Now & Next, highlights, a watchlist and source health.

[Open the latest private guide on GitHub](https://github.com/eobversion1/whats-on-today-ie/releases/tag/daily-guide). Sign in to read the dated schedule or download the self-contained HTML edition for the interactive views. Each successful GitHub refresh updates the same release. Previously downloaded files retain their original publication time. Individual browser settings can be carried between editions using Settings → Export and Import preferences.

## Run locally

Requires Python 3.12 or later and a current browser. No API credentials, package installation or database are needed for default feeds.

```sh
python -m guide.refresh
python -m http.server 3000 --bind 127.0.0.1 --directory site
```

Open [the local guide](http://127.0.0.1:3000). Set GUIDE_PRIVATE_VIRGIN=1 for personal, non-commercial use in an owner-only deployment. The first run can take a minute. Source-specific caching speeds up subsequent checks.

Supply an authorised XMLTV file through GUIDE_XMLTV_PATH and its public provenance URL through GUIDE_XMLTV_PROVENANCE. GUIDE_VERIFIED_PATH accepts a JSON array of independently sourced announcements and corrections. Each entry supplies title, category, url and dated fields. Streaming entries require day, platform, market set to IE and a separate rightsUrl. A stable episodeId or eventId identifies a correction with status set to cancelled or rescheduled. On-demand release entries have no start time.

## Personalise

Settings includes individual programme and team follows, genres, categories, accessible channels, subscriptions and the light theme. The bookmark button saves a listing to the watchlist. Settings are local to the browser. The backup controls import and export preferences as JSON. Android browsers can install the guide via the browser menu. Previously opened snapshots remain available offline with their existing verification times.

## Tests

```sh
python -m unittest discover -s tests -v
node tests/logic.test.mjs
```

The optional Chromium smoke test uses Playwright and a running server. It exercises the real soaps and films present in the launch snapshot. Fixtures under tests/fixtures are synthetic and never staged into a deployment.

## Deploy independently

The source includes a private-host deployment workflow, a private Pages option for eligible GitHub organisations and a standalone Irish-time scheduler. The original Sites worker is preserved as the earlier pilot implementation. The independent build requires only `site/`, the standard-library Python updater and its data sources. See the [deployment instructions](deploy/README.md).

The selected source refresh intervals range from 2.8 to 24 hours. The workflow retains successful source units across runs. Its health summary reports checked, partial, failed and unsupported feeds. Use the manual Actions trigger to force new source checks.

## Troubleshooting

- An empty or partial day may mean that a source has no dated episodes, that its horizon is shorter than 14 days, or that its check failed. Source health identifies the difference by feed.
- If an upstream source rejects requests or rate-limits them, wait for its normal update window. The guide keeps previous valid rows when available.
- If GitHub suppresses or delays schedules, use the manual workflow and inspect the repository's Actions settings. GitHub can suspend inactive scheduled workflows.
- A stale offline snapshot updates when the app reconnects and reloads successfully. Use Source health to check its timestamps.

Read [architecture](ARCHITECTURE.md), [data sources](DATA_SOURCES.md), [coverage](COVERAGE.md), and [security](SECURITY.md). TVmaze listings carry separate CC BY-SA attribution.
