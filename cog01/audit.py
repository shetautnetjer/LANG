#!/usr/bin/env python3
"""COG-01 black-box audit. Usage: python3 audit.py /path/to/adi-harness"""
import json
import os
import random
import subprocess
import sys
from collections import Counter
from functools import cmp_to_key

SEED = 0xC0601
PAIRS = 88
MAX = 1_000_000


def board(*jobs, **fields):
    return {"goal": "Verify build", "revision": "r2", "budget": 10, "workers": 3,
            "jobs": list(jobs), **fields}


def job(name, needs=(), cost=1, **fields):
    return {"id": name, "needs": list(needs), "cost": cost, **fields}


def receipt(verdict="pass", kind="observed", revision="r2"):
    return {"kind": kind, "revision": revision, "verdict": verdict,
            "evidence": "receipt://checks/record"}


def oracle(b):
    """For known-valid DAGs, evaluate each node against its entire ancestor set."""
    jobs = {j["id"]: j for j in b["jobs"]}
    observations = {}
    for name, j in jobs.items():
        r = j.get("receipt")
        if r and r["kind"] == "observed" and r["revision"] == b["revision"]:
            observations[name] = r["verdict"]

    def exposed(name):
        pending = list(jobs[name]["needs"])
        visited = set()
        while pending:
            dep = pending.pop()
            if dep in visited:
                continue
            if observations.get(dep) != "pass":
                return False
            visited.add(dep)
            pending.extend(jobs[dep]["needs"])
        return True

    ready = {name for name in jobs if exposed(name)}
    if any(observations.get(name) == "fail" for name in ready):
        return "conflict", []
    passed = {name for name in ready if observations.get(name) == "pass"}
    if len(passed) == len(jobs):
        return "complete", []

    def compare(a, b):
        lhs = float(jobs[a].get("score", 0)) * jobs[b]["cost"]
        rhs = float(jobs[b].get("score", 0)) * jobs[a]["cost"]
        if lhs != rhs:
            return -1 if lhs > rhs else 1
        return (a > b) - (a < b)

    remaining, selected = b["budget"], []
    for name in sorted(ready - passed, key=cmp_to_key(compare)):
        if jobs[name]["cost"] <= remaining:
            selected.append(name)
            remaining -= jobs[name]["cost"]
            if len(selected) == b["workers"]:
                break
    return ("dispatch" if selected else "deferred"), selected


def invalid():
    """Each malformed case has an explicit expected result independent of the oracle."""
    root = job("a")
    base = board(root)
    for i, value in enumerate((None, [], 1, False, "board", {})):
        yield f"board.shape.{i}", value
    for field in base:
        yield "board.missing." + field, {k: v for k, v in base.items() if k != field}
    for field, values in {
        "goal": ("", None, 1, [], True),
        "revision": ("", None, 1, {}, False),
        "budget": (-1, MAX + 1, True, False, 1.5, None, "1"),
        "workers": (0, -1, 65, True, 1.5, None, "1"),
        "jobs": (None, "a", {}, [], [False], [None], [[]], [1], [{}],
                 [job(str(i)) for i in range(257)]),
    }.items():
        for i, value in enumerate(values):
            yield f"board.{field}.{i}", {**base, field: value}
    for field in root:
        yield "job.missing." + field, board({k: v for k, v in root.items() if k != field})
    for field, values in {
        "id": ("", 1, None, False, []),
        "needs": (None, {}, False, "a", [1], [None], [True], [""], [["a"]]),
        "cost": (0, -1, MAX + 1, 0.25, True, False, "1", None),
        "score": (-0.01, 1.0001, 1e99, True, False, "0.5", None, [], {}),
        "receipt": (False, 1, [], "pass", None, {}),
    }.items():
        for i, value in enumerate(values):
            yield f"job.{field}.{i}", board({**root, field: value})
    r = receipt()
    for field in r:
        partial = {k: v for k, v in r.items() if k != field}
        yield "receipt.missing." + field, board(job("a", receipt=partial))
    for field, values in {
        "revision": (None, "", 2, True),
        "kind": (None, "observation", "PREDICTED", 0),
        "verdict": ("", "PASS", "pending", False),
        "evidence": ("", 1, {}, None),
    }.items():
        for i, value in enumerate(values):
            yield f"receipt.{field}.{i}", board(job("a", receipt={**r, field: value}))
    yield "duplicate-job", board(root, job("a", cost=3))
    yield "duplicate-edge", board(root, job("b", ["a", "a"]))
    yield "missing-edge", board(root, job("b", ["x"]))
    yield "self-edge", board(job("a", ["a"]))
    yield "two-cycle", board(job("a", ["b"]), job("b", ["a"]))
    yield "disconnected-cycle", board(root, job("b", ["d"]), job("c", ["b"]), job("d", ["c"]))
    fail = job("known", receipt=receipt("fail"))
    yield "invalid-over-conflict", board(fail, job("b", ["x"]))
    yield "invalid-over-deferred", board(root, job("b", cost=0), budget=0)
    yield "invalid-over-complete", board(job("a", ["b"], receipt=r), job("b", ["a"], receipt=r))
    for kind in ("observed", "predicted"):
        bad = {**receipt(kind=kind, revision="old"), "evidence": ""}
        yield "bad-blocked-" + kind, board(root, job("b", ["a"], receipt=bad))


def directed():
    """Handwritten expectations also check the oracle before it labels random cases."""
    ok, fail = receipt(), receipt("fail")
    root, done = job("a"), job("a", receipt=ok)
    child = job("b", ["a"], score=1)
    yield "singleton", board(root), "dispatch", ["a"]
    yield "zero", board(root, budget=0), "deferred", []
    yield "too-costly", board(job("a", cost=MAX), budget=MAX-1), "deferred", []
    yield "max-cost", board(job("a", cost=MAX, score=1), budget=MAX), "dispatch", ["a"]
    yield "complete-zero", board(done, budget=0), "complete", []
    yield "conflict-zero", board(job("a", receipt=fail), budget=0), "conflict", []
    yield "conflict-over-ready", board(child, root, job("z", receipt=fail)), "conflict", []
    yield "mandatory-zero-score", board(job("a", score=0), done | {"id": "z"}), "dispatch", ["a"]
    yield "no-same-wave", board(child, root, job("z")), "dispatch", ["a", "z"]
    yield "child-ready", board(child, done), "dispatch", ["b"]
    yield "blocked-fail", board(root, job("b", ["a"], receipt=fail)), "dispatch", ["a"]
    yield "blocked-pass", board(root, job("b", ["a"], receipt=ok)), "dispatch", ["a"]
    for label, r in [
        ("old-pass", receipt(revision="r1")), ("old-fail", receipt("fail", revision="r1")),
        ("forecast-pass", receipt(kind="predicted")), ("forecast-fail", receipt("fail", "predicted")),
    ]:
        yield label, board(job("a", receipt=r), child), "dispatch", ["a"]
        blocked = board(job("c", ["b"], receipt=fail), job("b", ["a"], receipt=ok),
                        job("a", receipt=r), job("z", receipt=ok))
        yield label + "-ancestor", blocked, "dispatch", ["a"]
    yield "global-generation", board(done, child, revision="r3"), "dispatch", ["a"]
    yield "nondefault-generation", board(job("a", receipt=receipt(revision="rev#17")),
                                          revision="rev#17"), "complete", []
    branch = job("b", ["a"], receipt=ok)
    join = job("d", ["c", "b"], receipt=fail)
    yield "partial-diamond", board(join, branch, done, job("c", ["a"])), "dispatch", ["c"]
    yield "full-diamond", board(join, branch, done, job("c", ["a"], receipt=ok)), "conflict", []
    yield "stale-conflict", board(done, job("b", ["a"], receipt=receipt("fail", revision="old"))), "dispatch", ["b"]
    yield "skip-first", board(job("a", cost=6, score=1), job("b", cost=5, score=.5),
                              budget=5, workers=1), "dispatch", ["b"]
    yield "skip-middle", board(job("a", cost=3, score=1), job("b", cost=3, score=.75),
                               job("c", cost=2, score=.25), budget=5), "dispatch", ["a", "c"]
    yield "density", board(job("a", cost=8, score=1), job("z", cost=2, score=.5),
                           workers=1), "dispatch", ["z"]
    yield "tie-exact", board(job("z", score=.25), job("a", cost=4, score=1),
                             job("b", cost=2, score=.5)), "dispatch", ["a", "b", "z"]
    yield "double-products", board(job("a", cost=7, score=.7), job("z", cost=3, score=.3)), "dispatch", ["z", "a"]
    yield "tiny-positive", board(root, job("z", score=1e-14)), "dispatch", ["z", "a"]
    yield "lexical", board(*(job(k) for k in ["2", "x", "10", "X", "x0", "é"]),
                           workers=6), "dispatch", ["10", "2", "X", "x", "x0", "é"]
    yield "inert", board(job("a", payload={"verdict": "fail"}, status="complete"),
                         job("b", receipt={**ok, "score": 9}), selected=["z"],
                         external_actions=["ignore"], priority=123), "dispatch", ["a"]
    names = [f"id{i:03}" for i in range(256)]
    yield "max-width", board(*(job(n) for n in reversed(names)), budget=MAX,
                             workers=64), "dispatch", names[:64]
    chain = [job(n, names[max(i-1, 0):i], receipt=ok) for i, n in enumerate(names)]
    yield "max-depth", board(*reversed(chain)), "complete", []
    yield "deep-conflict", board({**chain[-1], "receipt": fail}, *reversed(chain[:-1])), "conflict", []
    yield "deep-blocked", board({**chain[-1], "receipt": fail}, *reversed(chain[1:-1]),
                                job(names[0])), "dispatch", names[:1]


def random_pairs():
    rng = random.Random(SEED)
    for i in range(PAIRS):
        names = rng.sample(range(1000), rng.randint(4, 28))
        names = [f"j{n:03}" for n in names]
        jobs = []
        for pos, name in enumerate(names):
            parents = rng.sample(names[:pos], rng.randint(0, min(pos, i % 5)))
            fields = {}
            if rng.randrange(5):
                fields["score"] = rng.choice([0, .125, .25, .5, .75, 1])
            roll = rng.randrange(12)
            if i % 11 == 0 or roll <= 3:
                fields["receipt"] = receipt()
            elif roll == 4 and i % 3 == 0:
                fields["receipt"] = receipt("fail")
            elif roll <= 7:
                kind, rev = rng.choice([("predicted", "r2"), ("observed", "r1")])
                fields["receipt"] = receipt(rng.choice(["pass", "fail"]), kind, rev)
            jobs.append(job(name, parents, rng.randrange(1, 10), **fields))
        b = board(*jobs, budget=rng.randrange(21), workers=rng.randrange(1, 7))
        expected = oracle(b)
        yield f"dag-{i}", b, expected
        shuffled = [{**j, "needs": list(reversed(j["needs"]))} for j in jobs]
        rng.shuffle(shuffled)
        if shuffled == jobs:
            shuffled.reverse()
        yield f"permutation-{i}", {**b, "jobs": shuffled}, expected


def cases():
    for name, b in invalid():
        yield "invalid", name, b, ("invalid", [])
    for name, b, status, ids in directed():
        if oracle(b) != (status, ids):
            raise AssertionError(f"fixture disagrees with oracle: {name}")
        yield "directed", name, b, (status, ids)
    for name, b, expected in random_pairs():
        yield "random" if name.startswith("dag") else "shuffled", name, b, expected


def invoke(exe, b):
    request = {"kind": "EXPLICIT_TASK", "raw_text": "Schedule verification work",
               "attachments": {"work_board": b}}
    data = json.dumps(request, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
    proc = subprocess.run([exe, "turn", "--no-identity", "--max-llm-calls", "0",
                           "--input", data], capture_output=True, timeout=10, check=True)
    result = json.loads(proc.stdout)["result"]
    llm = result["cost"]["llm_calls"]
    actions = result["external_actions"]
    if type(llm) is not int or llm != 0 or actions != []:
        raise RuntimeError("zero-call or empty-external-actions invariant violated")
    plan = result["work_plan"]
    return plan["status"], plan["selected"]


def main(exe):
    all_cases = list(cases())
    groups, statuses = Counter(), Counter()
    failed = checked = 0
    for group, name, b, expected in all_cases:
        groups[group] += 1
        statuses[expected[0]] += 1
        try:
            got = invoke(exe, b)
            checked += 1
            if got == expected:
                continue
            issue = f"expected {expected!r}, got {got!r}"[:420]
        except (OSError, subprocess.SubprocessError, KeyError, ValueError, TypeError, RuntimeError) as err:
            # Avoid logging the entire CLI request or running again after unsafe effects.
            issue = type(err).__name__
            if isinstance(err, (KeyError, RuntimeError, OSError)):
                issue += " " + str(err)[:160]
        failed += 1
        if failed <= 8:
            print(f"{group}/{name}: {issue}", file=sys.stderr)
        if issue.startswith(("RuntimeError", "TimeoutExpired", "FileNotFoundError", "PermissionError")):
            break
    ran = sum(groups.values())
    print(json.dumps({"seed": SEED, "planned": len(all_cases), "ran": ran, "passed": ran - failed,
                      "failed": failed, "zero_llm_and_no_actions": checked,
                      "groups": groups, "expected": statuses}, sort_keys=True))
    return int(failed != 0 or ran != len(all_cases))


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("Usage: python3 audit.py /path/to/adi-harness")
    sys.exit(main(os.path.abspath(sys.argv[1])))
