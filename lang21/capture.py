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


def validate_commit(repo, rev):
    object_format = git(repo, "rev-parse", "--show-object-format").strip()
    size = {b"sha1": 40, b"sha256": 64}.get(object_format)
    if size is None or not re.fullmatch(r"[0-9a-f]{%d}" % size, rev):
        raise ValueError("expected full commit")
    if git(repo, "cat-file", "-t", rev).strip() != b"commit":
        raise ValueError("expected commit object")


def capture(repo, rev):
    validate_commit(repo, rev)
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
        stop = position + int(size)
        if stop >= len(batch) or batch[stop:stop+1] != b"\n":
            raise ValueError("truncated blob")
        blobs[path] = batch[position:stop]
        position = stop + 1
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
        # Normalize only the lexical scan; the source digest retains raw bytes.
        logical = data.replace(b"\r\n", b"\n").replace(b"\r", b"\n")
        for quote, text in INCLUDE.findall(logical):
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
    """Compare flat closures by forward traversal, independent of Ptah."""
    changed = {k for k in a.keys() | b.keys()
               if k not in a or k not in b or a[k] != b[k]}
    if not changed:
        return set()

    # Until the first changed record, all edges are identical on both
    # sides. Treat those first differences as terminals, including additions
    # and removals. A reader is affected iff it can reach such a terminal.
    # Iterative Tarjan visits each unchanged record once. Components finish
    # dependencies first, so a shared cycle gets one definitive answer.
    affected = set(changed)
    index, low = {}, {}
    active, stack = set(), []

    def enter(node):
        index[node] = low[node] = len(index)
        active.add(node)
        stack.append(node)
        return node, iter(a[node][1])

    for root in a:
        if root in changed or root in index:
            continue
        frames = [enter(root)]
        while frames:
            node, edges = frames[-1]
            for dep in edges:
                if dep in changed:
                    continue
                if dep not in index:
                    frames.append(enter(dep))
                    break
                if dep in active:
                    low[node] = min(low[node], index[dep])
            else:
                frames.pop()
                if frames:
                    parent = frames[-1][0]
                    low[parent] = min(low[parent], low[node])
                if low[node] == index[node]:
                    component = []
                    while True:
                        member = stack.pop()
                        active.remove(member)
                        component.append(member)
                        if member == node:
                            break
                    if any(dep in affected for k in component for dep in a[k][1]):
                        affected.update(component)
    return affected
