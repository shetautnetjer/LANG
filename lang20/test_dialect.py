"""Public edge cases for language parity. Private trial vectors are not required."""

import os
import unittest

from lang18.audit import ptah
from .dialect import parse, snapshot
from .native import Native
from .score import binding


class Grammar(unittest.TestCase):
    def test_reject(self):
        for bad in ("", "return True", "return 1.5", "return a % 3", "return a**2",
                    "return x", "return a.b", "return a[0]", "return abs(a)",
                    "return rem(a)", "require a < b < c\nreturn d",
                    "let a = 3\nreturn a", "return a\nreturn b", "return 1 # c",
                    "return 9223372036854775808", "return a\n" + " " * 4096,
                    "\n".join(f"let u{i} = a * b" for i in range(126)) + "\nreturn a"):
            with self.subTest(bad=bad[:24]), self.assertRaises((SyntaxError, ValueError, OverflowError)):
                parse(bad)

    def test_revision_separate_from_value(self):
        s = snapshot([0, 99, -2, 8], 1)
        self.assertIn("obs arga read case a 1 direct settled i64 0\n", s)
        self.assertIn("obs argc read case c 1 direct settled i64 -2\n", s)
        for bad in ([1, 2, 3], [1, 2, 3, 4, 5], [True, 0, 0, 0], [0, 0, 0, 2**63]):
            with self.assertRaises((ValueError, OverflowError)):
                snapshot(bad)

    def test_exact_arithmetic(self):
        self.assertEqual(parse("return net(a,b,c)").run([2**53 + 1, 2**53, 0, 0]), 1)
        self.assertEqual(parse("return muldiv(a,b,c)").run([-5, 7, 3, 0]), -11)
        self.assertEqual(parse("return rem(a,b)").run([-5, 3, 0, 0]), -2)


@unittest.skipUnless(os.environ.get("PTAH"), "PTAH must point to an absolute native executable")
class Parity(unittest.TestCase):
    def test_edges(self):
        cases = [
            ("require a >= 1\nreturn a / b", [5, 2, 0, 0], 2),
            ("require a >= 1\nreturn a / b", [0, 2, 0, 0], None),
            ("return a/b", [-2**63, -1, 0, 0], None),
            ("return a/b", [-7, 3, 0, 0], -2),
            ("return rem(a,b)", [-7, 3, 0, 0], -1),
            ("return muldiv(a,b,c)", [2**62, 3, 3, 0], None),
            ("return net(a,b,c)", [2**53 + 1, 2**53, 1, 0], 0),
            ("return a+b", [2**63-1, 1, 0, 0], None),
            ("return -9223372036854775808", [0, 0, 0, 0], -2**63),
            ("let ignored = a / b\nreturn c", [1, 0, 2, 0], None),
            ("let x = a*b\nreturn c", [2**62, 4, 5, 0], None),
            ("let x = a*b\nlet y = x+1\nrequire c >= 0\nreturn c", [2**62, 4, 5, 0], None),
            ("let x = a*b\nlet y = x+1\nrequire c >= 0\nreturn c", [3, 4, 5, 0], 5),
            ("let x = a*b\nlet y = a/b\nreturn c", [1, 0, 5, 0], None),
        ]
        plans = [parse(text) for text, _, _ in cases]
        cli = Native([p.ptah() for p in plans])
        self.addCleanup(cli.close)
        for i, (_, args, expected) in enumerate(cases):
            with self.subTest(i=i):
                self.assertEqual(plans[i].run(args), expected)
                self.assertEqual(cli.run(i, args)["value"], expected)
        self.assertIsNone(cli.run(0, [4, 1, 0, 0], revision=1)["value"])

    def test_wrong_reference_and_deferral(self):
        args = ("m1", [0, 1, 2, 3], "bridge")
        zero = binding(*args, 0)
        defer = binding(*args, None)
        for candidate, reference, reason in (
            (defer, zero, "__equal:decision:bound"),
            (defer, defer, "__contract.decision.original"),
        ):
            r = ptah(0, 0, candidate, reference, host_pin=zero)
            self.assertFalse(r["receipt"])
            self.assertIsNone(r["value"])
            self.assertEqual([(b["id"], b["reason"]) for b in r["blockers"]],
                             [(reason, "counterexample")])


if __name__ == "__main__":
    unittest.main()
