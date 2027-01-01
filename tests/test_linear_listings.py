"""Regression cases for the New Year's Day publication and Sky directory."""
from datetime import datetime
import unittest

from guide import sky_epg, public_epg
from guide.reconciliation import reviewed_linear_listings
from scripts.publication_policy import check_public
from test_sky_epg import directory, event, schedule


CLOCK = datetime.fromisoformat("2027-01-01T14:57:14Z")


class LinearListings(unittest.TestCase):
    def setUp(self):
        self.sky = dict(source="sky-epg-authorised", scheduleRegion="GB-LONDON", skyServiceId="6504",
                        status="confirmed", publicationEligible=True, date="2027-01-01",
                        endConfidence="confirmed", verifiedAt="2027-01-01T14:47:36Z", maxAgeHours=12)
        self.penny = dict(self.sky, category="TV", channel="itv1", title="In for a Penny",
                          start="2027-01-01T06:25:00Z", end="2027-01-01T07:10:00Z")
        self.early = dict(source="tvmaze-gb", market="GB", status="confirmed", category="Soaps",
                          title="Emmerdale", channel="itv1", broadcast="New", endConfidence="estimated",
                          date="2027-01-01", originalDate="2027-01-01", start="2027-01-01T07:00:00Z",
                          episodeId="tvmaze:3878002", url="https://www.tvmaze.com/episodes/3878002/emmerdale-56x01-friday-1st-january")

    def test_release_time_is_not_a_second_linear_broadcast(self):
        evening = dict(self.early, source="verified", start="2027-01-01T20:00:00Z", endConfidence="confirmed")
        self.assertEqual(reviewed_linear_listings([self.early, self.penny, evening], CLOCK), [self.penny, evening])
        self.assertEqual(reviewed_linear_listings([self.early], CLOCK), [])
        for change in (dict(start="2027-01-01T20:00:00Z"), dict(channel="utv"),
                       dict(source="verified"), dict(status="rescheduled"), dict(endConfidence="confirmed"),
                       dict(category="Streaming"), dict(corroboration=[{"source":"verified"}])):
            row = dict(self.early, **change)
            self.assertEqual(reviewed_linear_listings([self.penny, row], CLOCK), [self.penny, row])

    def test_summer_local_time_and_missing_or_changed_evidence(self):
        day = "2027-06-01"
        clock = datetime.fromisoformat(day+"T06:20:00Z")
        release = dict(self.early, date=day, originalDate=day, title="Coronation Street",
                       start=day+"T06:00:00Z", episodeId="tvmaze:example", url="https://www.tvmaze.com/")
        slot = dict(self.penny, date=day, start=day+"T05:30:00Z", end=day+"T06:30:00Z",
                    verifiedAt=day+"T06:15:00Z")
        self.assertEqual(reviewed_linear_listings([slot, release], clock), [slot])
        self.assertEqual(reviewed_linear_listings([release], clock), [release])
        for change in (dict(stale=True), dict(verifiedAt="2027-05-30T06:00:00Z"),
                       dict(title="New: Coronation Street"), dict(channel="utv"), dict(skyServiceId="6510"),
                       dict(end=release["start"]), dict(endConfidence="estimated")):
            other = dict(slot, **change)
            self.assertIn(release, reviewed_linear_listings([other, release], clock))

    def test_only_reviewed_documentary_identity_changes(self):
        raw = dict(self.sky, channel="vm-four", scheduleRegion="IE", skyServiceId="1316",
                   category="Sport", title="Sports Stories: Joe Brolly", id="164eceecd3eb3ca9f796",
                   sportKind="documentary", providerNewFlag=False, start="2027-01-01T19:00:00Z",
                   seriesId="sky:5a6506af-f3b3-42a5-a71b-49a6f07941bc",
                   programmeId="sky:71bb207e-2776-43ab-8a0c-704cd9ff99af")
        result, = reviewed_linear_listings([raw], CLOCK)
        self.assertEqual(result["title"], "Sport Stories: Joe Brolly")
        self.assertEqual(result["sourceTitle"], raw["title"])
        self.assertNotIn("sportKind", result)
        self.assertEqual(result["category"], "TV")
        for field in ("id", "start", "providerNewFlag", "programmeId", "seriesId", "verifiedAt"):
            self.assertEqual(result[field], raw[field])
        for change in (dict(seriesId=None), dict(programmeId="other"), dict(channel="vm-one"),
                       dict(stale=True), dict(title="Sports Stories: Other"), dict(sportKind="live-event"),
                       dict(coverageType="replay-labelled"), dict(publicationEligible=False)):
            other = dict(raw, **change)
            self.assertEqual(reviewed_linear_listings([other], CLOCK), [other])

    def test_publication_corrects_cached_rows_without_rewriting_provider_units(self):
        from guide.refresh import published_snapshot
        from copy import deepcopy
        rows = [
            dict(self.early, id="early", outlet="ITV1", platform=None, end="2027-01-01T07:22:00Z"),
            dict(self.sky, id="doc", channel="vm-four", scheduleRegion="IE", skyServiceId="1316",
                 outlet="Virgin Media Four", platform=None, title="Sports Stories: Joe Brolly",
                 category="Sport", start="2027-01-01T19:00:00Z", end="2027-01-01T20:00:00Z",
                 seriesId="sky:5a6506af-f3b3-42a5-a71b-49a6f07941bc",
                 programmeId="sky:71bb207e-2776-43ab-8a0c-704cd9ff99af",
                 url="https://awk.epgsky.com/hawk/linear/schedule/20270101/1316"),
        ]
        units = {r["id"]: dict(source=r["source"], day=r["date"], rows=[r],
                              succeededAt=self.sky["verifiedAt"], maxAgeHours=12) for r in rows}
        copy = deepcopy(units)
        listing, = published_snapshot(units, CLOCK, CLOCK.date(), CLOCK.date())["listings"]
        self.assertEqual((listing["id"], listing["category"]), ("doc", "TV"))
        self.assertEqual(units, copy)

    def test_only_exact_sports_directory_switch_preserves_subscription(self):
        payload = directory(sid="3835")
        entry = payload["services"][0]
        self.assertEqual(sky_epg.services(payload, region="IE")["3835"].name, "SkySp DartsHD")
        entry.update(t="SkySp F1 HD", sg=7, xsg=7, c="407")
        for change in (dict(sg=6), dict(xsg=6), dict(sid="4018"), dict(c="865"), dict(avail=["OTT"]),
                       dict(adult=True), dict(sf="SD"), dict(t="SkySp F1 UHD")):
            self.assertFalse(sky_epg.services({"services":[dict(entry, **change)]}, region="IE"))
        self.assertFalse(sky_epg.services(payload, region="NI"))
        service = sky_epg.services(payload, region="IE")["3835"]
        rows = sky_epg.parse_schedule(schedule(event(eg=7, title="F1 Highlights", duration=86400), sid="3835"),
                                      service=service, requested_day="20261211")
        row, = public_epg.checked_sky_day(rows, "2026-12-11", CLOCK)
        self.assertEqual(row["outlet"], "Sky Sports F1 HD · 407")
        self.assertEqual(row["access"], "additional subscription")
        self.assertEqual(row["sportKind"], "highlights")
        check_public({"distribution":"public", "listings":[row], "sources":[]})
