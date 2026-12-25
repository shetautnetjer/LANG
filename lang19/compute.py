"""LANG-19 bounded equation calls. All scalars are canonical rational strings."""

import json
import re
import sys
from fractions import Fraction

# Each entry carries the rule revision, result unit and exact input names.
SCHEMA = {
    "weighted": (1, "score", ("values", "weights")),
    "posterior": (1, "probability", ("prior", "sensitivity", "false_positive")),
    "expectation": (1, "utility", ("values", "probabilities")),
    "evc": (1, "utility", ("improved", "current", "cost")),
    "feasible": (1, "utility", ("costs", "utilities", "budget")),
}
VECTORS = frozenset(("values", "weights", "probabilities", "costs", "utilities"))


def scalar(x):
    if type(x) is not str or not re.fullmatch(r"-?[0-9]{1,16}(/[1-9][0-9]{0,15})?", x):
        raise ValueError("expected bounded rational string")
    v = Fraction(x)
    if str(v) != x:
        raise ValueError("expected reduced canonical fraction")
    return v


def parse(name, x):
    if name not in VECTORS:
        return scalar(x)
    if type(x) is not list or not 1 <= len(x) <= 32:
        raise ValueError("expected 1..32 entries")
    return [scalar(v) for v in x]


def solve(rule, args):
    if type(rule) is not str or rule not in SCHEMA:
        raise ValueError("unknown equation or abstention")
    _, _, fields = SCHEMA[rule]
    if type(args) is not dict or args.keys() != set(fields):
        raise ValueError("missing or unexpected argument")
    values = [parse(k, args[k]) for k in fields]
    if rule in ("weighted", "expectation"):
        xs, weights = values
        total = sum(weights)
        if min(weights) < 0 or not total or (rule == "expectation" and total != 1):
            raise ValueError("invalid weights or probability mass")
        return sum(x * w for x, w in zip(xs, weights, strict=True)) / total
    if rule == "posterior":
        prior, sensitivity, fp = values
        if not all(0 <= v <= 1 for v in values):
            raise ValueError("outside probability range")
        joint = prior * sensitivity
        evidence = joint + (1 - prior) * fp
        if not evidence:
            raise ValueError("impossible observation")
        return joint / evidence
    if rule == "evc":
        improved, current, cost = values
        if cost < 0:
            raise ValueError("negative additional cost")
        return improved - current - cost
    if rule == "feasible":
        costs, utilities, budget = values
        if min(costs) < 0 or budget < 0:
            raise ValueError("negative cost or budget")
        feasible = [u for c, u in zip(costs, utilities, strict=True) if c <= budget]
        if not feasible or feasible.count(max(feasible)) != 1:
            raise ValueError("no unique feasible optimum")
        return max(feasible)
    raise ValueError("unsupported rule")


def compute(call):
    if type(call) is not dict or call.keys() != {"rule", "version", "args", "unit"}:
        raise ValueError("invalid call schema")
    rule = call["rule"]
    if type(rule) is not str or rule not in SCHEMA:
        raise ValueError("rule not in registry")
    version, unit, _ = SCHEMA[rule]
    if type(call["version"]) is not int or call["version"] != version or call["unit"] != unit:
        raise ValueError("unsupported revision or output unit")
    return {**call, "value": str(solve(rule, call["args"]))}


def unique(pairs):
    data = dict(pairs)
    if len(data) != len(pairs):
        raise ValueError("duplicate field")
    return data


if __name__ == "__main__":
    try:
        raw = sys.stdin.buffer.read(16385)
        if len(raw) > 16384:
            raise ValueError("oversized request")
        result = compute(json.loads(raw, object_pairs_hook=unique))
        print(json.dumps(dict(status="candidate", result=result), sort_keys=True))
    except (ValueError, RecursionError) as exc:
        print(json.dumps(dict(status="defer", reason=str(exc))))
        sys.exit(2)
