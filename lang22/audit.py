"""Supplementary replay including a live cold reference for each timed request."""
import json
import statistics
import subprocess
import sys
import time
from pathlib import Path

from lang21.capture import digest
from lang21.compare import run
from .capture import blobs, capture, encoded, require
from .runtime import read_pin


def client_tokens(codec, scope, state, prior, frame):
    ids = {line.split()[1] for line in state["full"].splitlines()[1:-1]}
    frames = [(state, frame)]
    if prior:
        ids.update(line.split()[1] for line in prior["full"].splitlines()[1:-1])
        frames.insert(0, (prior, prior["full"]))
    wire = f"{scope} {len(ids)}\n" + "".join(x+"\n" for x in sorted(ids))
    for snap, body in frames:
        wire += f"{snap['epoch']} {snap['root']} {len(body)}\n" + body
    return len(codec.encode_ordinary(wire))


def audit(root, bins, toolchain, trial, dest):
    import tiktoken
    codec = tiktoken.get_encoding("o200k_base")
    dest.mkdir(mode=0o700)
    results = []
    for row in json.loads((trial / "trial.json").read_bytes()):
        p, i = row["pair"], row["index"]
        repo = (root / p["repo"]).resolve()
        require(repo.is_relative_to(root.resolve()), "repo path")
        folder = trial / str(i)
        initial = read_pin(folder, row["baseline"])
        scope = initial["scope"]
        ns = {"cold": [], "resume": []}
        local = {}
        for sample in range(3):
            order = list(ns)
            if (sample+i) % 2 == 0:
                order.reverse()
            for mode in order:
                fresh = dest / (str(i)+mode+str(sample))
                fresh.mkdir()
                req = dict(repo=str(repo), rev=p["after"], units=p["units"], flags=p["flags"],
                           scope=scope, epoch=2, toolchain=toolchain, binaries=str(bins),
                           store=str(fresh))
                if mode == "resume":
                    pin = row["baseline"]
                    (fresh/pin).hardlink_to(folder/pin)
                    req.update(previous=pin, parent=p["before"])
                start = time.perf_counter_ns()
                files = blobs(repo, p["after"])
                graph, _, _ = capture(files, p["units"], p["flags"], toolchain)
                ref = run(bins/"driver", "full", scope, [(2, graph)])[0]
                req["trusted_root"] = ref["root"]
                out = subprocess.run([sys.executable, "-m", "lang22.runtime"],
                                     input=encoded(req), stdout=subprocess.PIPE,
                                     check=True, timeout=120)
                ns[mode].append(time.perf_counter_ns()-start)
                res = json.loads(out.stdout)
                require(res["pin"] == row["final"], "drift during expanded timing")
                state = read_pin(fresh, res["pin"])
                prior = initial if mode == "resume" else None
                local[mode] = client_tokens(codec, scope, state, prior, res["frame"])
        results.append(dict(index=i, ns=ns, local=local))
        print(i, local, flush=True)
    (dest/"expanded.json").write_bytes(encoded(results))
    med = {k: [statistics.median(r["ns"][k])/1e6 for r in results] for k in ns}
    print({k: statistics.median(x) for k, x in med.items()},
          "wins", sum(x < y for x, y in zip(med["resume"], med["cold"])),
          "wire", {k: sum(r["local"][k] for r in results) for k in ns})


if __name__ == "__main__":
    audit(Path(sys.argv[1]), Path(sys.argv[2]).resolve(), sys.argv[3],
          Path(sys.argv[4]), Path(sys.argv[5]))
