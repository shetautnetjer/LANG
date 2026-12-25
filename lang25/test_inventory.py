import os
import subprocess
import unittest
from pathlib import Path

from lang21.capture import oracle
from lang21.compare import packet, schedule
from lang22.capture import capture
from .replay import block, coverage, records

OUT = Path(os.environ["OUT"])
SCOPE = "fixture"


def execute(mode, stream):
    return subprocess.run([OUT / "driver25", mode, SCOPE], text=True, input=stream,
                          capture_output=True, timeout=30)


class Replay(unittest.TestCase):
    def test_compiler_and_consumer(self):
        def scan(data, old=None):
            files = {"main.c": b'#define HEADER "v.h"\n#include HEADER\n',
                     "other.c": b"int v;\n", "v.h": data}
            return capture(files, ["main.c", "other.c"], [], "a"*64, old,
                           trusted_fixture=True)
        a, cache, _ = scan(b"int a;\n")
        b, _, scans = scan(b"int b;\n", cache)
        fresh, _, _ = scan(b"int b;\n")
        self.assertEqual(scans, 1)
        self.assertEqual(b, fresh)
        first = records(SCOPE, a)
        parent = coverage(1, first)
        start = packet(1, a) + block(first)*5
        control = records(SCOPE, fresh)
        delta = records(SCOPE, fresh, a, parent)
        self.assertLess(len(delta), len(control))
        runs = []
        for mode, inv in [("cold", control), ("full", control), ("delta", delta)]:
            proc = execute(mode, start + packet(2, b) + block(inv)*5)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            x, y, tail = proc.stdout.split("end\n")
            self.assertFalse(tail)
            frames = []
            for part, pin in [(x, parent), (y, coverage(2, inv))]:
                stats, frame = part.split("\n", 1)
                self.assertEqual(stats.split()[1], pin)
                frames.append(frame + "end\n")
            runs.append(frames)
        self.assertEqual(runs[0], runs[1])
        self.assertEqual(runs[0], runs[2])
        roots = [f.split()[4] for f in runs[0]]
        initial, update = schedule(OUT/"consumer25", SCOPE, set(a), runs[2], roots)
        self.assertEqual(initial, ["ok", *sorted(a)])
        self.assertEqual(update, ["ok", *sorted(oracle(a, b))])
        self.assertEqual(schedule(OUT/"consumer21", SCOPE, set(a), runs[2], roots)[0][0],
                         "blocked")

    def test_omission_drift_and_truncation(self):
        a, b = {"a": ("1"*64, ())}, {"b": ("2"*64, ())}
        first = records(SCOPE, a)
        start = packet(1, a) + block(first)*5 + packet(2, b)
        inv = records(SCOPE, b, a, coverage(1, first))
        good = block(inv)
        self.assertEqual(execute("delta", start + good*5).returncode, 0)
        for key in inv:
            bad = block({k: v for k, v in inv.items() if k != key})
            for suffix in (bad*5, bad + good*4, good*4 + bad, good*4):
                self.assertNotEqual(execute("delta", start + suffix).returncode, 0)
