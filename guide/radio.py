"""Parse Radio New Zealand Limited's expressly licensed, dated concert schedules."""
from xml.etree import ElementTree

from .config import PROFILE, key
from .model import listing, utc

ROOT = "https://www.rnz.co.nz/concert/schedules/"


def concert(xml, day):
    document = ElementTree.fromstring(xml)
    if document.tag != "schedule_events" or not document.findtext("license"):
        raise ValueError("Unrecognised RNZ programme schedule")
    picks = {key(title) for title in PROFILE["radioPicks"]}
    for item in document.findall("item"):
        title = item.findtext("title", "").strip()
        stamp = item.findtext("starts_at", "")
        if not stamp.startswith(day) or key(title) not in picks:
            continue
        utc(stamp)
        yield listing(title, "Radio", "rnz", ROOT + day.replace("-", ""), start=stamp,
                      channel="rnz-concert", originalDate=day, originalStart=stamp,
                      sourceTimezone="Pacific/Auckland", watchUrl="https://www.rnz.co.nz/concert")
