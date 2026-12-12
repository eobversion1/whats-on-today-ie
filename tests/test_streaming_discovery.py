from datetime import UTC, date, datetime
from unittest import TestCase
from unittest.mock import patch
from tempfile import TemporaryDirectory
from pathlib import Path
import json

from guide import refresh
from guide.model import listing, reconciled
from guide.sources import tvmaze
from guide.streaming import candidate_report, coverage_by_platform, discover

DAY = "2026-12-11"
NOW = datetime(2026, 12, 11, 12, tzinfo=UTC)
DATE = date.fromisoformat(DAY)
STAMP = "2026-12-11T12:00:00Z"


def episode(n=1, country=None, platform="Netflix", day=DAY, **changes):
    row = {"id": 1000 + n, "airdate": day, "airtime": "", "airstamp": DAY + "T12:00:00Z",
           "season": 1, "number": n, "url": f"https://www.tvmaze.com/episodes/{1000+n}/synthetic",
           "_embedded": {"show": {"id": 500, "name": "Synthetic Series", "genres": ["Drama"],
                                 "rating": {"average": 9}, "webChannel": {"name": platform, "country": country}}}}
    row.update(changes)
    return row


def unit(rows, source="tvmaze-web-global", **extra):
    return {"source": source, "day": DAY, "succeededAt": STAMP, "attemptedAt": STAMP, "rows": rows, **extra}


class StreamingDiscoveryTests(TestCase):
    def test_global_candidate_not_irish_listing_and_no_invented_time(self):
        row, = discover([episode()], day=DAY)
        self.assertEqual(row["availability"], "unverified")
        self.assertEqual(row["discoveryMarket"], "global")
        for field in ("start", "end", "market", "summary", "image", "category"):
            self.assertNotIn(field, row)
        self.assertEqual(tvmaze([episode()], market="IE", day=DAY, web=True), [])
        with self.assertRaises(ValueError):
            tvmaze([episode(country={"code": "GB"})], market="GB", day=DAY, web=True)

    def test_scope_and_platform_filters(self):
        records = [episode(), episode(2, {"code": "GB"}), episode(3, {"code": "US"}),
                   episode(4, platform="Unrelated service"), episode(5, day="2026-12-12")]
        self.assertEqual([r["episodeId"] for r in discover(records, day=DAY)], ["tvmaze:1001"])
        self.assertEqual([r["episodeId"] for r in discover(records, day=DAY, market="GB")], ["tvmaze:1002"])

    def test_bad_rows_do_not_poison_valid_ones(self):
        missing_country = episode(2)
        del missing_country["_embedded"]["show"]["webChannel"]["country"]
        rows = [None, episode(3, url="https://www.tvmaze.com:bad/episode"),
                episode(4, url="https://wrong.example/episode"),
                episode(5, _embedded=[]), missing_country, episode()]
        self.assertEqual(len(discover(rows, day=DAY)), 1)
        with self.assertRaises(ValueError):
            discover({"error": "wrong response"}, day=DAY)

    def test_candidate_batch_preserves_episode_identity_and_source_evidence(self):
        global_rows = discover([episode(), episode(2), episode()], day=DAY)
        gb_rows = discover([episode(2, {"code": "GB"})], day=DAY, market="GB")
        report, = candidate_report({"global": unit(global_rows), "gb": unit(gb_rows, "tvmaze-web-gb")}, DATE, DATE)
        self.assertEqual(report["episodeCount"], 2)
        self.assertEqual(report["irishAvailability"], "unverified")
        self.assertEqual(len(report["episodes"][1]["discoveryEvidence"]), 2)

    def test_only_exact_fresh_irish_episode_clears_review_queue(self):
        rows = discover([episode(), episode(2)], day=DAY)
        ie, = tvmaze([episode(country={"code": "IE"})], market="IE", day=DAY, web=True)
        units = {"global": unit(rows)}
        report, = candidate_report(units, DATE, DATE, [ie])
        self.assertEqual(report["episodeCount"], 1)
        self.assertEqual(report["episodes"][0]["episodeId"], "tvmaze:1002")
        for wrong in ({**ie, "stale": True}, {**ie, "publicationEligible": False}, {**ie, "date": "2026-12-12"}, {**ie, "platform": "Disney+"},
                      {**ie, "source": "verified", "rightsUrl": None}):
            self.assertEqual(candidate_report(units, DATE, DATE, [wrong])[0]["episodeCount"], 2)

    def test_irish_episode_identity_preserved_through_reconciliation(self):
        rows = tvmaze([episode(country={"code": "IE"}), episode(2, {"code": "IE"})], market="IE", day=DAY, web=True)
        self.assertEqual(len({r["id"] for r in rows}), 2)
        self.assertEqual(len(reconciled(rows + [rows[0]])), 2)
        self.assertEqual({r["episodeNumber"] for r in rows}, {1, 2})

    def test_verified_corroboration_keeps_identity_and_metadata(self):
        row, = tvmaze([episode(country={"code": "IE"})], market="IE", day=DAY, web=True)
        verified = listing("Synthetic Series", "Streaming", "verified", "https://example.test/announcement",
                           day=DAY, platform="Netflix", market="IE", episodeId=row["episodeId"],
                           rightsUrl="https://example.test/irish-rights")
        result, = reconciled([row, verified])
        self.assertEqual(result["source"], "verified")
        self.assertEqual(result["seriesId"], "tvmaze:show:500")
        self.assertEqual(result["episodeNumber"], 1)

    def test_discovery_cannot_enter_listings_or_reset_freshness(self):
        rows = discover([episode()], day=DAY)
        result = refresh.published_snapshot({"global": unit(rows)}, NOW, DATE, DATE)
        self.assertEqual(result["listings"], [])
        self.assertIsNone(result["lastSuccessful"])
        health = next(s for s in result["sources"] if s["id"] == "tvmaze-web-global")
        self.assertEqual((health["count"], health["candidateCount"], health["status"]), (0, 1, "ok"))

    def test_failed_candidate_check_retains_stale_evidence_not_listing(self):
        rows = discover([episode()], day=DAY)
        units = {"global": unit(rows, error="HTTP 503")}
        report, = candidate_report(units, DATE, DATE)
        self.assertTrue(report["episodes"][0]["discoveryEvidence"][0]["stale"])
        result = refresh.published_snapshot(units, NOW, DATE, DATE)
        self.assertEqual(result["listings"], [])
        self.assertEqual(next(s for s in result["sources"] if s["id"] == "tvmaze-web-global")["status"], "partial")

    def test_jobs_bounded_and_scope_urls(self):
        from datetime import timedelta
        calls = []
        class FakeCache:
            def request(self, url, ttl, force=False):
                calls.append(url)
                return "[]"
        plan = list(refresh.jobs(FakeCache(), DATE - timedelta(days=1), DATE + timedelta(days=13), DATE, False))
        discovery = [job for job in plan if job.source in {"tvmaze-web-global", "tvmaze-web-gb"}]
        self.assertEqual(len(discovery), 10)
        for job in discovery:
            job.run()
        self.assertEqual(sum("country=&" in url for url in calls), 8)
        self.assertEqual(sum("country=GB&" in url for url in calls), 2)

    def test_mocked_public_refresh_separates_review_queue(self):
        # Exercise the actual refresh path without external network access.
        rows = discover([episode(), episode(2)], day=DAY)
        ie = tvmaze([episode(country={"code": "IE"})], market="IE", day=DAY, web=True)
        jobs = [refresh.Job("global", "tvmaze-web-global", DAY, 6, lambda: rows),
                refresh.Job("ie", "tvmaze-web-ie", DAY, 6, lambda: ie)]
        with TemporaryDirectory() as folder, patch.object(refresh, "jobs", return_value=jobs):
            path = Path(folder)
            result = refresh.refresh(path / "schedule.json", path / "cache", NOW, 1, False, public=True)
            self.assertEqual(result, 0)
            snapshot = json.loads((path / "schedule.json").read_text())
            queue = json.loads((path / "cache/streaming-candidates.json").read_text())
            self.assertEqual(snapshot["distribution"], "public")
            self.assertEqual(len(snapshot["listings"]), 1)
            self.assertEqual(queue[0]["episodes"][0]["episodeId"], "tvmaze:1002")
            self.assertNotIn("tvmaze:1002", json.dumps(snapshot))


class StreamingCoverageTests(TestCase):
    def test_platform_counts_deduplicate_candidates_and_keep_titles_private(self):
        rows = discover([episode(), episode(2), episode(3, platform="Disney+")], day=DAY)
        ie, = tvmaze([episode(country={"code": "IE"})], market="IE", day=DAY, web=True)
        gb = discover([episode(2, {"code": "GB"})], day=DAY, market="GB")
        units = {"global": unit(rows), "gb": unit(gb, "tvmaze-web-gb")}
        counts = coverage_by_platform(units, DATE, DATE, [ie], ["Netflix", "Disney+"])
        self.assertEqual(counts[DAY]["Netflix"], {"confirmed": 1, "unverifiedEpisodes": 1})
        self.assertEqual(counts[DAY]["Disney+"], {"confirmed": 0, "unverifiedEpisodes": 1})
        self.assertNotIn("Synthetic Series", json.dumps(counts))
        self.assertNotIn("tvmaze:", json.dumps(counts))
        blocked = coverage_by_platform(units, DATE, DATE, [{**ie, "publicationEligible": False}], ["Netflix", "Disney+"])
        self.assertEqual(blocked[DAY]["Netflix"], {"confirmed": 0, "unverifiedEpisodes": 2})


    def test_film_candidates_are_private_and_exactly_cleared(self):
        from guide.streaming import film_candidate_report, film_candidate_counts
        film = {"source":"film-calendar","publicationEligible":False,"calendarRegion":"IE",
                "tmdbId":123,"date":DAY,"title":"Synthetic Film","platform":"Netflix",
                "url":"https://filmcalendar.app/ie/film/123-synthetic","releaseType":"digital"}
        unknown = {**film,"tmdbId":456,"platform":None}
        rows = [film,dict(film),unknown,{**film,"releaseType":"theatrical"},
                {**film,"tmdbId":789,"calendarStatus":"CANCELLED"}]
        units = {"calendar":{"source":"film-calendar-discovery","day":None,"rows":rows,
                              "succeededAt":NOW.isoformat(),"attemptedAt":NOW.isoformat()}}
        report = film_candidate_report(units,DATE,DATE)
        self.assertEqual(len(report),2)
        counts = film_candidate_counts(units,DATE,DATE)
        self.assertEqual(counts[DAY],{"awaitingConfirmation":2,"unknownPlatform":1,"olderEvidence":0})
        self.assertNotIn("Synthetic Film",json.dumps(counts))
        confirmed = listing("Synthetic Film","Streaming","verified","https://example.test/date",
                            day=DAY,platform="Netflix",market="IE",tmdbId=123,broadcast="Premiere",mediaType="movie",
                            rightsUrl="https://example.test/rights")
        self.assertEqual(len(film_candidate_report(units,DATE,DATE,[confirmed])),1)
        self.assertEqual(len(film_candidate_report(units,DATE,DATE,[{**confirmed,"platform":"Disney+"}])),2)
        self.assertEqual(len(film_candidate_report(units,DATE,DATE,[{**confirmed,"stale":True}])),2)
        self.assertEqual(len(film_candidate_report(units,DATE,DATE,[{**confirmed,"publicationEligible":False}])),2)
        snapshot = refresh.published_snapshot(units,NOW,DATE,DATE)
        self.assertEqual(snapshot["listings"],[])
        self.assertNotIn("Synthetic Film",json.dumps(snapshot))
        self.assertEqual(snapshot["streamingCoverage"]["filmCandidatesByDate"],counts)


class ReleaseEligibility(TestCase):
    def test_promos_and_blank_platforms_never_supply_dated_ie_releases(self):
        from guide.streaming import confirmed_release
        for change in (dict(name="Official Trailer"), dict(type="preview"), dict(platform="  "), dict(name="Sneak peek")):
            self.assertFalse(tvmaze([episode(country={"code": "IE"}, **change)], market="IE", day=DAY, web=True))
            self.assertFalse(discover([episode(**change)], day=DAY))
        row, = tvmaze([episode(country={"code": "IE"})], market="IE", day=DAY, web=True)
        self.assertFalse(confirmed_release(dict(row, broadcast="New to catalogue")))
