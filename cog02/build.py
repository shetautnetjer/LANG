"""Rebuild the trusted examiner and two single-file submissions in clean directories."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys
from time import perf_counter

HERE = Path(__file__).resolve().parent


def build(ticket):
    folder = work / ticket
    source = folder / "sdk"
    start = perf_counter()
    shutil.copytree(base, source, ignore=shutil.ignore_patterns(".git", "build"))
    if ticket != "pilot":
        path = HERE / "submissions" / (ticket + ".cpp")
        shutil.copyfile(path, source / "src/work_plan.cpp")
    binary = folder / "build"
    with (folder / "build.log").open("w") as log:
        for cmd in (["cmake", "-S", harness, "-B", binary, "-G", "Ninja",
                     "-DCOGNITIVE_SDK_SOURCE_DIR=" + str(source), "-DCMAKE_BUILD_TYPE=Debug"],
                    ["cmake", "--build", binary, "-j3"]):
            result = subprocess.run(cmd, stdout=log, stderr=subprocess.STDOUT, timeout=360)
            if result.returncode:
                return {"built": False, "stage": cmd[1]}
    return {"built": True, "build_wall_seconds": round(perf_counter()-start, 3),
            "source_sha256": sha256((source / "src/work_plan.cpp").read_bytes()).hexdigest()}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("base", type=Path, help="COG-01 SDK checkout")
    cli.add_argument("harness", type=Path, help="COG-02 harness checkout")
    cli.add_argument("work", type=Path, help="empty build location")
    cli.add_argument("tickets", nargs="*")
    args = cli.parse_args()
    base, harness, work = (p.resolve() for p in (args.base, args.harness, args.work))
    names = args.tickets or ["pilot", "east", "west"]
    if set(names) - {"pilot", "east", "west"} or len(set(names)) != len(names) or any((work/k).exists() for k in names):
        sys.exit("Use distinct tickets and new output paths")
    if sha256((base / "src/work_plan.cpp").read_bytes()).hexdigest() != json.loads(
            (HERE / "frozen.json").read_text())["base_source_sha256"]:
        sys.exit("Unexpected base planner")
    with ThreadPoolExecutor(max_workers=2) as pool:
        report = dict(zip(names, pool.map(build, names)))
    print(json.dumps(report, indent=2))
    sys.exit(int(any(not r["built"] for r in report.values())))
