"""Replay the actual December 17 source-expiry regression, and healthy V381.

No provider network requests or artificial verification timestamps.
"""
from datetime import datetime
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.operational_watch import assess, exact_findings, gate, snapshot_identity, stamp

COMMITS = {
    "v376": None, # identify actual verified artifact by run ID and checksum
    "v377": "c36c4530b1a4d4ddcec5df15ed381b98591496d1",
    "v381": "652cf893ac9f6da39b164866909a9b1e239d2eea",
}
RUNS = {"v376":"50025748215","v377":"50038428310","v381":"50061581270"}


def load(root,label):
    identity,data=snapshot_identity(root/"data",root/"build-provenance.json")
    assert str(identity["workflowRunId"])==RUNS[label], identity
    if COMMITS[label]:
        assert identity["sourceCommit"]==COMMITS[label],identity
    return data


def main(good, broken, healthy):
    a=load(good,"v376")
    b=load(broken,"v377")
    c=load(healthy,"v381")
    old=gate(good/"data",stamp(a["attemptedAt"]))
    bad_clock=stamp("2026-12-17T11:10:10.964Z")
    new=gate(broken/"data",bad_clock)
    recover, operator, notes=exact_findings(old,new,bad_clock,"since previous verified release")
    for title,key in [("The One Show","dated-tv:the one show:bbc-one:2026-12-17T19:00:00.000Z"),
                      ("Fair City","dated-soap:fair city:rte-one:2026-12-17T20:00:00.000Z")]:
        assert any(title in reason and key in reason for reason in recover), recover
    print("PASS: real V376 -> V377 cross-release loss detects both exact missing transmissions despite small listing count change.",flush=True)
    # The same two facts also aged out in the older snapshot on the clock.
    same=gate(good/"data",bad_clock)
    aged=exact_findings(old,same,bad_clock,"since publication")[0]
    assert all(any(name in reason for reason in aged) for name in ("Fair City","The One Show")),aged
    print("PASS: actual earlier public snapshot detects both omissions after its evidence expiry without a new publication.",flush=True)
    clock=stamp("2026-12-17T13:16:45.983Z")
    current=gate(healthy/"data",clock,ROOT/"guide")
    assert not current["failures"], current["failures"]
    recover,operator,notes=assess(healthy/"data",clock,ROOT/"guide",
                                    manifest=healthy/"build-provenance.json")
    assert not recover and not operator,(recover,operator,notes)
    assert any("WWE Raw" in n for n in notes),notes
    assert any("AEW Worlds End" in n for n in notes),notes
    print("PASS: V381 current independent contract and exact protected stages healthy; future platform expiry remains explicit advisory, not automatic recovery.",flush=True)
    print("Actual protected slots checked: "+str(sum(len(d["watchSlots"]) for d in current["days"])),flush=True)


if __name__=="__main__":
    main(*map(Path,sys.argv[1:4]))
