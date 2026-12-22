"""Replay COG-01's own verification via a trusted local, single-writer board."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
NEEDS = {"sdk": [], "harness": [], "audit": ["sdk", "harness"],
         "reuse": ["sdk", "harness"], "ranking": ["audit", "reuse"]}


def check(key, out):
    if key == "sdk":
        return b"ALL 83 CHECKS PASSED" in out
    if key == "harness":
        return b"all 16 suites passed" in out
    data = json.loads(out)
    if key == "audit":
        return data["failed"] == 0 and data["passed"] == data["zero_llm_and_no_actions"] == 329
    if key == "reuse":
        return (data["first"] == {"status": "dispatch", "selected": ["audio", "render"]}
                and data["remaining_budget"] == 0 and not data["achieved"]
                and data["pending"] == ["credits", "verify"]
                and data["next"] == {"status": "deferred", "selected": []})
    return key == "ranking" and data["compared"] == 1400 and data["max_error"] < 1e-10


def run(args):
    exe = args.binary.resolve()
    cmds = {"sdk": [exe.parent / "adi_cog_sub/test_adi_cog"],
            "harness": [exe.parent / "test_adi_harness"],
            **{key: [sys.executable, "-E", file + ".py", exe] for key, file in
               [("audit", "audit"), ("reuse", "reuse"), ("ranking", "benchmark")]}}
    files = [exe, cmds["sdk"][0], cmds["harness"][0], *sorted(ROOT.glob("*.py")),
             ROOT / "CONTRACT.md", ROOT / "fit.json", ROOT / "parity.json",
             ROOT / "../lang17/decisions.jsonl.gz.b64", ROOT / "../lang17/masked/decisions.jsonl.gz.b64"]
    def revision():
        h = sha256(sys.version.encode())
        for f in files:
            h.update(sha256(f.read_bytes()).digest())
        return h.hexdigest()

    rev = revision()
    env = {"PATH": os.defpath, "LC_ALL": "C"}
    db = sqlite3.connect(args.db)
    db.execute("CREATE TABLE IF NOT EXISTS runs (rev TEXT, job TEXT, code INTEGER, "
               "output BLOB, digest TEXT, PRIMARY KEY (rev, job))")

    def execute(key):
        p = subprocess.run(cmds[key], cwd=ROOT, env=env, stdout=subprocess.PIPE,
                           stderr=subprocess.STDOUT, timeout=180)
        return (rev, key, p.returncode, p.stdout, sha256(p.stdout).hexdigest())

    waves = []
    while True:
        receipts = {}
        for key, code, out, digest in db.execute(
                "SELECT job, code, output, digest FROM runs WHERE rev=?", (rev,)):
            if key not in NEEDS or sha256(out).hexdigest() != digest:
                raise ValueError("Invalid evidence record")
            verdict = "pass" if code == 0 and check(key, out) else "fail"
            receipts[key] = dict(revision=rev, kind="observed", verdict=verdict, evidence=digest)
        passed = {k for k, v in receipts.items() if v["verdict"] == "pass"}
        if any(set(NEEDS[k]) - passed for k in receipts) or revision() != rev:
            raise ValueError("Changed inputs or missing prerequisite evidence")
        jobs = [dict(id=k, needs=v, cost=1) for k, v in NEEDS.items()]
        for job in jobs:
            if job["id"] in receipts:
                job["receipt"] = receipts[job["id"]]
        remaining = len(NEEDS) - len(receipts)
        board = dict(goal="COG-01 acceptance", revision=rev, budget=remaining, workers=2, jobs=jobs)
        req = dict(kind="EXPLICIT_TASK", raw_text="Schedule acceptance", attachments=dict(work_board=board))
        p = subprocess.check_output([exe, "turn", "--no-identity", "--max-llm-calls", "0"],
                                    input=json.dumps(req).encode(), env=env, cwd=ROOT, timeout=10)
        result = json.loads(p)["result"]
        decision = result["work_plan"]
        status, selected = decision["status"], decision["selected"]
        if result["external_actions"] or result["cost"]["llm_calls"]:
            raise ValueError("Unexpected action on planning turn")
        if status != "dispatch":
            expected = "conflict" if len(passed) < len(receipts) else "complete"
            if status != expected or selected or (status == "complete" and passed != set(NEEDS)):
                raise ValueError("Unjustified stop")
            break
        ready = {k for k, v in NEEDS.items() if k not in receipts and set(v) <= passed}
        if (len(passed) != len(receipts) or not 1 <= len(selected) <= min(2, remaining)
                or len(set(selected)) != len(selected) or set(selected) - ready):
            raise ValueError("Unjustified dispatch")
        if args.one_wave and waves:
            status = "paused"
            break
        with ThreadPoolExecutor(max_workers=2) as pool:
            records = list(pool.map(execute, selected))
        with db:
            db.executemany("INSERT INTO runs VALUES (?,?,?,?,?)", records)
        waves.append(selected)
    db.close()
    print(json.dumps(dict(status=status, waves=waves, remaining=remaining, revision=rev,
                          passed=sorted(passed), digests={k:v["evidence"] for k,v in receipts.items()})))
    return int(status == "conflict")


if __name__ == "__main__":
    if not __debug__:
        sys.exit("Assertions required")
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("binary", type=Path)
    cli.add_argument("db", type=Path)
    cli.add_argument("--one-wave", action="store_true")
    sys.exit(run(cli.parse_args()))
