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


class CoverageTests(TestCase):
    def test_calendar_strand_requires_exact_subject_and_same_date(self):
        slot = dict(category="TV", status="confirmed", channel="itv1", date="2027-01-03", market="GB",
                    start="2027-01-03T19:00:00Z", end="2027-01-03T19:30:00Z")
        epg = dict(slot, title="Our Economy This Year? Tonight", programmeId="sky:p", id="a", season=20,
                   source="sky-epg-authorised", seriesId="sky:s", episodeNumber=2, endConfidence="confirmed")
        other = dict(slot, title="Tonight", source="tvmaze-gb", id="b", season=2027, originalDate=slot["date"],
                     episodeId="tvmaze:123", url="https://www.tvmaze.com/episodes/123/tonight-2027-01-03-our-economy-this-year")
        single, = reconcile_tv([other, epg])
        self.assertEqual(single["corroboration"][0]["season"], 2027)
        for changes in (dict(episodeNumber=1), dict(originalDate="2027-01-04"), dict(season=2026),
                        dict(url=other["url"]+"-part-two")):
            self.assertEqual(len(reconcile_tv([epg, {**other, **changes}])), 2)

    def test_adjacent_film_amendment_requires_event_boundaries_and_new_evidence(self):
        from guide.reconciliation import amended_films
        now = utc("2027-01-03T18:00:00Z")
        film = dict(id="old", title="Example", category="Films", source="sky-epg-authorised", market="IE",
                    scheduleRegion="IE", skyServiceId="1", skyEventId="s", programmeId="p", channel="bbc-one-ni",
                    start="2027-01-03T23:30:00Z", end="2027-01-04T01:10:00Z", endConfidence="confirmed",
                    date="2027-01-03", status="confirmed", verifiedAt="2027-01-03T09:00:00Z",
                    url="https://awk.epgsky.com/hawk/linear/schedule/20270104/1")
        new = dict(film, id="new", url=film["url"].replace("0104", "0103"), verifiedAt="2027-01-03T16:00:00Z",
                   start="2027-01-03T23:20:00Z", end="2027-01-04T01:00:00Z")
        row, = amended_films([new, film], now)
        self.assertEqual((row["id"], row["corroboration"][0]["id"]), ("new", "old"))
        for changes in (dict(verifiedAt=film["verifiedAt"]), dict(skyEventId="t"), dict(stale=True),
                        dict(end=film["end"]), dict(url=film["url"]), dict(channel="bbc-one")):
            self.assertEqual(len(amended_films([film, {**new, **changes}], now)), 2)

    def test_evergreen_dates(self):
        from datetime import date
        for day in ("2027-03-17", "2027-03-28", "2027-03-29", "2028-04-16", "2030-02-01",
                    "2027-05-03", "2027-06-07", "2027-08-02", "2027-10-25"):
            self.assertTrue(quality.occasion(date.fromisoformat(day)), day)
        for day in ("2027-03-30", "2030-02-04", "2027-04-16", "2027-10-18"):
            self.assertFalse(quality.occasion(date.fromisoformat(day)), day)


class SeasonalEpisodeEvidenceTests(TestCase):
    def test_christmas_special_requires_positive_structured_identity(self):
        common = dict(category="TV", status="confirmed", channel="5", market="GB",
                      date="2026-12-17", start="2026-12-17T20:00:00Z", end="2026-12-17T21:00:00Z",
                      season=4, episodeNumber=1)
        sky = dict(common, title="New: Synthetic Series: Christmas Special", programmeId="sky:episode",
                   seriesId="sky:series", id="a", source="sky-epg-authorised", endConfidence="confirmed")
        other = dict(common, title="Synthetic Series", source="tvmaze-gb", id="b", episodeId="tvmaze:123",
                     endConfidence="estimated",
                     url="https://www.tvmaze.com/episodes/123/synthetic-series-4x01-christmas-special-city")
        item, = reconcile_tv([other, sky])
        self.assertEqual(item["id"], "a")
        self.assertEqual(item["title"], sky["title"])
        self.assertEqual(item["corroboration"][0]["id"], "b")
        self.assertEqual(item["corroboration"][0]["episodeNumber"], 1)
        for changes in (dict(episodeNumber=None), dict(episodeNumber=2), dict(season=5),
                        dict(url=other["url"].replace("christmas-special-city","episode-1")),
                        dict(url=other["url"].replace("synthetic-series","different-series")),
                        dict(stale=True), dict(broadcast="Repeat"), dict(market="IE"),
                        dict(start="2026-12-17T20:05:00Z"), dict(end="2026-12-17T21:05:00Z")):
            with self.subTest(changes=changes):
                self.assertEqual(len(reconcile_tv([sky, {**other, **changes}])), 2)
        for changes in (dict(seriesId=None), dict(title="New: Synthetic Series: Holiday Special"),
                        dict(episodeNumber=None)):
            self.assertEqual(len(reconcile_tv([{**sky, **changes}, other])), 2)

    def test_explicit_episode_disagreement_remains_unresolved(self):
        left = dict(season=13, episodeNumber=35)
        right = dict(season=13, episodeNumber=17)
        self.assertEqual(quality.slot_reason([left, right]), "episode-disagreement")

    def test_exact_episode_subject_and_irish_simulcast(self):
        slot = dict(category="TV", channel="bbc-one", market="GB", status="confirmed", date="2026-12-20",
                    start="2026-12-20T19:00:00Z", end="2026-12-20T20:00:00Z", season=49, episodeNumber=11)
        sky = dict(slot, title="Antiques Roadshow: Unseen Treasures", programmeId="sky:p", seriesId="sky:s",
                   skyEventId="x", source="sky-epg-authorised", id="a", providerNewFlag=True, endConfidence="confirmed")
        tv = dict(slot, title="Antiques Roadshow", episodeId="tvmaze:3849250", source="tvmaze-gb",
                  id="b", originalDate=slot["date"], broadcast="New", endConfidence="estimated",
                  url="https://www.tvmaze.com/episodes/3849250/antiques-roadshow-49x11-unseen-treasures")
        merged, = reconcile_tv([tv, sky])
        self.assertEqual(merged["corroboration"][0]["id"], "b")
        for change in (dict(title="Antiques Roadshow: Other Subject"), dict(providerNewFlag=False), dict(season=48),
                       dict(episodeNumber=12), dict(seriesId=None), dict(skyEventId=None),
                       dict(end="2026-12-20T20:05:00Z"), dict(stale=True), dict(broadcast="Replay")):
            self.assertEqual(len(reconcile_tv([tv, {**sky, **change}])), 2)
        sky.update(channel="sky-one", market="IE", scheduleRegion="IE", skyServiceId="3082",
                   title="New: Dynamo Vs Houdini", season=1, episodeNumber=1,
                   providerNewFlag=True, providerNewLabel=True)
        tv.update(channel="sky-one", title="Dynamo Vs Houdini", season=1, episodeNumber=1,
                  url="https://www.tvmaze.com/episodes/3849250/dynamo-vs-houdini-1x01-the-burning-car-escape")
        merged, = reconcile_tv([sky, tv])
        self.assertEqual((merged["id"], merged["market"], merged["corroboration"][0]["market"]), ("a", "IE", "GB"))
        for change in (dict(providerNewFlag=False), dict(skyServiceId="3083"), dict(scheduleRegion="NI"),
                       dict(title="New: Dynamo"), dict(start="2026-12-20T02:00:00Z")):
            self.assertEqual(len(reconcile_tv([{**sky, **change}, tv])), 2)
        for change in (dict(url=tv["url"].replace("houdini", "other")), dict(episodeId="tvmaze:9"),
                       dict(originalDate="2026-12-19"), dict(broadcast="Repeat")):
            self.assertEqual(len(reconcile_tv([sky, {**tv, **change}])), 2)


class DatedTransmissionReviewTests(TestCase):
    def setUp(self):
        import json
        from pathlib import Path
        from guide import reconciliation
        self.facts = json.loads(Path(reconciliation.__file__).with_name("reconciliation_reviews.json").read_text())
        self.now = utc("2026-12-17T14:14:20Z")

    def row(self, fingerprint, checked):
        return {**fingerprint, "status": "confirmed", "verifiedAt": checked, "maxAgeHours": 24,
                "date": fingerprint["start"][:10]}

    def test_disputed_tg4_slot_preserves_only_the_independently_confirmed_transmission(self):
        from guide.reconciliation import reviewed_transmissions
        fact = next(f for f in self.facts if f["kind"] == "disputed-tg4-slot")
        now = utc(fact["checked"])
        a, b = [self.row(fact[k], fact["checked"]) for k in ("primary", "secondary")]
        result, = reviewed_transmissions([b, a], now)
        self.assertIn("Saorview", result.pop("changeNote"))
        self.assertEqual(result, a)
        for group in ([a], [b], [a, b, {**a, "id":"third"}], [a, {**b, "stale":True}],
                      [{**a, "programmeId":"new"}, b], [a, {**b, "episodeId":"changed"}],
                      [{**a, "stale":True}, b], [a, {**b, "broadcast":"Repeat"}]):
            self.assertEqual(reviewed_transmissions(group, now), group)

    def test_december_28_seven_weekend_conflicts(self):
        from guide.reconciliation import reviewed_transmissions
        expected = {"tvmaze:" + str(n) for n in
                    (3855934, 3858029, 3859666, 3868416, 3860779, 3860771, 3860750)}
        facts = [f for f in self.facts if f["secondary"].get("episodeId") in expected]
        now = utc("2026-12-28T15:15:00Z")
        rows = [self.row(f[k], "2026-12-28T08:00:40Z") for f in facts for k in ("primary", "secondary")]
        self.assertEqual(len(rows), 14)
        merged = reviewed_transmissions(rows, now)
        self.assertEqual(len(merged), 7)
        self.assertEqual({r["corroboration"][0]["episodeId"] for r in merged}, expected)
        self.assertEqual({r["id"] for r in merged}, {f["primary"]["id"] for f in facts})
        for row in rows:
            row["stale"] = True
        self.assertEqual(reviewed_transmissions(rows, now), rows)

    def test_exact_dated_review_preserves_check_and_declines_changed_inputs(self):
        from guide.reconciliation import reviewed_transmissions
        for fact in (f for f in self.facts if f["kind"] == "same-transmission"):
            now = utc(fact["checked"])
            a = self.row(fact["primary"], (now - timedelta(minutes=10)).isoformat())
            b = self.row(fact["secondary"], (now - timedelta(minutes=5)).isoformat())
            self.assertEqual(len(reviewed_transmissions([a, b], now - timedelta(seconds=1))), 2)
            single, = reviewed_transmissions([b, a], now)
            self.assertEqual(single["id"], a["id"])
            self.assertEqual(single["verifiedAt"], a["verifiedAt"])
            self.assertEqual(single["market"], a["market"])
            self.assertEqual(single["corroboration"][0]["id"], b["id"])
            self.assertEqual(single["corroboration"][0]["verifiedAt"], b["verifiedAt"])
            self.assertEqual(single["corroboration"][0]["end"], b["end"])
            if a["start"] != b["start"]:
                self.assertEqual(fact["confirmedStart"], a["start"])
                self.assertEqual(single["corroboration"][0]["start"], b["start"])
                self.assertEqual(len(reviewed_transmissions([a, b, {**a, "id":"third"}], now)), 3)
                self.assertEqual(len(reviewed_transmissions([a, {**b, "start":a["start"]}], now)), 2)
            if a["end"] != b["end"]:
                self.assertEqual(a["end"], fact["confirmedEnd"])
                self.assertEqual(b["endConfidence"], "estimated")
                for change in (dict(endConfidence="confirmed"), dict(end=None), dict(end=a["end"])):
                    self.assertEqual(len(reviewed_transmissions([a, {**b, **change}], now)), 2)
            for field in ("start", "end", "season", "episodeNumber", "providerNewFlag"):
                self.assertEqual(single[field], a[field])
            for change in (dict(stale=True), dict(status="cancelled"), dict(publicationEligible=False),
                           dict(creditsVerifiedAt="2026-12-17T13:05:00Z"), dict(broadcast="Replay"),
                           dict(episodeNumber=987654), dict(title="Different episode")):
                self.assertEqual(len(reviewed_transmissions([a, {**b, **change}], now)), 2)
            self.assertEqual(len(reviewed_transmissions([a, b, {**b, "id":"different"}], now)), 3)
            self.assertEqual(reviewed_transmissions([a], now), [a])

    def test_reviewed_radio_revision_requires_current_later_check_and_clear_slot(self):
        from guide.reconciliation import reviewed_radio_revision
        fact = next(f for f in self.facts if f["kind"] == "overnight-radio-revision")
        a = self.row(fact["primary"], "2026-12-17T13:05:00Z")
        b = self.row(fact["secondary"], "2026-12-17T13:00:00Z")
        single, = reviewed_radio_revision([b, a], self.now)
        self.assertEqual(single["id"], a["id"])
        self.assertEqual(single["start"], "2026-12-21T22:30:00Z")
        self.assertEqual(single["verifiedAt"], a["verifiedAt"])
        self.assertEqual(single["corroboration"][0]["id"], b["id"])
        for change in (dict(verifiedAt=b["verifiedAt"]), dict(stale=True), dict(skyEventId="different"),
                       dict(end="2026-12-22T01:15:00Z"), dict(status="cancelled")):
            self.assertEqual(len(reviewed_radio_revision([{**a, **change}, b], self.now)), 2)
        self.assertEqual(len(reviewed_radio_revision([a,b,{**a,"id":"competing","title":"Other programme"}], self.now)), 3)


class IPlayerExclusivesTests(TestCase):
    def test_new_year_extras_never_suppress_linear_or_changed_episodes(self):
        from guide.reconciliation import misassigned_iplayer_extra
        for episode, slug in (('3859503', 'traitor-or-faithful-claudia-decides'),
                              ('3859504', 'the-traitors-the-recruitment-tapes')):
            row = dict(source='tvmaze-gb', market='GB', channel='bbc-one', category='TV',
                       start='2027-01-01T21:05:00Z', title='The Traitors', season=5,
                       status='confirmed', endConfidence='estimated', episodeId='tvmaze:'+episode,
                       url=f'https://www.tvmaze.com/episodes/{episode}/the-traitors-s05-special-{slug}')
            self.assertTrue(misassigned_iplayer_extra(row))
            for change in (dict(title='The Traitors: Uncloaked'), dict(episodeId='tvmaze:3838771'),
                           dict(episodeId='tvmaze:3838770'), dict(url='https://example.org'),
                           dict(start='2027-01-01T20:00:00Z'), dict(channel='bbc-one-ni'),
                           dict(source='sky-epg-authorised'), dict(endConfidence='confirmed'),
                           dict(category='Streaming'), dict(status='cancelled')):
                self.assertFalse(misassigned_iplayer_extra({**row, **change}))


class ChristmasTG4Tests(TestCase):
    def test_december_29_sport_is_not_an_alias_or_live_promotion(self):
        import json
        from pathlib import Path
        from guide import reconciliation
        reviews = json.loads(Path(reconciliation.__file__).with_name("reconciliation_reviews.json").read_text())
        fact, = [f for f in reviews if f["kind"] == "disputed-tg4-slot"
                 and f["primary"]["start"] == "2026-12-29T16:25:00Z"]
        now = utc(fact["checked"])
        a, b = [{**fact[k], "status":"confirmed", "verifiedAt":fact["checked"], "maxAgeHours":24,
                 "date":"2026-12-29"} for k in ("primary", "secondary")]
        result, = reconciliation.reviewed_transmissions([b, a], now)
        self.assertIn("TG4", result.pop("changeNote"))
        self.assertEqual(result, a)
        for group in ([a], [b], [a, b, {**a, "id":"third"}], [a, {**b, "stale":True}],
                      [{**a, "sportKind":"live-labelled-event"}, b], [a, {**b, "episodeId":"changed"}],
                      [{**a, "stale":True}, b], [a, {**b, "broadcast":"Repeat"}]):
            self.assertEqual(reconciliation.reviewed_transmissions(group, now), group)


class NewYearReviewTests(TestCase):
    def test_new_year_originals_require_exact_outlet_and_provider_evidence(self):
        from pathlib import Path
        from guide import sources, editorial_renewal, reconciliation
        from guide.model import reconciled
        manual = list(sources.verified_entries(Path(reconciliation.__file__).with_name("editorial_broadcasts.json")))
        expected = {
            "2026-12-29": ("19:30", "20:00", None, None),
            "2026-12-30": ("20:00", "20:30", "19:30", None),
            "2026-12-31": ("19:00", "20:00", "19:45", "20:30"),
            "2027-01-01": ("20:00", "20:30", "19:30", "19:00"),
            "2027-01-03": ("20:00", "20:30", None, "20:30"),
            "2027-01-04": ("20:00", "20:30", "19:30", None),
        }
        outlets = [("Emmerdale", "itv1"), ("Coronation Street", "itv1"),
                   ("EastEnders", "bbc-one"), ("Fair City", "rte-one")]
        for day, slots in expected.items():
            for (title, channel), time in zip(outlets, slots):
                if not time:
                    continue
                start = f"{day}T{time}:00Z"
                row, = [r for r in manual if (r["title"], r["channel"], r["start"]) == (title, channel, start)]
                self.assertTrue(editorial_renewal.original(row))
                sky = {**row, "id": "a"*20, "programmeId": "sky:observed", "source": "sky-epg-authorised",
                       "url": "https://example.test/guide", "publicationEligible": True,
                       "providerNewFlag": False, "broadcast": None, "originalDate": None}
                now = utc(row["verifiedAt"])
                self.assertIn(row["id"], editorial_renewal.capture_bindings([row, sky], {}, now))
                self.assertFalse(editorial_renewal.capture_bindings([row, {**sky, "channel": "other"}], {}, now))
                merged, = reconciled([dict(sky), dict(row)])
                self.assertTrue(editorial_renewal.original(merged))
                self.assertEqual(merged["originalDate"], day)
                self.assertFalse(editorial_renewal.original(sky))
