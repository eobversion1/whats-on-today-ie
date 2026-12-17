"""Real V378 snapshot acceptance and a later-check continuity rehearsal.

The later check is simulated with the same actual recorded provider identities.
It tests the expiry transition, not the availability of any future live feed.
"""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from datetime import datetime

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from guide import editorial_renewal as renewal
from guide.model import reconciled
from guide.sources import verified_entries

CLOCK = "2026-12-17T11:38:13.719Z"
LATER = "2026-12-18T23:35:00Z"
BASE = "9939c316bfea807c009f89eef615b11bfb9e8502"
STAMP = "2026-12-17T11:19:44Z"

def main(site):
    payload = (site / "data/schedule.json").read_bytes()
    manifest = json.loads((site / "build-provenance.json").read_text())
    assert manifest["sourceCommit"] == BASE, manifest
    assert hashlib.sha256(payload).hexdigest() == manifest["scheduleSha256"]
    data = json.loads(payload)
    catalogue = ROOT / "guide/editorial_broadcasts.json"
    raw = subprocess.check_output(["node", str(ROOT / "scripts/editorial_gate.mjs"), str(site / "data"),
        CLOCK, str(catalogue), str(ROOT / "guide/launch_announcements.json")], text=True)
    report = json.loads(raw)
    assert not report["failures"], report["failures"]
    with tempfile.TemporaryDirectory() as work:
        result = Path(work) / "report.json"
        result.write_text(raw)
        subprocess.run([sys.executable, str(ROOT / "tests/production_editorial_gate.py"),
                        str(site), str(result)], check=True)
    print("PASS: actual V378 seven-day rendered acceptance under V379 publication contract.", flush=True)

    manual_rows = [r for r in verified_entries(catalogue) if r.get("verifiedAt") == STAMP
                   and r["title"] in ("Fair City", "The One Show")]
    assert len(manual_rows) == 5
    proofs = []
    for row in manual_rows:
        actual = [r for r in data["listings"] if r["id"] == row["id"]]
        assert len(actual) == 1, (row["title"], row["start"], actual)
        r = actual[0]
        for c in r.get("corroboration", []):
            if c.get("source") != renewal.SKY or not c.get("id") or not c.get("programmeId"):
                continue
            # Reconstruct only fields actually retained in the reconciled
            # artifact's provider evidence; don't claim missing raw metadata.
            proof = {**{k: row[k] for k in ("title", "category", "channel", "date", "status", "market", "access", "outlet", "platform")},
                     **{k: c[k] for k in ("source", "id", "url", "start", "end", "verifiedAt", "programmeId",
                                          "providerNewFlag", "providerNewLabel") if k in c},
                     "publicationEligible": True, "maxAgeHours": 36}
            if proof.get("start") and proof.get("end") and proof.get("verifiedAt"):
                proofs.append(proof)
    clock = datetime.fromisoformat(CLOCK)
    originals = [{**r, "maxAgeHours":36} for r in manual_rows]
    bindings = renewal.capture_bindings(originals + proofs, {}, clock)
    sunday, = [r for r in originals if r["date"] == "2026-12-20"]
    # This is the known concrete next expiry risk. An unchanged provider
    # identity must be demonstrable on the actual V378 artifact.
    assert sunday["id"] in bindings, ("Sunday Fair City lacks durable provider identity", len(proofs), list(bindings))
    print(f"Actual artifact contains stable recorded provider identity for {len(bindings)} of five checked original slots, including Sunday Fair City.", flush=True)
    p = next(p for p in proofs if renewal.slot(p) == renewal.slot(sunday))
    later = datetime.fromisoformat(LATER)
    # Model a successful later fetch of the same transmission. The fixture
    # clock is explicitly synthetic; production never fabricates this stamp.
    new_proof = {**p, "verifiedAt": "2026-12-18T23:30:00Z", "maxAgeHours": 12}
    kept = renewal.capture_bindings([sunday, new_proof], bindings, later)
    restored = renewal.renew_rows([sunday, new_proof], kept, later)[0]
    assert restored["verifiedAt"] == new_proof["verifiedAt"]
    assert restored["originalEvidenceVerifiedAt"] == STAMP
    assert restored["scheduleEvidenceUrl"] == p["url"]
    winner, = reconciled([restored, new_proof])
    assert winner["source"] == "verified" and winner["broadcast"] == "New"
    assert winner.get("providerNewFlag") is not False
    for change in ({"programmeId":"sky:changed"}, {"id":"0"*20}, {"stale":True}, {"providerNewFlag": not p.get("providerNewFlag")}):
        changed = {**new_proof, **change}
        if renewal.proof_signature(changed) == renewal.proof_signature(new_proof) and not changed.get("stale"):
            continue
        # A genuinely positive fresh first-run flag is new evidence in its
        # own right; the failure case here is changed identity without that.
        if renewal.positive(changed):
            continue
        assert renewal.renew_rows([sunday, changed], kept, later)[0] == sunday
    print("PASS: Sunday expiry transition using actual recorded provider identity; changed identity and failed checks refuse renewal. Simulated later fetch, not live verification.", flush=True)

if __name__ == "__main__":
    main(Path(sys.argv[1]))
