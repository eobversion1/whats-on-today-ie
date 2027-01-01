"""Aggregate successful publication samples, never private viewing or guide data."""
from datetime import timedelta
import json
from pathlib import Path
from statistics import median
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts.operational_watch import DUBLIN, snapshot_identity, stamp


def sample(run, data):
    start = stamp(data["attemptedAt"]).astimezone(DUBLIN).date()
    week = [data["channelChecks"][(start + timedelta(days=i)).isoformat()] for i in range(7)]
    expected = set(week[0])
    if not expected or any(set(day) != expected for day in week):
        raise ValueError("Incomplete service inventory")
    states = [c["status"] for day in week for c in day.values()]
    if set(states) - {"complete", "failed", "deferred"}:
        raise ValueError("Unknown coverage state")
    return dict(run=int(run), at=data["attemptedAt"], total=len(states),
                complete=states.count("complete"), deferred=states.count("deferred"),
                older=data["quality"]["staleRows"], conflicts=data["quality"]["audit"]["startConflicts"])


def window(history, latest, days):
    end = stamp(latest["at"])
    samples = {}
    for item in [*history, latest]:
        if (set(item) != set(latest) or any(type(v) is not int or v < 0
                for k, v in item.items() if k != "at") or not item["total"]
                or item["complete"] + item["deferred"] > item["total"]):
            raise ValueError("Invalid publication counts")
        if end - timedelta(days=days) < stamp(item["at"]) <= end:
            samples[item["run"]] = item
    return sorted(samples.values(), key=lambda x: stamp(x["at"]))


def report(history, latest):
    print("### Rolling publication quality (including this candidate)")
    print("Samples of verified releases from 18 Dec 2026, plus this build. Missing runs are excluded.")
    print("|Window|Runs|Irish dates|Mean complete|Lowest complete|Median deferred|Median older listings|Median conflicts|")
    print("|---|---:|---:|---:|---:|---:|---:|---:|")
    for days in (7, 30):
        rows = window(history, latest, days)
        rates = [x["complete"]/x["total"] for x in rows]
        dates = {stamp(x["at"]).astimezone(DUBLIN).date() for x in rows}
        medians = "|".join(str(median(x[key] for x in rows)) for key in ("deferred", "older", "conflicts"))
        print(f"|{days} days|{len(rows)}|{len(dates)}|{sum(rates)/len(rows):.1%}|{min(rates):.1%}|{medians}|")
    return rows


if __name__ == "__main__":
    prior, backup = sys.argv[1:]
    out = Path(backup) / "reliability.json"
    manifest, data = snapshot_identity(Path("dist/data"), Path("dist/build-provenance.json"))
    latest = sample(manifest["workflowRunId"], data)
    seed = json.loads(Path(__file__).with_name("reliability_seed.json").read_text())
    path = Path(prior) / "reliability.json"
    history = []
    if path.exists():
        history = json.loads(path.read_text())
        if history[-1]["run"] != int(Path(prior).name):
            raise ValueError("Wrong previous release")
    else:
        print("::notice::No prior rolling artifact. Using sampled production baseline.")
    out.write_text(json.dumps(report(seed + history, latest), separators=(",", ":")) + "\n")
