"""Restore the 9-worker demonstration in an empty destination, pinned by LANG-04."""
import sys,base64,tempfile
from pathlib import Path
from pack import unpack,here
dest=Path(sys.argv[1]).resolve()
pin=(here.parent/'lang04/session.pin').read_text().strip()
with tempfile.TemporaryDirectory() as d:
    src=Path(d)/'demo.zst'
    src.write_bytes(base64.b64decode((here/'demo.zst.b64').read_bytes()))
    unpack(src,dest,pin)
print(pin)
