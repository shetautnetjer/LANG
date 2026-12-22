from invalidate import invalidate
import json,z3
from pathlib import Path
spec=json.loads(Path('math.json').read_text())
def normalize(d):
    return {'scale':2,'offset':1,**d}
edges={('min','x'),('max','x'),('x','y'),('offset','y'),('scale','z'),('y','z'),('z','claim')}
def check(d):
    if d['offset'] is None or d['scale'] is None:return 'unsupported',None
    s=z3.Solver()
    x,y,z=z3.Ints('x y z')
    if 'min' in d:s.add(x>=d['min'])
    if 'max' in d:s.add(x<=d['max'])
    s.add(y==x+d['offset'],z==d['scale']*y)
    status=s.check()
    if status==z3.unsat:return 'conflict',None
    if status!=z3.sat:return 'unknown',None
    s.add(z<6)
    status=s.check()
    if status==z3.unsat:return 'true',None
    if status==z3.unknown:return 'unknown',None
    model=s.model()
    return 'false',{str(v):model[v].as_long() for v in [x,y,z]}
base=normalize(spec['base'])
cached=check(base)
assert cached[0]=='true'
results={}
for key,case in spec['cases'].items():
    new=normalize(case)
    impact=invalidate(base,new,edges,edges,'claim')
    reference=check(new)
    verdict=check(new) if impact['reopen'] else cached
    assert verdict[0]==reference[0]
    results[key]=dict(**impact,verdict=verdict[0],witness=verdict[1])
assert [r['verdict'] for r in results.values()]=='false false true true conflict false false true unsupported true'.split()
print(json.dumps(results,indent=2))
