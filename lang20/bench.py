"""Sealed six-arm pilot. Explicit hashes gate compilation of reviewed local solutions."""

import json
import os
import random
import select
import subprocess
import sys
import textwrap
from contextlib import ExitStack
from pathlib import Path
from time import perf_counter_ns as ns

from lang18.audit import filehash
from .dialect import PRELUDE, checked, parse

HERE = Path(__file__).resolve().parent
PINS = {
    "cpp": "4fff93fb9c06152bf2cdf0278282f4551beaba1e09d89b8dac443ca27565b704",
    "sdk": "2bb764af38fc9a83dab42aa066db39cd9aa1d3ec9113c2ca296b52e7d8ed8f2b",
    "python": "19e7e1394128bc8215c01c5632fcc77848727bce85c452730626a353a922eb11",
    "ptah": "686fb4523a198f33a3afb61885022971289c55a3c76ff10ec673b8e2345df4c6",
    "bridge": "81c3bbac76f7cbf73eb139bd79b785943b4256d3653926e2c1901f2de8b3d476",
    "dialect": "cc51b86d7a5c3aebd418e9dfa965a9d9bbe3af03533a03c055e621cc774589d7",
    "tasks": "c8198c4ffb2fdb4f142463fdac872a1755989e8b9968afac5e19fc3ad94989a2",
    "inputs": "874bf95d8d12d8c237796743985159ed68b846404b5142c15696ec1776de2f5d",
    "key": "3eb11cd90fdb09b1abc59e461269f875dd81ef75b0eb46fea67ba29ae2c31b5b",
}
IDS = [f"{d}{i}" for d in "mc" for i in range(1, 7)]
PRIMARY = tuple(PINS)[:6]
CROSS = {"bridge_native": "bridge", "dialect_host": "dialect"}
ARMS = (*PRIMARY, *CROSS)


def load(root, kind):
    from hashlib import sha256
    directory = {"key": "key", "inputs": "cases"}.get(kind, "entries")
    data = (root / directory / f"l20_{kind}.json").read_bytes()
    if sha256(data).hexdigest() != PINS[kind]:
        raise ValueError(f"unrecognized {kind}")
    return json.loads(data)


def prepare(arm, bodies, folder):
    folder.mkdir()
    python = sys.executable
    if arm in ("cpp", "sdk"):
        names = ", ".join(f"f{i}" for i in range(len(bodies)))
        source = "".join(
            f"std::optional<long long> f{i}(long long a,long long b,long long c,long long d)"
            "{\n" + body + "\n}\n" for i, body in enumerate(bodies)
        )
        (folder / "solutions.inc").write_text(
            source + "auto (*functions[])(long long,long long,long long,long long)"
            "->std::optional<long long> = {" + names + "};\n", encoding="utf-8")
        exe = folder / "worker"
        cmd = ["g++", "-O2", "-std=c++20", "-I", folder, HERE / "worker.cpp", "-o", exe]
        if arm == "sdk":
            cmd.extend(["-DBENCH_SDK", "-I", Path(os.environ["SDK"]) / "include",
                        Path(os.environ["SDK_BUILD"]) / "libadi_cog_core.a"])
        subprocess.run(cmd, check=True, timeout=90)
        return [exe]
    if arm == "python":
        code = "import math, sys\nfrom fractions import Fraction\n"
        for i, body in enumerate(bodies):
            code += f"def f{i}(a,b,c,d):\n" + textwrap.indent(body, "    ") + "\n"
        code += "functions = [" + ",".join(f"f{i}" for i in range(12)) + "]\n"
        code += (
            "for row in sys.stdin:\n"
            "    i, *args = map(int, row.split())\n"
            "    result = functions[i](*args)\n"
            '    print("null" if result is None else result, flush=True)\n'
        )
        path = folder / "worker.py"
        path.write_text(code, encoding="utf-8")
        return [python, "-I", path]

    host = arm in ("bridge", "dialect_host")
    if arm == "ptah":
        bodies = [PRELUDE + code + "\n" for code in bodies]
    elif not host:
        bodies = [parse(code).ptah() for code in bodies]
    path = folder / "programs.json"
    path.write_text(json.dumps(bodies), encoding="utf-8")
    return [python, "-m", "lang20.serve", "host" if host else "ptah", path]


def exchange(proc, packet):
    start = ns()
    proc.stdin.write(packet)
    proc.stdin.flush()
    if not select.select([proc.stdout], [], [], 10)[0]:
        proc.kill()
        raise TimeoutError("stalled worker")
    line = proc.stdout.readline()
    elapsed = ns() - start
    if not line:
        raise RuntimeError("worker exited")
    value = json.loads(line)
    return None if value is None else checked(value), elapsed


def trial(root, dest):
    import tiktoken
    encoder = tiktoken.get_encoding("o200k_base")

    def count(body):
        return len(encoder.encode_ordinary(body))

    dest.mkdir()
    inputs = load(root, "inputs")
    packets = [(" ".join(map(str, [IDS.index(r["id"]), *r["args"]])) + "\n").encode()
               for r in inputs]
    meta = {"prompt": {t["id"]: count(t["prompt"]) for t in load(root, "tasks")},
            "tokenizer": tiktoken.__version__, "arms": {}}
    rng = random.Random(20032)
    with ExitStack() as stack:
        processes = {}
        for arm in ARMS:
            solutions = load(root, CROSS.get(arm, arm))
            bodies = [solutions[i] for i in IDS]
            start = ns()
            cmd = prepare(arm, bodies, dest / arm)
            build = ns() - start
            start = ns()
            proc = stack.enter_context(subprocess.Popen(
                cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE))
            processes[arm] = proc
            exchange(proc, packets[0])
            first = ns() - start
            for p in packets[16::16]:
                exchange(proc, p)
            meta["arms"][arm] = dict(tokens=dict(zip(IDS, map(count, bodies))),
                                     build_ns=build, first_ns=first)
        rows = []
        answers = {}
        for round_id in range(3):
            order = [(i, arm) for i in range(len(inputs)) for arm in ARMS]
            rng.shuffle(order)
            for i, arm in order:
                value, duration = exchange(processes[arm], packets[i])
                if answers.setdefault((i, arm), value) != value:
                    raise RuntimeError("non-deterministic answer")
                rows.append([round_id, i, arm, value, duration])
        for proc in processes.values():
            proc.stdin.close()
            if proc.wait(timeout=5):
                raise RuntimeError("worker failed")
    payload = {"meta": meta, "rows": rows, "pins": PINS}
    target = dest / "predictions.json"
    tmp = dest / "pending"
    tmp.write_text(json.dumps(payload), encoding="utf-8")
    tmp.rename(target)
    print(filehash(target), len(rows))


if __name__ == "__main__":
    trial(*[Path(x).resolve() for x in sys.argv[1:]])
