"""Ptah contract-3 audit. Callers provide a separately reconstructed binding."""

import hashlib
import json
import os
import subprocess
import tempfile
from pathlib import Path


def sha(data):
    return hashlib.sha256(data).hexdigest()


def pack(value):
    return sha(json.dumps(value, sort_keys=True, separators=(",", ":")).encode())


def filehash(name):
    return sha(Path(name).read_bytes())


PROGRAM = """ptah 1
observe decision i64 candidate audit run result
observe expected i64 reference audit oracle result
verify same = decision == expected
yield decision after same
"""
POLICY = """output decision i64
derive decision i64 candidate audit run result copy
require_equal decision matched i64 candidate audit run result reference audit oracle result
require_equal decision bound text evidence audit run digest baseline audit oracle digest
require decision inert bool effects audit host noauth true
"""


def ptah(decision, expected, binding, pinned, stale=False, action=False):
    records = []
    for name, source, key, kind, val in (
        ("candidate", "run", "result", "i64", int(decision)),
        ("reference", "oracle", "result", "i64", int(expected)),
        ("evidence", "run", "digest", "text", "s:" + binding),
        ("baseline", "oracle", "digest", "text", "s:" + pinned),
        ("effects", "host", "noauth", "bool", str(not action).lower()),
    ):
        epoch = 1 if stale and name == "candidate" else 2
        records += [
            f"head {name} audit {source} 2",
            f"obs {name} audit {source} {key} {epoch} direct settled {kind} {val}",
        ]
    members = "".join(f"member r{i} {sha(v.encode())}\n" for i, v in enumerate(records))
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "audit.ptah").write_text(PROGRAM)
        (root / "input").write_text(
            "".join(f"record r{i} {v}\n" for i, v in enumerate(records))
        )
        (root / "policy").write_text(
            "contract 3\ncoverage 2\nauthority replay\nauthority reference\ndependency schema 1\n"
            + members
            + POLICY
        )
        for owner in ("replay", "reference"):
            (root / (owner + ".inventory")).write_text(
                f"inventory {owner} 2\ndependency schema 1\n" + members
            )
        r = subprocess.run(
            [
                os.environ["PTAH"],
                "--run",
                "audit.ptah",
                "input",
                "--contract",
                "policy",
                "--inventories",
                ".",
                "--workers",
                "1",
            ],
            cwd=tmp,
            check=False,
            capture_output=True,
            text=True,
            timeout=5,
        )
        if r.returncode not in (0, 2):
            raise RuntimeError((r.stdout, r.stderr))
        record = json.loads(r.stdout)
        if r.returncode == 0:
            if (
                record["verdict"] != "verified"
                or record["value"] != int(decision)
                or not record["receipt"]
            ):
                raise ValueError(record)
        elif record["value"] is not None or record.get("receipt"):
            raise ValueError(record)
        return record


def controls():
    binding = pack("v1")
    rows = [
        ptah(1, 1, binding, binding),
        ptah(1, 0, binding, binding),
        ptah(1, 1, binding, pack("v2")),
        ptah(1, 1, binding, binding, stale=True),
        ptah(1, 1, binding, binding, action=True),
    ]
    expected = [True, False, False, False, False]
    if [bool(r.get("receipt")) for r in rows] != expected:
        raise ValueError("Ptah control mismatch")
    return rows


if __name__ == "__main__":
    print(controls())
