"""Recreate 144 Ptah decisions from receipts, retained artifacts and current pins."""

import json
import sys
from pathlib import Path

from cases import test_sources
from engine import binding, filehash, ptah, setup, truth

if not __debug__:
    raise RuntimeError("Research checks require assertions enabled")

base = Path(sys.argv[1]).resolve()
pins = json.loads((base / "pins.json").read_text())
for name, h in setup()[1].items():
    assert pins[name] == h, name
model = Path(sys.argv[2])
assert pins["freeze"] == filehash(model / "freeze.json")
assert pins["weights"] == filehash(model / "final.ck")
assert pins["suite"] == filehash(Path(__file__).with_name("suite.py"))
sources = list(test_sources())
seen = set()
n = 0
for line in (base / "results.jsonl").read_text().splitlines():
    row = json.loads(line)
    i = row["case"]
    arm = row["arm"]
    assert (i, arm) not in seen
    seen.add((i, arm))
    folder = base / f"p{i:02}"
    assert (folder / "input.aya").read_text() == sources[i]
    key = binding(
        folder, dict(pins, mathlib_escalation=arm == "adaptive" and row["routed"]), arm
    )
    assert row["digest"] == key and row["action_authorized"] is False
    actual = all(row["checks"].values())
    expected = all(truth(sources[i]))
    assert row["accept"] == actual and row["reference"] == expected
    rebuilt = ptah(actual, expected, key, key)
    assert row["receipt"] == rebuilt and row["verified"] == bool(rebuilt.get("receipt"))
    n += int(row["verified"])
assert len(seen) == 144
print(
    "Reproduced", len(seen), "Ptah decisions;", n, "issued;", len(seen) - n, "withheld"
)
