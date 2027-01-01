"""31 December 2026: provider renumbered the 4 January edition 16 -> 15."""
from contextlib import redirect_stdout
from datetime import timedelta
from io import StringIO
import unittest
from unittest.mock import patch

from guide import editorial_renewal as renewal
from guide.model import utc
from scripts.operational_watch import changed_originals, exact_findings


class DatedIdentityTests(unittest.TestCase):
    def setUp(self):
        day = "2027-01-04"
        slot = dict(title="The One Show", category="TV", channel="bbc-one", date=day,
                    start=day+"T19:00:00Z", end=day+"T19:30:00Z", status="confirmed")
        self.fact = dict(slot, id="a186913b9fae4ac2855a", source="verified",
                         url="https://tvradar.uk/the-one-show", verifiedAt="2026-12-29T12:28:22Z",
                         originalDate=day, broadcast="New", maxAgeHours=36)
        provider = dict(slot, id="5c7af59a0f7964f666c0", source=renewal.SKY,
                        url="https://awk.epgsky.com/hawk/linear/schedule/20270104/3000",
                        programmeId="sky:4650003e-3e7d-457b-9655-fa4e43cdca08",
                        seriesId="sky:6ea0f270-f89a-4c0e-baff-26426f10540b",
                        verifiedAt="2026-12-29T02:21:58Z", episodeNumber=16,
                        providerNewFlag=False, providerNewLabel=False,
                        maxAgeHours=48, publicationEligible=True)
        self.bound = renewal.capture_bindings([self.fact, provider], {}, utc("2026-12-29T12:34:40Z"))
        self.sky = dict(provider, episodeNumber=15, verifiedAt="2026-12-31T04:39:35Z")
        self.now = utc("2026-12-31T10:44:48Z")

    def test_warn_before_expiry_require_new_review_and_preserve_repeat_guards(self):
        early = utc("2026-12-30T00:00:00Z")
        changed = dict(self.sky, verifiedAt="2026-12-29T23:59:00Z")
        # Capture the simulated annotation so it never appears as a real
        # production warning when the release workflow runs this test.
        with (self.assertLogs("guide", level="WARNING") as logs,
              patch.dict("os.environ", GITHUB_ACTIONS="true"),
              redirect_stdout(StringIO()) as annotations):
            kept = renewal.capture_bindings([self.fact, changed], self.bound, early)
        self.assertIn("provider changed episodeNumber", logs.output[0])
        self.assertIn("::warning title=Editorial evidence changed::", annotations.getvalue())
        self.assertIn("provider changed episodeNumber", annotations.getvalue())
        self.assertEqual(kept, self.bound)
        self.assertEqual(renewal.renew_rows([self.fact, self.sky], kept, self.now)[0], self.fact)
        reviewed = dict(self.fact, verifiedAt="2026-12-31T11:08:09Z")
        new = renewal.capture_bindings([reviewed, self.sky], kept, utc(reviewed["verifiedAt"]))
        self.assertEqual(new[reviewed["id"]]["provider"]["episodeNumber"], 15)
        later = self.now + timedelta(hours=38)
        proof = dict(self.sky, verifiedAt="2027-01-02T00:30:00Z")
        self.assertEqual(renewal.renew_rows([reviewed, proof], new, later)[0]["verifiedAt"], proof["verifiedAt"])
        for change in (dict(episodeNumber=16), dict(broadcast="Repeat"), dict(programmeId="sky:replacement")):
            self.assertEqual(renewal.renew_rows([reviewed, dict(proof, **change)], new, later)[0], reviewed)

    def test_only_exact_changed_complete_gap_needs_independent_review(self):
        key = "dated-tv:the one show:bbc-one:2027-01-04T19:00:00.000Z"
        old = dict(self.fact, key=key, stages=["magazine", "timeline"])
        prior = {"days": [dict(day=old["date"], watchSlots=[old])]}
        current = {"days": [dict(day=old["date"], renewalGaps=[key], watchSourceChecks={"bbc-one": "complete"})]}
        def changes(*rows):
            return changed_originals({"listings": rows}, {"bindings": self.bound}, current, self.now)
        changed = changes(self.sky)
        self.assertEqual(changed, {key})
        for row in (dict(self.sky, stale=True), dict(self.sky, episodeNumber=16), dict(self.sky, channel="bbc-one-ni")):
            self.assertFalse(changes(row))
        self.assertFalse(changes(self.sky, dict(self.sky, episodeNumber=16)))
        recover, review, _ = exact_findings(prior, current, self.now, "test", changed)
        self.assertFalse(recover)
        self.assertIn("provider identity changed", review[0])
        current["days"][0]["watchSourceChecks"]["bbc-one"] = "deferred"
        recover, review, _ = exact_findings(prior, current, self.now, "test", changed)
        self.assertTrue(recover)
        self.assertFalse(review)
        current["days"][0]["renewalGaps"] = []
        self.assertFalse(changes(self.sky))

    def test_release_checks_current_clock_even_while_magazine_is_visible(self):
        from scripts.release_originals import pending
        proof = self.sky
        visible = dict(self.fact, episodeNumber=proof["episodeNumber"], corroboration=[proof])
        clock = utc(self.fact["verifiedAt"]) + timedelta(hours=35)
        for row in (proof, visible):
            self.assertEqual(list(pending([row], self.bound, [self.fact], clock)),
                             [(self.fact["title"],self.fact["start"])])
            checked = dict(self.fact, verifiedAt=clock.isoformat())
            self.assertFalse(list(pending([row], self.bound, [checked], clock)))
            for change in (dict(broadcast="Repeat"), dict(channel="bbc-one-ni"),
                           dict(verifiedAt=(clock+timedelta(minutes=1)).isoformat())):
                self.assertTrue(list(pending([row], self.bound, [dict(checked, **change)], clock)))
