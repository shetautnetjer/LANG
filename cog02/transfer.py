"""Run with python3 transfer.py /absolute/path/to/adi-harness. Uses integer cents."""
import hashlib
import inspect
import json
from pathlib import Path
import subprocess
import sys
from evidence import validate_inputs

# 96 copies, 8 pages printed on 4 sheets, packed in cartons of 32.
# Each row declares its prerequisite values, local inputs and Python operation.
def operations(rate):
    return {
        "covers":    ([], [96, 8], lambda copies, price: copies * price),
        "text":      ([], [96, 4, 3], lambda copies, sheets, price: copies * sheets * price),
        "ink":       ([], [96, 8, 2], lambda copies, pages, price: copies * pages * price),
        "paper":     (["covers", "text"], [], lambda covers, text: covers + text),
        "press":     (["paper", "ink"], [], lambda paper, ink: paper + ink),
        "envelopes": ([], [96, 4], lambda copies, price: copies * price),
        "packaging": (["envelopes"], [96, 2], lambda bags, copies, tape: bags + copies * tape),
        "shipping":  ([], [96, 32, rate], lambda copies, size, price: ((copies + size - 1) // size) * price),
        "delivery":  (["packaging", "shipping"], [], lambda packing, freight: packing + freight),
        "invoice":   (["press", "delivery"], [], lambda production, delivery: production + delivery),
        "budget":    (["invoice"], [5000], lambda amount, limit: amount <= limit),
    }


def digest(value):
    raw = json.dumps(value, sort_keys=True, separators=(",", ":")).encode()
    return "sha256:" + hashlib.sha256(raw).hexdigest()


def make_board(revision, rate, prior=None):
    jobs = [dict(id=k, needs=d, cost=1, stamp=digest(["python3-int", inspect.getsource(f).strip(), args]))
            for k, (d, args, f) in operations(rate).items()]
    board = dict(goal="Check the print invoice against a 5000-cent budget",
                 revision=revision, workers=3, budget=len(jobs), jobs=jobs)
    if prior is not None:
        board["previous"] = prior
    return board


def check(condition, detail):
    if not condition:
        raise AssertionError(detail)


def execute(board, rate, values, selected):
    # Separately calculated known answers, with a per-copy oracle for the invoice.
    invoice = sum(8 + 12 + 16 + 4 + 2 for _ in range(96)) + sum(rate for _ in range(0, 96, 32))
    expected = dict(covers=768, text=1152, ink=1536, paper=1920, press=3456,
                    envelopes=384, packaging=576, shipping=3*rate, delivery=576+3*rate,
                    invoice=invoice, budget=invoice <= 5000)
    rows = {j["id"]: j for j in board["jobs"]}
    check(len(selected) <= board["budget"], "budget exceeded")
    board["budget"] -= len(selected)
    before = values.copy()
    for name in selected:
        deps, args, op = operations(rate)[name]
        inputs = [before[d] for d in deps] + args
        answer = op(*inputs)
        check(name not in values and answer == expected[name], (name, inputs, answer))
        values[name] = answer
        proof = digest([board["revision"], name, rows[name]["stamp"], inputs, answer])
        rows[name]["receipt"] = dict(revision=board["revision"], kind="observed",
                                     evidence=proof, verdict="fail" if answer is False else "pass")


# Independent hand-derived schedules. Equal weights imply alphabetical dispatch.
COLD = [["covers", "envelopes", "ink"], ["packaging", "shipping", "text"],
        ["delivery", "paper"], ["press"], ["invoice"], ["budget"]]
WARM = [["shipping"], ["delivery"], ["invoice"], ["budget"]]
KEEP = ["covers", "envelopes", "ink", "packaging", "paper", "press", "text"]


def fixtures():
    previous, values = make_board("initial", 165), {}
    for wave in COLD:
        execute(previous, 165, values, wave)
    edited = make_board("edited", 225, previous)
    partial = make_board("edited", 225, previous)
    execute(partial, 225, {}, ["shipping"])
    expensive = make_board("expensive", 375)
    values = {}
    for wave in COLD:
        execute(expensive, 375, values, wave)
    failed = make_board("review", 375, expensive)
    invalid = make_board("edited", 225, previous)
    del invalid["jobs"][0]["stamp"]
    return [
        dict(name="cold_invoice", board=make_board("edited", 225),
             expected=dict(status="dispatch", selected=COLD[0])),
        dict(name="changed_freight", board=edited,
             expected=dict(status="dispatch", selected=["shipping"], retained=KEEP)),
        dict(name="freight_observed", board=partial,
             expected=dict(status="dispatch", selected=["delivery"], retained=KEEP)),
        dict(name="over_budget_carries", board=failed,
             expected=dict(status="conflict", selected=[], retained=sorted(operations(375)))),
        dict(name="missing_local_stamp", board=invalid, expected=dict(status="invalid", selected=[])),
    ]


def plan(board, expected):
    payload = dict(kind="EXPLICIT_TASK", raw_text="Schedule checks", attachments=dict(work_board=board))
    out = subprocess.run([sys.argv[1], "turn", "--no-identity", "--max-llm-calls", "0"],
                         input=json.dumps(payload), capture_output=True, text=True, check=True, timeout=10)
    actual = json.loads(out.stdout)["result"]["work_plan"]
    if expected["status"] == "invalid":
        check("retained" not in actual, actual)
        actual = {k: actual[k] for k in ("status", "selected")}
    check(actual == expected, (expected, actual))
    return actual


def run(revision, rate, previous=None):
    prior, cache, old_rate = previous or (None, {}, None)
    board = make_board(revision, rate, prior)
    validate_inputs(board, make_board(revision, rate),
                    make_board("initial", old_rate) if prior else None)
    extra = dict(retained=KEEP) if previous else {}
    waves, values = [], {}
    for wave in (WARM if previous else COLD):
        decision = plan(board, dict(status="dispatch", selected=wave, **extra))
        if not waves:
            values.update({k: cache[k] for k in decision.get("retained", [])})
        execute(board, rate, values, decision["selected"])
        waves.append(decision["selected"])
    status = "conflict" if rate == 375 else "complete"
    final = plan(board, dict(status=status, selected=[], **extra))
    receipts = {j["id"]: j["receipt"] for j in board["jobs"] if "receipt" in j}
    summary = dict(rate_cents=rate, jobs=len(receipts), waves=len(waves), dispatches=waves,
                   retained=final.get("retained", []), status=final["status"], values=values,
                   evidence={k: v["evidence"] for k, v in receipts.items()})
    return (board, values, rate), summary


def main():
    check(len(sys.argv) == 2 and Path(sys.argv[1]).is_absolute(), "Supply an absolute harness path")
    cases = fixtures()
    Path("transfer_cases.json").write_text(json.dumps(cases, indent=2) + "\n")
    for case in cases:
        plan(case["board"], case["expected"])
    initial, base = run("initial", 165)
    _, cold = run("edited", 225)
    _, warm = run("edited", 225, initial)
    _, high = run("expensive", 375, initial)
    check(cold["values"] == warm["values"], "replay mismatch")
    check(all(cold["evidence"][k] == v for k, v in warm["evidence"].items()), "evidence mismatch")
    check(high["values"]["budget"] is False, "expected an over-budget result")
    print(json.dumps(dict(initial=base, cold=cold, reuse=warm, failure=high, all_values_equal=True,
                          rerun_evidence_equal=True, fixtures_passed=[c["name"] for c in cases]), indent=2))


if __name__ == "__main__":
    main()
