"""Reproduce the elapsed-only alert on Pages 53216616821 with its original Irish clock."""
from contextlib import ExitStack
from pathlib import Path
import os
import shutil
import sys
import tempfile

from playwright.sync_api import sync_playwright
from release_assurance import ROOT, WIDTHS, FULL, open_page, geometry, serve, snapshot_identity, stamp


def replay(site, out):
    pub, data = snapshot_identity(site / "data", site / "build-provenance.json")
    assert pub["workflowRunId"] == "53216616821"
    day = "2027-01-01"
    clock = stamp(pub["sourceCheckedAt"])
    checks = data["channelChecks"][day]
    assert len(checks) == 68 and sum("partialCoverageSeconds" in c for c in checks.values()) == 25
    shutil.copytree(ROOT / "site", out)
    shutil.copyfile(site / "data/schedule.json", out / "data/schedule.json")
    problems = []
    with ExitStack() as stack:
        urls = [stack.enter_context(serve(s)) for s in (site, out)]
        runtime = stack.enter_context(sync_playwright())
        browser = runtime.chromium.launch(executable_path=os.environ["CHROMIUM_BIN"])
        for width in WIDTHS:
            screenshots = []
            for index, url in enumerate(urls):
                page, _ = open_page(browser, url, width, clock, problems)
                note = page.locator(".date-coverage")
                assert note.count() == 1 - index
                if not index:
                    assert "Listings still updating" in note.inner_text()
                    # Compare to the old reader with exactly the reported paragraph removed.
                    note.evaluate("el => el.remove()")
                geometry(page, str(width), problems)
                screenshots.append(page.screenshot(full_page=True, animations="disabled", caret="hide"))
                if width in FULL:
                    assert page.locator("#timeline details[data-item]").count() == 46
                    page.goto(url + "?view=week-planner")
                    first = page.locator(".planner-day").first
                    first.wait_for()
                    assert first.locator(".date-coverage").count() == 1 - index
                    page.goto(url + "?view=source-health")
                    page.locator("#dated-channels summary").click()
                    health = page.locator("#dated-channels .row-detail p").first.inner_text()
                    assert "43 of 68 known service checks current (25 failed)" in health
                    print(width, index, "Planner, 46 timeline picks and full diagnostics passed")
                page.context.close()
            assert screenshots[0] == screenshots[1], width
            print(width, "identical rendering after removing the old notice")
        browser.close()
    assert not problems, problems


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as work:
        replay(Path(sys.argv[1]), Path(work) / "candidate")
