"""Rehearse the last public reader and a candidate against one verified Pages edition."""
import argparse
from contextlib import ExitStack
from hashlib import sha256
from html import escape
import json
import os
from pathlib import Path
import sys
import time
import tempfile
from urllib.parse import urlparse

from PIL import Image, ImageChops
from playwright.sync_api import sync_playwright
from local_preview import serve
from production_editorial_gate import check_day

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.operational_watch import snapshot_identity, stamp, gate
from scripts.release_diff import changes, performance, review_errors, digest

WIDTHS = (320, 390, 430, 768, 1280, 1440)
FULL = (390, 1280)
SURFACES = {
    "lead": "#cover-slot [data-open]",
    "overview": "#tonight-slot .tonight-item",
    "now": "#now-next [data-open]",
    "magazine": ".magazine [data-open]",
    "timeline": "#timeline details[data-item]",
    "cards": "#guide-body [data-open]",
}


def reader_hash(site):
    return digest({str(p.relative_to(site)): sha256(p.read_bytes()).hexdigest()
                   for p in site.rglob("*") if p.is_file()
                   and p.name not in {"build-provenance.json", "editorial-ledger.json", "schedule.json"}})


def open_page(browser, url, width, clock, failures):
    context = browser.new_context(viewport={"width": width, "height": 844}, has_touch=width < 600,
                                  timezone_id="Europe/Dublin", locale="en-IE", service_workers="block")
    host = urlparse(url).netloc
    context.route("**/*", lambda route: route.continue_()
                  if urlparse(route.request.url).netloc == host else route.abort())
    page = context.new_page()
    page.set_default_timeout(15000)
    page.clock.set_fixed_time(clock)
    page.on("pageerror", lambda exc: failures.append(f"{width}px script error {exc}"))
    start = time.monotonic()
    page.goto(url, wait_until="domcontentloaded")
    page.locator("#timeline").wait_for()
    page.evaluate("document.fonts.ready.then(()=>true)")
    elapsed = round(1000 * (time.monotonic() - start), 1)
    return page, elapsed


def geometry(page, label, failures):
    issues = page.evaluate("""() => {
      const bad = [], root = document.documentElement;
      if (root.scrollWidth > root.clientWidth + 1) bad.push('horizontal overflow');
      for (const e of document.querySelectorAll('#primary button, .date-cell, #guide-body button[data-open], #timeline summary')) {
        const r = e.getBoundingClientRect();
        if (!r.width && !r.height) continue;
        if (!e.innerText.trim() && !e.getAttribute('aria-label')) bad.push('unlabelled control');
        if (e.closest('[inert]') || e.tabIndex < 0 && !e.matches('.date-cell')) bad.push('unreachable '+e.className);
        if (e.matches('[data-open], summary') && (r.left < -1 || r.right > innerWidth+1))
          bad.push('off screen '+e.className);
        if (e.scrollHeight > e.clientHeight+2 && getComputedStyle(e).overflowY === 'hidden')
          bad.push('clipped '+e.className);
      }
      return [...new Set(bad)];
    }""")
    failures.extend(f"{label} {issue}" for issue in issues)


def ids(page, selector):
    return page.locator(selector + ":visible").evaluate_all(
        "els=>els.map(e=>e.dataset.item||e.dataset.open)")


# These expectations belong only to the 31 December 21:07 published fixture.
# A later schedule may move or replace a broadcast.
BROLLY = (("afe52a8bdc613fa0acd1", "First of two", "Next at 09:00"),
          ("88fa0d7910678c221ed6", "Second of two", "First at 08:10"))


def check_double_bill(page, section, label, failures, screenshot):
    for uid, order, companion in BROLLY:
        row = page.locator(f'{section} details[data-item="{uid}"]')
        if row.count() != 1 or order not in row.locator("summary").inner_text():
            failures.append(f"{label} {section} missing {order}")
            continue
        if section == "#timeline":
            if companion not in row.text_content():
                failures.append(f"{label} missing companion time for {order}")
            card = page.locator(f'.magazine [data-open="{uid}"], #cover-slot [data-open="{uid}"]')
            if (uid == BROLLY[0][0] and card.count() != 1) or (card.count() and order + " · " + companion not in card.inner_text()):
                failures.append(f"{label} missing double bill card context")
            if screenshot:
                row.locator("summary").screenshot(path=screenshot.parent / f"{screenshot.stem}-{uid}.png")
    print(f"Checked Monday double bill in {section} on {label}", flush=True)


def collect(browser, url, width, clock, days, label, failures, screenshot=None, projection=False, replay_pair=False):
    page, elapsed = open_page(browser, url, width, clock, failures)
    result = {}
    try:
        if screenshot:
            page.screenshot(path=screenshot, full_page=True, animations="disabled", caret="hide")
        for idx, day in enumerate(days):
            date = day["day"]
            if idx:
                page.locator(f'.date-cell[data-date="{date}"]').click()
            page.locator(f'.date-cell.selected[data-date="{date}"]').wait_for()
            page.locator("#timeline").wait_for()
            geometry(page, f"{label} {width}px {date}", failures)
            if projection:
                check_day(page, day, width, label, failures)
            if replay_pair and date == "2027-01-04":
                check_double_bill(page, "#timeline", label, failures, screenshot)
            for name, selector in SURFACES.items():
                result[f"{date}/{name}"] = ids(page, selector)
        page.locator('#primary [data-view="All Listings"]').click()
        for day in days:
            date = day["day"]
            page.locator(f'.date-cell[data-date="{date}"]').click()
            page.locator(f'.date-cell.selected[data-date="{date}"]').wait_for()
            result[f"{date}/all"] = ids(page, "#guide-body details[data-item]")
            if replay_pair and date == "2027-01-04":
                check_double_bill(page, "#guide-body", label, failures, None)
            if not result[f"{date}/all"] and day["timelineCount"]:
                failures.append(f"{label} {width}px {date} empty All Listings")
        page.locator('#primary [data-view="For You"]').click()
        page.locator("#timeline").wait_for()
        return result, elapsed
    finally:
        page.context.close()


def visual(out, width):
    files = [out / f"{side}-{width}.png" for side in ("before", "after")]
    left, right = [Image.open(p).convert("RGB") for p in files]
    size = tuple(max(a, b) for a, b in zip(left.size, right.size))
    diff = ImageChops.difference(left.crop((0, 0, *size)), right.crop((0, 0, *size)))
    bounds = diff.getbbox()
    if not bounds and left.size == right.size:
        return None
    diff.save(out / f"diff-{width}.png")
    return dict(width=width, before=left.size, after=right.size, bounds=bounds,
                pixels=sha256(diff.tobytes()).hexdigest())


def publish(report, out, titles):
    review = ROOT / "tests/reader_review.json"
    failures = review_errors(report, json.loads(review.read_text()) if review.exists() else {})
    report["blocking"] = failures
    for row in report["editorial"]:
        row["title"] = titles.get(row["id"], "See listing ID")
    (out / "comparison.json").write_text(json.dumps(report, indent=2, ensure_ascii=False))
    summary = (f"Pages {report['run']} · {report['clock']} · {len(report['editorial'])} editorial differences"
               f" · {len(report['visual'])} changed widths · {len(failures)} blockers")
    print(summary, flush=True)
    for reason in failures[:15]:
        print(reason, flush=True)
    html = ['<!doctype html><meta charset="utf-8"><title>Release comparison</title>',
            '<style>body{font:16px system-ui;margin:2em} img{max-width:49%;vertical-align:top} pre{white-space:pre-wrap}</style>',
            '<h1>Release comparison</h1>', escape(summary), '<p>Published edition on the left. Candidate on the right.</p>',
            '<pre>', escape(json.dumps(report, indent=2, ensure_ascii=False)), '</pre>']
    for w in WIDTHS:
        html.append(f'<h2>{w}px</h2>')
        for side in ("before", "after", "diff"):
            name = f"{side}-{w}.png"
            if (out / name).exists():
                html.append(f'<a href="{name}"><img alt="{side} {w}" src="{name}"></a>')
    (out / "index.html").write_text("".join(html))
    if failures:
        raise SystemExit("Release comparison failed")


def rehearse_visual_failure():
    """Prove that a changed pixel and a longer page are both detected."""
    with tempfile.TemporaryDirectory() as work:
        root = Path(work)
        sample = Image.new("RGB", (320, 10), "white")
        sample.save(root / "before-320.png")
        sample.save(root / "after-320.png")
        assert visual(root, 320) is None
        sample.putpixel((23, 8), (0, 0, 0))
        sample.save(root / "after-320.png")
        assert visual(root, 320)["bounds"] == (23, 8, 24, 9)
        Image.new("RGB", (320, 16), "white").save(root / "after-320.png")
        assert visual(root, 320)["after"] == (320, 16)
        print("PASS: changed pixel and excess page height detected")


def main():
    rehearse_visual_failure()
    parser = argparse.ArgumentParser()
    parser.add_argument("baseline", type=Path)
    parser.add_argument("candidate", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--engines", nargs="+", default=["chromium", "firefox", "webkit"])
    args = parser.parse_args()
    base, candidate, out = args.baseline, args.candidate, args.output
    out.mkdir(parents=True, exist_ok=True)
    pub, data = snapshot_identity(base / "data", base / "build-provenance.json")
    snapshot_identity(candidate / "data", base / "build-provenance.json")
    clock = stamp(pub["sourceCheckedAt"])
    expected = gate(candidate / "data", clock, ROOT / "guide")
    days = expected["days"]
    if len(days) != 7:
        raise ValueError("Expected seven dates")
    problems = list(expected["failures"])
    report = dict(run=pub["workflowRunId"], clock=clock.isoformat(), source=pub["sourceCommit"],
                  candidate=os.getenv("GITHUB_SHA"), readers=[reader_hash(base), reader_hash(candidate)],
                  editorial=[], visual=[], speed={}, failures=problems, checks=[])
    with ExitStack() as stack:
        urls = [stack.enter_context(serve(p)) for p in (base, candidate)]
        runtime = stack.enter_context(sync_playwright())
        for engine in args.engines:
            chrome = engine == "chromium"
            options = {"executable_path": os.environ["CHROMIUM_BIN"]} if chrome else {}
            browser = getattr(runtime, engine).launch(**options)
            for w in WIDTHS if chrome else FULL:
                label = f"{engine}/{w}"
                pair, samples = [], [[], []]
                for i, side in enumerate(("before", "after")):
                    view, ms = collect(browser, urls[i], w, clock, days if w in FULL else days[:1],
                                       label + "/" + side, problems, out / f"{side}-{w}.png" if chrome else None,
                                       projection=bool(i) and w in FULL,
                                       replay_pair=bool(i) and pub["workflowRunId"] == "53038400141")
                    pair.append(view)
                    samples[i].append(ms)
                for change in changes(*pair):
                    report["editorial"].append(dict(change, check=label))
                if chrome:
                    diff = visual(out, w)
                    if diff:
                        report["visual"].append(diff)
                    if w in FULL:
                        for i in (1, 0, 0, 1):
                            page, ms = open_page(browser, urls[i], w, clock, problems)
                            samples[i].append(ms)
                            page.context.close()
                        perf = report["speed"][label] = performance(*samples)
                        if perf["regression"]:
                            problems.append(f"{label} slower cold load {perf}")
                report["checks"].append(label)
                print("Compared", label, len(pair[0]), "sections", flush=True)
            browser.close()
    publish(report, out, {r["id"]: r["title"] for r in data["listings"]})


if __name__ == "__main__":
    main()
