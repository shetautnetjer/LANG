"""Independent controls for Git capture, line endings and reachable changes."""
import hashlib
import random
import subprocess
import tempfile
import unittest
from pathlib import Path

from .capture import capture, closure, digest, name, oracle, scan


class Capture(unittest.TestCase):
    def test_lone_cr_and_raw_digest(self):
        data=b'#include "a.h"\r#include "b.h"\r\n#include "c.h"\n'
        graph, stats=scan({"src.c":data,"a.h":b"a","b.h":b"b","c.h":b"c"})
        self.assertEqual(graph[name("src.c")], (digest(data),tuple(sorted(name(x) for x in ("a.h","b.h","c.h")))))
        self.assertEqual(stats["resolved"],3)

    def test_recursive_capture_and_full_commit_formats(self):
        for mode in ("sha1","sha256"):
            with self.subTest(mode=mode), tempfile.TemporaryDirectory() as tmp:
                root=Path(tmp)
                def git(*args):
                    return subprocess.check_output(["git","-C",root,*args],stderr=subprocess.PIPE).strip()
                git("init","--object-format="+mode)
                git("config","user.name","fixture")
                git("config","user.email","fixture@example.invalid")
                (root/"nested").mkdir()
                (root/"nested"/"head.h").write_bytes(b"fixture")
                (root/"src.c").write_bytes(b'#include "nested/head.h"\r')
                git("add",".");git("commit","-m","fixture")
                rev=git("rev-parse","HEAD").decode()
                graph,stats=capture(root,rev)
                self.assertEqual(set(graph),{name("nested/head.h"),name("src.c")})
                self.assertEqual(stats["resolved"],1)
                with self.assertRaises(ValueError):
                    capture(root,git("rev-parse","HEAD^{tree}").decode())
                with self.assertRaises(ValueError):
                    capture(root,rev[:-1])

    def test_oracle_agrees_with_full_closure(self):
        rng=random.Random(21033)
        for _ in range(300):
            def graph():
                ids=[str(i) for i in range(rng.randint(3,10))]
                return {i:(hashlib.sha256(bytes([rng.randrange(4)])).hexdigest(),
                           tuple(sorted(rng.sample(ids,rng.randrange(min(4,len(ids))+1))))) for i in ids}
            a,b=graph(),graph()
            expected=set(a)^set(b)
            expected.update(k for k in a.keys()&b.keys() if closure(a,k)!=closure(b,k))
            self.assertEqual(oracle(a,b),expected)

    def test_shared_unchanged_cycle(self):
        class Counted(dict):
            reads = 0

            def __getitem__(self, key):
                self.reads += 1
                return super().__getitem__(key)

        # Each reader reaches both a changed leaf and a shared clean cycle.
        # A positive witness alone can leave the whole cycle uncached.
        n = 256
        readers = {f"a{i}" for i in range(n)}
        graph = {key: ("same", ("c", "z0")) for key in readers}
        graph.update({f"z{i}": ("same", (f"z{(i+1)%n}",)) for i in range(n)})
        for edges in (("c", "z0"), ("z0", "c")):
            for key in readers:
                graph[key] = ("same", edges)
            a, b = Counted(graph, c=("old", ())), Counted(graph, c=("new", ()))
            self.assertEqual(oracle(a, b), readers | {"c"})
            self.assertLess(a.reads + b.reads, 12 * len(a))

    def test_cycle_exit_and_membership(self):
        a = {"a": ("v", ("b", "c")), "b": ("v", ("a",)),
             "c": ("v", ()), "d": ("v", ("d",))}
        b = dict(a, c=("v", ("new",)), new=("w", ()))
        for before, after in ((a, b), (b, a)):
            self.assertEqual(oracle(before, after), {"a", "b", "c", "new"})

    def test_long_chain(self):
        a={str(i):("v1",(str(i-1),) if i else ()) for i in range(5000)}
        b=dict(a);b["0"]=("v2",())
        self.assertEqual(oracle(a,b),set(a))
        self.assertEqual(oracle(a,a),set())


if __name__=="__main__":
    unittest.main()
