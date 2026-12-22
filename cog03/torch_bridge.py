#!/usr/bin/env python3
"""Check a Boros 10-12-1 MLP export on CPU, opt-in CUDA, or pure Python.

    python3 torch_bridge.py export.json --reference
    python3 torch_bridge.py export.json
    python3 torch_bridge.py export.json --device cuda

Exit 0 for agreement, 1 for parity failures, 2 for invalid data or unavailable backend.
"""
import argparse
import json
import math
import sys


def number(value, label):
    if type(value) not in (float, int) or not math.isfinite(value):
        raise ValueError(f"{label} must be a finite number")
    return float(value)


def vector(obj, key, size, label="model"):
    values = obj.get(key) if isinstance(obj, dict) else None
    if not isinstance(values, list) or len(values) != size:
        raise ValueError(f"{label}.{key} must contain {size} values")
    return values


def load(path):
    with open(path, encoding="utf-8") as stream:
        data = json.load(stream)
    lengths = dict(center=10, scale=10, w1=120, b1=12, w2=12, b2=1, output=2)
    model = {k: [number(v, k) for v in vector(data, k, n)] for k, n in lengths.items()}
    cases = data.get("cases")
    if not isinstance(cases, list) or not cases:
        raise ValueError("cases must be a nonempty array")
    rows, expected = [], []
    for i, case in enumerate(cases):
        x = vector(case, "x", 10, f"cases[{i}]")
        if any(type(v) is not int for v in x):
            raise ValueError(f"cases[{i}].x must contain integers")
        rows.append([float(v) for v in x])
        expected.append(number(case.get("raw"), f"cases[{i}].raw"))
    return model, rows, expected


def reference(m, row):
    hidden = m["b1"].copy()
    for i, (x, center, scale) in enumerate(zip(row, m["center"], m["scale"])):
        z = (x - center) / scale if scale else 0.0
        for j in range(12):
            hidden[j] += z * m["w1"][12 * i + j]
    y = m["b2"][0]
    for h, weight in zip(hidden, m["w2"]):
        y += max(h, 0.0) * weight
    offset, scale = m["output"]
    return offset + scale * y


def predict(m, rows, device):
    if device == "reference":
        return [reference(m, row) for row in rows]
    try:
        import torch
    except ImportError as exc:
        raise RuntimeError(f"PyTorch unavailable ({exc}). Use --reference for Python only.") from exc
    if device == "cuda" and not torch.cuda.is_available():
        raise RuntimeError("CUDA requested but unavailable")

    def tensor(values):
        return torch.tensor(values, dtype=torch.float64, device=device)

    with torch.inference_mode():
        scale = tensor(m["scale"])
        valid = scale != 0
        z = (tensor(rows) - tensor(m["center"])) / torch.where(valid, scale, 1.0)
        z = torch.where(valid, z, 0.0)
        hidden = torch.relu(z @ tensor(m["w1"]).reshape(10, 12) + tensor(m["b1"]))
        y = hidden @ tensor(m["w2"]) + tensor(m["b2"])
        offset, output_scale = tensor(m["output"])
        return (offset + output_scale * y).cpu().tolist()


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("export", help="Boros JSON export")
    backend = parser.add_mutually_exclusive_group()
    backend.add_argument("--device", choices=("cpu", "cuda"), default="cpu")
    backend.add_argument("--reference", dest="device", action="store_const", const="reference")
    parser.add_argument("--atol", type=float, default=1e-9, help="absolute tolerance (default 1e-9)")
    args = parser.parse_args()
    if not math.isfinite(args.atol) or args.atol < 0:
        parser.error("--atol must be finite and nonnegative")
    try:
        model, rows, expected = load(args.export)
        actual = predict(model, rows, args.device)
        if len(actual) != len(expected) or not all(map(math.isfinite, actual)):
            raise ValueError("missing or non-finite predictions")
    except (OSError, ValueError, OverflowError, RuntimeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    pairs = list(zip(expected, actual))
    errors = [abs(a - b) for a, b in pairs]
    flips = [i for i, (a, b) in enumerate(pairs) if (a >= 0.5) != (b >= 0.5)]
    worst = max(errors)
    print(f"backend={args.device} cases={len(rows)} max_abs_error={worst:.12g} "
          f"atol={args.atol:g} reopen_mismatches={len(flips)}")
    if worst > args.atol or flips:
        i = flips[0] if flips else errors.index(worst)
        print(f"cases[{i}] expected={expected[i]:.17g} actual={actual[i]:.17g}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
