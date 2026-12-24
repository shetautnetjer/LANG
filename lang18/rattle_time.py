"""Compare one-shot and incremental replay builds with identical inputs."""

import hashlib
import json
import os
import select
import statistics
import subprocess as sp
import time
from pathlib import Path

from cases import POINTS, ROOT


if not __debug__:
    raise RuntimeError("Research checks require assertions enabled")

def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


body = (ROOT / "LANG-01/reference.rt").read_text().replace("#[total]\n", "")
src = "#![dialect(Rust)]\n" + body + "fn main() {\n"
for p, n, h in POINTS:
    src += 'println!("{}", expected_loss2(%s,%s,%s));\n' % (  # noqa: UP031
        2 * p,
        2 * n,
        str(bool(h)).lower(),
    )
src += "}\n"
base = Path.cwd()
lib = Path(os.environ["LIB"])
cc = os.environ["RATTLE"]
assert digest(cc) == "f33002fbf311d44a0c1d4df229dbcbed5bdb06e401a992fb12f615fdc35747e0"
names = "core,os,access,heap,global,alloc,std"
cmd = (
    [
        cc,
        "build",
        "--unproved",
        "--crate-name",
        "oracle",
        "--output",
        str(base / "oracle"),
        "--library-crates",
        names,
    ]
    + [f"{c}={lib}/{c}/{c}.rti" for c in names.split(",")]
    + [f"oracle={base}/main.rt,core,std"]
)
rows = []


def run(proc, i):
    Path("main.rt").write_text(
        src.replace("expected_loss2(0,0,false)", f"expected_loss2({i},0,false)", 1)
    )
    start = time.perf_counter()
    if proc is None:
        sp.run(cmd, check=True, timeout=20)
    else:
        if rows[-1]["mode"] == "incremental":
            proc.stdin.write("\n")
            proc.stdin.flush()
        assert select.select([proc.stdout], [], [], 20)[0]
        line = proc.stdout.readline()
        assert line.strip() == "ok", repr(line)
    elapsed = (time.perf_counter() - start) * 1000
    values = list(map(int, sp.check_output(["./oracle"], timeout=3).split()))
    assert values == [i] + [2 * (n if h else p) for p, n, h in POINTS[1:]], values
    rows.append(
        {
            "mode": "incremental" if proc else "fresh",
            "edit": i,
            "ms": elapsed,
            "sha": digest("oracle"),
        }
    )


edits = [0, 0, 1, 2, 3, 4, 5, 0]
for i in edits:
    run(None, i)
proc = sp.Popen(
    cmd[:2] + ["--incremental"] + cmd[2:], stdin=sp.PIPE, stdout=sp.PIPE, text=True
)
try:
    for i in edits:
        run(proc, i)
finally:
    proc.stdin.close()
    proc.wait(timeout=10)
print(rows)
Path("timings.json").write_text(json.dumps(rows, indent=2))
for group in (rows[:8], rows[8:]):
    print(group[0]["mode"], statistics.median(r["ms"] for r in group[2:]))
