"""End-to-end checks of the advisory dispatcher."""

from pathlib import Path
from tempfile import TemporaryDirectory

from audit import filehash
from cases import BASE, prefix
from dispatch import dispatch

if not __debug__:
    raise RuntimeError("Research checks require assertions enabled")

with TemporaryDirectory() as tmp:
    path = Path(tmp) / "p.aya"
    path.write_text(BASE)
    rev = filehash(path)
    for point, expected in [((5, 11, 1), 22), ((32767, 0, 0), 65534), ((0, 0, 1), 0)]:
        r = dispatch(path, *point, rev)
        assert (
            r["loss2"] == expected
            and r["ptah"]["receipt"]
            and not r["action_authorized"]
        )
        print(r)
    for i, (src, point, err) in enumerate(
        [
            (BASE, (-1, 0, 1), "domain"),
            (BASE, (32767, 1, 0), "domain"),
            (BASE, (1, 1, 2), "domain"),
            (BASE + "# edit", (1, 1, 1), "stale"),
            (prefix(17, "p") + BASE, (2, 3, 0), "counterexample"),
            (BASE.replace("sub total", "add total"), (1, 1, 0), "counterexample"),
        ]
    ):
        path.write_text(src)
        try:
            dispatch(path, *point, rev if i == 3 else filehash(path))
        except ValueError as e:
            assert err in str(e), e
            print("withheld", i, e)
        else:
            raise AssertionError("accepted invalid case")
    print("DISPATCH_OK")
