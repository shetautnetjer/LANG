"""Independent key opened only after predictions are frozen. No release authority."""

import json
import random
import sys
from collections import Counter
from pathlib import Path
from time import perf_counter_ns as ns

from lang19.publication import write_json_once
from lang18.audit import filehash, pack, ptah, controls
from .bench import ARMS, CROSS, IDS, PINS, load
from .dialect import checked


def binding(task, args, arm, value):
    return pack({"format": "lang20.integer.v1", "tasks": PINS["tasks"], "id": task,
                 "args": args, "arm": arm, "source": PINS[CROSS.get(arm, arm)], "oracle": PINS["key"],
                 "status": "defer" if value is None else "number", "value": value})


def score(root, folder, pin, destination):
    if destination.exists() or destination.is_symlink():
        raise FileExistsError(destination)
    data = folder / "predictions.json"
    if filehash(data) != pin:
        raise ValueError("prediction drift")
    predictions = json.loads(data.read_bytes())
    key = load(root, "key")
    if (predictions["pins"] != PINS
            or [dict(id=r["id"], args=r["args"]) for r in key] != load(root, "inputs")
            or len({(r["id"], *r["args"]) for r in key}) != 192
            or Counter((r["id"], r["expected"] is None) for r in key)
            != {(k, status): 4 if status else 12 for k in IDS for status in (False, True)}):
        raise ValueError("fixture alignment")
    rows = predictions["rows"]
    if (len(rows) != 3 * len(key) * len(ARMS)
            or {(r, i, arm) for r, i, arm, _, _ in rows}
            != {(r, i, a) for r in range(3) for i in range(len(key)) for a in ARMS}):
        raise ValueError("missing or duplicate measurements")
    controls()
    jobs = [(i, a, v) for r, i, a, v, _ in rows if r == 0]
    random.Random(32020).shuffle(jobs)
    records = []
    for i, arm, got in jobs:
        row = key[i]
        answer = row["expected"]
        args = row["id"], row["args"], arm
        reference = binding(*args, answer)
        expected = 0 if answer is None else checked(answer)
        start = ns()
        candidate = binding(*args, got)
        proposed = 0 if got is None else checked(got)
        evidence = ptah(proposed, expected, candidate, reference, host_pin=reference)
        elapsed = ns() - start
        match = got == answer
        if bool(evidence["receipt"]) != match:
            raise RuntimeError("receipt mismatch")
        blockers = set() if match else {"__equal:decision:bound"}
        if expected != proposed:
            blockers.update(("same", "__equal:decision:matched"))
        if ({b["id"] for b in evidence["blockers"]} != blockers or
                any(b["reason"] != "counterexample" for b in evidence["blockers"])):
            raise RuntimeError("incorrect rejection reason")
        records.append(dict(i=i, arm=arm, got=got, answer=answer, task=row["id"],
                            evidence=evidence, audit_ns=elapsed))
    write_json_once(destination, {"records": records, "predictions": pin}, sort_keys=False)
    print(filehash(destination), len(records))


if __name__ == "__main__":
    score(Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3], Path(sys.argv[4]))
