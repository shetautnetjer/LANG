"""Losslessly bundle large text logs for the repo transport."""
import json, base64, gzip, sys
from pathlib import Path
names = ['telemetry.jsonl','hunks.json','scores.json']
bundle = Path("replay.gz.b64")
if sys.argv[1:] == ['pack']:
    payload = json.dumps([Path(n).read_text() for n in names]).encode()
    bundle.write_bytes(base64.encodebytes(gzip.compress(payload,mtime=0)))
else:
    files = json.loads(gzip.decompress(base64.b64decode(bundle.read_bytes())))
    for n,data in zip(names,files,strict=True):
        p=Path(n)
        if p.exists():
            assert p.read_text()==data,n
        else:
            p.write_text(data)
