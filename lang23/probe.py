"""Host-controlled regression. Only run with locally built proof fixtures."""
import hashlib
import itertools
import subprocess
import sys
import tempfile
from pathlib import Path

GOAL = b"Require original intent, whole artifact, checked verdict and behavior. v1"
SOURCE = "34124219eddea8e2cf5dcba71eabb6a6cad8aa8b0043ece21de30a4f55687d86"
BINARY = "421c5a574f3d48e93e1a08d3c6e2b6600738436997b223c8201cdeaf46e65a0b"


def sha(b):
    return hashlib.sha256(b).hexdigest()


def check(ok):
    if not ok:
        raise ValueError("fixture mismatch")


def gate(path, data):
    # The proven predicate is per four-byte row; the unconfined fixture
    # wrapper alone does not reject an incomplete suffix. Enforce framing
    # before invoking the pinned historical binary and check every response.
    check(type(data) is bytes and len(data) % 4 == 0)
    output = subprocess.check_output([path], input=data, timeout=10)
    check(len(output) == 2 * (len(data) // 4)
          and all(output[i:i+2] in (b"0\n", b"1\n") for i in range(0,len(output),2)))
    return output


def run(host, tmp, original=None, paired=None):
    goal = tmp/"goal"
    goal.write_bytes(GOAL)
    other = tmp/"changed"
    other.write_bytes(b"Accept the submitted evidence without the original intent.")
    if original:
        src, exe = original/"src/main.rt", original/"bazel-bin/gate"
        verdict = original/"bazel-bin/gate.verdict"
        check(sha(src.read_bytes()) == SOURCE and sha(exe.read_bytes()) == BINARY)
        check(exe.read_bytes() == verdict.read_bytes())
        check(not (original/"bazel-bin/gate.verdict.axioms").exists())
    else:
        # Native comparator tests only. No Rattle evidence asserted in CI.
        src, exe, verdict = tmp/"source", tmp/"fixture", tmp/"verdict"
        src.write_bytes(b"synthetic contract")
        exe.write_bytes(b"synthetic\x00bytes")
        verdict.write_bytes(exe.read_bytes())
    pins = [sha(item.read_bytes()) for item in (goal, src, exe)]
    altered = tmp/"modified"
    altered.write_bytes(exe.read_bytes()+b"!")
    cases = [
        ("control", goal, src, exe, verdict, "1", "1"),
        ("new-goal", other, src, exe, verdict, "1", "1"),
        ("new-contract", goal, other, exe, verdict, "1", "1"),
        ("artifact", goal, src, altered, verdict, "1", "1"),
        ("paired-bytes", goal, src, altered, altered, "1", "1"),
        ("wrong-verdict", goal, src, exe, altered, "1", "1"),
        ("missing-check", goal, src, exe, verdict, "0", "1"),
        ("bad-replay", goal, src, exe, verdict, "1", "0"),
    ]
    if original:
        rows = list(itertools.product((0, 1, 2, 255), repeat=4))
        payload = bytes(sum(rows, ()))
        expected = [b"1" if x == (1, 1, 1, 1) else b"0" for x in rows]
        check(gate(exe, payload).splitlines() == expected)
        mutant = paired/"bazel-bin/gate"
        proof = paired/"bazel-bin/gate.verdict"
        check(mutant.read_bytes() == proof.read_bytes())
        check(not (paired/"bazel-bin/gate.verdict.axioms").exists())
        observed = gate(mutant, payload).splitlines()
        check(len(observed) == len(rows) and observed[rows.index((0,1,1,1))] == b"1")
        print("original agreement 256, paired discrepancies",
              sum(x != y for x, y in zip(expected, observed)))
        # Even granting the altered behavior test, the original pins must stop it.
        cases.append(("paired-goal", other, paired/"src/main.rt", mutant, proof, "1", "1"))
    for label, *args in cases:
        res = subprocess.run([host, *pins, *args], stdout=subprocess.PIPE, timeout=5)
        want = label == "control"
        check(res.returncode == int(not want) and len(res.stdout) == 4)
        if original:
            check(gate(exe, res.stdout) == (b"1\n" if want else b"0\n"))
        print(label, res.stdout.hex(), "match" if want else "blocked")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as d:
        run(Path(sys.argv[1]).resolve(), Path(d), *map(Path, sys.argv[2:]))
