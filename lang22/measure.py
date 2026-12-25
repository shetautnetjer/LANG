"""Offline paired benchmark. Invoke from repo root. Use a new private output dir."""
import json
import statistics
import subprocess
import sys
import time
from pathlib import Path
from tempfile import TemporaryDirectory

from lang21.capture import git, name, oracle
from lang21.compare import run
from .capture import (blobs, capture, digest, encoded, preprocess, require,
                      validate, write_tree)
from .runtime import read_pin


def reference(bins, scope, epoch, repo, rev, units, flags, toolchain):
    files = blobs(repo, rev)
    graph, cache, _ = capture(files, units, flags, toolchain)
    cold = run(bins / "driver", "full", scope, [(epoch, graph)])[0]
    with TemporaryDirectory() as tmp:
        write_tree(Path(tmp), files)
        pp = {u: digest(preprocess(Path(tmp), u, flags, projected=True)) for u in units}
    return graph, cache, cold, pp


def invoke(request, expected, ids):
    wire = encoded(request)
    start = time.perf_counter_ns()
    result = subprocess.run([sys.executable, "-m", "lang22.runtime"], input=wire,
                            stdout=subprocess.PIPE, check=True, timeout=120)
    elapsed = time.perf_counter_ns()-start
    out = json.loads(result.stdout)
    state = read_pin(Path(request["store"]), out["pin"])
    graph, cache, cold, _ = expected
    require(state["cache"] == cache and state["full"] == cold["frame"]
            and out["coverage"] == cold["coverage"], "cold mismatch")
    require(set(out["changed"]) == ids, "schedule mismatch")
    return out, elapsed


def evaluate(bins, repo, pair, index, store, tokenizer, toolchain):
    a, b = pair["before"], pair["after"]
    units, flags = pair["units"], pair["flags"]
    validate(units, flags)
    scope = "s"+digest(encoded([pair["repo"], a, units]))[:20]
    left, right = (reference(bins, scope, i, repo, r, units, flags, toolchain)
                   for i, r in enumerate([a, b], 1))
    parents = git(repo, "cat-file", "commit", b).split(b"\n\n", 1)[0].splitlines()
    require(b"parent "+a.encode() in parents, "not adjacent")
    changes = oracle(left[0], right[0])
    base = dict(repo=str(repo), units=units, flags=flags, toolchain=toolchain,
                binaries=str(bins), store=str(store), scope=scope)
    first, setup = invoke(dict(base, rev=a, epoch=1, trusted_root=left[2]["root"]),
                          left, set(left[0]))
    second = dict(base, rev=b, epoch=2, trusted_root=right[2]["root"])
    times = {"cold": [], "resume": []}
    outputs = {}
    for repeat in range(3):
        order = ["cold", "resume"]
        if (repeat+index) % 2:
            order.reverse()
        for mode in order:
            folder = store / (mode+str(repeat))
            folder.mkdir()
            req = dict(second, store=str(folder))
            if mode == "resume":
                pin = first["pin"]
                (folder / pin).hardlink_to(store / pin)
                req.update(previous=pin, parent=a)
            out, elapsed = invoke(req, right, changes if mode == "resume" else set(right[0]))
            require(outputs.setdefault(mode, out) == out, "nonrepeatable")
            times[mode].append(elapsed)
    require(outputs["cold"]["pin"] == outputs["resume"]["pin"], "checkpoint mismatch")
    affected = {u for u in units if "u"+name(u) in changes}
    projected = {u for u in units if left[3][u] != right[3][u]}
    direct = {u for u in units if name("/src/"+u) in changes}
    tokens = {mode: len(tokenizer.encode_ordinary(out["frame"]))
              for mode, out in dict(first=first, **outputs).items()}
    return dict(index=index, repo=pair["repo"], pair=pair, units=len(units),
                decisions=len(left[0].keys() | right[0].keys()), changed=len(changes),
                affected=len(affected), indirect=len(affected-direct),
                projected=len(projected), missed=sorted(projected-affected),
                excess=sorted(affected-projected), scans=outputs["resume"]["scans"],
                evaluated=outputs["resume"]["evaluated"], tokens=tokens, ns=times,
                setup_ns=setup, baseline=first["pin"], final=outputs["resume"]["pin"])


def summary(rows):
    for repo in sorted({r["repo"] for r in rows})+[None]:
        group = [r for r in rows if repo is None or r["repo"] == repo]
        counts = {k: sum(r[k] for r in group) for k in
                  ("units", "decisions", "changed", "affected", "indirect", "projected", "scans")}
        token = {k: sum(r["tokens"][k] for r in group) for k in ("first", "cold", "resume")}
        med = {k: [statistics.median(r["ns"][k])/1e6 for r in group] for k in ("cold", "resume")}
        print(repo, len(group), counts, token,
              {k: round(statistics.median(data), 3) for k, data in med.items()},
              "wins", sum(x < y for x, y in zip(med["resume"], med["cold"])),
              "missed", sum(len(r["missed"]) for r in group),
              "excess", sum(len(r["excess"]) for r in group))


def main(root, pin, bins, toolchain, dest):
    import tiktoken
    codec = tiktoken.get_encoding("o200k_base")
    data = (root/"set.json").read_bytes()
    require(digest(data) == pin, "sample mismatch")
    dest.mkdir(mode=0o700)
    rows = []
    for index, pair in enumerate(json.loads(data)):
        repo = (root / pair["repo"]).resolve()
        require(repo.is_relative_to(root.resolve()), "repo path")
        store = dest / str(index)
        store.mkdir(mode=0o700)
        try:
            row = evaluate(bins, repo, pair, index, store, codec, toolchain)
        except subprocess.CalledProcessError as e:
            if e.stderr:
                print(e.stderr[:400])
            raise
        (store/"result.json").write_bytes(encoded(row))
        print(index, row["repo"], row["units"], row["scans"], flush=True)
        rows.append(row)
    (dest/"trial.json").write_bytes(encoded(rows))
    summary(rows)


if __name__ == "__main__":
    main(Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3]).resolve(),
         sys.argv[4], Path(sys.argv[5]))
