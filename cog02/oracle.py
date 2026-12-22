"""COG-02 blind acceptance cases. Run python3 oracle.py to write JSON Lines."""
from copy import deepcopy
from functools import cmp_to_key
import json
from math import isfinite
import random

SEED = 20802459


class Invalid(ValueError):
    pass


def require(condition):
    if not condition:
        raise Invalid()


def nonempty(x):
    return type(x) is str and len(x) > 0


def integer(x, lo, hi):
    return type(x) is int and lo <= x <= hi


def manifest(board, pair):
    """Validate every field used by the contract, then build a prerequisite-first order."""
    require(type(board) is dict)
    require(nonempty(board.get("goal")) and nonempty(board.get("revision")))
    require(integer(board.get("workers"), 1, 64) and integer(board.get("budget"), 0, 10**6))
    jobs = board.get("jobs")
    require(type(jobs) is list and 1 <= len(jobs) <= 256)
    rows = {}
    for row in jobs:
        require(type(row) is dict)
        key = row.get("id")
        require(nonempty(key) and key not in rows)
        require(not pair or nonempty(row.get("stamp")))
        require(integer(row.get("cost"), 1, 10**6))
        score = row.get("score", 0)
        require(type(score) in (int, float) and 0 <= score <= 1 and isfinite(score))
        needs = row.get("needs")
        require(type(needs) is list and all(nonempty(k) for k in needs))
        require(len(set(needs)) == len(needs) and key not in needs)
        if "receipt" in row:
            r = row["receipt"]
            require(type(r) is dict)
            require(nonempty(r.get("revision")) and nonempty(r.get("evidence")))
            require(r.get("kind") in ("predicted", "observed"))
            require(r.get("verdict") in ("pass", "fail"))
        rows[key] = row
    finished = {}
    visiting = set()

    def visit(k):
        if k in finished:
            return
        require(k in rows and k not in visiting)
        visiting.add(k)
        for dep in rows[k]["needs"]:
            visit(dep)
        visiting.remove(k)
        finished[k] = rows[k]

    for k in rows:
        visit(k)
    return finished


def observed(row, board):
    receipt = row.get("receipt", {})
    if receipt.get("kind") == "observed" and receipt["revision"] == board["revision"]:
        return receipt["verdict"]
    return None


def compare(a, b):
    left = float(a.get("score", 0)) * b["cost"]
    right = float(b.get("score", 0)) * a["cost"]
    if left != right:
        return -1 if left > right else 1
    return (a["id"] > b["id"]) - (a["id"] < b["id"])


def solve(board):
    try:
        require(type(board) is dict)
        pair = "previous" in board
        rows = manifest(board, pair)
        past = {}
        if pair:
            previous = board["previous"]
            past = manifest(previous, True)
            require("previous" not in previous)
            require(previous["goal"] == board["goal"] and previous["revision"] != board["revision"])
    except Invalid:
        return {"status": "invalid", "selected": []}

    # Eligibility depends on the old chain only. Use current observations separately.
    current = {k: observed(row, board) for k, row in rows.items()}
    carried = {}
    for k, row in rows.items():
        if k not in past or current[k] is not None:
            continue
        prior = past[k]
        if row["stamp"] != prior["stamp"] or set(row["needs"]) != set(prior["needs"]):
            continue
        verdict = observed(prior, previous)
        if verdict and all(carried.get(parent) == "pass" for parent in row["needs"]):
            carried[k] = verdict

    result = {"selected": []}
    if pair:
        result["retained"] = sorted(carried)
    usable, ready = {}, []
    for k, row in rows.items():
        if all(usable.get(parent) == "pass" for parent in row["needs"]):
            verdict = current[k] or carried.get(k)
            if verdict:
                usable[k] = verdict
            else:
                ready.append(row)
    if "fail" in usable.values():
        status = "conflict"
    elif len(usable) == len(rows):
        status = "complete"
    else:
        budget = board["budget"]
        for row in sorted(ready, key=cmp_to_key(compare)):
            if len(result["selected"]) == board["workers"]:
                break
            if row["cost"] <= budget:
                result["selected"].append(row["id"])
                budget -= row["cost"]
        status = "dispatch" if result["selected"] else "deferred"
    result["status"] = status
    return result


def receipt(rev="v1", verdict="pass", kind="observed"):
    return dict(revision=rev, kind=kind, verdict=verdict, evidence="testlog/" + rev)


def job(k, deps=(), cost=1, score=None):
    j = dict(id=k, stamp="s." + k, needs=list(deps), cost=cost)
    if score is not None:
        j["score"] = score
    return j


def board(rows, budget=8, workers=3):
    return dict(goal="Batch signoff", revision="v2", jobs=deepcopy(rows), workers=workers, budget=budget)


def paired(rows, budget=8, workers=3):
    b = board(rows, budget, workers)
    prev = board(rows)
    prev["revision"] = "v1"
    for row in prev["jobs"]:
        row["receipt"] = receipt()
    b["previous"] = prev
    return b


def find(b, key, old=False):
    return next(j for j in (b["previous"] if old else b)["jobs"] if j["id"] == key)


def update(b, key, old=False, **kw):
    find(b, key, old).update(kw)


def specimen():
    return paired([job("last", ["merge", "z"]), job("z", ["w"], 3, .68),
                   job("x", ["root"], 2, .3), job("y", ["root"], 4, .64),
                   job("w", cost=2, score=.6), job("merge", ["y", "x"]),
                   job("root", cost=6, score=.9)])


def directed():
    b = specimen()
    yield "full-carry", b
    b["previous"]["jobs"].reverse()
    b["previous"].update(workers=1, budget=0)
    update(b, "last", needs=["z", "merge"], score=.9, cost=10**6)
    update(b, "merge", needs=["x", "y"], cost=42, comment="ignored")
    b["extension"] = {"previous": False}
    yield "reorder-rescore-resize", b

    for k in ("root", "x", "merge", "last"):
        for what in ("wrong-stamp", "missing", "stale", "prediction", "old-fail",
                     "new-pass", "new-fail", "new-stale-fail", "new-prediction"):
            b = specimen()
            past = find(b, k, True)
            if what == "wrong-stamp":
                update(b, k, stamp="changed")
            elif what == "missing":
                del past["receipt"]
            elif what == "stale":
                past["receipt"] = receipt("v2", "fail")
            elif what == "prediction":
                past["receipt"] = receipt("v1", "pass", "predicted")
            elif what == "old-fail":
                past["receipt"] = receipt("v1", "fail")
            elif what == "new-pass":
                update(b, k, receipt=receipt("v2"))
            elif what == "new-fail":
                update(b, k, receipt=receipt("v2", "fail"))
            elif what == "new-stale-fail":
                update(b, k, receipt=receipt("v1", "fail"))
            else:
                update(b, k, receipt=receipt("v2", "fail", "predicted"))
            yield "point-" + k + "-" + what, b

    for verdict in ("pass", "fail"):
        for old in ("pass", "fail"):
            for new in (receipt("v2", verdict), receipt("v1", verdict),
                        receipt("v2", verdict, "predicted")):
                b = specimen()
                update(b, "w", True, receipt=receipt("v1", old))
                update(b, "w", receipt=new)
                yield "replace-" + "-".join([old, verdict, new["kind"], new["revision"]]), b

    for kind, deps in [("replace", ["w"]), ("remove", []), ("add", ["root", "w"])]:
        b = specimen()
        update(b, "x", needs=deps)
        yield "edges-" + kind, b
        update(b, "x", receipt=receipt("v2"))
        yield "edges-" + kind + "-rechecked", b
    b = specimen()
    b["jobs"].append(job("new", ["last"]))
    yield "append-sink", b
    b["jobs"].append(job("early"))
    update(b, "root", needs=["early"])
    yield "add-source", b
    b = specimen()
    b["jobs"] = [j for j in b["jobs"] if j["id"] not in ("z", "w")]
    update(b, "last", needs=["merge"])
    update(b, "w", True, receipt=receipt("v1", "fail"))
    yield "delete-failed-branch", b
    b = specimen()
    update(b, "x", id="X")
    update(b, "merge", needs=["X", "y"])
    yield "case-sensitive-rename", b
    b = specimen()
    update(b, "x", stamp="s.X")
    update(b, "merge", receipt=receipt("v2", "fail"))
    yield "blocked-current-failure", b
    update(b, "x", receipt=receipt("v2"))
    yield "reachable-current-failure", b
    b = specimen()
    update(b, "root", receipt=receipt("v2"))
    update(b, "x", receipt=receipt("v2"))
    update(b, "y", receipt=receipt("v2"))
    update(b, "merge", True, receipt=receipt("v1", "fail"))
    yield "fresh-chain-cannot-restore-old-sink", b
    update(b, "merge", receipt=receipt("v2"))
    update(b, "last", receipt=receipt("v2"))
    yield "complete-current-and-retained", b
    b = specimen()
    update(b, "root", True, receipt=receipt("v1", "fail"))
    update(b, "last", receipt=receipt("v2", "fail"))
    b.update(budget=0, workers=1)
    yield "conflict-before-capacity", b

    # Greedy order, skipping, cost boundaries, and historical compatibility.
    for name, rows, limit, slots in [
        ("skip", [job("hi", cost=5, score=1), job("b", cost=3, score=.5),
                  job("c", cost=2, score=.3), job("d", cost=1)], 4, 3),
        ("tie", [job("b", cost=1, score=.25), job("a", cost=3, score=.75),
                 job("c", cost=2, score=.5)], 3, 2),
        ("greedy", [job("small", cost=2, score=.5), job("big", cost=6, score=1),
                    job("medium", cost=4, score=.5)], 6, 3),
        ("zero", [job(k) for k in ("a2", "a1", "a10", "Z", "!", "0", "a_", "z", "a")], 9, 9),
        ("large-cost", [job("b", cost=999999, score=.5), job("a", cost=10**6, score=1)], 10**6, 64),
        ("unaffordable", [job("x", cost=10**6)], 999999, 1),
        ("no-waves", [job("a", ["b"], 1, 1), job("b", ["c"], 1, 1), job("c")], 5, 3),
        ("empty-budget", [job("a")], 0, 1),
        ("one-slot", [job("A"), job("a", cost=2, score=.1), job("z", cost=3, score=.2)], 8, 1),
        ("double-cross", [job("a", cost=3, score=.3), job("z", cost=1, score=.1)], 4, 1)
    ]:
        b = board(rows, limit, slots)
        for row in b["jobs"]:
            row.pop("stamp")
        yield "legacy-" + name, b
        b = paired(rows, limit, slots)
        for row in b["previous"]["jobs"]:
            del row["receipt"]
        yield "pending-" + name, b
    b = board([job("A"), job("B", ["A"])])
    update(b, "A", stamp=False, receipt=receipt("v2", "fail", "predicted"))
    update(b, "B", receipt=receipt("v2", "fail"))
    yield "legacy-gated", b
    update(b, "A", receipt=receipt("v2"))
    yield "legacy-conflict", b
    update(b, "B", receipt=receipt("v2"))
    yield "legacy-complete", b

    chain = [job("j%03d" % n, ["j%03d" % (n - 1)] if n else []) for n in range(256)]
    b = paired(list(reversed(chain)), 10**6, 64)
    yield "max-chain", b
    update(b, "j097", receipt=receipt("v2"))
    yield "max-chain-refresh", b
    update(b, "j000", needs=["j255"])
    yield "max-chain-cycle", b
    b = paired([job("n%03d" % n) for n in reversed(range(256))], 64, 64)
    for row in b["previous"]["jobs"]:
        if int(row["id"][1:]) % 2:
            del row["receipt"]
    yield "max-workers", b
    b["budget"] = 63
    yield "one-below-max-workers", b


def malformed():
    for ix, bad in enumerate((None, False, "v1", [], {}, 1)):
        b = specimen()
        b["previous"] = bad
        yield "bad-history-type-%d" % ix, b
    for key, bad in (("previous", {}), ("goal", "batch signoff"), ("revision", "v2")):
        b = specimen()
        b["previous"][key] = bad
        yield "bad-link-" + key, b

    missing = object()
    mutations = [
        ("board", "goal", [missing, "", 9]),
        ("board", "revision", [missing, "", None]),
        ("board", "workers", [missing, 0, 65, True, 1.5]),
        ("board", "budget", [missing, -1, 1000001, False, .5]),
        ("board", "jobs", [missing, [], {}, [None], [job("j%d" % i) for i in range(257)]]),
        ("row", "id", [missing, "", "root", False]),
        ("row", "stamp", [missing, "", {}, 3]),
        ("row", "cost", [missing, 0, True, 1000001, 1.5]),
        ("row", "score", [False, -.1, 1.1, "1", None]),
        ("row", "needs", [missing, None, {}, ["x"], ["root", "root"], ["last"],
                           ["y", "bad"], ["root", 0], [""], [["root"]]]),
        ("row", "receipt", [None, [], {}, False]),
        ("receipt", "revision", [missing, "", 2]),
        ("receipt", "kind", [missing, "Observed", 0]),
        ("receipt", "verdict", [missing, "pending", True]),
        ("receipt", "evidence", [missing, "", {}, None]),
    ]
    for old in (False, True):
        for target, key, inputs in mutations:
            for num, value in enumerate(inputs):
                b = specimen()
                row = find(b, "x", old)
                row["receipt"] = receipt("v0", "fail", "predicted")
                section = {"board": b["previous"] if old else b, "row": row,
                           "receipt": row["receipt"]}[target]
                if value is missing:
                    section.pop(key, None)
                else:
                    section[key] = value
                yield "bad-%s-%s-%s-%d" % ("old" if old else "new", target, key, num), b
        b = specimen()
        update(b, "z", old, needs=["w", "last"])
        update(b, "root", old, receipt=receipt("v1" if old else "v2", "fail"))
        yield "bad-cycle-and-conflict-%s" % old, b
        b = specimen()
        if old:
            b["jobs"] = [job("new-only")]
            update(b, "last", True, stamp="")
        else:
            b["jobs"].append(dict(id="new-only", needs=[], cost=1))
        yield "bad-unmatched-stamp-%s" % old, b
    for key in ("budget", "workers", "revision", "jobs", "goal"):
        b = specimen()
        del b["previous"]
        del b[key]
        yield "bad-legacy-no-" + key, b


def random_cases(count):
    rng = random.Random(SEED)
    costs = [1, 1, 2, 3, 4, 7, 8, 14]
    scores = [None, 0, .1, .2, .25, .3, .5, .75, .8, 1]
    for i in range(count):
        n = rng.randint(2, 15)
        ids = rng.sample(["p", "r", "A", "x", "X", "x1", "x10", "x2", "9", "n", "z", "K",
                          "n1", "c", "_", "B", "b", "2", "a", "m", "t", "o", "u"], n)
        rows = []
        for idx, key in enumerate(ids):
            deps = rng.sample(ids[:idx], rng.randint(0, min(idx, 3)))
            rows.append(job(key, deps, rng.choice(costs), rng.choice(scores)))
        b = paired(rows, rng.choice([0, 1, 2, 4, 6, 10, 14, 25, 57]), rng.randint(1, 5))
        prev = b["previous"]
        prev.update(budget=rng.randint(0, 30), workers=rng.randint(1, 64))
        for row in prev["jobs"]:
            mode = rng.randrange(12)
            if mode == 0:
                del row["receipt"]
            elif mode == 1:
                row["receipt"] = receipt("v1", "fail")
            elif mode == 2:
                row["receipt"] = receipt(rng.choice(["v0", "v2"]), rng.choice(["pass", "fail"]))
            elif mode == 3:
                row["receipt"] = receipt("v1", rng.choice(["pass", "fail"]), "predicted")
        if i % 5 == 0:
            removed = rng.choice(ids)
            b["jobs"] = [j for j in b["jobs"] if j["id"] != removed]
            for row in b["jobs"]:
                row["needs"] = [d for d in row["needs"] if d != removed]
        if i % 4 == 0:
            b["jobs"].append(job("added", rng.sample([j["id"] for j in b["jobs"]], 1)))
        earlier = []
        for row in b["jobs"]:
            if rng.random() < .19:
                row["needs"] = rng.sample(earlier, rng.randint(0, min(len(earlier), 3)))
            rng.shuffle(row["needs"])
            earlier.append(row["id"])
            if rng.random() < .2:
                row["stamp"] += "-2"
            if rng.random() < .6:
                row.update(cost=rng.choice(costs), score=rng.choice(scores[1:]))
            r = rng.randrange(14)
            if r <= 2:
                row["receipt"] = receipt("v2")
            elif r == 3:
                row["receipt"] = receipt("v2", "fail")
            elif r == 4:
                row["receipt"] = receipt("v1", rng.choice(["pass", "fail"]))
            elif r == 5:
                row["receipt"] = receipt("v2", rng.choice(["pass", "fail"]), "predicted")
        rng.shuffle(b["jobs"])
        rng.shuffle(prev["jobs"])
        if i % 19 == 0:
            del b["previous"]
        yield "seed-%d-%03d" % (SEED, i), b


def cases():
    for group in (directed(), malformed(), random_cases(212)):
        for name, b in group:
            snapshot = deepcopy(b)
            expected = solve(b)
            assert b == snapshot, name
            assert (expected["status"] == "invalid") == name.startswith(("bad-", "max-chain-cycle")), name
            assert ("retained" in expected) == ("previous" in b and expected["status"] != "invalid"), name
            yield {"name": name, "board": snapshot, "expected": expected}


if __name__ == "__main__":
    dataset = list(cases())
    assert len({x["name"] for x in dataset}) == len(dataset)
    assert 200 <= len(dataset) <= 500
    assert {x["expected"]["status"] for x in dataset} == {"complete", "dispatch", "deferred", "invalid", "conflict"}
    for test in dataset:
        print(json.dumps(test, separators=(",", ":"), allow_nan=False))
