"""Independent driver for frozen COG-02 cases. Run in a disposable checkout."""
import argparse
from collections import Counter
from hashlib import sha256
import json
import os
from pathlib import Path
import resource
import subprocess as sp
import sys
import time

HERE = Path(__file__).resolve().parent
OLD = HERE.parent / "cog01"
ENV = {"PATH": os.defpath, "LC_ALL": "C"}
TICKETS = ("east", "west")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(data):
    return sha256(data).hexdigest()


def encode(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def invoke(exe, cmd, request):
    args = [exe, cmd]
    if cmd == "turn":
        args += ["--no-identity", "--max-llm-calls", "0"]
    env = json.loads(sp.check_output(args, input=encode(request), env=ENV, timeout=25))
    require(env["ok"] and env["command"] == cmd, "invalid response")
    return env["result"]


def observe(exe, board):
    r = invoke(exe, "turn", dict(kind="EXPLICIT_TASK", raw_text="Plan checks",
                                 attachments={"work_board": board}))
    require(not r["external_actions"] and r["cost"]["llm_calls"] == 0, "unexpected action")
    return r["work_plan"]


def discover(exe, cases):
    return invoke(exe, "trial", dict(mode="discover", cases=cases))


def compare(pilot, exe, cases):
    answers = {c["name"]: observe(exe, c["board"]) for c in cases}
    verdict = invoke(pilot, "trial", dict(mode="verify", cases=cases, observations=answers))
    # Double check with a distinct comparison implementation in the coordinator.
    mismatch = [c["name"] for c in cases if encode(answers[c["name"]]) != encode(c["expected"])]
    require(verdict["checked"] == len(cases) == len(answers) and
            sorted(verdict["mismatches"]) == sorted(mismatch) and
            verdict["status"] == ("reject" if mismatch else "pass"), "judges disagree")
    verdict["output_sha256"] = digest(encode(answers))
    verdict["status_counts"] = dict(Counter(c["expected"]["status"] for c in cases))
    verdict["redundant_selections"] = sum(
        len(set(answers[c["name"]]["selected"]) & set(c["expected"].get("retained", []))) for c in cases)
    verdict["wrong_retentions"] = sum(
        len(set(answers[c["name"]].get("retained", [])) - set(c["expected"].get("retained", [])))
        for c in cases)
    return verdict


def cpu():
    return sum(u.ru_utime + u.ru_stime for u in
               (resource.getrusage(resource.RUSAGE_CHILDREN), resource.getrusage(resource.RUSAGE_SELF)))


def check_cog01(exe, script):
    got = json.loads(sp.check_output([sys.executable, "-E", script+".py", exe],
                                    cwd=OLD, env=ENV, timeout=180))
    require(got == json.loads((OLD / (script+".json")).read_bytes()), "legacy regression "+script)
    return digest(encode(got))


def validate(pilot, exe, cases, holdout, source, base):
    out = {"source_sha256": digest(source.read_bytes()), "binary_sha256": digest(exe.read_bytes())}
    changes = sp.run(["git", "diff", "--no-index", "--numstat", base, source],
                     capture_output=True, text=True)
    require(changes.returncode == 1, "missing candidate patch")
    out["added"], out["removed"] = map(int, changes.stdout.split()[:2])
    gates, durations = {}, {}

    def test(label, operation):
        start = cpu()
        result = operation()
        durations[label] = round(cpu() - start, 5)
        gates[label] = result
        return result

    def native():
        text = sp.check_output(["ctest", "--test-dir", exe.parent, "--output-on-failure"],
                               timeout=90, text=True)
        require("0 tests failed out of 4" in text, "native tests incomplete")
        return 4

    test("ctest", native)
    for label, group in [("discovery", cases), ("blind", holdout)]:
        test(label, lambda: compare(pilot, exe, group))
    for script in ("audit", "reuse", "benchmark"):
        test(script, lambda: check_cog01(exe, script))
    # Independent, original SDK closes the acceptance board. Only the examiner
    # can create receipts. No candidate plan can serve as its own receipt.
    revision = digest(encode([out, gates]))
    jobs = []
    for key, result in gates.items():
        ok = key not in ("discovery", "blind") or result["status"] == "pass"
        receipt = dict(revision=revision, kind="observed", evidence=digest(encode(result)),
                       verdict="pass" if ok else "fail")
        jobs.append(dict(id=key, needs=[], cost=1, receipt=receipt))
    verdict = observe(pilot, dict(goal="independent SDK acceptance", revision=revision,
                                  workers=1, budget=0, jobs=jobs))
    require(verdict["status"] in ("complete", "conflict"), "unresolved verification")
    return dict(**out, verification=gates, cpu_seconds=durations, revision=revision,
                decision=verdict["status"])


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("pilot", type=Path, help="trusted trial harness linked to COG-01")
    cli.add_argument("base", type=Path, help="unmodified COG-01 sdk source tree")
    cli.add_argument("root", type=Path, help="folder with east and west /sdk and /build")
    args = cli.parse_args()
    pilot, root = args.pilot.resolve(), args.root.resolve()
    require(__debug__, "assertions required")
    frozen = json.loads((HERE / "frozen.json").read_text())
    for name, sha in frozen["inputs"].items():
        require(digest((HERE / name).read_bytes()) == sha, "changed input: " + name)
    cases = json.loads((HERE / "challenge.json").read_text())
    raw = sp.check_output([sys.executable, "-E", HERE / "oracle.py"], env=ENV, timeout=30)
    require(digest(raw) == frozen["cases_sha256"], "exam drift")
    holdout = [json.loads(line) for line in raw.splitlines()]
    gap = discover(pilot, cases)
    require(gap == json.loads((HERE / "discovery.json").read_text())["result"], "probe drift")
    require(gap["selected"] == list(TICKETS) and gap["status"] == "dispatch", "unexpected tickets")
    report = dict(baseline=compare(pilot, pilot, cases), candidates={})
    for ticket in gap["selected"]:
        work = root / ticket
        try:
            report["candidates"][ticket] = validate(
                pilot, work / "build/adi-harness", cases, holdout,
                work / "sdk/src/work_plan.cpp", args.base / "src/work_plan.cpp")
        except (OSError, ValueError, KeyError, sp.SubprocessError) as exc:
            report["candidates"][ticket] = dict(decision="blocked", error=type(exc).__name__)
            print(ticket, str(exc)[:250], file=sys.stderr)
    eligible = [(r["added"], key) for key, r in report["candidates"].items() if r["decision"] == "complete"]
    report["retained"] = min(eligible)[1] if eligible else None
    if eligible:
        exe = root / report["retained"] / "build/adi-harness"
        replay = discover(exe, cases)
        require(replay["status"] == "pass" and replay["selected"] == [], "repeat repair")
        report["replay"] = replay
        # A plausible wrong result in one otherwise perfect batch must be rejected.
        fake = {c["name"]:c["expected"] for c in cases}
        c = next(c for c in cases if c["expected"]["status"] == "conflict")
        fake[c["name"]] = dict(c["expected"], status="complete")
        veto = invoke(pilot, "trial", dict(mode="verify", cases=cases, observations=fake))
        require(veto["status"] == "reject" and veto["false_complete"] == 1, "missed negative control")
        report["negative_control"] = veto
    print(json.dumps(report, indent=2))
    return int(not eligible)


if __name__ == "__main__":
    sys.exit(main())
