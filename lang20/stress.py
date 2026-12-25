"""Unscored during pilot. New adversarial boundary cases, immutable prior programs."""

import hashlib
import json
import sys
import subprocess
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory

from lang19.publication import write_json_once
from lang18.audit import pack, ptah
from .bench import ARMS, CROSS, IDS, PINS, load, prepare
from .dialect import checked


def check(root, pin, out):
    if out.exists() or out.is_symlink():
        raise FileExistsError(out)
    data = (root / "stress" / "l20_stress.json").read_bytes()
    if hashlib.sha256(data).hexdigest() != pin:
        raise ValueError("stress key drift")
    cases = json.loads(data)
    base = {(r["id"], *r["args"]) for r in load(root, "inputs")}
    current = {(r["id"], *r["args"]) for r in cases}
    if (len(current) != 288 or base & current
            or Counter((r["id"], r["expected"] is None) for r in cases)
            != {(t, k): 12 for t in IDS for k in (False, True)}):
        raise ValueError("overlap or invalid sample")
    stream = "".join(" ".join(map(str, [IDS.index(r["id"]), *map(checked, r["args"])]))
                     + "\n" for r in cases)
    result = {}
    with TemporaryDirectory() as folder:
        for arm in ARMS:
            source = load(root, CROSS.get(arm, arm))
            cmd = prepare(arm, [source[i] for i in IDS], Path(folder) / arm)
            p = subprocess.run(cmd, input=stream, text=True, capture_output=True,
                               timeout=30, check=True)
            values = [json.loads(line) for line in p.stdout.splitlines()]
            reports = []
            for i, (got, row) in enumerate(zip(values, cases, strict=True)):
                expected = row["expected"]
                if got is not None:
                    checked(got)
                if expected is not None:
                    checked(expected)
                context = [pin, i, arm, PINS[CROSS.get(arm, arm)], row["id"], row["args"]]
                original = pack([context, expected])
                evidence = ptah(got or 0, expected or 0, pack([context, got]), original,
                                host_pin=original)
                if bool(evidence["receipt"]) != (got == expected):
                    raise RuntimeError("adjudication disagreement")
                reports.append(dict(value=got, expected=expected, audit=evidence))
            result[arm] = reports
            print(arm, sum(v["value"] == v["expected"] for v in reports),
                  [i for i, v in enumerate(reports) if v["value"] != v["expected"]][:10],
                  flush=True)
    write_json_once(out, dict(key=pin, arms=result), sort_keys=False)


if __name__ == "__main__":
    check(Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3]))
