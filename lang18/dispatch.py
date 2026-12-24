"""Evaluate one LANG-01 program under full verification. No execution authority."""

import argparse
import json
import sys
import tempfile
from pathlib import Path

from audit import filehash, ptah, sha
from cases import evaluate, truth
from engine import binding, lean, native, oracle, prepare, setup, z3


def dispatch(path, p, n, h, revision):
    point = (p, n, h)
    if (
        any(type(x) is not int for x in point)
        or min(p, n) < 0
        or p + n > 32767
        or h not in (0, 1)
    ):
        raise ValueError("input outside the certified domain")
    original = path.read_bytes()
    if not 0 < len(original) <= 65536 or revision != sha(original):
        raise ValueError("missing or stale source")
    if not original.isascii():
        raise ValueError("invalid source")
    src = original.decode("ascii")
    if "\x00" in src:
        raise ValueError("invalid source")
    env, pins = setup()
    pins.update(dispatch=filehash(__file__), source=revision, point=point)
    with tempfile.TemporaryDirectory() as tmp:
        d = Path(tmp) / "request"
        prepare(src, d)
        key = binding(d, pins, "full")
        if not z3(d):
            raise ValueError("Z3 found a contract counterexample")
        if not all(truth(src)):
            raise ValueError("independent reference disagrees")
        if not lean(d, env, True):
            raise ValueError("Mathlib proof failed")
        if native(d) != oracle(d):
            raise ValueError("Rattle replay disagrees")
        actual = native(d, [point])[0]
        expected = 2 * (n if h else p)
        if evaluate(src, *point) != (expected, True):
            raise ValueError("source mismatch")
        latest = path.read_bytes()
        if latest != original or setup()[1] != {
            k: v for k, v in pins.items() if k not in ("dispatch", "source", "point")
        }:
            raise ValueError("dependency changed during check")
        receipt = ptah(actual, expected, binding(d, pins, "full"), key)
        if not receipt.get("receipt") or actual != expected:
            raise ValueError("Ptah withheld result")
        return {
            "status": "verified",
            "loss2": actual,
            "loss": actual // 2,
            "source": revision,
            "inputs": point,
            "evidence": key,
            "ptah": receipt,
            "action_authorized": False,
        }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path)
    parser.add_argument("p", type=int)
    parser.add_argument("n", type=int)
    parser.add_argument("h", type=int)
    parser.add_argument("--sha256", required=True)
    a = parser.parse_args()
    try:
        print(json.dumps(dispatch(a.source, a.p, a.n, a.h, a.sha256)))
    except Exception as e:  # noqa: BLE001 - CLI must withhold on every host failure.
        print(
            json.dumps(
                {
                    "status": "defer",
                    "reason": str(e) if isinstance(e, ValueError) else type(e).__name__,
                    "action_authorized": False,
                }
            )
        )
        sys.exit(2)
