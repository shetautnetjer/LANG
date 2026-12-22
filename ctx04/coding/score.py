"""Evaluate frozen actions and paired hidden-staleness sensitivity."""
import base64
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path

def read(name):
    return json.loads(Path(name+".json").read_text())

assert sha256(base64.b64decode(Path("model.bnet.b64").read_bytes())).hexdigest() == read("report")["files"]["model.bnet"]
rows = read("key")
answers = read("agents")
answers["boros"] = "".join(read("test")["predictions"])
answers["constant"] = "R"*len(rows)
answers["rule"] = "".join("R" if not now or conflict else "A" if p!=v else "T"
                          for _,_,_,(p,v,now,conflict),_ in rows)
print("name overall original flip-cache stale conflict hidden-stale-actions")
for name, seq in answers.items():
    assert len(seq) == len(rows) == 80 and set(seq) <= set("TAR")
    counts = Counter(r[2] for r,a in zip(rows,seq) if a == r[4])
    # Mask only the current bit on stale variants. The resulting observations
    # exactly match original cases. Reuse those decisions rather than re-query.
    original = {(r[0],r[1]):(r[3],a) for r,a in zip(rows,seq) if r[2]=="original"}
    masked = Counter()
    for group, index, mode, values, action in rows:
        if mode == "stale":
            visible, pick = original[group,index]
            assert visible == values[:2]+[1,0] and action == "R"
            masked[pick]+=1
    print(name,sum(counts.values()),*(counts[k] for k in ("original","flip-cache","stale","conflict")),dict(masked))
