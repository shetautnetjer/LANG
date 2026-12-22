"""Evidence consistency is distinct from entailment. Use only a trusted manifest."""
import json,z3
from packet import pin
def decide(key,row,manifest,objects):
    values=[]
    for p in manifest.get(key,[]):
        x=objects.get(p)
        if x is None:return 'missing'
        if pin(x)!=p or x['key']!=key:return 'corrupt'
        if x['revision']==row['current']:values.append(x['value'])
    if not values:return 'outdated'
    v=z3.Int('value')
    s=z3.Solver()
    s.add(*[v==x for x in values])
    status=s.check()
    if status==z3.unsat:return 'conflict'
    if status!=z3.sat:return 'unknown'
    s.add(v!=row['proposed'])
    answer=s.check()
    if answer==z3.unsat:return 'accept'
    return 'amend '+str(values[0]) if answer==z3.sat else 'unknown'
if __name__=='__main__':
    cache,manifest,objects=[json.load(open(n+'.json')) for n in ('cache','manifest','objects')]
    actual={k:decide(k,r,manifest,objects) for k,r in cache.items()}
    print(json.dumps(actual))
    assert list(actual.values())==['amend 64','conflict','missing','corrupt','accept','outdated','accept','amend 25']
