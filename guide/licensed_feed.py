"""Import a private provider's HTTPS XMLTV export without retaining its URL or raw payload."""
import gzip
import io
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

from .sources import xmltv

LIMIT = 48 * 1024 * 1024


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise ValueError("Provide the provider's final HTTPS feed URL")


def read_feed(url, provenance):
    public = urlsplit(provenance or "")
    if public.query or public.fragment or url == provenance:
        raise ValueError("Provide a separate public source page without query parameters")
    target = urlsplit(url)
    if target.scheme != "https" or not target.hostname or target.username or target.password or target.fragment:
        raise ValueError("An HTTPS subscription URL is required")
    with build_opener(NoRedirect).open(Request(url, headers={"User-Agent": "WhatsOnTodayIreland/1.1"}), timeout=30) as reply:
        raw = reply.read(LIMIT + 1)
    if len(raw) > LIMIT:
        raise ValueError("XMLTV size limit exceeded")
    if raw.startswith(b"\x1f\x8b"):
        with gzip.GzipFile(fileobj=io.BytesIO(raw)) as compressed:
            raw = compressed.read(LIMIT + 1)
    if len(raw) > LIMIT or b"<!DOCTYPE" in raw.upper():
        raise ValueError("Unsupported XMLTV document")
    return list(xmltv(io.BytesIO(raw), provenance=provenance))
