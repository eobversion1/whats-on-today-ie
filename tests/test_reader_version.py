"""Version digits can also occur in artwork, timestamps and programme IDs."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from scripts.reader_version import update


class ReaderVersionTests(unittest.TestCase):
    def test_only_designated_reader_fields_change(self):
        with TemporaryDirectory() as directory:
            site = Path(directory)
            sources = Path(__file__).resolve().parents[1] / "site"
            for name in ("app.js", "index.html", "sw.js"):
                (site / name).write_bytes((sources / name).read_bytes())
            update(site, "3960")
            app = site / "app.js"
            before = app.read_text() + '\n// #396065, 3960, unrelated?v=3960\n'
            app.write_text(before)
            update(site, "3970")
            self.assertEqual(app.read_text(), before.replace("./logic.js?v=3960", "./logic.js?v=3970")
                             .replace("Reader 396 ·", "Reader 397 ·"))
            index = site / "index.html"
            index.write_text(index.read_text().replace("logic.js?v=3970", "logic.js?v=1234"))
            unchanged = app.read_bytes()
            with self.assertRaises(ValueError):
                update(site, "3971")
            self.assertEqual(app.read_bytes(), unchanged)
