from datetime import UTC, datetime
from io import BytesIO
from unittest import TestCase

from guide.config import category_for
from guide.radio import concert
from guide.scheduler import slot
from guide.sources import xmltv


class MigrationTests(TestCase):
    def test_summer_and_winter_scheduled_utc_hour(self):
        for month, hour in ((6, 5), (12, 6)):
            instant = datetime(2026, month, 11, hour, 1, tzinfo=UTC)
            self.assertEqual(slot(instant).astimezone(UTC).hour, hour)
            self.assertEqual(slot(instant).hour, 6)
        marker = slot(datetime(2026, 12, 11, 2, tzinfo=UTC))
        self.assertEqual((marker.day, marker.hour), (10, 21))

    def test_rnz_keeps_new_zealand_instant(self):
        xml = '<schedule_events><license>Test</license><item><title>Music Alive</title><starts_at>2026-12-12T00:15:00+13:00</starts_at></item></schedule_events>'
        row, = concert(xml, "2026-12-12")
        self.assertEqual((row["date"], row["start"]), ("2026-12-11", "2026-12-11T11:15:00Z"))
        self.assertEqual(row["originalStart"], "2026-12-12T00:15:00+13:00")
        self.assertIsNone(row["end"])

    def test_xmltv_identifies_exact_outlet_and_radio(self):
        for name, category, channel in [("Radio 3 Unwind", "Radio", "bbc-radio-3-unwind"),
                                        ("TNT Sports 2 HD", "TV", "tnt-sports-2")]:
            raw = f'<tv><channel id="station"><display-name>{name}</display-name></channel><programme start="20261210220000 +0000" channel="station"><title>Synthetic event</title></programme></tv>'
            item, = xmltv(BytesIO(raw.encode()), provenance="https://example.test/guide")
            self.assertEqual((item["channel"], item["category"]), (channel, category))

    def test_typographic_apostrophes_in_news_titles(self):
        self.assertEqual(category_for("RTÉ News: Nine O’Clock"), "News")
