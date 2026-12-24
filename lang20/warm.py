"""Exploratory resident Ptah crossover. Validate full records against the pinned CLI."""

import json
import random
import statistics
import subprocess
import sys
from contextlib import ExitStack
from pathlib import Path
from time import perf_counter_ns as ns

from lang18.audit import filehash
from .bench import IDS, load
from .native import Native


def probe(root, folder, resident, pin, destination):
    data = folder / "predictions.json"
    if filehash(data) != pin:
        raise ValueError("unrecognized predictions")
    rows = json.loads(data.read_bytes())["rows"]
    expected = {(i, a): v for r, i, a, v, _ in rows if r == 0}
    inputs = load(root, "inputs")
    indices = [IDS.index(row["id"]) for row in inputs]
    packets = [(" ".join(map(str, [idx, *r["args"]])) + "\n").encode()
               for idx, r in zip(indices, inputs, strict=True)]
    arms = ("ptah", "dialect", "bridge_native")
    timings = []
    oracle = {}
    with ExitStack() as stack:
        workers = {}
        for arm in arms:
            programs = json.loads((folder / arm / "programs.json").read_bytes())
            cli = Native(programs)
            stack.callback(cli.close)
            for i, row in enumerate(inputs):
                record = cli.run(indices[i], row["args"])
                if record["value"] != expected[i, arm]:
                    raise ValueError("original result drift")
                oracle[i, arm] = record
            workers[arm] = stack.enter_context(subprocess.Popen(
                [resident, *cli.files], stdout=subprocess.PIPE, stdin=subprocess.PIPE))
        order = list(oracle)
        rng = random.Random(32021)
        for rep in range(-1, 3):
            rng.shuffle(order)
            for i, arm in order:
                proc = workers[arm]
                start = ns()
                proc.stdin.write(packets[i])
                proc.stdin.flush()
                line = proc.stdout.readline()
                duration = ns() - start
                if json.loads(line) != oracle[i, arm]:
                    raise RuntimeError("CLI record mismatch")
                if rep >= 0:
                    timings.append([rep, i, arm, duration])
        for proc in workers.values():
            proc.stdin.close()
            if proc.wait(timeout=5):
                raise RuntimeError("worker exit")
    for arm in arms:
        values = [statistics.median([t for _, j, a, t in timings if j == i and a == arm])
                  for i in range(len(inputs)) if expected[i, arm] is not None]
        print(arm, len(values), statistics.median(values) / 1000)
    with destination.open("x", encoding="utf-8") as f:
        json.dump(dict(pin=pin, timings=timings, records=[
            [i, a, v] for (i, a), v in oracle.items()]), f)


if __name__ == "__main__":
    probe(Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]), sys.argv[4], Path(sys.argv[5]))
