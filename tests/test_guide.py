from datetime import UTC, date, datetime
from pathlib import Path
from unittest import TestCase
from urllib.error import URLError

from guide.model import iso, listing, local_date, reconciled, utc
from guide.refresh import Job, published_snapshot, run_job
from guide.sources import sportsdb, tvmaze, xmltv


SOURCE = "https://example.test/synthetic"
FIXTURES = Path(__file__).parent / "fixtures"


class VerifiedStageTests(TestCase):
    def test_explicit_stage_metadata_survives_verified_import(self):
        import json
        from tempfile import TemporaryDirectory
        from guide.sources import verified_entries
        with TemporaryDirectory() as temp:
            path = Path(temp) / "entries.json"
            path.write_text(json.dumps([{"title":"Synthetic World Darts Championship", "category":"Sport", "url":SOURCE, "channel":"sky-sports-main-event", "start":"2026-12-11T20:00:00Z", "stage":"QF"}]))
            row = next(verified_entries(path))
            self.assertEqual(row["stage"], "QF")
            self.assertEqual(row["source"], "verified")

class TimeTests(TestCase):
    def test_winter_and_summer_overnight(self):
        for stamp, day in (("2026-01-08T20:00:00-05:00", "2026-01-09"),
                           ("2026-06-08T20:00:00-04:00", "2026-06-09")):
            self.assertEqual(local_date(stamp), day)
            self.assertTrue(iso(utc(stamp)).endswith("Z"))
            from guide.config import DUBLIN
            self.assertEqual(utc(stamp).astimezone(DUBLIN).strftime("%H:%M"), "01:00")

    def test_clock_changes(self):
        from guide.config import DUBLIN
        spring = [utc(f"2026-03-29T0{hour}:30:00Z").astimezone(DUBLIN).hour for hour in (0, 1)]
        autumn = [utc(f"2026-10-25T0{hour}:30:00Z").astimezone(DUBLIN).hour for hour in (0, 1)]
        self.assertEqual(spring, [0, 2])
        self.assertEqual(autumn, [1, 1])


class ScheduleTests(TestCase):
    def setUp(self):
        self.soap = next(xmltv(FIXTURES / "SYNTHETIC-only.xml", provenance=SOURCE))

    def test_changed_soap_time_comes_from_source(self):
        self.assertEqual(self.soap["start"], "2026-12-10T20:15:00Z")
        self.assertEqual(self.soap["category"], "Soaps")
        self.assertEqual(self.soap["broadcast"], "New")

    def test_cancelled_episode_replaces_old_broadcast(self):
        cancelled = listing("Fair City", "Soaps", "verified", SOURCE, day=self.soap["date"],
                            status="cancelled", episodeId=self.soap["episodeId"], channel="rte-one")
        result = reconciled([self.soap, cancelled])
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["status"], "cancelled")

    def test_reschedule_replaces_old_fixture(self):
        original = listing("Synthetic fixture", "Sport", "sportsdb", SOURCE, start="2026-12-10T21:00:00Z", eventId="fixture")
        changed = listing("Synthetic fixture", "Sport", "verified", SOURCE, start="2026-12-11T21:00:00Z", eventId="fixture",
                          status="rescheduled")
        self.assertEqual(reconciled([original, changed]), [changed])

    def test_coverage_start_reconciles_with_fixture_and_cancellation(self):
        fixture = listing("Synthetic fixture", "Sport", "sportsdb", SOURCE,
                          start="2026-12-10T20:00:00Z", eventId="fixture")
        broadcast = listing("Synthetic fixture", "Sport", "verified", SOURCE,
                            start="2026-12-10T19:45:00Z", channel="premier-sports-1", eventId="fixture",
                            timeKind="Coverage starts", fixtureStart=fixture["start"])
        entries = reconciled([fixture, broadcast])
        self.assertEqual(len(entries), 1)
        self.assertEqual(entries[0]["start"], "2026-12-10T19:45:00Z")
        self.assertEqual(entries[0]["fixtureStart"], "2026-12-10T20:00:00Z")
        cancelled = {**fixture, "status": "cancelled"}
        self.assertEqual(reconciled([cancelled, broadcast]), [cancelled])

    def test_reused_sport_event_id_preserves_distinct_games_and_redzone(self):
        def event(title, channel, teams=None, source="sky-epg-authorised"):
            return listing(title, "Sport", source, SOURCE, channel=channel,
                           start="2026-12-13T20:00:00Z", eventId="reused-event",
                           competition="NFL", **({"teams": teams} if teams else {}))
        eagles = event("Live NFL Eagles @ Colts", "sky-sports-nfl",
                       ["Philadelphia Eagles", "Indianapolis Colts"])
        steelers = event("Live NFL Steelers @ Bengals", "sky-sports-main-event",
                         ["Pittsburgh Steelers", "Cincinnati Bengals"])
        redzone = event("Live NFL RedZone", "sky-sports-mix")
        for rows in ([eagles, steelers, redzone], [redzone, steelers, eagles]):
            result = reconciled(rows)
            self.assertEqual({r["id"] for r in result}, {r["id"] for r in rows})
            self.assertTrue(all(not r.get("alternatives") for r in result))
        simulcast = event("Live NFL Eagles @ Colts", "sky-sports-main-event", eagles["teams"])
        result = reconciled([eagles, simulcast, redzone])
        self.assertEqual(len(result), 2)
        self.assertEqual(sum(len(r.get("alternatives", [])) for r in result), 1)
        verified = event("Live NFL Eagles @ Colts", "sky-sports-mix", eagles["teams"], "verified")
        self.assertEqual(len(reconciled([verified, redzone])), 2)
        fixture = {**steelers, "source": "sportsdb", "market": "unverified",
                   "status": "cancelled", "channel": None}
        broadcast = {**verified, "timeKind": "Coverage starts",
                     "fixtureStart": verified["start"]}
        self.assertEqual(len(reconciled([fixture, broadcast])), 2)

    def test_reused_event_id_cannot_turn_a_replay_or_separate_session_into_an_alternative(self):
        def session(channel, hour, label):
            return listing("World Darts Championship", "Sport", "sky-epg-authorised", SOURCE,
                           start=f"2026-12-14T{hour:02}:00:00Z", end=f"2026-12-14T{hour+3:02}:00:00Z",
                           endConfidence="confirmed", channel=channel, eventId="shared", broadcast=label)
        rows = [session("sky-sports-mix", 12, "Full replay"), session("sky-sports-darts", 12, "Live"),
                session("sky-sports-main-event", 19, "Live")]
        for catalogue in (rows, rows[::-1]):
            self.assertEqual({i["id"] for i in reconciled(catalogue)}, {i["id"] for i in rows})

    def test_duplicate_and_simulcast(self):
        alternative = listing("Fair City", "Soaps", "xmltv", SOURCE, start="2026-12-10T21:15:00Z",
                              episodeId=self.soap["episodeId"], channel="rte-one-plus-1")
        result = reconciled([self.soap, alternative, self.soap])
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["alternatives"][0]["channel"], "rte-one-plus-1")

    def test_reconciled_editorial_radio_retains_confirmed_broadcaster_end(self):
        manual = listing("Cinematic Soundtracks", "Radio", "verified", SOURCE,
                         channel="bbc-radio-3-unwind", start="2026-12-11T20:00:00Z")
        official = listing("Cinematic Soundtracks", "Radio", "bbc-rms-authorised",
                           "https://rms.api.bbc.co.uk/v2/broadcasts/schedules/bbc_radio_three_unwind/2026-12-11",
                           channel="bbc-radio-3-unwind", start=manual["start"],
                           end="2026-12-11T21:00:00Z", endConfidence="confirmed",
                           publicationEligible=True, stale=False)
        for entries in ([manual, official], [official, manual]):
            row, = reconciled(entries)
            self.assertEqual(row["source"], "verified")
            self.assertEqual(row["end"], "2026-12-11T21:00:00Z")
            self.assertEqual(row["endConfidence"], "confirmed")
        for changed in ({**official, "stale": True},
                        {**official, "endConfidence": "estimated"},
                        {**official, "publicationEligible": False},
                        {**official, "status": "cancelled"}):
            self.assertIsNone(reconciled([manual, changed])[0]["end"])
        explicit = {**manual, "end": "2026-12-11T21:15:00Z", "endConfidence": "confirmed"}
        self.assertEqual(reconciled([explicit, official])[0]["end"], explicit["end"])

    def test_expired_supplement_does_not_hide_fresh_broadcaster_slot(self):
        manual = listing("Synthetic documentary", "TV", "verified", SOURCE,
                         channel="rte-one", start="2026-12-11T20:00:00Z", stale=True)
        official = listing("Synthetic documentary", "TV", "sky-epg-authorised", SOURCE,
                           channel="rte-one", start=manual["start"],
                           end="2026-12-11T21:00:00Z", endConfidence="confirmed",
                           publicationEligible=True, stale=False, providerNewFlag=True)
        for entries in ([manual, official], [official, manual]):
            row, = reconciled(entries)
            self.assertEqual(row["source"], "sky-epg-authorised")
            self.assertFalse(row["stale"])
            self.assertTrue(row["providerNewFlag"])
        fresh = {**manual, "stale": False}
        row, = reconciled([fresh, official])
        self.assertEqual(row["source"], "verified")
        self.assertTrue(row["providerNewFlag"])
        row, = reconciled([fresh, {**official, "stale": True}])
        self.assertNotIn("providerNewFlag", row)
        row, = reconciled([{**fresh, "providerNewFlag": False}, official])
        self.assertFalse(row["providerNewFlag"])

    def test_verified_same_day_new_soap_does_not_inherit_secondary_false_flags(self):
        for title in ("Emmerdale", "Coronation Street"):
            common = dict(channel="itv1", start="2026-12-14T20:00:00Z",
                          verifiedAt="2026-12-14T17:04:00Z")
            verified = listing(title, "Soaps", "verified", SOURCE, **common,
                               broadcast="New", originalDate="2026-12-14")
            sky = listing(title, "Soaps", "sky-epg-authorised", SOURCE, **common,
                          providerNewFlag=False, providerNewLabel=False)
            for pair in ([verified, sky], [sky, verified]):
                row, = reconciled(pair)
                self.assertEqual(row["source"], "verified")
                self.assertEqual(row["broadcast"], "New")
                self.assertNotIn("providerNewFlag", row)
                self.assertNotIn("providerNewLabel", row)
            row, = reconciled([sky])
            self.assertFalse(row["providerNewFlag"])
            row, = reconciled([{**verified, "originalDate": None}, sky])
            self.assertFalse(row["providerNewFlag"])
            row, = reconciled([{**verified, "providerNewFlag": False}, sky])
            self.assertFalse(row["providerNewFlag"])
            row, = reconciled([{**verified, "broadcast": "Repeat"}, sky])
            self.assertFalse(row["providerNewFlag"])

    def test_v366_verified_original_magazine_preserves_exact_episode_evidence(self):
        common = dict(channel="bbc-one", start="2026-12-15T19:00:00Z",
                      verifiedAt="2026-12-15T17:00:00Z")
        verified = listing("The One Show", "TV", "verified", SOURCE, **common,
                           broadcast="New", originalDate="2026-12-15")
        sky = listing("The One Show", "TV", "sky-epg-authorised", SOURCE, **common,
                      providerNewFlag=False, providerNewLabel=False)
        for pair in ([verified, sky], [sky, verified]):
            row, = reconciled(pair)
            self.assertEqual(row["source"], "verified")
            self.assertNotIn("providerNewFlag", row)
            self.assertNotIn("providerNewLabel", row)
        self.assertFalse(reconciled([sky])[0]["providerNewFlag"])
        self.assertFalse(reconciled([{**verified, "originalDate": None}, sky])[0]["providerNewFlag"])
        self.assertFalse(reconciled([{**verified, "broadcast": "Repeat"}, sky])[0]["providerNewFlag"])
        self.assertFalse(reconciled([{**verified, "providerNewFlag": False}, sky])[0]["providerNewFlag"])

    def test_same_slot_does_not_import_stale_or_conflicting_metadata(self):
        manual = listing("Synthetic programme", "TV", "verified", SOURCE,
                         channel="rte-one", start="2026-12-11T20:00:00Z", episodeId="ep:1")
        other = listing("Synthetic programme", "TV", "tvmaze-ie", SOURCE,
                        channel="rte-one", start=manual["start"], episodeId="ep:2", seriesId="series:2")
        result, = reconciled([manual, other])
        self.assertNotIn("seriesId", result)
        compatible = {**other, "episodeId": "ep:1"}
        self.assertEqual(reconciled([manual, compatible])[0]["seriesId"], "series:2")
        self.assertNotIn("seriesId", reconciled([manual, {**compatible, "stale": True}])[0])
        self.assertNotIn("seriesId", reconciled([manual, {**compatible, "publicationEligible": False}])[0])

    def test_same_title_slot_preserves_current_explicit_linear_number_disagreements(self):
        sky = listing("Synthetic programme", "TV", "sky-epg-authorised", SOURCE,
                      channel="channel-4", start="2026-12-14T20:00:00Z",
                      season=2026, episodeNumber=4, programmeId="sky:one")
        tv = listing("Synthetic programme", "TV", "tvmaze-gb", SOURCE,
                     channel="channel-4", start=sky["start"], season=14,
                     episodeNumber=4, episodeId="tvmaze:two")
        for rows in ([sky, tv], [tv, sky], [sky, tv, tv]):
            result = reconciled(rows)
            self.assertEqual({row["id"] for row in result}, {sky["id"], tv["id"]})
            self.assertEqual(len(result), 2)
            official = next(row for row in result if row["id"] == sky["id"])
            self.assertNotIn("episodeId", official)
            self.assertFalse(official.get("corroboration"))
        episode_conflict = {**tv, "season":2026, "episodeNumber":5}
        self.assertEqual(len(reconciled([sky, episode_conflict])), 2)
        for supplement in ({**tv, "season":2026}, {**tv, "season":0},
                           {**tv, "stale":True}, {**tv, "publicationEligible":False}):
            self.assertEqual(len(reconciled([sky, supplement])), 1)

    def test_announcement_freshness_is_separate_from_broadcast(self):
        from guide.quality import fresh
        now=utc("2026-12-18T12:00:00Z")
        row={"source":"verified","status":"announced","start":None,"verifiedAt":"2026-12-11T12:00:00Z","maxAgeHours":336}
        self.assertTrue(fresh(row,now))
        self.assertFalse(fresh({**row,"status":"confirmed"},now))
        self.assertFalse(fresh({**row,"start":"2026-12-24T20:00:00Z"},now))
        self.assertFalse(fresh(row,utc("2026-12-26T12:00:00Z")))

    def test_stale_confirmed_correction_does_not_remove_fresh_reschedule(self):
        old=listing("Synthetic programme","TV","verified",SOURCE,channel="rte-one",
                    episodeId="ep",start="2026-12-11T20:00:00Z",stale=True)
        fresh=listing("Synthetic programme","TV","sky-epg-authorised",SOURCE,channel="rte-one",
                      episodeId="ep",start="2026-12-11T21:00:00Z",stale=False)
        self.assertIn(fresh["id"],[row["id"] for row in reconciled([old,fresh])])

    def test_web_release_requires_irish_market_and_no_time(self):
        with self.assertRaises(ValueError):
            listing("Synthetic release", "Streaming", "verified", SOURCE, day="2026-12-10",
                    platform="Synthetic Stream", market="GB")
        with self.assertRaises(ValueError):
            listing("Synthetic release", "Streaming", "verified", SOURCE, day="2026-12-10",
                    platform="Synthetic Stream", market="IE", start="2026-12-10T12:00:00Z")
        release = listing("Synthetic release", "Streaming", "verified", SOURCE, day="2026-12-10",
                          platform="Synthetic Stream", market="IE")
        self.assertIsNone(release["start"])

    def test_us_airing_does_not_confirm_irish_streaming(self):
        episode = {"id": 100, "airdate": "2026-12-10", "url": SOURCE,
                   "_embedded": {"show": {"name": "The Daily Show", "webChannel": {"name": "Example", "country": {"code": "US"}}}}}
        self.assertEqual(tvmaze([episode], market="IE", day="2026-12-10", web=True), [])

    def test_no_assumption_of_friday_broadcast(self):
        self.assertEqual(tvmaze([], market="IE", day="2026-12-11"), [])

    def test_unverified_fixture_does_not_expose_a_broadcaster(self):
        payload = {"events": [{"strLeague": "NFL", "strSport": "American Football",
                               "strHomeTeam": "Philadelphia Eagles", "strAwayTeam": "Synthetic Team",
                               "strTimestamp": "2026-12-11T01:15:00", "dateEvent": "2026-12-11",
                               "strTime": "01:15:00", "idEvent": "100", "strEvent": "Synthetic fixture"}]}
        event = next(sportsdb(payload, queried_date="2026-12-11"))
        self.assertEqual(event["date"], "2026-12-11")
        self.assertEqual(event["market"], "unverified")
        self.assertIsNone(event["platform"])

    def test_news_alias_and_unknown_start(self):
        from guide.config import category_for
        self.assertEqual(category_for("RTE News: Six One and Weather"), "News")
        with self.assertRaises(ValueError):
            listing("Synthetic bulletin", "News", "verified", SOURCE, day="2026-12-10")

    def test_failure_retains_rows_but_marks_stale(self):
        def unreachable():
            raise URLError("synthetic outage")

        started = datetime(2026, 12, 10, 9, tzinfo=UTC)
        job = Job("synthetic", "xmltv", "2026-12-10", 0, unreachable)
        unit = run_job(job, {"source": "xmltv", "day": "2026-12-10", "rows": [self.soap], "succeededAt": "2026-12-10T06:00:00Z"}, started, False)
        result = published_snapshot({"synthetic": unit}, started, date(2026, 12, 10), date(2026, 12, 11))
        self.assertTrue(result["listings"][0]["stale"])
        self.assertEqual(result["lastSuccessful"], "2026-12-10T06:00:00Z")
        self.assertEqual(next(source for source in result["sources"] if source["id"] == "xmltv")["status"], "partial")

    def test_without_history_failure_is_distinct_from_empty_success(self):
        started = datetime(2026, 12, 10, 9, tzinfo=UTC)
        failed = {"source": "tvmaze-web-ie", "day": "2026-12-10", "error": "HTTP 503", "attemptedAt": iso(started)}
        empty = {"source": "tvmaze-ie", "day": "2026-12-10", "rows": [], "succeededAt": iso(started), "attemptedAt": iso(started)}
        result = published_snapshot({"failed": failed, "empty": empty}, started, date(2026, 12, 10), date(2026, 12, 11))
        statuses = {source["id"]: source["status"] for source in result["sources"]}
        self.assertEqual(statuses["tvmaze-web-ie"], "failed")
        self.assertEqual(statuses["tvmaze-ie"], "empty")


class CompletionEvidenceTests(TestCase):
    def test_completion_without_end_requires_dated_evidence(self):
        import json
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from guide.sources import verified_entries
        row = dict(title="Synthetic broadcast", category="TV", url="https://example.test/programme",
                   channel="rte-one", start="2026-12-12T01:00:00Z",
                   completionUrl="https://example.test/complete", completionVerifiedAt="2026-12-12T13:00:00Z")
        with TemporaryDirectory() as folder:
            path = Path(folder) / "entries.json"
            path.write_text(json.dumps([row]))
            item, = verified_entries(path)
            self.assertIsNone(item["end"])
            self.assertEqual(item["completionVerifiedAt"], row["completionVerifiedAt"])
            for change in ({"completionUrl":None},{"completionVerifiedAt":None},{"completionVerifiedAt":"2026-12-12T00:00:00Z"},{"status":"cancelled"}):
                path.write_text(json.dumps([{**row, **change}]))
                with self.assertRaises(ValueError):
                    list(verified_entries(path))


class LinearEpisodeEvidenceTests(TestCase):
    def test_explicit_episode_number_is_preserved_without_inference(self):
        episode = {"id":123, "url":"https://www.tvmaze.com/episodes/123/synthetic-2x03-episode-3",
                   "airstamp":"2026-12-11T20:00:00Z", "airtime":"20:00", "runtime":60,
                   "season":2, "airdate":"2026-12-11",
                   "show":{"name":"Synthetic series","network":{"name":"RTÉ One","country":{"code":"IE"}}}}
        for number in (3, 0):
            item, = tvmaze([{**episode, "number":number}], market="IE", day="2026-12-11")
            self.assertEqual(item["episodeNumber"], number)
        for number in (None, -1, True, "3", 3.5):
            item, = tvmaze([{**episode, "number":number}], market="IE", day="2026-12-11")
            self.assertNotIn("episodeNumber", item)
        item, = tvmaze([episode], market="IE", day="2026-12-11")
        self.assertNotIn("episodeNumber", item)
