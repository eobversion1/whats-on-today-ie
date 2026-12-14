# Public operations and recovery

[Production](https://eobversion1.github.io/whats-on-today-ie/) · [Refresh runs](https://github.com/eobversion1/whats-on-today-ie/actions/workflows/refresh.yml) · [Tests](https://github.com/eobversion1/whats-on-today-ie/actions/workflows/test.yml)

## V353 recovery

The immediate baseline is [V352](https://github.com/eobversion1/whats-on-today-ie/commit/9d86b78cfd4c8ca2ae6cb9cd40e61b2d57eff378), published by [run 49382181774](https://github.com/eobversion1/whats-on-today-ie/actions/runs/49382181774). V353 changes only test coverage, development CI and documentation; the reader and cache version 3520 are unchanged. The V352 artifact contained 11,350 listings, 65 of 66 complete service-day checks on 14 December, and no publication quality errors. BBC Four had an incomplete day; this is a source limitation, not a reason to infer listings or bypass freshness controls. Both schedule and portable HTML digests were verified against the manifest. The actual portable artifact was exercised at 1280 and 390 pixels with the Irish clock fixed on 14 December, including the three soaps, Chicken Run, the Sherlock Holmes exclusion and All Listings.

To recover from a V353-specific regression, revert the V353 release commit on an isolated branch from current main, preserve later verified fixes, rerun the documented tests and publish current data through the normal guarded release procedure. Do not rewind main, restore an old schedule, change the reader cache key or disable ordinary scheduled refreshes. The stable-edition policy below remains in effect after this consolidation.

## V349 recovery

The immediate rollback point is V348 at `debd034d00cc3795763ee6cc83f0a2cf5c5c552f`, published by [run 49328242810](https://github.com/eobversion1/whats-on-today-ie/actions/runs/49328242810). To recover, revert the V349 release commit on a branch from current main, run the README checks, verify the expected main SHA and fast-forward through the normal refresh workflow. Use fresh data. Verify the Pages manifest, schedule digest, portable HTML digest and rendered desktop and mobile editions. The older reader uses cache version 3480.

## Stable edition policy

Keep discretionary development paused until the owner explicitly resumes it.
Only address failed refreshes, broken publication, serious usability issues,
material data corruption or security problems. Keep schedule refreshes enabled.
The V340 rollback point is V330 at `95c51b2a7de1cfe54e030f1c6729be255f453bb9`.
Run 49128974371 published 11,425 rows at the 13 December 15:39 Dublin check,
with 19 unresolved starts and 64 of 66 complete service checks that day.
For a regression, revert the release commit on a branch from current main,
run the release checks, then fast-forward main after verifying its expected SHA.
Use the normal build to obtain current data. Compare the deployed
[manifest](https://eobversion1.github.io/whats-on-today-ie/build-provenance.json)
with the source commit, run, policy, schedule and downloaded HTML SHA-256 digests.

At midnight, tomorrow's services can become due together with today's.
The existing 100-request EPG limit still applies. Current-day checks run first.
Rechecks of established services for tomorrow share the remaining capacity
across TV, sport, film and radio before later dates. A service can be deferred
until a later run. A deferral never refreshes its timestamp. The normal
same-date quality gate still rejects a material loss. Run
`python tests/operational_week.py` for the offline rehearsal of six slots per
day with synthetic services, clock changes, expiry, an outage and recovery.
This cannot test GitHub scheduler delivery or the providers' future availability.

## V340 evidence and limits

On 13 December 2026 the Irish Sky directory identified service 4018 as
SkyJumanjiHD on 304. Only this exact HD cinema identity and the original
Sky Family HD name are recognised. Keep the existing access key. An
unrecognised rebrand still fails. TNT Sports 3 on 13 December and BBC Four on
14 December had gaps of 225 and 360 minutes. Retain the full-day gate.

Two explicit URC formats can recover the teams from a split Premier title
or an Irish TG4 live listing. Check that the pairing, outlets and coverage
windows agree before presenting them together. Coverage does not establish
kick-off. Cached generic titles are replaced only on normal source rechecks.
Premier Sports Ireland confirmed the four provincial broadcasts for
18–19 December. Dated Gold Nightcap and Gold Breakfast checks come from
the [station schedule](https://www.liveradio.ie/stations/rte-gold/schedule).
The 36-hour expiry still applies to manual observations. No recurring RTÉ
Gold feed is implied. Programme numbering conflicts and sparse later dates
remain visible in source health and the planner. Keep the development
freeze in effect until an explicit restart, with no automatic end date.

## V341 supplementary radio source

The owner confirmed permission to integrate candidate sources on 13 December 2026.
LiveRadio.ie is used only for the dated RTÉ Gold schedule, with an explicit Irish
clock, bounded date window, HTTPS provenance, robots check and six-hour refresh TTL.
Only titles and explicit timings are published; no descriptions, artwork or raw page
are retained. Partial current-day coverage is not labelled a complete EPG check.
A parsing or network failure retains existing verification expiry and last-good
behaviour. V340 remains the recovery point. The rendered page was reviewed before
implementation; the source adapter must be validated against a live refresh before
its coverage can be called operational. Do not treat this as permission for other
stations or other sites.

## V342 incremental release

V341 (`c43e31077bd06303fd350593ffa437c41afa6d1e`) is the immediate rollback point.
The first LiveRadio fetch failed validation; record a fixed reason code in refresh logs
without weakening date, timezone, robots or overlap checks. The compact overview gives
owner-reviewed Arrival, Blade Runner 2049 and Terminator 2 greater film priority, while
Die Hard 2 qualifies for the extended film list, not the automatic headline shortlist.
The hero and mobile overview use less vertical space without changing navigation,
44px touch targets or the existing two-column structure. Source success requires a live
refresh result, not just passing synthetic parser tests.

## V343 programming corrections

V342 (`b8b4fbbda3b5ac3ea6eea4cb99a11adbc094da43`) is the immediate rollback point.
Owner-reviewed films remain eligible for the compact shortlist even when the ordinary
specialist-film section reaches its cap. WWE weekly evening previews include fresh
verified next-morning broadcasts without changing the source date or time. Dated
Raw (John Cena Classic), NXT and SmackDown observations were checked on 13 December
against Netflix's live-event schedule and Irish title pages, with dated event listings
as corroboration. Existing 36-hour expiry remains unchanged: these are observations,
not a recurring verification feed. No end times or repeated future broadcasts inferred.
No design, source polling, or unrelated ranking changes in this programming release.

## V344 editorial intelligence

V343 (`3f9ef83d9b021c991784756185dbdd66ee656ae1`) is the immediate rollback point.
Apply contextual ranking only to editorial recommendations, not full channel listings.
Monday–Thursday and Friday before 18:00 Dublin time favour news, first-run soaps and
worthwhile films over routine sport. Friday evening and weekends retain established
sporting priorities. Protected sporting exceptions require actual eligible broadcast
evidence. Republic of Ireland senior women's and men's qualifiers share one rule.
Current TV and radio options require a dated, fresh, accessible personal selection;
an imminent programme may start within the next 90 minutes. No fabricated end times
or minimum recommendation count. The current options panel retains keyboard focus
during clock updates. Preserve V343 film and overnight WWE corrections.
The dated WWE verification expiry and RTÉ Gold validation problem remain outstanding;
no new polling, rights assumptions, source permissions or dependencies were added.

## Normal operation

GitHub Actions requests a refresh at 06:07, 09:07, 12:07, 15:07, 18:07 and 21:07 Europe/Dublin. A main push also builds. Dispatch forces checks, so reserve it for a genuine operational need. GitHub may delay a scheduled run or suspend inactive schedules. The browser checks for a newer snapshot every five minutes while visible and online, and on reconnect. Local clock updates do not contact providers.

Only the public default branch deploys. The independent-guide concurrency group serialises runs. The eligible unit cache and quality reference provide continuity. Release validation compares remaining coverage within the same dates. A failed gate leaves the existing publication available. The Pages and rolling public-guide release jobs consume the same successful build and finish independently. The rolling tag is unsuitable for code rollback. Keep the annotated v100 tag fixed.

## Diagnose and repair

1. Compare Source health, the attempted time in data/schedule.json, latest successful verification and the Actions run summary. Check the right civil date, outlet, programme ID, evidence age, channel status and alternative offers. An empty successful check has limited scope. A failed or deferred check cannot establish absence.
2. If the run failed, identify the first failing step. Distinguish stale units, rate limits, malformed responses, coverage loss, policy rejection, build errors and hosting failures. Check both publishers by commit. For an interrupted upload, inspect the current download link and hash before removing any older asset. Preserve the last successful publication. Retry the failed publisher on the current commit if its artifact is still available.
3. For an outdated device compare the current page and schedule with the production commit. Reconnect, wait for the worker and use Guide updated · Reload. Download a current edition if needed. Export settings before any site-data reset.
4. For a broken adapter verify existing permission, geography, terms, endpoint and schema. Reproduce with minimal synthetic fixtures. Fix parsing in guide/, preserving dates, evidence, status, retry limits, provider pauses and attribution. Test successful, empty, expired, malformed and failed responses. Keep failures visible. Only use a replacement within existing permissions and budgets. Obtain approval before changing either. Never renew a manual observation without checking it. Preserve the public allowlist and validate nested evidence.
5. The public EPG fetcher retains a 100-request ceiling per run and its existing pacing. Check cache restore, request deferrals and provider status before considering intervention. No regular manual refresh is required.

## Safe deployment

Start from freshly fetched origin/main on an isolated branch. Record the expected SHA. Review concurrent changes and stage only intended paths. Run the [release gate](../README.md) and compare at an identical input and Irish clock. Check git diff --cached --check. Before publishing, fetch again, require the expected SHA and fast-forward ancestry, then use an ordinary push to main. Stop and reconcile on any mismatch. Never force a publication. Verify both Actions workflows, the Pages deployment SHA and success time, downloaded HTML digest, offline operation and the live desktop and phone layouts. Record the evidence without triggering another production push.

## Restore the functional baseline

Fetch origin and the v100 tag. Compare the peeled commit with the release receipt. In a clean recovery branch from current origin/main inspect changes since v100. Prefer a new revert commit for the specific faulty change. To recover the whole functional tree, review all intervening changes first, including security fixes, permissions and evidence updates. In that isolated worktree only, use the commands below.

```sh
git fetch origin --tags
git rev-parse 'v100^{commit}'
git switch -c recover-functional-baseline origin/main
git diff --stat v100..HEAD
git restore --source=v100 --staged --worktree -- .
git diff --cached --stat
```

Preserve any required later fixes and newer source restrictions. Run the release gate and publish a new guarded commit as above. The tag restores code and rules. Generate a current schedule through the normal workflow. Never present an archived snapshot as current. Keep the storage key, test an exported backup and verify a worker upgrade.

## Separate private host

Historical private deployments are independent of this public workflow. Never enable private feeds for Pages. The standalone scheduler and private publisher require an isolated checkout, HTTPS authentication, separate credentials and non-public state. Retain the Caddy access boundary. Verify anonymous access fails for both the page and JSON.

## Run without GitHub scheduling

On an existing always-on private host, use the same Caddy configuration and run the following command as a supervised service with automatic restart. Use a dedicated checkout. Choose this scheduler or the self-hosted Actions publishing job for a given deployment.

```sh
python -m guide.scheduler --root /absolute/private/deployment
```

On startup it catches up the most recent Irish slot, locks the job, validates and publishes. State records the last completed slot. It retries failed releases after five minutes. The six target hours are 06:00, 09:00, 12:00, 15:00, 18:00 and 21:00 Europe/Dublin. For a manual update on this host, stop the scheduler temporarily, run the commands below from the checkout, then restart it.

```sh
python -m guide.refresh --force --cache "$GUIDE_DEPLOY_ROOT/state"
python scripts/check_publication.py site/data/schedule.json
python scripts/build.py
python scripts/publish_private.py dist "$GUIDE_DEPLOY_ROOT"
```

## Version 200 recovery

The immediate baseline is [199.1](https://github.com/eobversion1/whats-on-today-ie/commit/2d701e86944caf551d9d45ba32bc599e5a3b4a66) with [successful publication 49050351038](https://github.com/eobversion1/whats-on-today-ie/actions/runs/49050351038). For a specific regression start a recovery branch at fetched main, revert the Version 200 commit and review any intervening changes. Validate both outputs with a current schedule, test worker replacement and follow the guarded fast-forward procedure above. Keep the storage key. Do not republish a historical snapshot as current.

## Version 300 rollback

The verified parent is [Version 299](https://github.com/eobversion1/whats-on-today-ie/commit/f0c37cd0e50dd2baa158eaa61f4e2f13b1e9290e) from [refresh 49057952880](https://github.com/eobversion1/whats-on-today-ie/actions/runs/49057952880). Recover on a fresh isolated branch from current origin/main. Identify the single Version 300 child of that SHA, review later changes and revert that child with a new commit. Check the public build, the transition from cache 3000 to the restored shell, and preference persistence. Follow Safe deployment above. Do not rewind main, restore old schedules over fresh ones, or change permissions. Public HTML is a rolling release asset and its download URL changes with each successful refresh.
