import sys,random
from pathlib import Path
sys.path.insert(0,str(Path('..').resolve()))
from probe import base as original,run as call
rng=random.Random(1708)
def mask(prefix,keys):
    return {prefix+str(i):k for i,k in enumerate(rng.sample(list(keys),len(keys)))}
systems=mask('S',original)
inputs={t:mask('X',original[s]) for t,s in systems.items()}
outputs={t:mask('Y',call(s,original[s])) for t,s in systems.items()}
base={t:{x:original[s][k] for x,k in inputs[t].items()} for t,s in systems.items()}
def run(t,d):
    r=call(systems[t],{inputs[t][x]:v for x,v in d.items()})
    return {y:r[k] for y,k in outputs[t].items()}
import json,pathlib
if __name__=='__main__':
    name=sys.argv[1]
    assert name in ('arch','snow','bay')
    print({t:(s,run(t,s)) for t,s in base.items()})
    if not sys.stdin.isatty():
        raw=sys.stdin.read().strip()
        requests=json.loads(raw or '[]')
        p=pathlib.Path(name+'.log')
        prev=p.read_text().splitlines() if p.exists() else []
        assert len(prev)+len(requests)<=36
        for t,d in requests:
            assert set(d)<=base[t].keys() and all(type(v)==int and 0<=v<=12 for v in d.values())
            out=run(t,base[t]|d)
            with p.open('a') as f:f.write(json.dumps([t,d,out])+'\n')
            print(t,d,out)
