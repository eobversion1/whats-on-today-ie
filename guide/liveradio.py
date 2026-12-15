"""Dated RTÉ Gold listings from the owner-authorised LiveRadio schedule.

Only programme titles and explicit local times are retained. The source is
supplementary, never a claim of full station coverage or first-run status.
"""
import re
from datetime import datetime, timedelta
from html.parser import HTMLParser

from .config import DUBLIN
from .model import iso, listing, utc

SOURCE = "liveradio-rte-gold"
URL = "https://www.liveradio.ie/stations/rte-gold/schedule"
PLAYER = "https://www.rte.ie/radio/gold/"
DAY = re.compile(r"(?:(Today|Tomorrow),\s*)?(Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday)\s+([0-9]{1,2})\s+([A-Za-z]+)", re.I)
ROW = re.compile(r"([0-9]{2}:[0-9]{2})\s*[–—-]\s*([0-9]{2}:[0-9]{2})\s+(.+)")


class Schedule(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.active = False
        self.tag = None
        self.parts = []
        self.day = None
        self.groups = []
        self.text = []
        self.ignored = 0
        self.programme_list = False
        self.list_seen = False

    def handle_starttag(self, tag, attrs):
        if tag in {"script", "style", "template"}:
            self.ignored += 1
        if self.ignored:
            return
        # The programme section also contains undated navigation lists after
        # the final dated ordered list. Never interpret those links as slots.
        if self.active and self.day and tag == "ol":
            if self.programme_list or self.list_seen:
                raise ScheduleError("unexpected-programme-list")
            self.programme_list = True
            self.list_seen = True
        elif self.programme_list and tag == "ul":
            raise ScheduleError("nested-programme-list")
        if self.tag is None and (tag == "h2" or self.active and
                                 (tag == "h3" or tag == "li" and self.programme_list)):
            self.tag, self.parts = tag, []

    def handle_data(self, data):
        if self.ignored:
            return
        if data.strip():
            self.text.append(data.strip())
            if self.tag:
                self.parts.append(data.strip())

    def handle_endtag(self, tag):
        if tag in {"script", "style", "template"} and self.ignored:
            self.ignored -= 1
            return
        if self.ignored:
            return
        if tag == "ol" and self.programme_list:
            if self.tag == "li":
                raise ScheduleError("unclosed-programme-row")
            self.programme_list = False
        if tag != self.tag:
            return
        value = " ".join(" ".join(self.parts).split())
        self.tag, self.parts = None, []
        if tag == "h2":
            self.active = value.casefold() == "programmes by day"
            self.day = None
            self.programme_list = self.list_seen = False
        elif self.active and tag == "h3":
            self.programme_list = self.list_seen = False
            self.day = (value, [])
            self.groups.append(self.day)
        elif self.active and tag == "li" and self.day:
            self.day[1].append(value)


def local_stamp(day, clock):
    naive = datetime.combine(day, datetime.strptime(clock, "%H:%M").time())
    stamps = [naive.replace(tzinfo=DUBLIN, fold=f) for f in (0, 1)]
    if stamps[0].utcoffset() != stamps[1].utcoffset():
        raise ScheduleError("ambiguous-local-time")
    return iso(stamps[0])


class ScheduleError(ValueError):
    """A fixed reason code safe to log without publishing provider input."""


def dated_schedule(html, today):
    parser = Schedule()
    parser.feed(html)
    if "Europe/Dublin" not in " ".join(parser.text):
        raise ScheduleError("timezone-missing")
    if not parser.groups or len(parser.groups) > 8:
        raise ScheduleError("date-groups-missing")
    days = {}
    rows = []
    for heading, items in parser.groups:
        match = DAY.fullmatch(heading)
        if not match:
            raise ScheduleError("date-heading-invalid")
        relative, weekday, number, month = match.groups()
        candidates = [today + timedelta(days=i) for i in range(8)]
        valid = [day for day in candidates if day.day == int(number)
                 and day.strftime("%A").casefold() == weekday.casefold()
                 and day.strftime("%B").casefold() == month.casefold()]
        if len(valid) != 1:
            raise ScheduleError("date-outside-window")
        day = valid[0]
        if (relative and day != today + timedelta(days=int(relative.casefold() == "tomorrow"))
                or day in days or not items):
            raise ScheduleError("date-group-invalid")
        days[day] = True
        for item in items:
            row = ROW.fullmatch(item)
            if not row:
                raise ScheduleError("programme-row-invalid")
            begin, finish, title = row.groups()
            title = re.sub(r"\s+On air$", "", title, flags=re.I).strip()
            if not title or len(title) > 160 or begin == finish:
                raise ScheduleError("programme-title-or-duration-invalid")
            start = local_stamp(day, begin)
            end = local_stamp(day + timedelta(days=finish < begin), finish)
            if not timedelta(0) < utc(end) - utc(start) <= timedelta(hours=12):
                raise ScheduleError("duration-invalid")
            rows.append(listing(title, "Radio", SOURCE, URL, channel="rte-gold",
                                start=start, end=end, sourceTimezone=DUBLIN.key,
                                endConfidence="confirmed", watchUrl=PLAYER))
    if today not in days or today + timedelta(days=1) not in days:
        raise ScheduleError("today-tomorrow-missing")
    rows.sort(key=lambda row: row["start"])
    if any(utc(a["end"]) > utc(b["start"]) for a, b in zip(rows, rows[1:])):
        raise ScheduleError("overlapping-rows")
    return rows
