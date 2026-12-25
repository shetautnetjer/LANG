"""Guard immutable experimental outputs and text-only holdout inputs."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import patch

from .publication import write_json_once
from .blind import lock
from .followup import lock as followup


class Publication(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.root = Path(self.dir.name)
        self.prompts = self.root / "prompts.json"
        self.prompts.write_text('["caf\u00e9 unique fixture"]', encoding="utf-8")
        (self.root / "freeze.json").write_text("{}", encoding="utf-8")
        self.dest = self.root / "picks.json"

    def test_failed_json_write_leaves_no_committed_output(self):
        def fail(obj, out, **kwargs):
            out.write("{")
            raise OSError("synthetic write failure")
        with patch("lang19.blind.corpus", return_value=[]), patch("lang19.blind.predict", return_value=[{}]):
            with patch("json.dump", side_effect=fail), self.assertRaises(OSError):
                lock(self.root, self.prompts, self.dest)
            self.assertFalse(self.dest.exists())
            self.assertEqual(set(p.name for p in self.root.iterdir()), {"prompts.json", "freeze.json"})
            lock(self.root, self.prompts, self.dest)
            original = self.dest.read_bytes()
            with self.assertRaises(FileExistsError):
                lock(self.root, self.prompts, self.dest)
            self.assertEqual(self.dest.read_bytes(), original)

    def test_concurrent_writers_never_replace_winner(self):
        def publish(i):
            try:
                write_json_once(self.dest, {"writer": i})
                return True
            except FileExistsError:
                return False
        with ThreadPoolExecutor(max_workers=4) as pool:
            accepted = list(pool.map(publish, range(8)))
        self.assertEqual(sum(accepted), 1)
        self.assertEqual(json.loads(self.dest.read_text(encoding="utf-8")), {"writer": accepted.index(True)})
        self.assertEqual(set(p.name for p in self.root.iterdir()), {"freeze.json", "prompts.json", "picks.json"})

    def test_utf8_in_ascii_locale(self):
        program = """
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import patch
from lang19.blind import lock
import sys
p = Path(sys.argv[1])
with patch('lang19.blind.corpus', return_value=[]), patch('lang19.blind.predict', return_value=[{}]):
    lock(p, p/'prompts.json', p/'picks.json')
"""
        env = dict(os.environ, LC_ALL="C", PYTHONUTF8="0", PYTHONCOERCECLOCALE="0")
        out = subprocess.run([sys.executable, "-c", program, str(self.root)], env=env, capture_output=True)
        self.assertEqual(out.returncode, 0, out.stderr.decode("ascii", errors="replace"))
        self.assertTrue(self.dest.exists())

    def test_matching_prompt_token_sets_are_rejected(self):
        self.prompts.write_text('["fresh words"]', encoding="utf-8")
        with patch("lang19.blind.corpus", return_value=[("words fresh", "weighted")]):
            with self.assertRaisesRegex(ValueError, "overlapping"):
                lock(self.root, self.prompts, self.dest)
        pilot = self.root / "pilot.json"
        pilot.write_text('["words fresh"]', encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "overlap"):
            followup(self.root, pilot)


if __name__ == "__main__":
    unittest.main()
