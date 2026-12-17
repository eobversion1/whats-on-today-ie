"""Publication-only evidence continuity; no network or new source assumptions."""
from datetime import datetime
import unittest

from guide import editorial_renewal as renewal
from guide.model import reconciled

def at(value):
    return datetime.fromisoformat(value.replace("Z", "+00:00"))

NOW = at("2026-12-17T11:35:00Z")
LATER = at("2026-12-18T23:35:00Z")
DAY = "2026-12-20"
START, END = DAY + "T20:00:00Z", DAY + "T20:30:00Z"
MANUAL = {"id": "manual-fair-city", "title": "Fair City", "category": "Soaps", "channel": "rte-one",
          "source": "verified", "status": "confirmed", "date": DAY, "start": START, "end": END,
          "originalDate": DAY, "broadcast": "New", "url": "https://example.test/episode-guide",
          "verifiedAt": "2026-12-17T11:19:44Z", "maxAgeHours": 36,
          "platform": None, "outlet": "RTÉ One", "market": "IE", "access": "Free"}
SKY = {"id": "1234567890abcdefabcd", "title": "Fair City", "category": "Soaps", "channel": "rte-one",
       "source": renewal.SKY, "status": "confirmed", "date": DAY, "start": START, "end": END,
       "programmeId": "sky:episode-content", "providerNewFlag": False, "providerNewLabel": False,
       "publicationEligible": True, "url": "https://awk.epgsky.com/hawk/linear/schedule/20261220/123",
       "verifiedAt": "2026-12-17T11:30:00Z", "maxAgeHours": 12,
       "platform": None, "outlet": "RTÉ One", "market": "IE", "access": "Free"}

class EditorialRenewalTests(unittest.TestCase):
    def setUp(self):
        self.bindings = renewal.capture_bindings([MANUAL, SKY], {}, NOW)
        self.assertIn(MANUAL["id"], self.bindings)
        self.fresh_sky = {**SKY, "verifiedAt": "2026-12-18T23:30:00Z"}

    def test_expiry_with_same_exact_transmission(self):
        kept = renewal.capture_bindings([MANUAL, self.fresh_sky], self.bindings, LATER)
        renewed, provider = renewal.renew_rows([MANUAL, self.fresh_sky], kept, LATER)
        self.assertEqual(renewed["verifiedAt"], self.fresh_sky["verifiedAt"])
        self.assertEqual(renewed["originalEvidenceVerifiedAt"], MANUAL["verifiedAt"])
        self.assertEqual(renewed["originalEvidenceUrl"], MANUAL["url"])
        self.assertEqual(renewed["scheduleEvidenceUrl"], SKY["url"])
        self.assertEqual(renewed["maxAgeHours"], 12)
        self.assertTrue(renewal.fresh(renewed, LATER))
        self.assertEqual(MANUAL["verifiedAt"], "2026-12-17T11:19:44Z")
        self.assertEqual(provider, self.fresh_sky)

    def test_reconciled_false_flag_does_not_override_bound_original(self):
        rows = renewal.renew_rows([MANUAL, self.fresh_sky], self.bindings, LATER)
        winner, = reconciled(rows)
        self.assertEqual(winner["source"], "verified")
        self.assertEqual(winner["broadcast"], "New")
        self.assertIsNot(winner.get("providerNewFlag"), False)

    def test_no_retroactive_binding_no_artificial_timestamp(self):
        self.assertEqual(renewal.capture_bindings([MANUAL, self.fresh_sky], {}, LATER), {})
        self.assertEqual(renewal.renew_rows([MANUAL, self.fresh_sky], {}, LATER)[0], MANUAL)
        self.assertEqual(renewal.renew_rows([MANUAL, SKY], self.bindings, LATER)[0], MANUAL)

    def test_changed_identity_or_metadata_refuses_continuity(self):
        for changed in (
            {"id": "2234567890abcdefabcd"}, {"programmeId": "sky:other-episode"},
            {"episodeNumber": 175}, {"providerNewLabel": True, "providerNewFlag": False},
            {"end": DAY + "T21:00:00Z"}, {"start": DAY + "T20:01:00Z"},
            {"status": "cancelled"}, {"publicationEligible": False},
            {"stale": True}, {"channel": "rte2"},
        ):
            with self.subTest(changed=changed):
                updated = {**self.fresh_sky, **changed}
                self.assertEqual(renewal.renew_rows([MANUAL, updated], self.bindings, LATER)[0], MANUAL)
        self.assertEqual(renewal.renew_rows([MANUAL, self.fresh_sky,
                       {**self.fresh_sky, "programmeId": "sky:conflict"}], self.bindings, LATER)[0], MANUAL)

    def test_independent_current_episode_renews_without_binding(self):
        proof = {**self.fresh_sky, "id": "tvmaze-row", "source": "tvmaze-ie",
                 "providerNewFlag": None, "episodeId": "tvmaze:12345",
                 "originalDate": DAY, "broadcast": "New", "url": "https://www.tvmaze.com/episodes/12345"}
        renewed = renewal.renew_rows([MANUAL, self.fresh_sky, proof], {}, LATER)[0]
        self.assertEqual(renewed["originalEvidenceVerifiedAt"], proof["verifiedAt"])
        self.assertEqual(renewed["originalEvidenceUrl"], proof["url"])
        self.assertEqual(renewed["verifiedAt"], proof["verifiedAt"])
        repeat = {**proof, "providerNewFlag": False}
        self.assertEqual(renewal.renew_rows([MANUAL, self.fresh_sky, repeat], {}, LATER)[0], MANUAL)

    def test_failed_or_old_units_cannot_supply_current_proof(self):
        raw = {k:v for k,v in SKY.items() if k not in ("verifiedAt","maxAgeHours")}
        unit = {"source": renewal.SKY, "rows": [raw], "succeededAt": SKY["verifiedAt"], "maxAgeHours": 12}
        self.assertEqual(renewal.enriched_units({"failed": {**unit, "error":"TimeoutError"}}, LATER), [])
        self.assertTrue(renewal.enriched_units({"old":unit}, LATER)[0]["stale"])
        current = renewal.enriched_units({"current":{**unit, "succeededAt":self.fresh_sky["verifiedAt"]}}, LATER)[0]
        self.assertEqual(current["verifiedAt"], self.fresh_sky["verifiedAt"])
        self.assertFalse(current["stale"])

    def test_multi_day_binding_persists_but_never_rolls_forward(self):
        later = at("2026-12-20T11:35:00Z")
        provider = {**SKY,"verifiedAt":"2026-12-20T11:30:00Z"}
        kept = renewal.capture_bindings([MANUAL, provider], self.bindings, later)
        result = renewal.renew_rows([MANUAL, provider], kept, later)[0]
        self.assertEqual(result["verifiedAt"], provider["verifiedAt"])
        self.assertEqual(result["originalEvidenceVerifiedAt"], MANUAL["verifiedAt"])
        self.assertEqual(renewal.capture_bindings([MANUAL, provider], kept, at("2026-12-21T11:35:00Z")), {})

if __name__ == "__main__":
    unittest.main()
