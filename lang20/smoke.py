"""Self-contained public six-path smoke test. No hidden prompts, labels or solutions."""

import json
import os
import subprocess
import tempfile
from pathlib import Path

from lang18.audit import pack, ptah
from .bench import ARMS, prepare
from .dialect import parse

# Independent toy task. Combine two counts before splitting into equal batches.
# The inputs are integers between -100 and 100. A nonpositive denominator defers.
LANG = "require c > 0\nreturn (a + b) / c"
SOURCES = {
    "cpp": "if (c <= 0) return {}; return (a+b)/c;",
    "python": "return int(Fraction(a+b, c)) if c > 0 else None",
    "sdk": "if (c <= 0) return {}; return add(a,b)/c;",
    "ptah": "verify ok = c > 0\nlet s = a + b\nlet q = s / c\nyield q after ok",
    "bridge": LANG,
    "dialect": LANG,
    "bridge_native": LANG,
    "dialect_host": LANG,
}
PACKETS = "0 4 5 3 0\n0 1 -8 2 0\n0 9 3 0 0\n0 -6 7 -1 0\n"
EXPECTED = [3, -3, None, None]


def main():
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        for arm in ARMS:
            cmd = prepare(arm, [SOURCES[arm]] * 12, root / arm)
            r = subprocess.run(cmd, input=PACKETS, capture_output=True,
                               text=True, check=True, timeout=30)
            values = [json.loads(line) for line in r.stdout.splitlines()]
            if values != EXPECTED:
                raise RuntimeError((arm, values))
            for row, value, expected in zip(PACKETS.splitlines(), values, EXPECTED, strict=True):
                reference = pack([row, arm, expected])
                candidate = pack([row, arm, value])
                record = ptah(value or 0, expected or 0, candidate, reference, host_pin=reference)
                if not record["receipt"]:
                    raise RuntimeError(record)
            print(arm, "OK")
        file = root / "case.ptah"
        file.write_text(parse(LANG).ptah(), encoding="ascii")
        r = subprocess.run([os.environ["RESIDENT"], file], input=PACKETS,
                           text=True, capture_output=True, check=True, timeout=10)
        records = [json.loads(s) for s in r.stdout.splitlines()]
        if ([rec["value"] for rec in records] != EXPECTED or
                any(bool(rec["receipt"]) != (v is not None)
                    for rec, v in zip(records, EXPECTED, strict=True))):
            raise RuntimeError(records)
        print("resident OK")


if __name__ == "__main__":
    main()
