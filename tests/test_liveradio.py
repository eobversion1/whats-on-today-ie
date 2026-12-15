from datetime import date
import unittest

from guide import liveradio
from scripts.publication_policy import _eligible

TODAY = date(2026, 12, 13)
PAGE = """<h1>RTÉ Gold schedule</h1><h2>Programmes by day</h2>
<h3>Today, Sunday 13 December</h3><ol>
<li><time>18:00–22:00</time><span>20th Century Gold</span><span>On air</span></li>
<li><time>22:00–02:00</time><span>Gold Nightcap</span></li></ol>
<h3>Tomorrow, Monday 14 December</h3><ol>
<li>02:00–05:30 Gold on RTE Radio 1</li>
<li>22:00–03:00 Gold Nightcap</li></ol>
<h3>Tuesday 15 December</h3><ol><li>03:00–05:30 Gold on RTE Radio 1</li>
<li>22:00–03:00 Gold Nightcap</li></ol>
<p>Times are shown in your own time zone (Europe/Dublin).</p>
<h2>More radio schedules</h2><ul><li>22:00–23:00 Ignore me</li></ul>"""


class LiveRadioTests(unittest.TestCase):
    def test_explicit_dated_rows_and_midnight(self):
        rows = liveradio.dated_schedule(PAGE, TODAY)
        self.assertEqual(len(rows), 6)
        self.assertEqual(rows[0]["title"], "20th Century Gold")
        self.assertEqual(rows[1]["title"], "Gold Nightcap")
        self.assertEqual(rows[1]["date"], "2026-12-13")
        self.assertEqual(rows[1]["end"], "2026-12-14T02:00:00Z")
        self.assertTrue(all(_eligible(row) for row in rows))
        self.assertFalse(_eligible(dict(rows[0], channel="rte-radio-1")))
        self.assertFalse(_eligible(dict(rows[0], url=liveradio.URL + "?secret=bad")))

    def test_fails_closed(self):
        for page in (PAGE.replace("Europe/Dublin", "America/New_York"),
                     PAGE.replace("Sunday 13", "Sunday 6"),
                     PAGE.replace("02:00–05:30", "01:00–05:30", 1),
                     PAGE.replace("22:00–02:00", "22:00–22:00"),
                     PAGE.replace("Programmes by day", "Programme search")):
            with self.subTest(page=page):
                with self.assertRaises(ValueError):
                    liveradio.dated_schedule(page, TODAY)

    def test_dst_does_not_invent_fold(self):
        with self.assertRaises(ValueError):
            liveradio.local_stamp(date(2026, 10, 25), "01:30")
        self.assertEqual(liveradio.local_stamp(date(2026, 7, 1), "22:00"),
                         "2026-07-01T21:00:00Z")

    def test_static_validation_reason_and_unrelated_nested_navigation(self):
        with self.assertRaisesRegex(liveradio.ScheduleError, "^timezone-missing$"):
            liveradio.dated_schedule(PAGE.replace("Europe/Dublin", "UTC"), TODAY)
        page = '<nav><ul><li><ul><li>Station list</li></ul></li></ul></nav>' + PAGE
        self.assertEqual(len(liveradio.dated_schedule(page, TODAY)), 6)

    def test_related_navigation_is_not_a_programme_row(self):
        page = PAGE.replace("<h2>More radio schedules</h2>",
            '<ul><li><a href="/stations/rte-gold">RTÉ Gold: listen live and station details →</a></li>'
            '<li><a href="/schedule">Irish radio schedule: what’s on every station now →</a></li></ul>'
            '<h2>More radio schedules</h2>')
        self.assertEqual(liveradio.dated_schedule(page, TODAY), liveradio.dated_schedule(PAGE, TODAY))

    def test_actual_malformed_programme_is_still_rejected(self):
        page = PAGE.replace("02:00–05:30 Gold on RTE Radio 1", "Gold on RTE Radio 1")
        with self.assertRaisesRegex(liveradio.ScheduleError, "^programme-row-invalid$"):
            liveradio.dated_schedule(page, TODAY)
        page = PAGE.replace("</ol>\n<h3>Tomorrow", "</ol><ol><li>22:00–23:00 Duplicate list</li></ol>\n<h3>Tomorrow")
        with self.assertRaisesRegex(liveradio.ScheduleError, "^unexpected-programme-list$"):
            liveradio.dated_schedule(page, TODAY)
