"""Summaries retain per-task accuracy and timings. Times are wall clock microseconds."""

import json
import statistics
import sys
from pathlib import Path

from lang18.audit import filehash
from .bench import ARMS, IDS


def median(values):
    return round(statistics.median(values) / 1000, 2)


def report(predictions, evidence):
    src = json.loads(predictions.read_bytes())
    audit = json.loads(evidence.read_bytes())
    if audit["predictions"] != filehash(predictions):
        raise ValueError("wrong run")
    by_key = {(r["i"], r["arm"]): r for r in audit["records"]}
    if len(by_key) != len(ARMS) * 192 or len(audit["records"]) != len(by_key):
        raise ValueError("incomplete audit")
    times = {}
    for round_id, i, arm, v, elapsed in src["rows"]:
        if by_key[i, arm]["got"] != v:
            raise ValueError("unstable output")
        times.setdefault((i, arm), []).append(elapsed)
    common = [i for i in range(192)
              if all(by_key[i, a]["answer"] is not None and
                     by_key[i, a]["answer"] == by_key[i, a]["got"] for a in ARMS)]
    print("Common correct numeric cases", len(common))
    print("Shared prompt tokens", sum(src["meta"]["prompt"].values()))
    result = {}
    for arm in ARMS:
        rows = [by_key[i, arm] for i in range(192)]
        correct = [r for r in rows if r["answer"] == r["got"]]
        tasks = [sum(r["task"] == k for r in correct) for k in IDS]
        matching = sum(bool(r["evidence"]["receipt"]) for r in rows)
        speed = [statistics.median(times[i, arm]) for i in common]
        audit_ns = [rows[i]["audit_ns"] for i in common]
        meta = src["meta"]["arms"][arm]
        stats = dict(tokens=sum(meta["tokens"].values()),
                     typical_tokens=statistics.median(meta["tokens"].values()),
                     math=sum(tasks[:6]), code=sum(tasks[6:]),
                     tasks=tasks.count(16), correct=len(correct),
                     defer=sum(r["answer"] is None for r in correct),
                     incorrect_numbers=sum(r["got"] is not None and r["got"] != r["answer"]
                                           for r in rows),
                     receipts=matching,
                     exec_us=median(speed), audit_us=median(audit_ns),
                     pipeline_us=median([a + b for a, b in zip(speed, audit_ns)]),
                     all_us=median([t for i in range(192) for t in times[i, arm]]),
                     first_us=median([meta["first_ns"]]))
        result[arm] = stats
        print(arm, stats)
        print("per task", tasks, "tokens", [meta["tokens"][k] for k in IDS])
        print("misses", [(r["task"], r["i"], r["got"], r["answer"])
                         for r in rows if r["got"] != r["answer"]][:8])
    for a, b in (("bridge", "bridge_native"), ("dialect", "dialect_host")):
        print(a, "vs", b, "disagreements",
              sum(by_key[i, a]["got"] != by_key[i, b]["got"] for i in range(192)))
    return result


if __name__ == "__main__":
    report(*map(Path, sys.argv[1:]))
