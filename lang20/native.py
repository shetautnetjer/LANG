"""Native Ptah CLI adapter for trusted benchmark programs, with no result cache."""

import json
import os
import subprocess
import tempfile
from pathlib import Path

from .dialect import snapshot


class Native:
    def __init__(self, programs):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.files = []
        for i, pg in enumerate(programs):
            path = self.root / f"{i}.ptah"
            path.write_text(pg, encoding="ascii")
            self.files.append(path)

    def close(self):
        self.tmp.cleanup()

    def run(self, i, args, revision=2):
        if type(i) is not int or not 0 <= i < len(self.files):
            raise ValueError("invalid task index")
        with tempfile.TemporaryDirectory(dir=self.root) as tmp:
            inputs = Path(tmp) / "case"
            inputs.write_text(snapshot(args, revision), encoding="ascii")
            proc = subprocess.run([os.environ["PTAH"], "--run", self.files[i], inputs],
                                  capture_output=True, text=True, timeout=5)
        if proc.returncode not in (0, 2):
            raise RuntimeError((i, proc.stderr, proc.stdout))
        record = json.loads(proc.stdout)
        if proc.returncode == 0:
            if (record["verdict"] != "verified" or not record["receipt"]
                    or record["type"] != "i64" or type(record["value"]) is not int):
                raise ValueError("unverified native result")
        elif (record["verdict"] != "deferred" or record.get("receipt")
              or record["value"] is not None):
            raise ValueError("invalid deferral")
        return record
