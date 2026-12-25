"""Revision benchmark. The cold and full indexed controls share Ptah's leaf rules."""

import hashlib
import json
import statistics
import subprocess
import sys
from pathlib import Path

from .capture import capture, digest, git, oracle


def packet(epoch, graph):
    # Version 1 is a fixture-local file observation revision. Snapshot
    # ordering is separate. Git content digests and edges bind the evidence.
    lines = [f"{epoch} {len(graph)}"]
    for k, (h, reads) in sorted(graph.items()):
        lines.append(" ".join([k, h, "1", "1", str(len(reads)), *reads]))
    return "\n".join(lines) + "\n"


def run(driver, mode, scope, epochs):
    stream = "".join(packet(e, g) for e, g in epochs)
    result = subprocess.run([driver, mode, scope], input=stream, text=True,
                            stdout=subprocess.PIPE, timeout=90, check=True)
    data = result.stdout.splitlines()
    offset, records = 0, []
    for epoch, _ in epochs:
        ns, checks, evaluated, invalidated, deferred, coverage = data[offset].split()
        offset += 1
        magic, key, rev, previous, root, count = data[offset].split()
        stop = offset + int(count) + 2
        frame = "\n".join(data[offset:stop]) + "\n"
        if ((magic, key, int(rev)) != ("ptah33", scope, epoch)
                or data[stop-1] != "end" or int(deferred)):
            raise ValueError("unexpected status")
        changed = {line.split()[1] for line in data[offset+1:stop-1]}
        records.append(dict(ns=int(ns), checks=int(checks), evaluated=int(evaluated),
                            invalidated=int(invalidated), coverage=coverage,
                            frame=frame, root=root, changed=changed))
        offset = stop
    if offset != len(data):
        raise ValueError("unexpected output")
    return records


def schedule(consumer, scope, ids, frames, roots):
    stream = f"{scope} {len(ids)}\n" + "".join(x + "\n" for x in sorted(ids))
    for k, (frame, root) in enumerate(zip(frames, roots, strict=True), 1):
        stream += f"{k} {root} {len(frame)}\n" + frame
    result = subprocess.run([consumer], input=stream, text=True, timeout=20,
                            stdout=subprocess.PIPE, check=True)
    return [line.split() for line in result.stdout.splitlines()]


def compare(driver, consumer, scope, a, b, reverse=False):
    expected = oracle(a, b)
    ids = a.keys() | b.keys()
    direct = {k for k in ids if a.get(k) != b.get(k)}
    epochs = [(i, a if i % 2 else b) for i in range(1, 11)]
    modes = ["full", "incremental"]
    if reverse:
        modes.reverse()
    runs = {mode: run(driver, mode, scope, epochs) for mode in modes}
    full, inc = runs["full"], runs["incremental"]
    cold = run(driver, "full", scope, [(2, b)])[0]
    for i, (x, y) in enumerate(zip(full, inc, strict=True)):
        if (x["frame"] != y["frame"] or x["coverage"] != y["coverage"]
                or y["changed"] != (expected if i else set(a))):
            raise ValueError("full, incremental or reference disagreement")
    if cold["root"] != inc[1]["root"] or cold["coverage"] != inc[1]["coverage"]:
        raise ValueError("cold discrepancy")
    first, delta = inc[0]["frame"], inc[1]["frame"]
    pins = [full[0]["root"], cold["root"]]
    initial, update = schedule(consumer, scope, ids, [first, delta], pins)
    if (initial[0] != "ok" or set(initial[1:]) != ids or update[0] != "ok"
            or set(update[1:]) != expected):
        raise ValueError("downstream scheduling mismatch")
    return dict(scope=scope, union=len(ids), active=len(b), changed=len(expected),
                direct=len(direct), missed_by_direct=len(expected-direct),
                checks=inc[1]["checks"], reevaluated=inc[1]["evaluated"],
                full=[x["ns"] for x in full[1::2]], inc=[x["ns"] for x in inc[1::2]],
                cold_ns=cold["ns"], first=first, delta=delta, complete=cold["frame"],
                coverage=cold["coverage"], root=cold["root"])


def measure(root, binaries, pin, dest):
    import tiktoken
    t = tiktoken.get_encoding("o200k_base")
    raw = (root / "set.json").read_bytes()
    if digest(raw) != pin or dest.exists():
        raise ValueError("unknown sample or existing results")
    pairs = json.loads(raw)
    results = []
    for i, pair in enumerate(pairs):
        repo = (root / pair["dir"]).resolve()
        if not repo.is_relative_to(root.resolve()):
            raise ValueError("repository path")
        old, new = pair["before"], pair["after"]
        a, sa = capture(repo, old)
        b, sb = capture(repo, new)
        parents = git(repo, "cat-file", "commit", new).split(b"\n\n", 1)[0].splitlines()
        if b"parent " + old.encode() not in parents:
            raise ValueError("not adjacent")
        scope = "s" + hashlib.sha256((pair["repo"] + old).encode()).hexdigest()[:16]
        row = compare(binaries / "driver", binaries / "consumer21", scope, a, b, i % 2)
        for k in ("first", "delta", "complete"):
            row[k+"_tokens"] = len(t.encode_ordinary(row[k]))
        row.update(pair=pair, before=sa, after=sb)
        results.append(row)
    pending = dest.with_suffix(".pending")
    with pending.open("x", encoding="utf-8") as output:
        json.dump(results, output, sort_keys=True)
    dest.hardlink_to(pending)
    pending.unlink()
    for repo in sorted({r["pair"]["repo"] for r in results}) + [None]:
        rows = [r for r in results if not repo or r["pair"]["repo"] == repo]
        totals = {k: sum(r[k] for r in rows) for k in (
            "union", "active", "changed", "direct", "missed_by_direct", "checks",
            "reevaluated", "complete_tokens", "delta_tokens", "first_tokens")}
        med = {k: [statistics.median(r[k]) / 1000 for r in rows] for k in ("full", "inc")}
        print(repo, len(rows), totals, {k: round(statistics.median(v), 2) for k, v in med.items()},
              "wins", sum(a < b for a, b in zip(med["inc"], med["full"])),
              "aggregate", round(sum(med["full"])/sum(med["inc"]), 3))
    print("post-snapshot edges", {k:sum(r["after"][k] for r in results)
                                   for k in ("resolved", "ambiguous", "unresolved")})


if __name__ == "__main__":
    measure(Path(sys.argv[1]), Path(sys.argv[2]).resolve(), sys.argv[3], Path(sys.argv[4]))
