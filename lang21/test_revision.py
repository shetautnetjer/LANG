"""Cross-process checks using only synthetic files and public test vectors."""

import os
import unittest
from pathlib import Path

from .capture import scan, name, oracle
from .compare import compare, schedule, run


class Integration(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.driver = Path(os.environ["OUT"]) / "driver"
        cls.consumer = Path(os.environ["OUT"]) / "consumer21"

    def test_graph(self):
        files = {"lib/a.h": b'#include "b.h"\n', "lib/b.h": b'#include "a.h"\n',
                 "top.c": b'#include <lib/a.h>\n', "other.c": b"untouched"}
        a, _ = scan(files)
        b, _ = scan({**files, "lib/b.h": b"changed"})
        self.assertEqual(oracle(a, b), {name(x) for x in files if x != "other.c"})
        r = compare(self.driver, self.consumer, "public", a, b)
        self.assertEqual((r["changed"], r["reevaluated"], r["checks"]), (3, 3, 1))
        same = compare(self.driver, self.consumer, "public", a, a)
        self.assertEqual(same["reevaluated"], 0)

    def test_membership_and_resolution(self):
        a, _ = scan({"a/core.h": b"x", "test.c": b'#include "core.h"'})
        b, extra = scan({"a/core.h": b"x", "b/core.h": b"y",
                         "test.c": b'#include "core.h"'})
        self.assertEqual(extra["ambiguous"], 1)
        for old, new in ((a, b), (b, a)):
            r = compare(self.driver, self.consumer, "scope", old, new)
            self.assertEqual(r["changed"], 2)

    def test_bad_pins_and_retry(self):
        a, _ = scan({"one.h": b"a", "two.h": b"b"})
        b, _ = scan({"one.h": b"c", "two.h": b"b"})
        one, two, three = run(self.driver, "incremental", "test", [(1,a), (2,b), (3,b)])
        reused = two["frame"]
        pins = [one["root"], two["root"], three["root"]]
        variants = [one["frame"], reused.replace("test", "alien"),
                    reused.replace("put", "drop"), reused.replace(one["root"], "0"*64),
                    reused.replace(two["root"], "0"*64), reused[:-1]]
        for frame in variants:
            result = schedule(self.consumer, "test", set(a),
                              [one["frame"], frame], pins[:2])
            self.assertEqual(result[1][0], "blocked")
            self.assertEqual(set(result[1][1:]), set(a))
        result = schedule(self.consumer, "test", set(a), [one["frame"], reused],
                          [one["root"], "0"*64])
        self.assertEqual(result[1][0], "blocked")

    def test_deleted_record(self):
        a, _ = scan({"one.h": b"a", "two.h": b"b"})
        b, _ = scan({"one.h": b"a"})
        x, y = run(self.driver, "incremental", "files", [(1, a), (2, b)])
        self.assertIn("drop " + name("two.h") + "\n", y["frame"])
        self.assertEqual(y["invalidated"], 1)


if __name__ == "__main__":
    unittest.main()
