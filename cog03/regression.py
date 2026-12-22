"""Replay earlier fixtures without modifying the archived tests or requiring a second build."""
import json
from pathlib import Path
import subprocess
import sys
from hashlib import sha256

here=Path(__file__).resolve().parent
old=here.parent/"cog02"
sys.path.insert(0,str(old))
from judge import check_cog01, observe, require


def run(exe):
    raw=subprocess.check_output([sys.executable,"-E",old/"oracle.py"])
    require(sha256(raw).hexdigest()==json.loads((old/"frozen.json").read_text())["cases_sha256"],"fixture drift")
    rows=[json.loads(line) for line in raw.splitlines()]
    for file in ("challenge.json","transfer_cases.json"):
        rows+=json.loads((old/file).read_text())
    for c in rows:
        require(observe(exe,c["board"])==c["expected"],"regression "+c["name"])
    return dict(cog02=len(rows),cog01={s:check_cog01(exe,s) for s in ("audit","reuse","benchmark")})


if __name__=="__main__":
    print(json.dumps(run(Path(sys.argv[1]).resolve()),indent=2))
