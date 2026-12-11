"""Loopback server used only by the browser tests."""
from contextlib import contextmanager, nullcontext
import os
from pathlib import Path
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *_):
        pass


@contextmanager
def serve(directory):
    handler = partial(QuietHandler, directory=str(directory))
    with ThreadingHTTPServer(("127.0.0.1", 0), handler) as server:
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            yield f"http://127.0.0.1:{server.server_port}"
        finally:
            server.shutdown()
            thread.join()


def live_preview():
    url = os.environ.get("GUIDE_TEST_URL")
    if url:
        return nullcontext(url.rstrip("/") + "/")
    directory = Path(__file__).resolve().parents[1] / "dist"
    if not (directory / "data/schedule.json").is_file():
        raise ValueError("Build the public site before checking its live snapshot.")
    return serve(directory)
