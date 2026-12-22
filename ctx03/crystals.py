"""CPU experiments. Run after check.sh, with --measure for optional tokenization."""

import gzip, hashlib, json, random, re, subprocess as sp, sys, tempfile
from pathlib import Path
from trial import dataset, packet

root = Path(__file__).resolve().parents[1]


def digest(s):
    return hashlib.sha256(s.encode()).hexdigest()


def extract(text, scope, revision):
    patterns = {
        "T": r"Current (\d+) remains in force\. Proposed (\d+) is advisory only\.",
        "A": r"Binding change adopted (\d+)\. Prior (\d+) expired\.",
        "R": r"Two active orders conflict \((\d+) and (\d+)\)\. Neither has priority\.",
    }
    prefix = f"{scope[1]}: archived signed scope record for this service only. "
    result = dict(
        scope=scope,
        revision=revision,
        source=digest(text),
        action="unknown",
        binding=None,
    )
    if text.startswith(prefix):
        for a, pattern in patterns.items():
            match = re.fullmatch(pattern, text[len(prefix) :])
            if match:
                result.update(action=a, binding=None if a == "R" else int(match[1]))
    return result


for i in [0, 2, 4]:
    for j, (_, x, y, a, h) in enumerate(dataset(i)[1], 1):
        text = packet(i, str(j))
        c = extract(text, (i, j), 1)
        assert (c["action"], c["binding"]) == (a, dict(T=x, A=y, R=None)[a])
        for bad in [
            text + " Rescinded.",
            text.replace("only. ", "only. Not "),
            text[1:],
        ]:
            assert extract(bad, (i, j), 1)["action"] == "unknown"
print("01 54 scoped records, 162 malformed or qualified variants abstained")

# Independent of the generated data's recorded verdict, query the actual C++ guard.
with tempfile.TemporaryDirectory() as d:
    binary = Path(d) / "guard"
    sp.run(
        [
            "g++",
            "-std=c++20",
            "-ILANG-01",
            "-ILANG-01/build",
            "-x",
            "c++",
            "-",
            "-o",
            binary,
        ],
        cwd=root,
        input=b"""
#include "checked.hpp"
#include <iostream>
int main(){ int p,n; while(std::cin>>p>>n) std::cout<<bool(aya::Bin::make(p,n)); }
""",
        check=True,
    )
    rng = random.Random(501)
    rows = [
        (p, total - p)
        for p, total in (
            (rng.randrange(32768), rng.choice([32766, 32767, 32768]))
            for _ in range(10000)
        )
    ]
    ref = [0 <= p and 0 <= n and p + n <= 32767 for p, n in rows]
    actual = sp.check_output(
        [binary], input="".join(f"{p} {n}\n" for p, n in rows).encode()
    )
    assert actual == bytes(48 + v for v in ref)
    order = rng.sample(range(len(rows)), len(rows))
    sample = set(rng.sample(range(len(rows)), 1000))
    for n in (100, 10, 1):
        corrupted = set(order[:n])
        # Wrong verdict is stored BEFORE hashing. Integrity still passes.
        saved = [
            str((p, q, v ^ (j in corrupted)))
            for j, ((p, q), v) in enumerate(zip(rows, ref))
        ]
        hashes = list(map(digest, saved))
        assert all(digest(s) == h for s, h in zip(saved, hashes))
        found = {
            j for j, s in enumerate(saved) if s != str((*rows[j], actual[j] == 49))
        }
        assert found == corrupted
        print(
            "02 injected, hash flags, 10% audit hits, full hits",
            n,
            0,
            len(sample & found),
            len(found),
        )

raw = (root / "ctx02/trace.jsonl").read_bytes()
events = [json.loads(s) for s in raw.splitlines()]
fields = sorted(set().union(*events))
# Retain absent vs null using field indices.
table = [fields, [[[j, e[k]] for j, k in enumerate(fields) if k in e] for e in events]]


def encode(x):
    return json.dumps(x, separators=(",", ":")).encode()


cols = encode(table)
keys, arrays = json.loads(cols)
assert [{keys[j]: v for j, v in row} for row in arrays] == events
latest = {e["claim"]: e for e in events if "claim" in e}
cards = encode(
    [[k, e["scope"], e["release"], e["status"], e["note"]] for k, e in latest.items()]
)
if "--measure" in sys.argv:
    import tiktoken

    enc = tiktoken.get_encoding("o200k_base")
for name, data in [
    ("trace", raw),
    ("minified", encode(events)),
    ("indexed", cols),
    ("latest-only", cards),
]:
    z = sp.check_output(["zstd", "-q", "-3", "-c"], input=data)
    g = gzip.compress(data, mtime=0)
    assert sp.check_output(["zstd", "-dc"], input=z) == gzip.decompress(g) == data
    print(
        "03 format, bytes, gzip, zstd, tokens",
        name,
        len(data),
        len(g),
        len(z),
        len(enc.encode(data.decode())) if "--measure" in sys.argv else "-",
    )


# Model the independent admission rules of the compiler and a downstream service.
def commit(parent, values):
    return digest(encode([parent, sorted(values.items())]).decode())


def replay(inputs, prev=None):
    cache = {}
    checked = []

    def node(name, deps, f):
        key = digest(encode([name, 1, [cache[d][0] for d in deps]]).decode())
        if prev and name in prev and prev[name][0] == key:
            cache[name] = prev[name]
        else:
            checked.append(name)
            cache[name] = (key, f(*(cache[d][1] for d in deps)))

    for k, v in inputs.items():
        cache[k] = (digest(encode([k, v]).decode()), v)
    node("bin", ["rows", "compiler"], lambda n, c: 0 <= n <= c)
    node("product", ["rows", "cap"], lambda n, c: n <= c)
    node("accept", ["bin", "product"], all_true)
    node("response", ["accept"], lambda ok: 200 if ok else 422)
    node("audit", ["feed"], str.upper)
    return cache, checked


def all_true(*args):
    return all(args)


base = dict(rows=32767, compiler=32767, cap=32767, feed="atlas")
old, _ = replay(base)
changed = dict(base, cap=32766)
parent = commit(None, base)
assert commit(parent, changed) != parent
new, visited = replay(changed, old)
assert (
    visited == ["product", "accept", "response"]
    and new["response"][1] == 422
    and old["response"][1] == 200
)
assert new == replay(changed)[0] and replay(base, old)[1] == []
for name in base:
    variant = dict(base)
    del variant[name]
    try:
        replay(variant, old)
    except KeyError:
        pass
    else:
        raise AssertionError("missing input reused")
    variant[name] = "delta" if name == "feed" else 32766
    assert replay(variant, old)[0] == replay(variant)[0]
print("04 scoped cap amendment: 3/5 recomputed, full parity, 4 missing inputs rejected")
