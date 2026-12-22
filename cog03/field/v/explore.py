import sys
sys.path.insert(0,'..')
from probe import probe
import json
from pathlib import Path
cache_file=Path('trials.json')
trials=json.loads(cache_file.read_text()) if cache_file.exists() else {}
def trial(values):
    key=''.join(map(str,values))
    if key not in trials:
        assert len(trials)<96
        result=list(probe(list(values)))
        trials[key]=result
        cache_file.write_text(json.dumps(trials,indent=1))
    return trials[key]
def star(center,alternate):
    ref=trial(center)
    print('center',center,ref)
    effects=[]
    for i in range(10):
        other=list(center)
        other[i]=alternate[i]
        r=trial(other)
        change=[y-x for x,y in zip(ref,r)]
        effects.append(change)
        print(i,change,r)
    print('calls',len(trials))
    return effects
stars=[]
stars.append(star([0]*10,[9]*10))
stars.append(star([9]*10,[0]*10))
stars.append(star([2,7,6,3,8,4,1,5,6,8],[7,2,3,6,1,9,8,2,9,1]))
stars.append(star([7,2,3,6,1,9,8,2,9,1],[2,7,6,3,8,4,1,5,6,8]))
stars.append(star([3,4,8,2,5,7,5,9,8,6],[8,5,0,7,4,3,4,0,2,9]))
stars.append(star([8,5,1,7,4,3,4,0,2,9],[3,4,8,2,5,7,5,9,8,6]))
stars.append(star([6,8,3,1,6,1,6,7,9,8],[1,9,5,4,2,6,7,3,5,3]))
stars.append(star([1,9,5,4,2,6,7,3,5,3],[6,8,3,1,6,1,6,7,9,8]))
for n in [2,3,4,5]:
    for m in [1,8]:
        print(n,m,trial([6,8,3,1,6,n,7,m,9,8]))
edges=[set() for _ in range(6)]
for a,va in trials.items():
    for b,vb in trials.items():
        changes=[k for k,(aa,bb) in enumerate(zip(a,b)) if aa!=bb]
        if len(changes)==1:
            for i,(x,y) in enumerate(zip(va,vb)):
                if x!=y: edges[i].add(changes[0])
Path('edges.json').write_text(json.dumps([sorted(s) for s in edges])+'\n')
print('distinct calls',len(trials))
