"""Exercise the persisted planner with isolated copies of completed receipts."""
from pathlib import Path
import json
import sqlite3
import subprocess
import sys
import tempfile


def main(binary, original):
    trials = [
        ("unchanged", "SELECT 1", "complete"),
        ("missing", "DELETE FROM runs WHERE job='sdk'", "missing prerequisite evidence"),
        ("damaged", "UPDATE runs SET output=X'00' WHERE job='audit'", "Invalid evidence record"),
        ("failed", "UPDATE runs SET code=1 WHERE job='ranking'", "conflict"),
        ("stale", "UPDATE runs SET rev='old'", "paused"),
    ]
    result = {}
    with tempfile.TemporaryDirectory() as tmp:
        for key, statement, expected in trials:
            target = Path(tmp) / key
            with sqlite3.connect(original) as src, sqlite3.connect(target) as db:
                src.backup(db)
                db.execute(statement)
            db.close()
            src.close()
            proc = subprocess.run([sys.executable, "cycle.py", binary, target, "--one-wave"],
                                  capture_output=True, text=True, timeout=45)
            if key in ("damaged", "missing"):
                assert proc.returncode != 0 and expected in proc.stderr and not proc.stdout
            else:
                r = json.loads(proc.stdout)
                assert proc.returncode == int(key == "failed") and r["status"] == expected
                assert r["waves"] == ([["harness", "sdk"]] if key == "stale" else [])
            result[key] = expected
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    if not __debug__:
        sys.exit("Assertions required")
    main(*sys.argv[1:])
