"""Git fixture capture and Linux compiler discovery. No build scripts or linking."""
import json
import os
import posixpath
import re
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

from lang21.capture import digest, git, name, validate_commit

SIMPLE = re.compile(r"[A-Za-z0-9_+.][A-Za-z0-9_+./-]*")
ENV = {"PATH": "/usr/bin", "LC_ALL": "C", "SOURCE_DATE_EPOCH": "1000000000"}


def require(ok, why):
    if not ok:
        raise ValueError(why)


def encoded(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":")).encode()


def safe(path):
    return not path.startswith("/") and not set(path.split("/")) & {"", ".", "..", ".git"}


def blobs(repo, rev):
    validate_commit(repo, rev)
    files = {}
    size = 0
    for item in git(repo, "ls-tree", "-rlz", rev).split(b"\0"):
        if not item:
            continue
        meta, raw = item.split(b"\t", 1)
        mode, kind, oid, length = meta.split()
        if mode not in (b"100644", b"100755") or kind != b"blob":
            continue
        size += int(length)
        path = raw.decode("utf-8", "surrogateescape")
        require(safe(path), "non-canonical git entry")
        files[path] = oid
    require(0 < len(files) <= 12000 and size <= 128 * 1024**2, "tree budget")
    data = git(repo, "cat-file", "--batch", data=b"".join(x+b"\n" for x in files.values()))
    out = {}
    pos = 0
    for path, expected in files.items():
        end = data.index(b"\n", pos)
        oid, kind, length = data[pos:end].split()
        require(oid == expected and kind == b"blob", "wrong object")
        pos = end+1
        out[path] = data[pos:pos+int(length)]
        pos += int(length)
        require(data[pos:pos+1] == b"\n", "broken batch")
        pos += 1
    require(pos == len(data), "trailing batch bytes")
    return out


def validate(units, flags):
    require(0 < len(units) <= 256 and len(set(units)) == len(units), "units")
    for unit in units:
        require(SIMPLE.fullmatch(unit) and safe(unit) and unit.endswith((".c", ".cc", ".cpp")),
                "unsupported unit")
    for flag in flags:
        require(flag.startswith("-I") and SIMPLE.fullmatch(flag[2:])
                and ".." not in flag[2:].split("/"), "use only relative -I paths")


def compiler(unit):
    return "/usr/bin/gcc" if unit.endswith(".c") else "/usr/bin/g++"


def parse_depfile(data, unit):
    # Restricted Make grammar, reject escaping and extra rules.
    require(data.isascii(), "non-ASCII dependency rule")
    rule = data.decode("ascii").replace("\\\n", " ")
    if rule.endswith("\n"):
        rule = rule[:-1]
    rule = rule.strip(" \t")
    require(rule.startswith("obj: ") and all(ord(c)>=32 or c=="\t" for c in rule),
            "expected one dependency rule")
    deps = set()
    for token in re.split(r"[ \t]+", rule[5:].strip(" \t")):
        require(SIMPLE.fullmatch(token.lstrip("/")) and not token.startswith("//"),
                "unsupported dependency spelling")
        path = posixpath.normpath(posixpath.join("/src", token))
        require(path.startswith(("/src/", "/usr/")), "outside dependency roots")
        deps.add(path)
    require("/src/" + unit in deps, "unit missing from rule")
    return sorted(deps)


def loader_link(path, fallback):
    # Match the trusted host's merged-/usr loader layout inside the sandbox;
    # do not bind extra host directories or silently broaden isolation.
    source = Path(path) if Path(path).exists() else Path(fallback)
    target = source.resolve()
    require(target.is_relative_to("/usr"), "unsupported loader layout")
    return str(target).lstrip("/")


def preprocess(root, unit, flags, *, projected=False, trusted_fixture=False):
    # Only self-authored synthetic test strings may use the CI fixture path.
    command = [compiler(unit), *flags]
    command += ["-E", "-P"] if projected else ["-M", "-MT", "obj", "-MF", "-"]
    command += [unit]
    if not trusted_fixture:
        command = [
            "/usr/bin/bwrap", "--unshare-all", "--die-with-parent", "--new-session",
            "--ro-bind", "/usr", "/usr", "--symlink", loader_link("/lib", "/usr/lib"), "/lib",
            "--symlink", loader_link("/lib64", "/usr/lib64" if Path("/usr/lib64").exists() else "/usr/lib"),
            "/lib64", "--ro-bind", str(root), "/src",
            "--chdir", "/src", "--dev", "/dev", "--tmpfs", "/tmp",
            "/usr/bin/prlimit", "--as=805306368", "--cpu=8", "--", *command,
        ]
    return subprocess.run(command, cwd=root, env=ENV, stdin=subprocess.DEVNULL,
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=True,
                          timeout=15).stdout


def write_tree(root, files):
    for path, blob in files.items():
        require(safe(path), "bad fixture path")
        target = root / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(blob)
        os.utime(target, (1000000000, 1000000000))


def capture(files, units, flags, toolchain, old=None, *, trusted_fixture=False):
    """Caller pins a stable toolchain image. Rediscover on membership drift."""
    validate(units, flags)
    require(all(u in files for u in units) and re.fullmatch("[0-9a-f]{64}", toolchain),
            "unit missing or toolchain pin absent")
    compilers = {compiler(u) for u in units}
    ctx = digest(encoded(["linux-gcc-1", ENV, toolchain, flags, trusted_fixture,
                          {c: digest(Path(c).read_bytes()) for c in compilers}]))
    names = digest(encoded(sorted(files)))
    prior = old if old and old["ctx"] == ctx and old["names"] == names else None
    hashes = {}

    def observe(path):
        if path not in hashes:
            if path.startswith("/src/"):
                buf = files[path[5:]]
            else:
                require(path.startswith("/usr/") and Path(path).resolve().is_relative_to("/usr"),
                        "external path")
                buf = Path(path).read_bytes()
            hashes[path] = digest(buf)
        return hashes[path]

    deps = {}
    pending = []
    for u in units:
        reads = prior["deps"].get(u) if prior else None
        if reads and all(observe(k) == prior["hashes"][k] for k in reads):
            deps[u] = reads
        else:
            pending.append(u)
    if pending:
        with TemporaryDirectory() as tmp:
            write_tree(Path(tmp), files)
            for u in pending:
                output = preprocess(Path(tmp), u, flags, trusted_fixture=trusted_fixture)
                deps[u] = parse_depfile(output, u)
    paths = set().union(*deps.values())
    current = {p: observe(p) for p in sorted(paths)}
    graph = {name(p): (h, ()) for p, h in current.items()}
    require(len(graph) == len(paths), "path identifier collision")
    for u in units:
        graph["u"+name(u)] = (ctx, tuple(sorted(name(p) for p in deps[u])))
    return graph, dict(ctx=ctx, names=names, hashes=current, deps=deps), len(pending)
