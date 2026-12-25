"""Fail closed on malformed requests, collisions and stalled responses."""
import json
import os
import subprocess
import sys
import tempfile
import threading
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from .worker_io import exchange_record
from .dialect import parse
from .native import Native
from .score import score
from .warm import checked_programs, probe
from .bench import IDS, native_programs


class WorkerSafety(unittest.TestCase):
    def test_bad_indices_and_malformed_requests(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "programs.json"
            path.write_text(json.dumps(["return a", "return b"]), encoding="utf-8")
            for packet in ("-1 1 2 3 4\n", "2 1 2 3 4\n", "0 1 2 3\n", "not a request\n", "\n"):
                with self.subTest(packet=packet):
                    r = subprocess.run([sys.executable, "-m", "lang20.serve", "host", path],
                                       input=packet, capture_output=True, text=True, timeout=5)
                    self.assertNotEqual(r.returncode, 0)
                    self.assertEqual(r.stdout, "")
            r = subprocess.run([sys.executable, "-m", "lang20.serve", "host", path],
                               input="0 1 2 3 4\n", capture_output=True, text=True, check=True, timeout=5)
            self.assertEqual(r.stdout, "1\n")

    def test_partial_line_times_out(self):
        code = "import sys,time; sys.stdin.readline(); print('{',end='',flush=True); time.sleep(30)"
        with subprocess.Popen([sys.executable, "-c", code], stdin=subprocess.PIPE, stdout=subprocess.PIPE) as proc:
            with self.assertRaises(TimeoutError):
                exchange_record(proc, b"request\n", timeout=0.3)
            self.assertIsNotNone(proc.poll())

    def test_worker_exit_is_explicit(self):
        code = "import sys; sys.stdin.readline(); sys.exit(1)"
        with subprocess.Popen([sys.executable, "-c", code], stdin=subprocess.PIPE, stdout=subprocess.PIPE) as proc:
            with self.assertRaisesRegex(RuntimeError, "exited"):
                exchange_record(proc, b"request\n", timeout=2)

    def test_resident_program_bytes_are_bound_to_reviewed_source(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "dialect").mkdir()
            path = root / "dialect" / "programs.json"
            sources = {i: "return a" for i in IDS}
            programs = native_programs("dialect", list(sources.values()))
            path.write_text(json.dumps(programs), encoding="utf-8")
            with patch("lang20.warm.load", return_value=sources):
                self.assertEqual(checked_programs(root, root, "dialect"), programs)
                programs[0] = parse("return a+0").ptah()
                path.write_text(json.dumps(programs), encoding="utf-8")
                with self.assertRaisesRegex(ValueError, "program drift"):
                    checked_programs(root, root, "dialect")

    @unittest.skipUnless(os.environ.get("RESIDENT"), "resident worker required")
    def test_resident_malformed_packet_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "test.ptah"
            source.write_text(parse("return a").ptah(), encoding="ascii")
            for packet in ("-1 1 2 3 4\n", "0 1 2 3\n", "0 1 2 3 4 extra\n", "0 1 2 3 4\n-"):
                with self.subTest(packet=packet):
                    r = subprocess.run([os.environ["RESIDENT"], source], input=packet,
                                       capture_output=True, text=True, timeout=5)
                    self.assertNotEqual(r.returncode, 0)
                    self.assertIn("invalid resident request", r.stderr)

    def test_existing_output_rejected_before_inputs(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            dest = root / "results"
            dest.write_bytes(b"original")
            for job in (lambda: score(root, root, "pin", dest),
                        lambda: probe(root, root, root / "resident", "pin", dest)):
                with self.assertRaises(FileExistsError):
                    job()
            self.assertEqual(dest.read_bytes(), b"original")

    def test_native_concurrent_calls_have_independent_snapshots(self):
        cli = Native([parse("return a").ptah()])
        self.addCleanup(cli.close)
        gate = threading.Barrier(2)
        def fake_run(cmd, **kwargs):
            gate.wait(timeout=5)
            line = next(s for s in Path(cmd[-1]).read_text(encoding="ascii").splitlines()
                        if s.startswith("obs arga "))
            value = int(line.split()[-1])
            return SimpleNamespace(returncode=0, stderr="", stdout=json.dumps(
                dict(verdict="verified", receipt="fixture", type="i64", value=value)))
        with patch.dict(os.environ, {"PTAH": "mock-ptah"}), patch("lang20.native.subprocess.run", side_effect=fake_run):
            with ThreadPoolExecutor(max_workers=2) as pool:
                values = list(pool.map(lambda x: cli.run(0, [x,0,0,0])["value"], (17, 39)))
        self.assertEqual(values, [17, 39])


if __name__ == "__main__":
    unittest.main()
