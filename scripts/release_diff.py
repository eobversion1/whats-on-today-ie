"""Pure checks for paired reader releases. Routine data refreshes do not compare dates."""
from collections import defaultdict
from hashlib import sha256
import json
from statistics import median


def positions(ids):
    result = defaultdict(list)
    for rank, uid in enumerate(ids, 1):
        result[uid].append(rank)
    return result


def changes(old, new):
    """Retain multiplicity and order. Moving an item between sections produces two entries."""
    rows = []
    for key in sorted(old.keys() | new.keys()):
        if key not in old or key not in new:
            raise ValueError(f"Missing comparison surface {key}")
        left, right = positions(old[key]), positions(new[key])
        for uid in sorted(left.keys() | right.keys()):
            if left[uid] == right[uid]:
                continue
            action = ("added" if not left[uid] else "lost" if not right[uid]
                      else "multiplicity" if len(left[uid]) != len(right[uid]) else "moved")
            rows.append(dict(surface=key, id=uid, action=action, before=left[uid], after=right[uid]))
    return rows


def performance(old, new):
    if min(len(old), len(new)) < 3 or min(*old, *new) <= 0:
        raise ValueError("Incomplete performance samples")
    a, b = median(old), median(new)
    return dict(before=old, after=new, baselineMedian=a, candidateMedian=b,
                regression=b > a + max(300, .35 * a))


def digest(value):
    return sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def review_errors(report, reviewed):
    # A previous exception cannot cover a new code pair or a new editorial delta.
    failures = list(report["failures"])
    for row in report["editorial"]:
        if row["surface"].endswith("/all") and len(row["after"]) < len(row["before"]):
            failures.append(f"Original listing lost from {row['surface']} {row['id']}")
    for kind in ("editorial", "visual"):
        delta = report[kind]
        if not delta:
            continue
        token = digest([report["readers"], kind, delta])
        report.setdefault("reviewKeys", {})[kind] = token
        item = reviewed.get(kind, {})
        if item.get("key") != token or not item.get("reason", "").strip():
            failures.append(f"Unreviewed {kind} change ({len(delta)} entries, key {token})")
    return failures
