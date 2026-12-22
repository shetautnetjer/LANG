"""Rebuild the real SDK test binaries in one isolated directory with a fixed toolchain."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import argparse
import json
import os
import resource
import shutil
import subprocess as sp
import tempfile
from time import perf_counter
from judge import observe, digest, encode, require, cpu

CORE = ["json", "math_faculties", "operators", "sha256", "sim_env", "work_plan"]
TEST = ["test_adi_cog", "test_work_history"]
FLAGS = ["-Iinclude", "-std=c++20", "-Wall", "-Wextra", "-Wpedantic", "-Werror"]
ENV = {"LC_ALL":"C", "PATH":os.defpath}


def command(args, must_pass=True):
    p = sp.run(args, env=ENV, stdout=sp.PIPE, stderr=sp.STDOUT, timeout=100)
    if must_pass and p.returncode:
        raise RuntimeError(p.stdout.decode()[:500])
    return p


def run(exe, label, previous=None):
    start, begin = cpu(), perf_counter()
    compiler = command(["c++","--version"]).stdout
    stamp = digest(compiler + encode(FLAGS))
    tasks, actions = {}, {}

    def add(key, deps, args, output=None, local=""):
        tasks[key] = dict(id=key, needs=deps, cost=1, stamp=digest(encode([stamp, args, local])))
        actions[key] = args, output

    for name in CORE + TEST:
        path = ("src/" if name in CORE else "tests/") + name + ".cpp"
        # Fresh compiler dependency scan for local headers. System headers,
        # compiler and linker are held constant within this single experiment.
        deptext = command(["c++", *FLAGS, "-MM", path]).stdout.decode().replace(chr(92)+"\n", " ")
        files = sorted(deptext.split(":",1)[1].split())
        local = [(f, digest(Path(f).read_bytes())) for f in files]
        add(name, [], ["c++", *FLAGS, "-c", path, "-o", name+".o"], name+".o", local)
    for test in TEST:
        add("link-"+test, CORE+[test], ["c++", *[f+".o" for f in CORE+[test]], "-o", test], test)
        add("run-"+test, ["link-"+test], ["./"+test])

    board = dict(goal="verify SDK", workers=4, budget=len(tasks), revision=label, jobs=list(tasks.values()))
    if previous:
        board["previous"] = previous
    waves, results, retained = [], {}, None

    def execute(key):
        args, output = actions[key]
        p = command(args, must_pass=bool(output))
        evidence = digest(Path(output).read_bytes() if output else p.stdout)
        if not output:
            expected = b"ALL 83 CHECKS PASSED" if key == "run-test_adi_cog" else b"7 work history cases passed"
            good = p.returncode == 0 and expected in p.stdout
        else:
            good = True
        return key, dict(revision=label, kind="observed", verdict="pass" if good else "fail",
                         evidence=evidence)

    while True:
        plan = observe(exe, board)
        if retained is None:
            retained = plan.get("retained", [])
            if previous:
                old = {j["id"]:j for j in previous["jobs"]}
                for k in retained:
                    output = actions[k][1]
                    require(output and digest(Path(output).read_bytes()) == old[k]["receipt"]["evidence"],
                            "missing or corrupt cached artifact")
        if plan["status"] != "dispatch":
            require(plan["status"] in ("conflict","complete"), "unexpected stop")
            break
        batch = plan["selected"]
        done = set(results) | set(retained)
        require(0 < len(batch) == len(set(batch)) <= min(board["budget"], board["workers"]) and
                all(k not in done and set(tasks[k]["needs"]) <= done for k in batch), "invalid wave")
        with ThreadPoolExecutor(max_workers=4) as pool:
            for k, result in pool.map(execute, batch):
                results[k] = tasks[k]["receipt"] = result
        board["budget"] -= len(batch)
        waves.append(batch)
    fails = sorted(k for k,v in results.items() if v["verdict"] == "fail")
    if plan["status"] == "complete":
        require(not fails and set(results) | set(retained) == set(tasks), "false completion")
    return board, dict(status=plan["status"], waves=waves, retained=retained, failed=fails,
                       jobs=len(results), compiles=sum(k in CORE+TEST for k in results),
                       binaries={t:digest(Path(t).read_bytes()) for t in TEST},
                       tests={t:results["run-"+t]["evidence"] for t in TEST},
                       cpu_s=round(cpu()-start,4), wall_s=round(perf_counter()-begin,4))


def experiment(cli, old, new):
    # Use the exact same tests and working directory across the two source revisions.
    resource.setrlimit(resource.RLIMIT_CORE,(0,0))
    origin = Path.cwd()
    with tempfile.TemporaryDirectory() as tmp:
        try:
            os.chdir(tmp)
            for folder in ("src", "tests", "include"):
                shutil.copytree(new/folder, folder)
            for k in CORE:
                shutil.copyfile(old/"src"/(k+".cpp"), "src/"+k+".cpp")
            prior, before = run(cli, "before")
            require(before["failed"] == ["run-test_work_history"], "expected only history regression")
            for k in CORE:
                shutil.copyfile(new/"src"/(k+".cpp"), "src/"+k+".cpp")
            _, warm = run(cli, "candidate", prior)
            for f in [*Path(".").glob("*.o"), *map(Path, TEST)]:
                f.unlink()
            _, cold = run(cli, "candidate")
            require(warm["status"] == cold["status"] == "complete", "unfinished rebuild")
            require(warm["tests"] == cold["tests"] and warm["binaries"] == cold["binaries"],
                    "incremental and clean builds disagree")
            require(warm["compiles"] == 1 and cold["compiles"] == 8, "unexpected compile count")
            return dict(before=before, incremental=warm, clean=cold, identical=True)
        finally:
            os.chdir(origin)


if __name__ == "__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    for name in ["harness","base_sdk","new_sdk"]:
        ap.add_argument(name, type=Path)
    a=ap.parse_args()
    print(json.dumps(experiment(a.harness.resolve(),a.base_sdk.resolve(),a.new_sdk.resolve()), indent=2))
