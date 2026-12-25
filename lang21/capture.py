"""Offline C/C++ include approximation. Read committed Git blobs, never checkout code."""

import hashlib
import posixpath
import re
import subprocess
from collections import defaultdict
from pathlib import PurePosixPath

INCLUDE = re.compile(rb'(?m)^[ \t]*#[ \t]*include[ \t]*([<"])([^">\r\n]+)[">]')
EXT = set(".c .cc .cpp .cxx .h .hh .hpp .hxx .ipp .inl .inc .tcc".split())


def digest(data):
    return hashlib.sha256(data).hexdigest()


def name(path):
    return "f" + digest(path.encode("utf-8", "surrogateescape"))[:16]


def git(repo, *args, data=None):
    return subprocess.run(["git", "-C", str(repo), "--no-replace-objects", *args],
                          input=data, stdout=subprocess.PIPE, check=True, timeout=60).stdout


def capture(repo, rev):
    if not re.fullmatch("[0-9a-f]{40}", rev):
        raise ValueError("expected full commit")
    files = {}
    for line in git(repo, "ls-tree", "-rz", rev).split(b"\0"):
        if not line:
            continue
        meta, raw = line.split(b"\t", 1)
        mode, kind, oid = meta.split()
        path = raw.decode("utf-8", "surrogateescape")
        if (kind == b"blob" and mode in (b"100644", b"100755")
                and PurePosixPath(path).suffix.lower() in EXT):
            files[path] = oid
    if not files or len(files) > 5000:
        raise ValueError("empty or oversized sample")
    batch = git(repo, "cat-file", "--batch", data=b"".join(x+b"\n" for x in files.values()))
    blobs, position = {}, 0
    for path, expected in files.items():
        end = batch.index(b"\n", position)
        oid, kind, size = batch[position:end].split()
        position = end + 1
        if oid != expected or kind != b"blob":
            raise ValueError("blob identity")
        blobs[path] = batch[position:position+int(size)]
        position += int(size) + 1
    if position != len(batch):
        raise ValueError("trailing input")
    return scan(blobs)


def scan(files):
    suffixes = defaultdict(set)
    for path in files:
        parts = path.split("/")
        for i in range(len(parts)):
            suffixes["/".join(parts[i:])].add(path)
    graph = {}
    stats = {"unresolved": 0, "ambiguous": 0, "resolved": 0}
    for path, data in files.items():
        reads = set()
        for quote, text in INCLUDE.findall(data):
            include = text.decode("utf-8", "surrogateescape")
            relative = posixpath.normpath(posixpath.join(posixpath.dirname(path), include))
            if quote == b'"' and relative in files:
                matches = {relative}
            else:
                matches = suffixes.get(posixpath.normpath(include), set())
            if not matches:
                stats["unresolved"] += 1
            else:
                stats["ambiguous" if len(matches) > 1 else "resolved"] += 1
                reads.update(name(x) for x in matches)
        graph[name(path)] = (digest(data), tuple(sorted(reads)))
    if len(graph) != len(files):
        raise ValueError("identifier collision")
    return graph, stats


def closure(graph, key):
    # Full reference per root, independent of reverse invalidation.
    seen, pending = set(), [key]
    while pending:
        current = pending.pop()
        if current not in seen:
            seen.add(current)
            pending.extend(graph[current][1])
    return {k: graph[k] for k in seen}


def oracle(a, b):
    changed = set(a) ^ set(b)
    for k in a.keys() & b.keys():
        if closure(a, k) != closure(b, k):
            changed.add(k)
    return changed
