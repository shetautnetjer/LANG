"""Reproducible one-coordinate interventions and response contrasts."""
import sys
sys.path.insert(0, '..')
from probe import probe
import json
from pathlib import Path
from itertools import combinations

cache = {}
log = Path('observations.jsonl')
if log.exists():
    for line in log.read_text().splitlines():
        x, y = json.loads(line)
        cache[tuple(x)] = y

def run(x):
    key = tuple(x)
    assert len(key) == 10 and all(type(i)==int and 0<=i<=9 for i in key)
    if key not in cache:
        assert len(cache)<96
        y = list(probe(list(x)))
        cache[key] = y
        with log.open('a') as out:
            print(json.dumps([key,y]), file=out)
    return cache[key]

def contrast(x, a):
    y = run(x)
    print('base',x,y)
    for i,b in enumerate(a):
        v = x.copy()
        v[i] = b
        z = run(v)
        print(i,b,[r-s for r,s in zip(z,y)])

def edges():
    found = [set() for _ in range(6)]
    for (x,y),(a,b) in combinations(cache.items(),2):
        changed = [i for i,(v,w) in enumerate(zip(x,a)) if v!=w]
        if len(changed)==1:
            for j,(v,w) in enumerate(zip(y,b)):
                if v != w:
                    found[j].add(changed[0])
    print(len(cache),'distinct calls',list(map(sorted, found)))
    return found

contrast([0]*10, [9]*10)
contrast([9]*10, [0]*10)
contrast([3,7,0,6,1,8,2,5,9,4], [8,2,5,1,6,3,7,0,4,9])
edges()
contrast([9,1,9,3,4,2,7,8,6,5], [5,8,2,8,9,9,4,1,0,6])
contrast([8,2,8,5,5,0,8,3,6,7], [2,7,5,6,0,6,0,9,1,3])
contrast([7,6,7,4,2,1,3,4,2,6], [6,0,1,2,8,5,6,6,3,1])
edges()
contrast([9,1,2,3,4,2,7,8,6,5], [1,7,3,9,9,8,1,0,2,0])
edges()
contrast([4,3,2,7,3,7,5,2,5,8], [7,5,4,0,7,4,3,7,8,2])
edges()
# Revisit the exceptional response with short one-coordinate steps.
anchor = [9,1,2,3,4,2,7,8,6,5]
for i,b in [(2,0),(2,1),(2,6),(1,4),(8,7),(0,8),(7,6),(5,0),(3,4)]:
    v = anchor.copy()
    v[i] = b
    print(i,b,run(v))
found = edges()
# Check that matching values on the inferred inputs always imply equal
# observations in the measured sample, even for nonadjacent points.
for j, indices in enumerate(found):
    by_inputs = {}
    for x,y in cache.items():
        xs = tuple(x[i] for i in sorted(indices))
        assert by_inputs.setdefault(xs,y[j]) == y[j]
assert all(len(set(col))==10 for col in zip(*cache))
Path("edges.json").write_text(json.dumps(list(map(sorted,found)))+"\n")
