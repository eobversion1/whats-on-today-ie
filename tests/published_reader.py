"""Read-only, independent mobile and desktop check after a main code publication."""
import os
from pathlib import Path
import sys

from playwright.sync_api import sync_playwright
from production_editorial_gate import check_day

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.operational_watch import snapshot_identity, stamp, gate

URL = "https://eobversion1.github.io/whats-on-today-ie/"


def verify(site, run, sha):
    manifest, data = snapshot_identity(site / "data", site / "build-provenance.json")
    if manifest["workflowRunId"] != run or manifest["sourceCommit"] != sha:
        raise ValueError("Unexpected publication")
    clock = stamp(data["attemptedAt"])
    report = gate(site / "data", clock, ROOT / "guide")
    errors = list(report["failures"])
    if len(report["days"]) != 7:
        raise ValueError("Incomplete publication")
    with sync_playwright() as runtime:
        browser = runtime.chromium.launch(executable_path=os.environ["CHROMIUM_BIN"])
        for width in (390, 1280):
            context = browser.new_context(viewport={"width": width, "height": 844},
                                          timezone_id="Europe/Dublin", is_mobile=width < 600,
                                          has_touch=width < 600, service_workers="block")
            page = context.new_page()
            page.on("pageerror", lambda exc: errors.append(str(exc)))
            page.clock.set_fixed_time(clock)
            with page.expect_response(lambda r: "/data/schedule.json" in r.url) as received:
                page.goto(URL)
            if received.value.body() != (site / "data/schedule.json").read_bytes():
                raise ValueError("Browser did not receive the validated edition")
            page.locator("#timeline").wait_for()
            for day in report["days"]:
                page.locator('.date-cell[data-date="' + day["day"] + '"]').click()
                page.locator("#timeline").wait_for()
                check_day(page, day, width, "public", errors)
            context.close()
            print(f"Checked seven live dates at {width}px")
        browser.close()
    if errors:
        raise AssertionError(errors)
    print(f"PASS: public Pages {run}, {sha}, {clock.isoformat()}")


if __name__ == "__main__":
    verify(Path(sys.argv[1]), sys.argv[2], sys.argv[3])
