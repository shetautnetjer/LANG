"""Native Ptah CLI adapter for trusted benchmark programs, with no result cache."""

import hashlib
import json
import re
import os
import subprocess
import tempfile
from pathlib import Path

from .dialect import checked, snapshot


def validate_record(record, program_digest, returncode=None):
    keys = {"claim", "verdict", "reason", "receipt", "program_sha256", "type", "value"}
    if (type(record) is not dict or set(record) != keys or
            any(type(record[k]) is not str for k in keys - {"value"}) or
            record["program_sha256"] != program_digest or record["type"] != "i64"):
        raise ValueError("invalid native record")
    if record["verdict"] == "verified":
        if returncode not in (None, 0) or not re.fullmatch(r"[0-9a-f]{64}", record["receipt"]):
            raise ValueError("unverified native result")
        checked(record["value"])
    elif record["verdict"] == "deferred":
        if returncode not in (None, 2) or record["receipt"] != "" or record["value"] is not None:
            raise ValueError("invalid deferral")
    else:
        raise ValueError("unknown native verdict")
    return record


class Native:
    def __init__(self, programs):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.files = []
        self.digests = []
        for i, pg in enumerate(programs):
            path = self.root / f"{i}.ptah"
            path.write_text(pg, encoding="ascii")
            self.files.append(path)
            self.digests.append(hashlib.sha256(path.read_bytes()).hexdigest())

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
        return validate_record(json.loads(proc.stdout), self.digests[i], proc.returncode)
