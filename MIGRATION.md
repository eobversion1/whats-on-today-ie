# Private migration verification · 10 December 2026

## Release status

The independent application runs from a static release directory. Its first standalone scheduler execution completed at 22:54 Irish time, with 887 genuine listings for the rolling window from 9 to 23 December. The scheduler caught up the 21:00 slot on startup. The first execution triggered by the six-slot GitHub timer is still unobserved. The private Cloud preview is temporary.

The existing Sites project remains active on its previous published version. Its permanent pilot address is https://whats-on-today-ie.eobversion1.chatgpt.site. The private [GitHub repository](https://github.com/eobversion1/whats-on-today-ie) now contains the migration history on main. The push triggered the [test suite](https://github.com/eobversion1/whats-on-today-ie/actions/runs/48669790743) and [source refresh](https://github.com/eobversion1/whats-on-today-ie/actions/runs/48669790290). Both succeeded. The GitHub runner built 207 listings with the private Virgin Media feed disabled. One TheSportsDB team request was rate-limited. Publication steps were skipped because a private hosting target has yet to be configured. A permanent independent website URL remains outstanding.

## What was confirmed

| Area | Verified result |
| --- | --- |
| News | RTÉ One on Friday 11 December carries the One O’Clock News at 13:00, Six One at 18:01 and Nine O’Clock at 21:00. BBC One NI, UTV and Channel 5 have dated bulletins. 5 News at 5 is present at 17:00 on Friday. |
| Soaps | Friday's UTV schedule carries Emmerdale at 20:00 and Coronation Street at 20:30. Irish transmissions are separately attributed. Where sources do not establish an episode identity, the guide preserves each transmission. |
| Sport | Bristol–Munster on Saturday 12 December has coverage on Premier Sports 1 at 19:45 and kickoff at 20:00. Its Irish packages include NOW Sports Extra Membership and Sky Ireland Sports Extra. Pittsburgh at Jacksonville on Tuesday 15 December is listed at 01:10 on Sky Sports NFL and Main Event, with kickoff at 01:15. |
| Radio | The release contains six timed radio listings. Four come from RNZ Concert's automatic licensed feed. Friday evening on BBC Radio 3 Unwind includes Cinematic Soundtracks at 20:00 and Night Tracks at 22:00. Those two transmissions were individually verified. Irish streaming access for Unwind remains unverified. |
| Personalisation | The original team, competition, soap, comedy, news, favourite film and TV lists were carried across. Optional radio genres and exact sports packages extend the settings. Device-specific changes can be carried from the old domain via **Settings → Export preferences** and imported in the replacement. |
| Streaming | The Irish TVmaze web feed returned zero dated rows in this release. The interface reports incomplete platform coverage. |
| Channel distribution | Virgin Media contributed 680 raw rows from eight days across four channels. TVmaze contributed 171 UK linear rows across 14 outlets and seven Irish linear rows. Under Source health, the selected-date channel breakdown includes all mapped outlets with zero verified rows. |
| Feed durability | The independent scheduler and GitHub workflow use the same Python source adapters. Successful source units persist between checks. Failures are reported with prior data marked stale. An empty deployment was rejected and the identical earlier release stayed live. |
| Verification | 18 Python and nine JavaScript tests passed. Desktop navigation, watchlist, preference import/export, search, date controls, online/offline transitions and touch controls passed in Chromium. News, radio, exact sports channels, Irish/UK soaps and horizontal fit passed at 360, 393 and 768 CSS pixels. These were emulated viewports. |
| Hosting controls | The private server configuration returned HTTP 401 for anonymous page, listings, personal profile and service-worker requests. An authorised test account retrieved the real snapshot. Actionlint validated both active workflows. The live personal Cloud preview uses the Cloud portal’s access control. |

## Continuing coverage

TVmaze IE/GB/web, Virgin Media in private mode, TheSportsDB, Jolpica F1 and Radio New Zealand Limited are automated. Individual Sky, Premier Sports, RTÉ, UTV and Radio 3 Unwind records retain their verification times. Teams and regional TV rights, fixtures, and broadcast starts remain separate. Irish XMLTV is optional and requires a licensed source. Full daily RTÉ news, UK soaps, BBC Radio 3 Unwind, Film4, Sky Cinema, other specialist channels and Irish streaming catalogues have incomplete ongoing coverage.

The source and deployment files are private-ready. Generated listings, raw downloads, secrets, service state and browser preferences are excluded from the source distribution. There were no purchases or new recurring charges. Private GitHub Pages requires an eligible Enterprise Cloud organisation. A private Linux host can use the existing server and domain budget. [Deployment instructions](deploy/README.md) · [Data-source register](DATA_SOURCES.md)
