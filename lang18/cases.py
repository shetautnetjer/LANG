"""Finite LANG-01 source families and an exact independent oracle."""

from pathlib import Path
from random import Random

ROOT = Path(__file__).resolve().parents[1]
BASE = (ROOT / "LANG-01/replay.aya").read_text()
POINTS = [
    (p, n, h)
    for p, n in [(0, 0), (1, 1), (5, 11), (17, 0), (0, 23), (49, 7)]
    for h in [0, 1]
]


def evaluate(src, p, n, h):
    v = {"p": p, "n": n}
    safe = True
    for line in src.splitlines():
        row = line.split("#")[0].split()
        if not row:
            continue
        if row[0] == "return":
            return v[row[1]], safe
        name, op = row[1], row[3]
        a, b = [v[k] for k in row[-2:]]
        if op == "pick":
            out = a if h else b
        elif op == "add":
            out = a + b
        elif op == "sub":
            out = a - b
        else:
            raise ValueError(op)
        v[name] = out
        safe &= -(1 << 31) <= out < (1 << 31)
    raise ValueError("no return")


def truth(src):
    # For fixed h every instruction is affine. Its extrema over the triangle
    # are at vertices. Includes dead instructions and both values of h.
    same = safe = True
    for p, n in [(0, 0), (32767, 0), (0, 32767)]:
        for h in [0, 1]:
            val, ok = evaluate(src, p, n, h)
            same &= val == 2 * (n if h else p)
            safe &= ok
    return same, safe


def features(src):
    rows = (x.partition("#")[0].split() for x in src.splitlines())
    lines = [row for row in rows if row and row[0] == "let"]
    depths = {"p": 0, "n": 0}
    for line in lines:
        a, b = line[-2:]
        depths[line[1]] = max(depths[a], depths[b]) + int(a == b and line[3] == "add")
    # One cheap scalar probe plus source shape. No solver or oracle labels.
    return [
        len(lines) / 64,
        max(depths.values()) / 24,
        sum(r[3] == "pick" for r in lines) / 5,
        sum(r[3] == "sub" for r in lines) / 16,
        float(evaluate(src, 2, 3, 0)[0] != 4),
        sum(r[-2] == r[-1] for r in lines) / 32,
    ]


def prefix(depth, seed, op="add"):
    out = ""
    for i in range(depth):
        name = "x" + str(i)
        out += f"let {name} = {op} {seed} {seed}\n"
        seed = name
    return out


def training(seed, count):
    rng = Random(seed)
    data = []
    while len(data) < count:
        d = rng.randrange(0, 22)
        a = rng.choice(["p", "n"])
        base = rng.choice(
            [BASE] * 4
            + [
                BASE.replace("sub total", "add total"),
                BASE.replace("delta opposite", "opposite delta"),
                BASE.replace("sub n p", "add n p"),
            ]
        )
        extra = "".join(
            f"let unused{i} = sub {a} {a}\n" for i in range(rng.randrange(6))
        )
        src = prefix(d, a) + extra + base
        if src not in data:
            data.append(src)
    return data


def test_sources():
    # Shift to factored expressions and previously unseen cancellation errors.
    yield BASE
    yield BASE.replace("sub total", "add total")
    for d in [15, 16, 17, 18]:
        yield prefix(d, "p") + BASE
    for a, b in [("n", "p"), ("p", "n"), ("p", "p"), ("n", "n")]:
        for d in [0, 16, 17]:
            yield (
                f"let chosen = pick h {a} {b}\n"
                + prefix(d, "chosen")
                + "let out = add chosen chosen\nreturn out\n"
            )
    for d in [1, 14, 16, 17, 18, 20]:
        yield (
            "let zero = sub p p\n"
            + prefix(d, "zero")
            + BASE.replace(
                "return loss", "let restored = add loss zero\nreturn restored"
            )
        )
