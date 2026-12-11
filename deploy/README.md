# Independent deployment

The daily guide is a static website. Its Python updater, Actions jobs and standalone scheduler operate independently of Sites. Use a private repository and restrict readers to the intended audience. The desktop and phone can be switched off.

## Host the full private guide

1. On an always-on Linux host, give the guide a permanent HTTPS hostname. Install Python 3.12+, Caddy and, for GitHub-driven deployment, a dedicated self-hosted GitHub Actions runner labelled `guide-private`. Register this runner only to the private repository. Use a runner service that starts automatically after boot.
2. Set `GUIDE_DEPLOY_ROOT` to an absolute, private directory writable by the runner. Grant the Caddy service user traversal of the root and read/traverse permission on the release directories and files. One Linux option is a default read ACL for the Caddy user on `releases`, plus traversal permission on its ancestors. Keep `state` private to the updater. Confirm the web service can read a published file before enabling the hostname.
3. Configure Caddy with [Caddyfile](Caddyfile). Set `GUIDE_DOMAIN`, `GUIDE_DEPLOY_ROOT` and a bcrypt `GUIDE_PASSWORD_HASH` in its service environment. Generate the hash interactively using `caddy hash-password`. Keep the plaintext password in a password manager. Only `current` is a web root. The root, JSON, icons and worker all require the same login. Use a private browser profile on shared devices because the guide supports offline storage.
4. In the private repository, set Actions variable `GUIDE_HOST=self-hosted`. For personal use on the owner-only host, set `GUIDE_PRIVATE_VIRGIN=1`. An authorised XMLTV export can be supplied as secret `GUIDE_XMLTV_URL` with variable `GUIDE_XMLTV_PROVENANCE` set to the provider’s separate public source page. Keep provider terms, territory and retention rights with the subscription.
5. The default-branch workflow runs after a main-branch push, six times daily, or via **Actions → Refresh and deploy Irish guide → Run workflow**. The manual trigger forces fresh checks. Tests, ingestion and publication checks precede an atomic switch to the new release. Persistent data lives in `state`. The two latest releases are available for recovery.
6. Verify anonymous HTTPS requests to both `/` and `/data/schedule.json` return 401. Sign in, inspect **Source health**, and compare its update timestamp after a scheduled run. The Pages and self-hosted branches of the workflow deploy to different targets.

GitHub Actions requests publication at 06:07, 09:07, 12:07, 15:07, 18:07 and 21:07 in Europe/Dublin. GitHub applies daylight-saving changes. The seven-minute offset avoids the busiest minute of each hour. Actions can queue or miss a scheduled event. The release heading gives the actual check time. The Actions **schedule** event filter shows timer-triggered runs separately from pushes and manual refreshes.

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

## GitHub Pages

GitHub documents private Pages publication for organisations using Enterprise Cloud. Private source repositories can otherwise publish publicly. For an eligible organisation with owner-only repository access, enable Pages using GitHub Actions, set its visibility to private, then set the Actions variable `GUIDE_HOST=pages`. Both build and deploy check the Pages API for private visibility. This route disables the private Virgin Media integration and subscription XMLTV import. The deployment URL comes from the successful `deploy-pages` job. [GitHub Pages visibility](https://docs.github.com/en/pages/getting-started-with-github-pages/changing-the-visibility-of-your-github-pages-site)

With no hosting variable configured, Actions publishes the signed-in GitHub edition at the stable daily-guide release and records source counts in its job summary. A validated HTML snapshot and a chronological release description are produced from the same refresh. GitHub serves the attachment as a download. It opens locally with settings, search and date navigation. The release excludes private-only upstream feeds. An existing Linux server can avoid additional hosting charges. Hardware, a domain, GitHub plan and runner-minute allowances depend on the owner’s setup.
