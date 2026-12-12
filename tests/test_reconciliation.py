"""Frozen synthetic coverage checks. Never contact an upstream service."""
from datetime import timedelta
from unittest import TestCase

from guide import quality, refresh, sport
from guide.model import utc
from guide.reconciliation import reconcile_tv


class ReconciliationTests(TestCase):
    def test_same_episode_requires_both_identity_and_slot(self):
        slot = dict(category="TV", status="confirmed", channel="channel-4", date="2026-12-13",
                    start="2026-12-13T20:00:00Z", end="2026-12-13T21:00:00Z", season=1)
        epg = dict(slot, title="New: Our Scottish Hotel", programmeId="sky:hotel", id="a", market="IE",
                   source="sky-epg-authorised", scheduleRegion="IE", episodeNumber=2, endConfidence="confirmed")
        other = dict(slot, title="Our Scottish Hotel", source="tvmaze-gb", id="b", market="GB",
                     endConfidence="estimated", episodeId="tvmaze:123",
                     url="https://www.tvmaze.com/episodes/123/our-scottish-hotel-1x02-episode-2")
        merged, = reconcile_tv([other, epg])
        self.assertEqual(merged["id"], "a")
        self.assertEqual(merged["corroboration"][0]["id"], "b")
        self.assertEqual(merged["corroboration"][0]["endConfidence"], "estimated")
        self.assertEqual(merged["endConfidence"], "confirmed")
        for change in (dict(stale=True), dict(episodeNumber=3), dict(season=2), dict(end=None),
                       dict(channel="channel-4-ni"), dict(title="New: Our Scottish"), dict(episodeNumber=0),
                       dict(start="2026-12-13T19:00:00Z"), dict(publicationEligible=False)):
            self.assertEqual(len(reconcile_tv([other, {**epg, **change}])), 2)
        self.assertEqual(len(reconcile_tv([other, epg, dict(other, id="c")])), 3)

    def test_irish_live_coverage_match_does_not_invent_fixture_evidence(self):
        common = dict(category="Sport", market="IE", status="confirmed", channel="premier-sports-2",
                      competition="European Champions Cup", start="2026-12-12T15:10:00Z",
                      end="2026-12-12T17:15:00Z", endConfidence="confirmed")
        manual = sport.classify(dict(common, source="verified", title="Montpellier Hérault Rugby vs Vodacom Bulls",
                                     id="a", timeKind="Coverage starts", broadcast="Live", fixtureStart="2026-12-12T15:15:00Z",
                                     rightsUrl="https://example.test/ie"))
        epg = sport.classify(dict(common, source="sky-epg-authorised", scheduleRegion="IE", id="b",
                                  title="Live Champions Cup: Montpellier v Bulls", url="https://example.test/epg"))
        row, = sport.reconcile_rugby([manual, epg])
        self.assertNotIn("fixtureVerifiedAt", row)
        self.assertEqual(row["corroboration"][0]["start"], manual["start"])
        for change in (dict(endConfidence="estimated"), dict(teams=["Racing 92","Gloucester"]),
                       dict(end="2026-12-12T17:00:00Z"), dict(scheduleRegion="NI")):
            self.assertEqual(len(sport.reconcile_rugby([manual, {**epg, **change}])), 2)

    def test_exceptional_announcement_does_not_extend_schedule_range(self):
        now = utc("2026-12-12T12:00:00Z")
        item = dict(date="2027-01-01", category="Radio", source="verified", title="New Year concert",
                    channel="rte-lyric", status="announced", outlet="RTÉ lyric fm", id="concert", start=None, end=None, platform=None,
                    significance=4, verifiedAt="2026-12-11T12:00:00Z", url="https://example.test/concert")
        unit = dict(source="verified", day=None, rows=[item])
        end = now.date() + timedelta(days=13)
        doc = refresh.published_snapshot({"verified":unit}, now, now.date(), end)
        self.assertEqual(doc["range"][1], "2026-12-25")
        self.assertEqual([r["id"] for r in doc["listings"]], ["concert"])
        for change in (dict(status="confirmed"), dict(source="tvmaze-gb"), dict(significance=3),
                       dict(date="2026-12-28"), dict(date="2028-01-01"), dict(start="2027-01-01T10:00:00Z"),
                       dict(verifiedAt="2026-11-01T12:00:00Z"), dict(publicationEligible=False)):
            self.assertFalse(quality.advance_announcement({**item, **change}, now))

    def test_strand_only_and_cut_off_titles_need_specific_episode_evidence(self):
        slot = dict(category="TV", status="confirmed", date="2026-12-15",
                    start="2026-12-15T21:00:00Z", end="2026-12-15T23:35:00Z")
        epg = dict(slot, programmeId="sky:production", id="a", market="IE",
                   source="sky-epg-authorised", scheduleRegion="IE", endConfidence="confirmed")
        other = dict(slot, source="tvmaze-gb", id="b", market="GB",
                     endConfidence="estimated", episodeId="tvmaze:123")
        for channel, title, series, slug, numbers in [
            ("sky-arts", "New: Summerfolk: National Theatre Live: New", "National Theatre Live",
             "national-theatre-live-2x04-summerfolk", {}),
            ("channel-4", "New: Grand Designs: House of", "Grand Designs: House of the Year",
             "grand-designs-house-of-the-year-9x03-episode-3", dict(season=9, episodeNumber=3, seriesId="sky:series"))]:
            a = dict(epg, channel=channel, title=title, **numbers)
            b = dict(other, channel=channel, title=series, season=numbers.get("season", 2),
                     url="https://www.tvmaze.com/episodes/123/" + slug)
            row, = reconcile_tv([a, b])
            self.assertEqual(row["market"], "IE")
            self.assertEqual(row["corroboration"][0]["market"], "GB")
            self.assertEqual(row["title"], series if numbers else title)
            for change in (dict(title="New: " + series.split()[0]), dict(episodeNumber=6),
                           dict(channel="another"), dict(broadcast="Repeat")):
                self.assertEqual(len(reconcile_tv([{**a, **change}, b])), 2)


class ReviewedSlotTests(TestCase):
    def setUp(self):
        import json
        from pathlib import Path
        from guide import reconciliation
        self.facts = json.loads(Path(reconciliation.__file__).with_name("schedule_reviews.json").read_text())
        self.apply = reconciliation.reviewed_slots
        self.now = utc("2026-12-12T18:00:00Z")

    def pair(self, fact):
        return dict(date=fact["date"], channel=fact["channel"], start=fact["start"], end=fact.get("end"),
                    status="confirmed", verifiedAt="2026-12-12T14:00:00Z", market="IE", endConfidence="confirmed")

    def test_timing_correction_requires_the_same_conflict_and_a_free_destination(self):
        fact = next(f for f in self.facts if "correct" in f)
        common = dict(self.pair(fact), category="TV", market="GB", source="tvmaze-gb", endConfidence="estimated")
        row = dict(common, id="a", title=fact["title"], episodeId=fact["correct"])
        other = dict(common, id="b", title=fact["otherTitle"], episodeId=fact["otherEpisode"])
        result = self.apply([row, other], self.now)
        self.assertEqual(result[0]["start"], "2026-12-20T15:50:00Z")
        self.assertEqual(result[0]["end"], "2026-12-20T16:50:00Z")
        self.assertEqual(result[0]["corroboration"][0]["start"], row["start"])
        self.assertEqual(result[1], other)
        for changes in (dict(stale=True), dict(episodeId="another"), dict(channel="bbc-one-ni"),
                        dict(endConfidence="confirmed"), dict(status="cancelled"), dict(publicationEligible=False)):
            pair = [dict(row, **changes), other]
            self.assertEqual(self.apply(pair, self.now), pair)
        occupied = [row, other, dict(other, start=fact["newStart"], id="c")]
        self.assertEqual(self.apply(occupied, self.now), occupied)
        self.assertEqual(self.apply([row], self.now), [row])
        self.assertEqual(self.apply([row, other], self.now + timedelta(hours=36)), [row, other])
        self.assertEqual(self.apply([row, other], self.now - timedelta(hours=1)), [row, other])

    def test_reviewed_rugby_windows_preserve_kickoff_and_legacy_id(self):
        for fact in (f for f in self.facts if "teams" in f):
            common = dict(self.pair(fact), category="Sport")
            sky = dict(common, id="sky", source="sky-epg-authorised", scheduleRegion="IE", title=fact["short"],
                       programmeId=fact["programmeId"], sportKind="other")
            verified = dict(common, id="v", source="verified", teams=fact["teams"], url=fact["url"],
                            competition="United Rugby Championship", fixtureStart="2026-12-18T19:45:00Z",
                            sportKind="live-event", rightsUrl="https://example.test/rights")
            row, = self.apply([sky, verified], self.now)
            self.assertEqual(row["corroboration"][0]["id"], "sky")
            self.assertEqual(row["fixtureStart"], verified["fixtureStart"])
            self.assertEqual(row["verifiedAt"], verified["verifiedAt"])
            self.assertNotIn("fixtureVerifiedAt", row)
            for change in (dict(teams=["A", "B"]), dict(end=None), dict(rightsUrl=None), dict(stale=True),
                           dict(sportKind="replay"), dict(endConfidence="estimated")):
                self.assertEqual(len(self.apply([sky, dict(verified, **change)], self.now)), 2)
            for change in (dict(programmeId="other"), dict(scheduleRegion="NI"), dict(teams=["A", "B"])):
                self.assertEqual(len(self.apply([dict(sky, **change), verified], self.now)), 2)

    def test_reviewed_abbreviation_requires_exact_episode_and_slot(self):
        fact = next(f for f in self.facts if f.get("episodeId"))
        common = dict(self.pair(fact), category="TV")
        sky = dict(common, id="sky", source="sky-epg-authorised", scheduleRegion="IE", title=fact["short"],
                   programmeId=fact["programmeId"])
        other = dict(common, id="tv", source="tvmaze-gb", market="GB", title=fact["title"], url=fact["url"],
                     season=1, episodeId=fact["episodeId"])
        row, = self.apply([other, sky], self.now)
        self.assertEqual(row["title"], other["title"])
        self.assertEqual(row["sourceTitle"], sky["title"])
        self.assertEqual(row["corroboration"][0]["id"], "tv")
        for change in (dict(episodeId="different"), dict(title="another"), dict(episodeNumber=1),
                       dict(end=None), dict(url="https://example.test"), dict(status="cancelled")):
            self.assertEqual(len(self.apply([sky, dict(other, **change)], self.now)), 2)
