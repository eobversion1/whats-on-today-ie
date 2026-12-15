"""Regression coverage for the December 15 operational incident."""
import unittest
from datetime import datetime, timezone, timedelta
from scripts.operational_watch import age_reasons, projection_reasons, recovery_blocker

UTC = timezone.utc
DAY = "2026-12-15"
BUILD = datetime(2026, 12, 15, 1, 22, tzinfo=UTC)


def report(count, day=DAY, failures=()):
    return {"days": [{"day": day, "timelineCount": count}], "failures": list(failures)}


class TestOperationalWatch(unittest.TestCase):
    def test_detect_missed_refresh_before_freshness_cliff(self):
        data = {"attemptedAt": BUILD.isoformat()}
        self.assertFalse(age_reasons(data, BUILD + timedelta(hours=4, minutes=59)))
        self.assertTrue(age_reasons(data, BUILD + timedelta(hours=5)))
        self.assertTrue(age_reasons(data, BUILD + timedelta(hours=12, minutes=54)))

    def test_actual_incident_shape(self):
        self.assertTrue(projection_reasons(report(47), report(4),
                                           BUILD + timedelta(hours=12, minutes=54)))

    def test_early_depletion_even_when_snapshot_recent(self):
        self.assertTrue(projection_reasons(report(40), report(30), BUILD))
        self.assertFalse(projection_reasons(report(40), report(37), BUILD))

    def test_quiet_day_is_not_a_failure(self):
        self.assertFalse(projection_reasons(report(3), report(3), BUILD))
        self.assertFalse(projection_reasons(report(0), report(0), BUILD))
        self.assertTrue(projection_reasons(report(3), report(0), BUILD))

    def test_civil_date_rollover(self):
        tomorrow = BUILD + timedelta(days=1)
        self.assertTrue(projection_reasons(report(47), report(47), tomorrow))
        self.assertFalse(projection_reasons(report(9, "2026-12-16"),
                                            report(9, "2026-12-16"), tomorrow))

    def test_editorial_contract_failure(self):
        self.assertTrue(projection_reasons(report(47), report(47, failures=["missing"]), BUILD))

    def test_invalid_future_clock(self):
        self.assertTrue(age_reasons({"attemptedAt": (BUILD + timedelta(hours=1)).isoformat()}, BUILD))

    def test_recovery_is_bounded_and_new(self):
        def run(status, event, age):
            return {"status": status, "event": event,
                    "created_at": (BUILD - timedelta(hours=age)).isoformat()}
        self.assertIsNone(recovery_blocker([], BUILD))
        self.assertTrue(recovery_blocker([run("queued", "schedule", 0)], BUILD))
        self.assertTrue(recovery_blocker([run("completed", "workflow_dispatch", 1)], BUILD))
        self.assertIsNone(recovery_blocker([run("completed", "workflow_dispatch", 2)], BUILD))
        self.assertIsNone(recovery_blocker([run("completed", "schedule", 1)], BUILD))
