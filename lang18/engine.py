"""Bounded, advisory LANG-01 verifier. Every request compiles into a fresh directory."""

import os
import subprocess as sp
import time
from pathlib import Path

from audit import filehash, pack, ptah
from cases import POINTS, ROOT, truth

HERE = ROOT / "lang18"
AYA = HERE / "build/aya"
SOLVER = HERE / "build/solver"
MATHLIB = Path(os.environ["MATHLIB"]).resolve()
ORACLE = Path(os.environ["ORACLE"]).resolve()


def run(cmd, cwd, stdin="", timeout=20, allowed=(0,), env=None):
    r = sp.run(
        cmd,
        input=stdin,
        check=False,
        cwd=cwd,
        text=True,
        capture_output=True,
        timeout=timeout,
        env=env,
    )
    if r.returncode not in allowed:
        raise RuntimeError((cmd, r.returncode, r.stdout[-500:], r.stderr[-500:]))
    return r


def setup():
    if (
        run(["git", "rev-parse", "HEAD"], MATHLIB).stdout.strip()
        != "c44e0c8ee63ca166450922a373c7409c5d26b00b"
    ):
        raise ValueError("Mathlib revision")
    if run(["git", "status", "--porcelain", "--untracked-files=no"], MATHLIB).stdout:
        raise ValueError("dirty Mathlib sources")
    if "version 4.19.0," not in run(["lean", "--version"], ROOT).stdout:
        raise ValueError("Lean pin")
    if Path(str(ORACLE) + ".verdict.axioms").exists() or filehash(ORACLE) != filehash(
        str(ORACLE) + ".verdict"
    ):
        raise ValueError("Rattle verdict mismatch")
    path = run(
        ["lake", "env", "printenv", "LEAN_PATH"], MATHLIB, timeout=60
    ).stdout.strip()
    pins = {
        p.name: filehash(p)
        for p in [
            AYA,
            SOLVER,
            HERE / "replay.cpp",
            ORACLE,
            Path(os.environ["PTAH"]),
            MATHLIB / "lake-manifest.json",
            MATHLIB / ".lake/build/lib/lean/Mathlib/Tactic/Ring.olean",
            ROOT / ".tools/lean-4.19.0-linux/bin/lean",
            ROOT / "LANG-01/compiler.cpp",
            ROOT / "LANG-01/reference.rt",
            HERE / "solver.cpp",
            HERE / "cases.py",
            HERE / "audit.py",
            HERE / "engine.py",
        ]
    }
    if oracle(ROOT) != [2 * (n if h else p) for p, n, h in POINTS]:
        raise ValueError("Rattle outputs disagree")
    pins["oracle_source"] = filehash(HERE / "oracle.rt")
    pins["z3"] = filehash(Path(os.environ["ZDIR"]) / "lib/libz3.so")
    return dict(os.environ, LEAN_PATH=path), pins


def prepare(src, folder):
    folder.mkdir()
    (folder / "input.aya").write_text(src)
    run([AYA], folder, src)
    (folder / "Loss.lean").rename(folder / "Std.lean")
    before = [filehash(folder / f) for f in ("loss.hpp", "check.smt2", "loss.aln")]
    run([AYA, "--mathlib"], folder, src)
    if before != [filehash(folder / f) for f in ("loss.hpp", "check.smt2", "loss.aln")]:
        raise ValueError("inconsistent emission")
    run(
        [
            "g++",
            "-O1",
            "-std=c++20",
            "-fsanitize=undefined",
            "-fno-sanitize-recover=all",
            "-I.",
            HERE / "replay.cpp",
            "-o",
            "native",
        ],
        folder,
    )


def binding(folder, pins, arm):
    files = ["input.aya", "check.smt2", "loss.hpp", "Std.lean", "Loss.lean", "native"]
    return pack(
        [
            pins,
            arm,
            POINTS,
            "p,n>=0;p+n<=32767;i32;loss2-v1",
            [(n, filehash(folder / n)) for n in files],
        ]
    )


def native(folder, points=POINTS):
    if not all(
        all(type(v) is int for v in (p, n, h))
        and min(p, n) >= 0
        and p + n <= 32767
        and h in (0, 1)
        for p, n, h in points
    ):
        raise ValueError("outside LANG-01 domain")
    raw = "".join(f"{p} {n} {h}\n" for p, n, h in points)
    values = list(map(int, run(["./native"], folder, raw).stdout.split()))
    if len(values) != len(points):
        raise ValueError("incomplete replay")
    return values


def z3(folder):
    out = run([SOLVER, "check.smt2"], folder).stdout
    (folder / "z3.log").write_text(out)
    if out.strip() == "unsat":
        return True
    if out.partition("\n")[0] != "sat":
        raise ValueError("solver inconclusive")
    return False


def lean(folder, env, math):
    f = folder / ("Loss.lean" if math else "Std.lean")
    p = run(
        ["lean", f],
        MATHLIB if math else folder,
        env=env if math else None,
        allowed=(0, 1),
    )
    log = p.stdout + p.stderr
    f.with_suffix(".log").write_text(log)
    if (p.returncode == 0 and "sorry" in log) or "error: unknown" in log:
        raise RuntimeError(log)
    if p.returncode:
        if "omega could not prove" not in log and not (
            math and "unsolved goals" in log
        ):
            raise RuntimeError(log)
        return False
    if (
        math
        and "theorem intermediates" in f.read_text()
        and "'intermediates' depends on axioms" not in log
    ):
        raise RuntimeError(log)
    if math and (
        not all(f"'{x}' depends on axioms" in log for x in ["correct", "bounded"])
    ):
        raise RuntimeError(log)
    return True


def oracle(folder):
    return list(map(int, run([ORACLE], folder).stdout.split()))


def check(folder, arm, env, pins, escalate=False):
    t = time.perf_counter_ns()
    pins = dict(pins, mathlib_escalation=arm == "adaptive" and escalate)
    before = binding(folder, pins, arm)
    trace = {}
    if arm == "cpp":
        trace["sample"] = native(folder) == [2 * (n if h else p) for p, n, h in POINTS]
    elif arm == "z3":
        trace["machine"] = z3(folder)
    elif arm in ("lean", "mathlib"):
        trace[arm] = lean(folder, env, arm == "mathlib")
    elif arm in ("rattle", "adaptive"):
        if arm == "adaptive":
            trace["machine"] = z3(folder)
            trace["mathlib" if escalate else "lean"] = lean(folder, env, escalate)
        trace["sample"] = native(folder) == oracle(folder)
    else:
        raise ValueError(arm)
    decision = all(trace.values())
    elapsed = (time.perf_counter_ns() - t) / 1e6
    expected = all(truth((folder / "input.aya").read_text()))
    audit_start = time.perf_counter_ns()
    receipt = ptah(decision, expected, before, binding(folder, pins, arm))
    verified = bool(receipt.get("receipt"))
    return {
        "arm": arm,
        "checks": trace,
        "accept": decision,
        "reference": expected,
        "verified": verified,
        "digest": before,
        "receipt": receipt,
        "check_ms": elapsed,
        "ptah_ms": (time.perf_counter_ns() - audit_start) / 1e6,
        "action_authorized": False,
    }
