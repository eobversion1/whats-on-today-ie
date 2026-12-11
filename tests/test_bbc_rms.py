"""Synthetic tests only; no BBC responses are bundled or fetched."""
from copy import deepcopy
from datetime import datetime
from unittest import TestCase

from guide import bbc_rms as rms
from guide.model import reconciled
from scripts.publication_policy import check_public

RADIO = "bbc_radio_three"
UNWIND = "bbc_radio_three_unwind"
DAY = "2026-12-11"


def event(start="2026-12-11T00:00:00Z", end="2026-12-11T01:00:00Z", *, service=RADIO, identity="synthetic-1"):
    return {"type": "broadcast_summary", "id": identity, "urn": "urn:example:programme:1",
            "start": start, "end": end, "duration": int((datetime.fromisoformat(end) - datetime.fromisoformat(start)).total_seconds()),
            "service_id": service, "network": {"id": service},
            "titles": {"primary": "Synthetic concert", "secondary": "Winter programme", "tertiary": "Episode subtitle"},
            "synopses": {"short": "Short synthetic text", "medium": "Medium synthetic text", "long": "Long synthetic running order"},
            "image_url": "https://ichef.bbci.co.uk/images/ic/{recipe}/synthetic.jpg",
            "container": {"id": "synthetic-brand"}, "playable_item": None}


def parse(*events, service=RADIO, day=DAY):
    return rms.parse_schedule({"data": list(events)}, service_id=service, requested_day=day)


class BBCParserTests(TestCase):
    def test_service_mapping_and_restricted_fields(self):
        for service, channel in [(RADIO, "bbc-radio-3"), (UNWIND, "bbc-radio-3-unwind")]:
            row, = parse(event(service=service), service=service)
            self.assertEqual((row["category"], row["channel"], row["source"]), ("Radio", channel, rms.SOURCE))
            self.assertEqual((row["status"], row["market"], row["access"]), ("unverified",)*3)
            self.assertIs(row["publicationEligible"], False)
            self.assertNotIn("watchUrl", row)
            self.assertNotIn("rightsUrl", row)

    def test_null_playable_retains_broadcast_and_descriptions(self):
        row, = parse(event())
        self.assertFalse(row["providerPlayableItemPresent"])
        self.assertEqual(row["broadcastDuration"], 3600)
        self.assertEqual(row["subtitle"], "Winter programme")
        self.assertEqual(row["episodeTitle"], "Episode subtitle")
        self.assertEqual(row["synopsis"], "Medium synthetic text")
        self.assertEqual(row["providerSynopses"]["long"], "Long synthetic running order")
        self.assertEqual(row["bbcContainerId"], "synthetic-brand")
        self.assertIn("{recipe}", row["providerImageTemplate"])

    def test_original_network_does_not_override_broadcast(self):
        raw = event(service=UNWIND)
        raw["playable_item"] = {"id": "synthetic-playable", "network": {"id": RADIO},
                                "duration": {"value": 3540}, "availability": {"from": "2026-12-11T01:00:00Z", "to": "2027-01-11T01:00:00Z"},
                                "release": {"date": "2025-12-11T00:00:00Z"},
                                "download": {"file_url": "https://example.test/never-publish"}}
        row, = parse(raw, service=UNWIND)
        self.assertEqual(row["channel"], "bbc-radio-3-unwind")
        self.assertEqual(row["bbcOriginalServiceId"], RADIO)
        self.assertEqual(row["broadcastDuration"], 3600)
        self.assertEqual(row["providerPlayableDuration"], 3540)
        self.assertEqual(row["end"], "2026-12-11T01:00:00Z")
        self.assertEqual(row["providerReleaseDate"], "2025-12-11T00:00:00Z")
        self.assertEqual(row["access"], "unverified")
        self.assertNotIn("never-publish", str(row))

    def test_optional_metadata_missing_or_bad(self):
        raw = event()
        for k in ("urn", "synopses", "image_url", "container", "playable_item"):
            raw.pop(k)
        raw["titles"]["secondary"] = None
        row, = parse(raw)
        self.assertNotIn("programmeId", row)
        self.assertNotIn("subtitle", row)
        self.assertNotIn("synopsis", row)
        raw["playable_item"] = {"release": {"date": "broken"}, "availability": {"from": "2026-12-11"}}
        row, = parse(raw)
        self.assertNotIn("providerReleaseDate", row)
        self.assertNotIn("providerAvailabilityFrom", row)

    def test_bad_image_template_not_retained(self):
        raw = event()
        raw["image_url"] = "https://example.test/image.jpg"
        row, = parse(raw)
        self.assertNotIn("providerImageTemplate", row)

    def test_reject_wrong_service_or_network(self):
        with self.assertRaises(ValueError):
            parse(event(service=UNWIND))
        raw = event()
        raw["network"]["id"] = UNWIND
        with self.assertRaises(ValueError):
            parse(raw)
        with self.assertRaises(ValueError):
            parse(event(), service="bbc_unknown")

    def test_malformed_and_empty_responses(self):
        for payload in (None, {}, {"data": []}, {"data": {}}, {"data": [None]}, {"status": 400}):
            with self.subTest(payload=payload), self.assertRaises(ValueError):
                rms.parse_schedule(payload, service_id=RADIO, requested_day=DAY)

    def test_required_fields(self):
        for field in ("type", "id", "titles", "start", "end", "duration", "network", "service_id"):
            raw = event()
            raw.pop(field)
            with self.subTest(field=field), self.assertRaises(ValueError):
                parse(raw)

    def test_duration_and_invalid_time(self):
        for name, value in (("duration", 3599), ("duration", True), ("duration", 0), ("start", "2026-12-11T00:00:00"), ("end", "not-a-date")):
            raw = event()
            raw[name] = value
            with self.subTest(name=name, value=value), self.assertRaises(ValueError):
                parse(raw)

    def test_wrong_date_or_stale_response(self):
        with self.assertRaises(ValueError):
            parse(event(), day="2026-12-25")
        with self.assertRaises(ValueError):
            parse(event(), day="2026-12-12")
        with self.assertRaises(ValueError):
            parse(event(), day="20261211")
        with self.assertRaises(ValueError):
            parse(event(), day="2026-02-31")

    def test_inclusive_supported_horizon(self):
        for day, expected in [("2026-11-10", False), ("2026-11-11", True), (DAY, True), ("2026-12-18", True), ("2026-12-19", False), ("2026-12-25", False)]:
            self.assertEqual(rms.supported_day(day, today=DAY), expected)
        self.assertTrue(rms.supported_day("2026-12-25", today="2026-12-18"))

    def test_midnight_and_adjacent_fetch_deduplication(self):
        raw = event("2026-12-10T23:30:00Z", "2026-12-11T00:30:00Z")
        before, = parse(raw, day="2026-12-10")
        after, = parse(raw)
        self.assertEqual(before["id"], after["id"])
        self.assertEqual(after["date"], "2026-12-10")
        self.assertEqual(len(rms.merge_schedules([before], [after])), 1)

    def test_repeat_airings_and_distinct_stations_retained(self):
        first = event()
        repeat = event("2026-12-11T01:00:00Z", "2026-12-11T02:00:00Z", identity="synthetic-repeat")
        other = event(service=UNWIND)
        rows = rms.merge_schedules(parse(first, repeat), parse(other, service=UNWIND))
        self.assertEqual(len({r["id"] for r in rows}), 3)
        self.assertEqual(len({r["programmeId"] for r in rows}), 1)
        self.assertEqual(len(reconciled(rows)), 3)

    def test_conflicting_slot_rejected(self):
        first = event()
        changed = deepcopy(first)
        changed["titles"]["primary"] = "Conflicting programme"
        with self.assertRaises(ValueError):
            parse(first, changed)
        with self.assertRaises(ValueError):
            rms.merge_schedules([{**parse(first)[0], "publicationEligible": True}])

    def test_full_coverage_and_partial_gap(self):
        first = event("2026-12-10T23:30:00Z", "2026-12-11T12:00:00Z")
        second = event("2026-12-11T12:00:00Z", "2026-12-12T00:30:00Z", identity="synthetic-2")
        rows = parse(first, second)
        self.assertEqual(rms.coverage(rows, requested_day=DAY), {"daySeconds": 86400, "gapSeconds": 0, "overlapSeconds": 0, "intersectingRows": 2})
        self.assertEqual(rms.coverage(rows[:1], requested_day=DAY)["gapSeconds"], 43200)
        self.assertEqual(rms.coverage([], requested_day=DAY)["gapSeconds"], 86400)

    def test_overlap_report_and_mixed_service_rejection(self):
        a = event()
        b = event("2026-12-11T00:30:00Z", "2026-12-11T02:00:00Z", identity="synthetic-2")
        self.assertEqual(rms.coverage(parse(a, b), requested_day=DAY)["overlapSeconds"], 1800)
        with self.assertRaises(ValueError):
            rms.coverage(parse(a) + parse(event(service=UNWIND), service=UNWIND), requested_day=DAY)

    def test_irish_dst_day_lengths(self):
        for day, start, end, seconds in [("2026-03-29", "2026-03-29T00:00:00Z", "2026-03-29T23:00:00Z", 82800),
                                          ("2026-10-25", "2026-10-24T23:00:00Z", "2026-10-26T00:00:00Z", 90000)]:
            result = rms.coverage(parse(event(start, end), day=day), requested_day=day)
            self.assertEqual((result["daySeconds"], result["gapSeconds"]), (seconds, 0))

    def test_publication_policy_blocks_bbc_rows_and_nested_provenance(self):
        row, = parse(event())
        allowed = {"source": "tvmaze-ie"}
        for listings in ([row], [{**allowed, "corroboration": [row]}], [{**allowed, "alternatives": [row]}]):
            with self.assertRaises(ValueError):
                check_public({"distribution": "public", "listings": listings, "sources": []})
