"""Exploratory resident Ptah crossover. Validate full records against the pinned CLI."""

import json
import random
import statistics
import subprocess
import sys
from contextlib import ExitStack
from pathlib import Path

from lang19.publication import write_json_once
from .bench import CROSS, IDS, load, native_programs, read_pinned_json
from .native import Native, validate_record
from .worker_io import exchange_record, finish_worker, stop_worker


def checked_programs(root, folder, arm):
    sources = load(root, CROSS.get(arm, arm))
    expected = native_programs(arm, [sources[i] for i in IDS])
    programs = json.loads((folder / arm / "programs.json").read_bytes())
    if programs != expected:
        raise ValueError("generated program drift")
    return programs


def probe(root, folder, resident, pin, destination):
    if destination.exists() or destination.is_symlink():
        raise FileExistsError(destination)
    data = folder / "predictions.json"
    rows = read_pinned_json(data, pin)["rows"]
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
            programs = checked_programs(root, folder, arm)
            cli = Native(programs)
            stack.callback(cli.close)
            for i, row in enumerate(inputs):
                record = cli.run(indices[i], row["args"])
                if record["value"] != expected[i, arm]:
                    raise ValueError("original result drift")
                oracle[i, arm] = record
            workers[arm] = stack.enter_context(subprocess.Popen(
                [resident, *cli.files], stdout=subprocess.PIPE, stdin=subprocess.PIPE))
            stack.callback(stop_worker, workers[arm])
        order = list(oracle)
        rng = random.Random(32021)
        for rep in range(-1, 3):
            rng.shuffle(order)
            for i, arm in order:
                proc = workers[arm]
                record, duration = exchange_record(proc, packets[i])
                validate_record(record, oracle[i, arm]['program_sha256'])
                if record != oracle[i, arm]:
                    raise RuntimeError("CLI record mismatch")
                if rep >= 0:
                    timings.append([rep, i, arm, duration])
        for proc in workers.values():
            finish_worker(proc)
    for arm in arms:
        values = [statistics.median([t for _, j, a, t in timings if j == i and a == arm])
                  for i in range(len(inputs)) if expected[i, arm] is not None]
        print(arm, len(values), statistics.median(values) / 1000)
    write_json_once(destination, dict(pin=pin, timings=timings, records=[
        [i, a, v] for (i, a), v in oracle.items()]), sort_keys=False)


if __name__ == "__main__":
    probe(Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]), sys.argv[4], Path(sys.argv[5]))
