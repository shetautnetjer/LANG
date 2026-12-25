"""Fail closed on malformed requests, collisions and stalled responses."""
import hashlib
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

from .worker_io import exchange_record, finish_worker
from .dialect import parse
from .native import Native, validate_record
from .score import score
from .warm import checked_programs, probe
from .bench import IDS, native_programs, prepare, read_pinned_json


class WorkerSafety(unittest.TestCase):
    def test_bad_indices_and_malformed_requests(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "programs.json"
            path.write_text(json.dumps(["return a", "return b"]), encoding="utf-8")
            for packet in ("-1 1 2 3 4\n", "2 1 2 3 4\n", "0 1 2 3\n", "not a request\n", "\n", "0-1+2-3+4\n", "0 1_2 3 4 5\n", "0 +1 2 3 4\n", "0 01 2 3 4\n", "0 -0 2 3 4\n", "0 ١ 2 3 4\n", "0 1\x1c2 3 4\n", "0 1\x1d2 3 4\n", "0 1\x1e2 3 4\n", "0 1\x1f2 3 4\n", "0 1\v2 3 4\n", "0 1\f2 3 4\n", "0 1\r2 3 4\n", "0 1 2 3 4"):
                with self.subTest(packet=packet):
                    r = subprocess.run([sys.executable, "-m", "lang20.serve", "host", path],
                                       input=packet, capture_output=True, text=True, timeout=5)
                    self.assertNotEqual(r.returncode, 0)
                    self.assertEqual(r.stdout, "")
            r = subprocess.run([sys.executable, "-m", "lang20.serve", "host", path],
                               input="0 1 2 3 4\n", capture_output=True, text=True, check=True, timeout=5)
            self.assertEqual(r.stdout, "1\n")

    def test_generated_python_worker_rejects_negative_and_partial_indices(self):
        with tempfile.TemporaryDirectory() as tmp:
            cmd = prepare("python", ["return a"]*12, Path(tmp)/"python")
            for data in ("-1 1 2 3 4\n", "0 1 2\n0 3 4 5 6\n", "0 1 2 3 9223372036854775808\n", "0-1+2-3+4\n", "0 1_2 3 4 5\n", "0 +1 2 3 4\n", "0 01 2 3 4\n", "0 -0 2 3 4\n", "0 ١ 2 3 4\n", "0 1\x1c2 3 4\n", "0 1\x1d2 3 4\n", "0 1\x1e2 3 4\n", "0 1\x1f2 3 4\n", "0 1\v2 3 4\n", "0 1\f2 3 4\n", "0 1\r2 3 4\n", "0 1 2 3 4"):
                with self.subTest(data=data):
                    result = subprocess.run(cmd, input=data, text=True, capture_output=True, timeout=5)
                    self.assertNotEqual(result.returncode, 0)
                    self.assertEqual(result.stdout, "")

    @unittest.skipUnless(os.environ.get("SDK") and os.environ.get("SDK_BUILD"), "native build required")
    def test_generated_cpp_workers_reject_cross_line_packets(self):
        with tempfile.TemporaryDirectory() as tmp:
            for arm in ("cpp", "sdk"):
                cmd = prepare(arm, ["return a;"]*12, Path(tmp)/arm)
                for data in ("-1 1 2 3 4\n", "0 1 2\n0 3 4 5 6\n", "0 1 2 3\n", "0-1+2-3+4\n", "0 1_2 3 4 5\n", "0 +1 2 3 4\n", "0 01 2 3 4\n", "0 -0 2 3 4\n", "0 ١ 2 3 4\n", "0 1\x1c2 3 4\n", "0 1\x1d2 3 4\n", "0 1\x1e2 3 4\n", "0 1\x1f2 3 4\n", "0 1\v2 3 4\n", "0 1\f2 3 4\n", "0 1\r2 3 4\n", "0 1 2 3 4"):
                    with self.subTest(arm=arm, data=data):
                        result = subprocess.run(cmd, input=data, text=True, capture_output=True, timeout=5)
                        self.assertNotEqual(result.returncode, 0)
                        self.assertEqual(result.stdout, "")

    def test_delayed_surplus_response_rejected_at_finish(self):
        code = "import sys,time; sys.stdin.readline(); print('1',flush=True); sys.stdin.readline(); print('2',flush=True); time.sleep(.1); print('3',flush=True)"
        with subprocess.Popen([sys.executable, "-c", code], stdin=subprocess.PIPE, stdout=subprocess.PIPE) as proc:
            self.assertEqual(exchange_record(proc, b"first\n")[0], 1)
            self.assertEqual(exchange_record(proc, b"second\n")[0], 2)
            with self.assertRaisesRegex(ValueError, "additional"):
                finish_worker(proc)
            self.assertIsNotNone(proc.poll())

    def test_pinned_json_hashes_the_bytes_it_consumes(self):
        first = b'{"value":1}'
        path = SimpleNamespace(name="prediction", read_bytes=lambda: first)
        self.assertEqual(read_pinned_json(path, hashlib.sha256(first).hexdigest()), {"value": 1})
        with self.assertRaises(ValueError):
            read_pinned_json(path, "0"*64)

    def test_native_record_types_and_receipts(self):
        digest = "b"*64
        good = dict(claim="x", reason="match", verdict="verified", receipt="a"*64,
                    type="i64", value=1, program_sha256=digest)
        self.assertEqual(validate_record(good, digest, 0), good)
        for changes in ({"value":True}, {"value":1.0}, {"value":2**63}, {"receipt":"x"},
                        {"receipt":True}, {"program_sha256":"c"*64}, {"type":"bool"}):
            with self.subTest(changes=changes), self.assertRaises((ValueError, OverflowError)):
                validate_record(dict(good, **changes), digest)
        deferred = dict(good, verdict="deferred", receipt="", value=None)
        self.assertEqual(validate_record(deferred, digest, 2), deferred)
        with self.assertRaises(ValueError):
            validate_record(dict(deferred, receipt=False), digest)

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
            for packet in ("-1 1 2 3 4\n", "0 1 2 3\n", "0 1 2 3 4 extra\n", "0 1 2 3 4\n-", "0-1+2-3+4\n", "0 1_2 3 4 5\n", "0 +1 2 3 4\n", "0 01 2 3 4\n", "0 -0 2 3 4\n", "0 ١ 2 3 4\n", "0 1\x1c2 3 4\n", "0 1\x1d2 3 4\n", "0 1\x1e2 3 4\n", "0 1\x1f2 3 4\n", "0 1\v2 3 4\n", "0 1\f2 3 4\n", "0 1\r2 3 4\n", "0 1 2 3 4"):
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
                dict(claim="fixture", reason="match", verdict="verified", receipt="a"*64, type="i64", value=value, program_sha256=hashlib.sha256(Path(cmd[-2]).read_bytes()).hexdigest())))
        with patch.dict(os.environ, {"PTAH": "mock-ptah"}), patch("lang20.native.subprocess.run", side_effect=fake_run):
            with ThreadPoolExecutor(max_workers=2) as pool:
                values = list(pool.map(lambda x: cli.run(0, [x,0,0,0])["value"], (17, 39)))
        self.assertEqual(values, [17, 39])


if __name__ == "__main__":
    unittest.main()
