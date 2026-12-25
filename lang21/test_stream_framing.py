"""Reject incomplete trailing frames instead of confusing them with clean EOF."""
import os
from pathlib import Path
import subprocess
import unittest

from .capture import scan
from .compare import packet, run

class StreamFraming(unittest.TestCase):
    def run_frame(self, exe, data, *args):
        return subprocess.run([str(Path(os.environ["OUT"]) / exe), *args],
                              input=data, capture_output=True, timeout=10)

    def test_consumer_clean_eof(self):
        for suffix in (b"", b"\n \t"):
            with self.subTest(suffix=suffix):
                result = self.run_frame("consumer21", b"scope 1\na\n" + suffix)
                self.assertEqual(result.returncode, 0)
                self.assertEqual(result.stdout, b"")

    def test_consumer_incomplete_or_invalid_header(self):
        pin = b"0" * 64
        for suffix in (b"1", b"1 " + pin, b"1 " + pin + b" 18446744073709551616",
                       b"18446744073709551616", b"1 " + pin + b" 3\na", b"invalid"):
            with self.subTest(suffix=suffix):
                result = self.run_frame("consumer21", b"scope 1\na\n" + suffix)
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual(result.stdout, b"")

    def test_valid_record_then_partial_record(self):
        graph, _ = scan({"one.h": b"one"})
        driver = Path(os.environ["OUT"]) / "driver"
        frame = run(driver, "incremental", "scope", [(1, graph)])[0]
        header = ("scope 1\n" + next(iter(graph)) + "\n").encode()
        record = f"1 {frame['root']} {len(frame['frame'])}\n".encode() + frame["frame"].encode()
        valid = self.run_frame("consumer21", header + record)
        self.assertEqual(valid.returncode, 0)
        self.assertTrue(valid.stdout.startswith(b"ok "))
        truncated = self.run_frame("consumer21", header + record + b"2 ")
        self.assertNotEqual(truncated.returncode, 0)
        self.assertEqual(truncated.stdout, valid.stdout)
        source = packet(1, graph).encode()
        self.assertEqual(self.run_frame("driver", source, "incremental", "scope").returncode, 0)
        self.assertNotEqual(self.run_frame("driver", source + b"-", "incremental", "scope").returncode, 0)

    def test_driver_clean_eof(self):
        for suffix in (b"", b"\n \t"):
            with self.subTest(suffix=suffix):
                result = self.run_frame("driver", suffix, "incremental", "scope")
                self.assertEqual(result.returncode, 0)
                self.assertEqual(result.stdout, b"")

    def test_driver_incomplete_or_invalid_header(self):
        for suffix in (b"1", b"18446744073709551616", b"-", b"invalid"):
            with self.subTest(suffix=suffix):
                result = self.run_frame("driver", suffix, "incremental", "scope")
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual(result.stdout, b"")

if __name__ == "__main__":
    unittest.main()
