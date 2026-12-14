# Public source register · Version 100

Current controls are in [publication policy](scripts/publication_policy.json) and guide/public_epg.py. See [EPG activation](#authorised-epg-activation-for-the-existing-github-pages-guide) and the [December access review](#authorised-access-review--12-december-2026). Earlier feasibility checks are historical. Only approved minimal schedule facts enter the public guide. A bounded programme form may be derived from an authorised description. Raw descriptions, discovery titles and private profiles stay out.

# Data source feasibility

Probes on 10 December 2026 used public programme guides or documented developer endpoints. A successful response establishes accessibility only. The pilot excludes broadcaster pages where terms disallow extraction or where reuse permission is unclear.

| Source | Probe result and coverage | Rights, limits and decision |
| --- | --- | --- |
| [TVmaze API](https://www.tvmaze.com/api) | IE and GB dated linear JSON returned 1 and 20 episodes respectively on 10 December. The Irish web date query returned an empty list. UK dates sometimes have more entries. | Free with no key. CC BY-SA with attribution to TVmaze. At least 20 requests per 10 seconds per IP. Dated requests and conditional caching. Sparse episodic coverage. |
| [Virgin Media Television](https://www.virginmediatelevision.ie/tv-guide) | Current dated guide served four Virgin linear channels with local times. A `?date=` query silently returned today's guide. | [Terms](https://www.virginmediatelevision.ie/terms-and-conditions) allow own personal, non-commercial use. Private pilot only, limited to schedule facts, with robots and date checks. No descriptions, images or copied branding. |
| [RTÉ](https://www.rte.ie/entertainment/tv-listings/) | Guide and related endpoints returned 403 with an explicit automated access prohibition. | Direct adapter excluded. Irish linear TVmaze entries and a separately authorised EPG are alternatives. |
| [BBC](https://www.bbc.co.uk/iplayer/guide) | Dated BBC One and BBC Two guides and Sounds schedules returned structured data. | [robots and terms](https://www.bbc.co.uk/robots.txt) oppose automated extraction and dataset creation. TVmaze carries a limited subset independently. BBC streaming access is a separate geography question. |
| [ITV](https://www.itv.com/watch/tv-guide) | Today and tomorrow UK guide returned embedded structured schedule data. | [Terms](https://www.itv.com/terms/articles/itv-services) prohibit data extraction. Excluded. No inference of ITVX access in Ireland. |
| [Channel 4](https://www.channel4.com/tv-guide) | Confirmed dated EPG HTML including Film4. | [Terms](https://www.channel4.com/4viewers/ts-and-cs) bar automated collection without approval. Excluded. |
| [Channel 5](https://www.channel5.com/) | The guide path redirected to geographic restriction. | No direct automation. 5 News is available intermittently via TVmaze GB. Provider-dependent linear access. |
| [TG4](https://www.tg4.ie/en/) | Home page accessible. Candidate dated schedule URLs did not return a usable authorised guide. | Direct feed unsupported. TVmaze or authorised XMLTV can supply entries. |
| [TheSportsDB API](https://www.thesportsdb.com/documentation) | Free daily fixture endpoints accessible. Free season queries were incomplete, and Irish event TV request returned no payload. | Free public developer key. Retain dated fixture facts and event links only. Seasonal gaps and Irish rights checked independently. |
| [Jolpica F1](https://github.com/jolpica/jolpica-f1) | 2026 timed rounds returned, 2027 endpoint returned no rounds in December probe. | Public Ergast-compatible API, no key. 500 requests/hour and 4/sec documented limits. Race times only. Rights verified via [official broadcaster listing](https://www.formula1.com/en/information/f1-broadcast-information.45y3LNsT1D6VoK0ZmX8ciJ) where stated. |
| [NBA League Pass](https://support.watch.nba.com/hc/en-us/articles/115002481154-League-Pass-Blackout-Guide) | Official guide states games are live outside US and Canada. | Rights reference. Separate League Pass subscription. |
| ESPN site API and URC official site | ESPN same-day scoreboard returned NBA and NFL fixture times, US TV data. URC public link redirected to an app shell. | No production use of undocumentated ESPN endpoint. Neither response supplies reliable Irish broadcasts. |
| Netflix, MUBI, Apple | Netflix press calendar selected France or errored on tested Irish queries. MUBI IE catalogue accessible with no reliable release dates. Apple Irish press path returned 404. | No location overrides, guessing dates or deriving availability from catalogue presence. Dated TVmaze IE releases and individually verified announcements can be used. |
| TMDB | Developer API identified. | Credentials and attribution needed. Country watch-provider data cannot establish the date a title joined a service. No credential required by pilot. |
| Entertainment.ie, WhatsOnTVNow.ie, WherestheMatch, TVGuide.co.uk | Independent listings candidates. TVGuide.co.uk guide returned UK listings HTML. | No permission found for dataset extraction or republication. Individual programme facts may be checked editorially with attribution. There is no bulk adapter for these services. |
| [Schedules Direct](https://www.schedulesdirect.org/) | JSON documentation describes approximately 20 days and international countries. | Personal use and approved projects. An account and lineup check are needed. Schedules Direct advertises US$35/year. Confirm Irish lineup and current price before subscribing. |
| [Gracenote](https://gracenote.com/tv-listings/) and other commercial EPG options | Licensing lead. | Quote required. Request Irish lineups, LCNs, corrections, retention and intended distribution permissions. |
| User-authorised XMLTV | Pilot accepts an attributable XMLTV file supplied under permission. | Rights belong to the provider. No unlicensed aggregated XMLTV or IPTV EPG is bundled. |

Use [TVmaze](https://www.tvmaze.com/) linked attribution for its listings. Any reused TVmaze data remains under [CC BY-SA](https://creativecommons.org/licenses/by-sa/4.0/). The separate software licence covers application code.

[Premier Sports Ireland](https://premiersportsireland.com/) published specific Irish live coverage slots for selected December rugby fixtures, including Bristol Bears v Munster at 19:45 on 12 December. The fixture feed establishes the 20:00 kickoff separately. The guide stores six individually checked broadcast facts with a verification timestamp. It does not import the broadcaster's schedule catalogue. Follow-up subscription information comes from [Premier Sports Ireland](https://premiersportsireland.com/how-to-watch/) and territory corroboration from [EPCR](https://www.epcrugby.com/where-to-watch-full-list).

Schedules Direct explicitly includes Ireland in its [SD-JSON regions](https://www.schedulesdirect.org/regions). Membership is advertised at US$35 per year or US$9 for two months with a seven-day free trial. Verify the actual channel lineup and eligibility for this private Site before committing to a service. [Schedules Direct](https://www.schedulesdirect.org/)

## Independent migration sources

- Radio New Zealand Limited publishes dated RNZ Concert schedule XML and expressly permits software to display parts of its schedules with attribution. The adapter retains the exact title and original offset timestamp, calculates Irish display time and links to the official dated schedule. Images, programme notes and audio are excluded. [Schedule example](https://www.rnz.co.nz/concert/schedules/20261211.xml) · [Adaptation terms](https://www.rnz.co.nz/about/legal) · [CC BY-ND 3.0 NZ](https://creativecommons.org/licenses/by-nd/3.0/nz/)
- The migration records a small editorial selection of dated Irish and UK transmission facts. Names, outlet and reported start/end instants are attributed on each row. Checks cover RTÉ One, UTV, BBC One NI and selected BBC Radio 3 Unwind programmes. These records age after 36 hours and expire from the rolling window. [RTÉ One listings](https://whatsontvnow.ie/rte-one) · [UTV listings](https://whatsontvnow.ie/utv) · [Radio-Lists](https://www.radio-lists.org.uk/3u/3u_2026-12-05.html)
- Sky Sports’ event page names the channel and coverage start for selected Pittsburgh and San Francisco games. Sky Ireland identifies its NFL subscription offering. A conflicting double-booking on December 13 was left unverified. [Sky schedule](https://www.skysports.com/watch/nfl-on-sky) · [Sky Ireland Sports](https://www.sky.com/ie/tv/sports)
- The selected Premier Sports rugby matches display NOW Sports Extra Membership and Sky Ireland Sports Extra under Irish viewing options. [Premier Sports Ireland](https://premiersportsireland.com/how-to-watch/)
- The production parser supports licensed local or private HTTPS XMLTV, including compressed exports and named sports subchannels. An authenticated subscription and appropriate reuse rights must come from the provider. Local cache, feed URL and generated schedule are excluded from Git.


The public GitHub build uses TVmaze, RNZ Concert, Jolpica F1 and individually checked broadcast facts. Virgin Media’s personal-use guide, provider XMLTV, arbitrary imported announcements and the TheSportsDB development key are excluded. [TheSportsDB terms](https://www.thesportsdb.com/docs_terms_of_use.php)

## Global streaming discovery (Phase 2, local implementation)

TVmaze's `schedule/web?country=&date=YYYY-MM-DD` supplies global web releases; the GB-scoped query is supplementary. The December 11 sample contains 59 episode records globally (43 retained by the guide's initial platform allowlist), grouped into 15 series/platform/date candidates. Neither global nor GB discovery confirms an Irish release date or Irish subscription availability.

The global adapter checks today plus seven days; GB checks today and tomorrow until evidence justifies expanding coverage. Existing 6/24-hour refresh intervals apply. The private/local review queue, `.cache/streaming-candidates.json` (or `.cache/public/streaming-candidates.json` for the public updater), contains only candidate identities, dates, platform labels and discovery provenance. It is not a Pages or release asset. Existing confirmed Irish records with the same episode, date and platform clear the review queue; no candidate is automatically promoted. Reviewers must corroborate Irish access and the exact release date before using the existing verified-announcement mechanism. The public deployment still excludes arbitrary imported announcements. The public source-health report exposes aggregate candidate counts only. TVmaze attribution and CC BY-SA obligations continue to apply. No third-party artwork or summaries are imported by this adapter.

## Optional TMDB enrichment (Phase 2, local implementation)

See [developer FAQ](https://developer.themoviedb.org/docs/faq), [authentication](https://developer.themoviedb.org/docs/authentication-application), [search and details](https://developer.themoviedb.org/docs/search-and-query-for-details) and [approved logos](https://www.themoviedb.org/about/logos-attribution). Enable only after reviewing accepted developer terms, rotating the exposed credential, installing an unmodified approved PNG at `site/tmdb-logo.png`, and setting repository variable `TMDB_METADATA_ENABLED=1`. The secret `TMDB_READ_ACCESS_TOKEN` is exposed only to the refresh step. Enrichment never determines Irish access or release dates. It accepts stable IDs or a unique exact title and original year, refuses ambiguous matches, uses a 24-request/60-second soft budget and caches only selected metadata (not raw responses or credentials). The cache is separate from site assets. Artwork paths are validated but not rendered in this increment. Public and portable builds require the logo when enriched records exist; the portable edition embeds the approved PNG. No live credential was used during development.

## Phase 2 — Sky EPG offline adapter

The owner supplied three regional directory samples and seven dated TV/sports schedule samples on 11 December 2026. `guide/sky_services.py` records a curated 58-service identity seed set (Ireland first, NI for UTV and the separate Channel 4 variant, London for supplementary channels). `guide/sky_epg.py` is an offline parser only: it is **not registered in refresh jobs or enabled by a flag**. It checks service/date identity, normalises timestamps and detects gaps, overlaps and conflicting duplicate slots. Provider flags are descriptive, not proof of first run, live fixture, HD transmission or Irish access. The parser retains boundary programmes and distinct repeat airings. All output is explicitly ineligible for public publication and access/status remains unverified. Directory and schedule access does not establish reuse permission; require an authorised scope before any network integration. Do not copy raw supplied sample data into the repository. See the phase handoff for results and remaining decisions.

The public Pages and portable-release builders share `scripts/publication_policy.json`; validators reject restricted or missing nested alternative/corroboration provenance and explicitly blocked rows. This prevents offline Sky rows entering published listings, but is not itself a legal review or a guarantee against deliberately mislabelled provenance.

## Phase 2 BBC RMS offline discovery (11 December 2026)

The owner supplied saved Radio 3 and Radio 3 Unwind responses using `https://rms.api.bbc.co.uk/v2/broadcasts/schedules/{service_id}/{YYYY-MM-DD}`. The two tested service IDs are `bbc_radio_three` and `bbc_radio_three_unwind`. A Christmas Day request on December 11 returned an explicit 30-days-past/7-days-future date limit. This is an observed inclusive request window, not a guaranteed schedule horizon.

`guide/bbc_rms.py` parses saved data only. It retains distinct broadcast identities, original programme identity, optional synopses and image templates, and uses top-level timing and service, not nested playable metadata. All rows are unverified and ineligible for public distribution. Null playable items do not invalidate broadcasts; playback availability is not Irish rights evidence. Automated access, caching, artwork use and public display permissions remain unresolved. No live job or activation toggle is registered. Do not copy raw sample payloads or parsed third-party data into public Git history, releases, Pages or artifacts. Use synthetic fixtures for tests. Until permission is established, retain independently verified editorial facts and official station reference links where appropriate.

## Phase 2 — Film Release Calendar offline discovery

The owner supplied the Irish all-release ICS snapshot from `https://filmcalendar.app/api/calendar?region=IE&type=all`. Its dated events carry TMDB IDs, all-day dates, a theatrical/digital/both category and sometimes a streaming provider label. `guide/film_calendar.py` parses the observed non-recurring VEVENT subset, unfolds UTF-8 lines, validates Irish calendar identity and matching film URLs, distinguishes release types, and keeps unknown platforms unknown. The feed timestamp is not an independent rights or freshness verification. The supplied snapshot contained 225 events and 220 distinct TMDB IDs; only nine digital-capable events were dated December 11 or later (six labelled Netflix and three without a known provider). Digital does not necessarily mean subscription streaming. No production job, network fetch, TMDB request or promotion is enabled. Every candidate has `publicationEligible=false` and unverified Irish availability. Public reuse rights are unresolved; use the feed as a supplementary reference, not a complete Irish release catalogue. Do not copy raw data or offline candidate output into public assets or Git history. The `type=digital` URL remains untested. Theatrical-only events stay outside streaming discovery. Use independent Irish platform/date evidence and the existing verified-announcement process before any eligible film listing is created.

## Sports classification (increment 6)

The shared offline classifier (`guide/sport.py`) derives descriptive coverage types and scoped team/competition aliases from existing listings. It uses exact team aliases in recognised NFL, NBA and rugby competitions, including a leading continuation of an explicitly truncated title. It does not infer a fixture from an incidental synopsis mention. Explicit highlights, previews, studio programmes, documentaries and replays take precedence over a live label; a provider-labelled live event is not independently verified coverage. Existing broadcast/fixture times, rights, source eligibility, IDs and status are not changed. No new source or network request is introduced. Sky samples remain offline-only; the current permitted refresh also uses the classifier. Review uncertain coverage rather than assuming it is a replay or live match.

## Release quality and retained editions

The refresh gates require at least one fresh, confirmed, remaining network-backed listing (not a manual announcement or discovery candidate). Successful empty sport/streaming checks are not outages by themselves. A compact, distribution-scoped accepted coverage reference compares remaining broadcasts on the same near-term dates (today/tomorrow, including an ongoing overnight broadcast), rather than comparing different days. The conservative initial thresholds reject loss of at least 75% of four or more expected rows or loss of at least two thirds of three or more channels when a relevant feed has failed, or when established linear/radio coverage collapses. The reference expires after 36 hours, with a diagnostic warning; this avoids permanently locking the pipeline after an extended outage. A rejected refresh leaves the existing schedule and accepted unit/reference cache unchanged and exits nonzero before deployment. GitHub Actions restores the reference alongside its existing public cache. It describes the accepted build, not a separately verified Pages deployment. A small or partial first edition can still pass; the gate does not establish comprehensive coverage, independently verify provider claims, or detect all gradual degradation. Metadata/discovery-only successes cannot make stale programme rows fresh. Cached rows retain their verification timestamps and age limits; the browser recalculates age even in retained and offline editions. Manual announcements require their own explicit verification timestamp and expire after 36 hours. Production calibration remains necessary.

## Authorised EPG activation for the existing GitHub Pages guide

The owner confirmed permission for integration into the existing public guide on 11 December 2026. The public workflow now requests the validated regional Sky lineup, BBC Radio 3 and Radio 3 Unwind, and the Virgin schedule only as a fallback where its access policy permits. The original offline source IDs remain prohibited in public outputs. The new IDs carry only programme facts and derived classification, without raw descriptions, artwork, playback claims, credentials or private caches. Film Calendar supplies discovery aggregates, not confirmed Irish streaming releases. The workflow retains its existing refresh cadence, a 100-request EPG budget per run, a one-and-a-half-second minimum request interval and a seven-day EPG planning window. Actual coverage depends on successful service identity and full-day schedule checks; do not assume all service-days are populated in one run. Provider access blocks and rate limits must be respected. Disable the workflow's GUIDE_AUTHORISED_EPG flag if permission changes.

### Cinema and radio coverage refinement

Seven additional Irish Sky Cinema services use exact identities from the saved ROI directory dated 11 December 2026: Christmas, Animation, Family, Comedy, Thriller, Drama and Sci-Fi/Horror. Service identity and day coverage still require validation at retrieval. Weekend sports take precedence, followed by cinema and selected radio service checks for the next two days, within the existing request budget. The browser enables radio for new preferences and honours existing explicit opt-outs. Unverified Irish BBC radio playback remains labelled, and access-only filtering excludes it. The cinema discovery shelf is schedule-based; it does not invent a rating, genre or personal fit.

### Editorial coverage pass (11 December 2026)

Wrestlepalooza: Perth is sourced from WWE's 2026 event page and Netflix's Irish title page; AEW Dynamite on ITV4 is a delayed UK broadcast, provider-dependent in Ireland. AEW Worlds End has an announced US date only. No results or invented live times. RTÉ Gold has dated verified programme entries for 11–13 December from IrishRadioLive; these are a short-lived manual supplement and not an automated station feed. Christmas FM variants have station links only pending current dated programme evidence. The new channelChecks map reports complete, failed and deferred service-day checks, not just row counts. Registered channels with no feed are not claimed covered.

### Live wrestling and curated listening (11 December 2026)

WWE dated programme information: official WWE event pages, the dated weekly broadcast article, and Netflix Ireland title pages/Netflix live event help. Correction verified 14 December: WWE announced two separate Raw broadcasts on 14 December, Perth at 6am ET (11:00 Dublin) and the John Cena Classic at 8pm ET (01:00 Dublin on 15 December). NXT TLC is dated and explicitly internationally on Netflix. The December 15 regular NXT episode is not assumed in the presence of Worlds Collide. AEW: MyAEW is a primary viewing link, not an archive schedule. The official AEW Dynamite page provides the December 16 event and regular broadcast slot, and MyAEW publishes its December 20 UTC Worlds End stream start. The latter requires a PPV or eligible package; individual regional/entitlement changes remain possible. No Collision live stream is inferred from a joint arena taping or an ITV4 replay. These dated announcements have real check timestamps and retain the existing verification-age safeguards; they are not an automatic recurring wrestling feed. Radio is selected by programme and genre, four per date, up to two per station and theme; full radio schedules remain in Radio. No generic schedule is fabricated.

### Flagship TV and weekly planning

RTÉ's dated Late Late Christmas special announcement (11 December), and contemporary schedules, establish the 21:35 RTÉ One broadcast. Guest names are deliberately omitted because the lineup changed. RTÉ's own 8 December awards announcement establishes 19 December at 20:05. The 18 December Handel's Messiah radio announcement is date-only until a dated airtime is checked. Movies and Musicals is a dated 12 December Lyric FM schedule supplement. Verified announcements retain genuine check timestamps; future schedules are not silently reverified. Seven-day EPG priority now covers core Irish and UK television, sport and radio across the supported window before less relevant channels. No request-limit or cadence increase. Next-week planning distinguishes advance announcements from full channel checks. Radio highlights avoid routine nightly/continuous formats, with up to three different themes/stations and dated specials first.

### Named listening favourites

Movies and Musicals, Marty in the Morning (RTÉ Lyric FM), and Gold Breakfast (RTÉ Gold only) are explicit recurring editorial favourites. Match verified schedule titles including presenter suffixes, not a guessed weekly timetable. They have their own section and are exempt from the three discretionary highlights quota, including weekly planning. Opera Night, Opera on 3 and Opera on Sunday remain eligible, higher-priority discretionary picks. Existing radio opt-out, access controls and freshness checks still apply. RTÉ's November 2026 Lyric FM programme announcement corroborates the regular formats; the RTÉ Gold schedule source is not an automated current feed, so no future Gold Breakfast airtime is inferred.

Named favourites now also include BBC Radio 3's Through the Night and BBC Radio 3 Unwind's Classical Wind Down and Cinematic Soundtracks. Classical Unwind is a discretionary programme pick. The regular favourites shelf no longer has a hard three-item limit; the separate discovery shelf remains capped at three. Dated schedule evidence, radio opt-out and Irish access labels are unchanged.

Premium wrestling uses explicit verified event-format metadata (PLE or PPV), independent of subscription price. Wrestlepalooza, NXT TLC and Worlds End have been marked using the existing dated source records. Weekly TV specials are not automatically premium events. Followed verified live premium events lead the daily and weekly editions and have a seven-day advance shelf, subject to normal freshness, access and hidden-item controls. No new event times or rights claims were added.

### Daily edition and film editorial standards

For You is strictly the selected Irish civil date, including its chronology and Now & Next sidebar (only on today's date). Weekly and fourteen-day planning are separate, reachable from the range buttons and Next week. No station-link directory at the bottom of either radio or For You; individual sourced programme links remain. The film catalogue contains editorial judgements rather than fabricated scores: classic (standing recommendation), major (mainstream television), acclaimed (also suitable for specialist channels). Sky Cinema, Film4 and other specialist film channels require stronger evidence or a personal favourite; main free-to-air / mainstream channels have a lower threshold for major films. UK reception remains provider-dependent. Confirmed available ratings may qualify a film; no arbitrary schedule-only film picks. Title-only EPG records do not guarantee remake identity, and incompatible known years invalidate catalogue details. Classics are not capped by the ordinary film shortlist, including the weekly planner. No film schedule times are invented and TMDB integration remains separately gated.

## Version 75 editorial checks, 12 December 2026

[Christmas FM](https://christmasfm.com/about-us/schedule/) supplied selected 12–13 December programme times in Dublin. [EPCR](https://www.epcrugby.com/) club pages supply kickoffs, with individual links and check times in the records. [Premier Sports Ireland](https://premiersportsireland.com/) and its [package information](https://premiersportsireland.com/how-to-watch/) establish separate coverage and viewing facts. [EVOKE](https://evoke.ie/2026/12/01/entertainment/tv/film-tv-december-2026) lists Emily in Paris season six on Netflix on 24 December. [Netflix Ireland](https://www.netflix.com/ie/title/81037371) corroborates the title and service, without independently confirming the date. These checks do not establish ongoing access or a recurring source job.

## Version 80 line-ups

Individual programme credits were checked on 12 December 2026 using [Christmas FM](https://christmasfm.com/about-us/schedule/) and the TVmaze episode records for [John Major](https://www.tvmaze.com/episodes/3842294/my-life-at-christmas-with-anita-rani-3x02-john-major), [Charlene White](https://www.tvmaze.com/episodes/3842295/my-life-at-christmas-with-anita-rani-3x03-charlene-white) and [The Graham Norton Show 34×13](https://www.tvmaze.com/episodes/3833182/the-graham-norton-show-34x13-dwayne-the-rock-johnson-kevin-hart-jack-black-suranne-jones-the-pretty-reckless). TVmaze facts retain CC BY-SA attribution. The local episode credit table cannot create a listing or renew a schedule. The Messiah performer was already named in the stored RTÉ announcement and retains the original check date. Cast, genres and short editorial notes in the film catalogue support taste matching. A title alone cannot resolve every remake.

## Authorised access review · 12 December 2026

No new feed, access grant, request or polling budget. The official RTÉ Gold page returned 403 from the review environment. Third-party radio directories were also unavailable. [Christmas FM Classics](https://play.christmasfm.com/classics/) identified the stream without a dated grid. Selected verified RTÉ Gold and Christmas FM evidence expires normally.

Reviewed [Netflix Ireland](https://www.netflix.com/ie/), [Prime Video](https://www.primevideo.com/region/eu/), [Disney+](https://www.disneyplus.com/en-ie), [Apple TV](https://tv.apple.com/ie), [NOW Ireland](https://www.nowtv.com/ie), [Paramount+](https://www.paramountplus.com/ie/) and [Virgin Media Play](https://play.virginmediatelevision.ie/). Apple TV+ maps to Apple TV. The Prime regional landing page alone cannot establish Irish availability. Requests for RTÉ Player and HBO Max Ireland were blocked here. Service discovery and aliases confer no rights. Only an Irish dated web release or an explicitly verified Irish listing with rights evidence qualifies. Promotional and transactional material is excluded. Group episodes by service, civil date, series and season.

## Version 300

### Irish streaming review, 13 December 2026

This desk review uses the existing permitted queues, the service checks above and public documentation. The [TVmaze web schedule](https://www.tvmaze.com/api) accepts a country and date. The existing public API needs no account or fee and retains its CC BY-SA attribution. The IE check returned no releases. The global and GB queues contained 59 unconfirmed episodes in total. The Irish Film Calendar added four film leads, three without a known service. These aggregates are safe to publish. Neither queue proves that a specific subscription or player gains the title on that date.

| Service | Unconfirmed episodes | Irish date and release type | Ongoing verification |
|---|---:|---|---|
| Netflix | 35 | One separate verified Irish season premiere on 24 December, Emily in Paris. [Irish reporting](https://evoke.ie/2026/12/01/entertainment/tv/film-tv-december-2026) and [Irish title page](https://www.netflix.com/ie/title/81037371) | Check both territory and season manually. A press calendar can change region. |
| Disney+ | 0 | Irish storefront, no verified dated addition | Check local releases individually. |
| Prime Video | 10 | Regional availability does not distinguish an Irish subscription premiere from a transaction | Confirm market and included offer for each title. |
| Apple TV+ | 6 | Irish Apple TV store also sells titles | Verify Apple subscription and date separately. |
| HBO Max | 2 | Irish service access was blocked in the prior review | No automated fallback to another country. |
| NOW | 0 | No evidenced Irish membership start date for a new title | Check the package and date, independently of Sky linear slots. |
| Paramount+ | 6 | Irish landing page, no corroborated new Irish episode | Global episodes require local confirmation. |
| MUBI | 0 | The Irish catalogue lacks evidence of first availability in this sample | A catalogue snapshot cannot establish a release. |
| RTÉ Player | 0 | Access restriction on prior check, no verified on-demand premiere | Never infer a player release from a transmission. |
| Virgin Media Play | 0 | No confirmed player debut from the linear guide | Separate permission and dated player evidence needed. |
| [TG4 Player](https://www.tg4.ie/en/player/) | 0 | Public programmes and schedule, no verified player debut in the sample | Separate live, replay and first availability. |

For each first-party route above, no approved automated republication arrangement for this public and downloadable edition was established. Reading public pages needs no new account here. Feed authentication and licence costs remain unknown. Maintaining eleven separate storefront scrapers would be high effort and is outside the current permissions. Zero leads means only that this check produced none.

[JustWatch](https://partners.justwatch.com/) requires partner registration. Price, reuse and historical Irish start-date coverage need a partner agreement. [Watchmode](https://api.watchmode.com/) lists Ireland and separates subscription offers. Its free non-commercial developer tier requires a key and attribution, advertises 2,500 monthly credits and up to three countries, and has cache/deletion conditions. A change to a source record is insufficient evidence of an Irish premiere. Confirm rights for durable offline copies and first-availability semantics before any integration. No accounts, credits, polling or attribution changed. The [TMDB prerequisites](#optional-tmdb-enrichment-phase-2-local-implementation) remain unchanged. Identifiers, credits and original years would help with remakes only where the upstream row provides an ID or year.

### Editorial evidence

The authorised schedule supplies times and outlets. Film notes are original editorial observations. The Academy records confirm [Winton Hoch’s colour cinematography](https://www.oscars.org/oscars/ceremonies/1950), [Pietro Scalia’s editing](https://www.oscars.org/oscars/ceremonies/2002) and [Christopher Rouse’s editing](https://www.oscars.org/oscars/ceremonies/2008). The [2023 Air synopsis](https://www.rottentomatoes.com/m/air_2023) identifies the Jordan story. Award or review evidence alone does not determine a recommendation. No review text, audience data, artwork or viewing history was imported.


## V318 — Virgin fallback cache scope

The authorised Virgin fallback keeps minimal schedule facts for its existing four
services for the requested civil day (including genuine overnight overlap).
The persistent cache is independent of which Sky services succeeded in the
current refresh; the publication projection suppresses fallback rows only
where current successful Sky evidence exists. A legacy subset is rechecked
when needed, without renewing retained evidence on failure. Successful
retrieval is not a claim of complete service-day coverage. No new provider,
permission, request budget or normal fallback TTL is introduced.


## V319 — cached service-day identity

Before reuse or priority ordering, authorised EPG listing units must match the
recorded source, requested date, and registered service identity. Sky and BBC
schedule URLs must identify that exact requested service and day; genuine
overnight records retain their own Irish start date. Mismatched units cannot
renew verification or be carried forward as yesterday's valid schedule.
Legacy Virgin migration retains authorised dated facts on failure; no new
source, service mapping, request budget or permission is introduced.


## V320 — malformed cache history recovery

Invalid, future-dated or chronologically inconsistent cache timestamps cannot
supply verification evidence, retained rows or cache-priority ordering.
Malformed HTTP cache records cannot supply a cached response or conditional
request headers. Recovery follows the existing bounded request policy and
normal publication gates. The authorised EPG reference migration also applies
the service-day identity check. No cadence, budget or source permission changes.


## V321 — linear episode identity evidence

The TVmaze linear schedule adapter retains an explicitly supplied non-negative
integer episode number. Missing or malformed values are not inferred from
titles or URL slugs. A broadcaster Christmas-special title may corroborate
the corresponding series episode only with exact channel, slot, market,
structured season/episode and matching series/special slug evidence.
Explicit episode or season disagreements remain unresolved. Existing cached
rows acquire the new field on their normal authorised recheck; no forced
provider refresh or additional request budget is introduced.


## V322 — explicit same-slot episode numbering disagreements

Fresh confirmed Sky and TVmaze linear records with an identical channel,
start, title and TV/news/soap category retain separate records when explicit
positive season or episode numbers disagree. Numbering schemes may legitimately
differ; this is a review signal rather than proof of two broadcasts. The curated
views offer the current broadcaster schedule for that exact slot without
merging or borrowing metadata; explicitly saved supplemental records remain
available. Raw listings and aggregate review diagnostics retain both records.
No title-slug inference, additional provider access or request changes.
