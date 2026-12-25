import os
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from lang21.capture import name, oracle
from lang21.compare import run
from .capture import blobs, capture, digest, loader_link, parse_depfile, write_tree
from .runtime import materialize, mirror, native, read_pin, save

PIN = "a"*64
UNITS = ["one.c", "two.c"]
FILES = {"one.c": b'#define HDR "leaf.h"\n#include HDR\n#if 0\n#include "no.h"\n#endif\n',
         "leaf.h": b"int x=1;\n", "two.c": b"int y=2;\n"}


def scan(files, prior=None, flags=(), tool=PIN):
    return capture(files, UNITS, flags, tool, prior, trusted_fixture=True)


class Discovery(unittest.TestCase):
    def test_git_object_format_and_unrelated_non_utf8_path(self):
        with TemporaryDirectory() as tmp:
            root=Path(tmp)
            def git(*args):
                return subprocess.check_output(["git","-C",root,*args],stderr=subprocess.PIPE).strip()
            git("init","--object-format=sha256")
            git("config","user.name","fixture");git("config","user.email","fixture@example.invalid")
            (root/"one.c").write_bytes(b"int x;")
            raw=os.fsencode(root)+b"/bad\xff"
            with open(raw,"wb") as f:
                f.write(b"unrelated")
            git("add",".");git("commit","-m","fixture")
            rev=git("rev-parse","HEAD").decode()
            files=blobs(root,rev)
            self.assertEqual(files[os.fsdecode(b"bad\xff")],b"unrelated")
            with TemporaryDirectory() as second:
                write_tree(Path(second),files)
                with open(os.fsencode(second)+b"/bad\xff","rb") as f:
                    self.assertEqual(f.read(),b"unrelated")
            with self.assertRaises(ValueError):
                blobs(root,git("rev-parse","HEAD^{tree}").decode())

    def test_loader_tracks_trusted_host_usr_layout(self):
        with patch("lang22.capture.Path") as path:
            path.return_value.exists.return_value=True
            path.return_value.resolve.return_value=Path("/usr/lib64")
            self.assertEqual(loader_link("/lib64","/usr/lib"),"usr/lib64")
            path.return_value.resolve.return_value=Path("/outside")
            with self.assertRaises(ValueError):
                loader_link("/lib64","/usr/lib")

    def test_macro_and_unused(self):
        a, old, scans = scan(FILES)
        self.assertEqual(scans, 2)
        self.assertIn(name("/src/leaf.h"), a)
        self.assertEqual(scan(FILES, old)[2], 0)
        b, _, n = scan(dict(FILES, **{"leaf.h": b"int x=3;"}), old)
        self.assertEqual(n, 1)
        self.assertEqual(oracle(a, b), {name("/src/leaf.h"), "u"+name("one.c")})

    def test_include_search_and_membership(self):
        fs = dict(FILES)
        fs["inc/leaf.h"] = fs.pop("leaf.h")
        g, cache, _ = scan(fs, flags=["-Iinc"])
        fs["leaf.h"] = b"int x=42;\n"
        h, _, count = scan(fs, cache, ["-Iinc"])
        self.assertEqual(count, 2)
        self.assertIn("u"+name("one.c"), oracle(g, h))
        self.assertIn(name("/src/leaf.h"), h)
        self.assertNotIn(name("/src/inc/leaf.h"), h)

    def test_missing_input(self):
        fs = dict(FILES)
        prior = scan(fs)[1]
        del fs["leaf.h"]
        with self.assertRaises(subprocess.CalledProcessError):
            scan(fs, prior)

    def test_configuration(self):
        first, old, _ = scan(FILES)
        for config in ({"flags": ["-I."]}, {"tool": "c"*64}):
            cur, _, scans = scan(FILES, old, **config)
            self.assertEqual(scans, 2)
            self.assertEqual(oracle(first, cur), {"u"+name(u) for u in UNITS})
        for flag in ("-I../other", "-I/tmp", "-fplugin=x", "@flags"):
            with self.assertRaises(ValueError):
                scan(FILES, old, [flag])

    def test_depfile_rejects_ambiguous_whitespace(self):
        for separator in (b"\xc2\xa0",b"\x1c",b"\x1d",b"\x1e",b"\x1f",b"\v",b"\f",b"\r"):
            with self.subTest(separator=separator), self.assertRaises(ValueError):
                parse_depfile(b"obj: a.c foo"+separator+b"bar.h\n","a.c")
        self.assertEqual(parse_depfile(b"obj: a.c\tb.h\n","a.c"),["/src/a.c","/src/b.h"])

    def test_format(self):
        for bad in (b"obj: a.c\nx: b.h", b"obj: a.c ../bad", b"obj: a.c a\\ b",
                    b"obj: a.c $(bad)", b"x: a.c", b"obj: b.c"):
            with self.assertRaises(ValueError):
                parse_depfile(bad, "a.c")
        self.assertEqual(parse_depfile(b"obj: a.c \\\n ./b.h\n", "a.c"),
                         ["/src/a.c", "/src/b.h"])


class Recovery(unittest.TestCase):
    def test_mirror_non_ascii_rejected_before_launch(self):
        with patch("lang22.runtime.subprocess.run") as run:
            with self.assertRaises(UnicodeEncodeError):
                mirror("unused","scope",{"id"},[(1,"a"*64,"ptah33 café\nend\n")])
            run.assert_not_called()

    def test_interrupted_publication(self):
        with TemporaryDirectory() as tmp:
            folder = Path(tmp)
            pin = save(folder, {"revision": 1})
            script = """
import os, signal, sys
from pathlib import Path
from lang22.runtime import save
os.link = lambda *args: os.kill(os.getpid(), signal.SIGKILL)
save(Path(sys.argv[1]), {"revision": 2})
"""
            p = subprocess.run([sys.executable, "-c", script, tmp], timeout=10)
            self.assertEqual(p.returncode, -9)
            self.assertEqual(read_pin(folder, pin), {"revision": 1})
            second = save(folder, {"revision": 2})
            (folder/second).write_bytes((folder/pin).read_bytes())
            with self.assertRaises(ValueError):
                read_pin(folder, second)
            with self.assertRaises(ValueError):
                save(folder, {"revision": 2})

    def test_restart(self):
        bins = Path(os.environ["OUT"]).resolve()
        a, _, _ = scan(FILES)
        b, _, _ = scan(dict(FILES, **{"leaf.h": b"int x=8;"}))
        state = None
        history = []
        for epoch, g in enumerate((a, b, b, a), 1):
            frame, saved, n, coverage = native(bins/"restart", "scope", epoch, g, state)
            ref = run(bins/"driver", "full", "scope", [(epoch, g)])[0]
            root = ref["root"]
            self.assertEqual(coverage, ref["coverage"])
            wanted = set(a) if epoch == 1 else set() if epoch == 3 else oracle(a, b)
            self.assertEqual(n, len(wanted))
            updates = history + [(epoch, root, frame)]
            self.assertEqual(set(mirror(bins/"consumer21", "scope", g, updates)), wanted)
            with self.assertRaises(ValueError):
                mirror(bins/"consumer21", "scope", g, history+[(epoch, "0"*64, frame)])
            prior = history[-1][-1] if history else ""
            full = materialize("scope", epoch, root, prior, frame)
            self.assertEqual(full, ref["frame"])
            history = [(epoch, root, full)]
            state = dict(ptah=saved.decode(), digest=digest(saved))
        for scope, epoch, old in (("wrong", 5, state), ("scope", 4, state),
                                  ("scope", 5, dict(state, ptah=state["ptah"][:-1]))):
            with self.assertRaises(subprocess.CalledProcessError):
                native(bins/"restart", scope, epoch, a, old)


if __name__ == "__main__":
    unittest.main()
