"""Run with Python -O too. No external verification programs required."""
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

os.environ.setdefault("ORACLE", "unused")
os.environ.setdefault("MATHLIB", "unused")
import audit
import cases
import dispatch
import engine


class Guardrails(unittest.TestCase):
    def test_inconclusive(self):
        with tempfile.TemporaryDirectory() as d, patch.object(engine, "run") as run:
            for raw in ("", "unknown\n", "unsat\nsat\n"):
                run.return_value.stdout = raw
                with self.assertRaisesRegex(ValueError, "solver inconclusive"):
                    engine.z3(Path(d))

    def test_comments(self):
        decorated = "\n".join("  " + x + " # trailing comment" for x in cases.BASE.splitlines())
        self.assertEqual(cases.features(cases.BASE), cases.features(decorated))

    def test_bad_receipts(self):
        with patch.object(audit, "ptah", return_value={"receipt": "bad"}):
            with self.assertRaisesRegex(ValueError, "control mismatch"):
                audit.controls()

    def test_bad_blockers(self):
        first = {"id": "same", "reason": "counterexample"}
        second = {"id": "__equal:decision:matched", "reason": "counterexample"}
        for blockers in (None, [first], [first, None], [first, {}], [first, first],
                         [first, dict(second, id=[])], [first, dict(second, id="wrong")],
                         [first, dict(second, reason="missing_evidence")]):
            fake = {"receipt": "", "verdict": "deferred", "blockers": blockers}
            valid = {"receipt": "ok", "verdict": "verified", "blockers": []}
            with patch.object(audit, "ptah", side_effect=[valid] + [fake] * 4):
                with self.assertRaisesRegex(ValueError, "control mismatch"):
                    audit.controls()

    def test_encoding(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "invalid.aya"
            path.write_bytes(b"\xff")
            with self.assertRaisesRegex(ValueError, "invalid source"):
                dispatch.dispatch(path, 1, 1, 0, audit.filehash(path))


if __name__ == "__main__":
    unittest.main()
