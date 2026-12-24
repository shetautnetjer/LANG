"""Six methods on the same held-out programs. Compilation shared and timed separately."""

import json
import os
import statistics
import sys
import time
from pathlib import Path

from boros import Sequential

from audit import controls, sha
from cases import features, test_sources
from engine import check, filehash, prepare, setup, truth

if not __debug__:
    raise RuntimeError("Research checks require assertions enabled")

out = Path(sys.argv[1]).resolve()
out.mkdir()
model = Path(os.environ["MODEL"])
freeze = json.loads((model / "freeze.json").read_text())
assert freeze["weights"] == filehash(model / "final.ck")
sources = list(test_sources())
assert [sha(s.encode()) for s in sources] == freeze["splits"][2]
env, pins = setup()
pins.update(
    weights=freeze["weights"],
    freeze=filehash(model / "freeze.json"),
    suite=filehash(__file__),
)
(out / "pins.json").write_text(json.dumps(pins, indent=2))
(out / "controls.json").write_text(json.dumps(controls(), indent=2))
network = Sequential.load(str(model / "final.ck"))
inputs = list(map(features, sources))
start = time.perf_counter()
scores = [
    s[0]
    for s in network.predict(inputs)
]
route_ms = (time.perf_counter() - start) * 1000
selected = set(sorted(range(len(scores)), key=lambda i: -scores[i])[: len(scores) // 2])
assert sorted(selected) == sorted(
    json.loads((model / "rank.json").read_text())["boros"]["ids"]
)
arms = ["cpp", "z3", "lean", "mathlib", "rattle", "adaptive"]
results = []
for i, src in enumerate(sources):
    directory = out / f"p{i:02}"
    start = time.perf_counter()
    prepare(src, directory)
    compile_ms = (time.perf_counter() - start) * 1000
    for arm in arms[i % 6 :] + arms[: i % 6]:
        row = check(directory, arm, env, pins, i in selected)
        row.update(case=i, compile_ms=compile_ms, score=scores[i], routed=i in selected)
        assert row["verified"] == (row["accept"] == row["reference"]), row
        results.append(row)
        with (out / "results.jsonl").open("a") as f:
            print(json.dumps(row), file=f)
    print(i, truth(src), flush=True)
summary = {
    "programs": len(sources),
    "compile_ms": statistics.median(x["compile_ms"] for x in results),
    "batch_prediction_ms": route_ms,
    "ptah_ms": statistics.median(x["ptah_ms"] for x in results),
    "verified": sum(x["verified"] for x in results),
}
for a in arms:
    items = [x for x in results if x["arm"] == a]
    summary[a] = {
        "median_ms": statistics.median(x["check_ms"] for x in items),
        "checked_with_ptah_ms": statistics.median(
            x["check_ms"] + x["ptah_ms"] for x in items
        ),
        "false_accept": [
            x["case"] for x in items if x["accept"] and not x["reference"]
        ],
        "false_reject": [
            x["case"] for x in items if not x["accept"] and x["reference"]
        ],
    }
(out / "summary.json").write_text(json.dumps(summary, indent=2))
print(summary)
