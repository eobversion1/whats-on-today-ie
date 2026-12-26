"""Update only cache names, local asset URLs and the reader label."""
import argparse
from pathlib import Path
import re


def update(site, version):
    if not re.fullmatch(r"[1-9][0-9]{3,}", version):
        raise ValueError("Expected reader number followed by one patch digit")
    paths = [site / name for name in ("app.js", "index.html", "sw.js")]
    app, index, worker = [path.read_text(encoding="utf-8") for path in paths]
    old, = re.findall(r'const CACHE = "wot-ie-public-v(\d+)"', worker)
    asset = re.compile(r'(\./(?:app\.js|logic\.js|style\.css)\?v=)(\d+)\b')
    updated = []
    for text, count in zip((app, index, worker), (1, 3, 7)):
        if [v for _, v in asset.findall(text)] != [old] * count:
            raise ValueError("Check mismatched reader references before updating")
        updated.append(asset.sub(lambda m: m[1]+version, text))
    label = f"Reader {old[:-1]} ·"
    if app.count(label) != 1:
        raise ValueError("Expected one reader label")
    updated[0] = updated[0].replace(label, f"Reader {version[:-1]} ·")
    updated[2] = updated[2].replace(f'const CACHE = "wot-ie-public-v{old}"',
                                    f'const CACHE = "wot-ie-public-v{version}"')
    for path, text in zip(paths, updated):
        path.write_text(text, encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("version")
    update(Path(__file__).resolve().parents[1] / "site", parser.parse_args().version)
