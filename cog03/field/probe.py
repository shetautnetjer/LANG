"""Budgeted local oracle. Run from a worker's own u or v subdirectory."""
import json
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "oracle"))
from unseen import evaluate

def probe(values):
    domain = Path.cwd().name
    assert domain in ("u","v") and type(values)==list and len(values)==10
    assert all(type(n)==int and 0<=n<=9 for n in values)
    log=Path("log.jsonl")
    if log.exists() and len(log.read_text().splitlines())>=96:
        raise ValueError("96 calls exhausted")
    ans=evaluate(domain,values.__getitem__)
    with log.open("a") as f:
        print(json.dumps([values,ans]),file=f)
    return ans

if __name__=="__main__":
    print(json.dumps(probe(list(map(int,sys.argv[1:])))))
