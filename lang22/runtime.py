"""One invocation per Git revision. Trust pins arrive from outside the cache."""
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

from lang21.compare import packet
from .capture import blobs, capture, digest, encoded, require

LIMIT = 192 * 1024**2


def read_pin(directory, pin):
    require(re.fullmatch("[a-f0-9]{64}", pin), "bad snapshot pin")
    with (directory / pin).open("rb") as stream:
        data = stream.read(LIMIT + 1)
    require(len(data) <= LIMIT and digest(data) == pin, "checkpoint mismatch")
    return json.loads(data)


def save(directory, state):
    # Immutable generations. Old pins survive interruption or partial writes.
    data = encoded(state)
    require(len(data) <= LIMIT, "checkpoint budget")
    pin = digest(data)
    with tempfile.NamedTemporaryFile(dir=directory, delete=False) as f:
        tmp = Path(f.name)
        try:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
            try:
                os.link(tmp, directory / pin)
            except FileExistsError:
                read_pin(directory, pin)
        finally:
            tmp.unlink()
    fd = os.open(directory, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)
    return pin


def native(binary, scope, epoch, graph, old):
    prior = old["ptah"].encode() if old else b""
    pin = old["digest"] if old else "-"
    wire = str(len(prior)).encode()+b"\n"+prior+packet(epoch, graph).encode()
    output = subprocess.run([binary, scope, pin], input=wire, stdout=subprocess.PIPE,
                            timeout=30, check=True).stdout
    header, body = output.split(b"\n", 1)
    n, coverage, size = header.decode().split()
    frame, saved = body[:int(size)], body[int(size):]
    require(saved and frame.endswith(b"end\n"), "incomplete revision")
    return frame.decode(), saved, int(n), coverage


def mirror(binary, scope, ids, frames):
    wire = (f"{scope} {len(ids)}\n" + "".join(x+"\n" for x in sorted(ids))).encode("ascii")
    for epoch, root, frame in frames:
        payload = frame.encode("ascii")
        wire += f"{epoch} {root} {len(payload)}\n".encode("ascii") + payload
    results = subprocess.run([binary], input=wire, stdout=subprocess.PIPE,
                             timeout=30, check=True).stdout.decode("ascii").splitlines()
    require(len(results) == len(frames) and all(x.split()[:1] == ["ok"] for x in results),
            "SDK refused")
    return results[-1].split()[1:]


def materialize(scope, epoch, root, prior, frame):
    table = {}
    for text in (prior, frame):
        for row in text.splitlines()[1:-1]:
            op, key, *rest = row.split()
            if op == "drop":
                del table[key]
            else:
                table[key] = rest[0]
    entries = "".join(f"put {k} {v}\n" for k, v in sorted(table.items()))
    return f"ptah33 {scope} {epoch} - {root} {len(table)}\n{entries}end\n"


def step(repo, rev, units, flags, toolchain, binaries, store, scope, epoch,
         trusted_root, previous=None, parent=None):
    prior = read_pin(store, previous) if previous else None
    if previous is not None:
        require(prior and prior["schema"] == 1 and prior["scope"] == scope and
                prior["commit"] == parent and prior["epoch"]+1 == epoch, "wrong parent")
    graph, cache, scans = capture(blobs(repo, rev), units, flags, toolchain,
                                  prior["cache"] if prior else None)
    frame, saved, count, coverage = native(binaries / "restart", scope, epoch, graph, prior)
    frames = []
    if prior:
        frames.append((prior["epoch"], prior["root"], prior["full"]))
    frames.append((epoch, trusted_root, frame))
    ids = set(graph)
    if prior:
        ids.update(row.split()[1] for row in prior["full"].splitlines()[1:-1])
    changed = mirror(binaries / "consumer21", scope, ids, frames)
    full = materialize(scope, epoch, trusted_root, prior["full"] if prior else "", frame)
    state = dict(schema=1, scope=scope, epoch=epoch, commit=rev, cache=cache,
                 ptah=saved.decode(), digest=digest(saved), full=full, root=trusted_root)
    pin = save(store, state)
    return dict(pin=pin, changed=changed, frame=frame, coverage=coverage, scans=scans,
                evaluated=count)


if __name__ == "__main__":
    request = json.load(sys.stdin)
    for field in ("repo", "binaries", "store"):
        request[field] = Path(request[field])
    print(json.dumps(step(**request)))
