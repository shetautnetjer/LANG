"""Construct grouped coding-session replay with controlled provenance faults."""
from pathlib import Path
import csv
import json
import random

base = Path(__file__).resolve().parent
features = ["cached", "observed", "current", "conflict"]
groups = ("compiler", "delta", "cache", "boundary")
records = []
for name in groups:
    rows = json.loads((base / "probes" / (name + ".json")).read_text())
    assert len(rows) == 10
    for n, r in enumerate(rows):
        p, v = int(r["prior"]), int(r["observed"])
        assert {p, v} <= {0, 1}
        for mode, values in [
            ("original", (p, v, 1, 0)),
            ("flip-cache", (1-p, v, 1, 0)),
            ("stale", (p, v, 0, 0)),
            ("conflict", (p, v, 1, 1)),
        ]:
            a, b, fresh, dispute = values
            action = "R" if dispute or not fresh else "T" if a == b else "A"
            records.append((name, n, mode, values, action))
train = [r for r in records if r[0] in groups[:2]]
test = [r for r in records if r[0] in groups[2:]]
random.Random(422).shuffle(test)
for filename, data in [("train", train), ("test", test)]:
    with (base / (filename + ".csv")).open("w", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(features + (["group", "action"] if filename == "train" else []))
        for name, n, mode, values, target in data:
            writer.writerow([*values] + ([name+str(n),target] if filename == "train" else []))
(base/"key.json").write_text(json.dumps(test)+"\n")
