"""Evaluate agent proposals by executing one independently altered return at a time."""
from pathlib import Path
import ast,inspect,itertools,json
import service
functions={k:v for k,v in vars(service).items() if inspect.isfunction(v)}
domains=dict(region='island',tier='pro',lang='fr',kind='folder')
def options(fn):
    return [(k,True if type(v.default)==bool else domains[k]) for k,v in inspect.signature(fn).parameters.items() if k!='n']
def invoke(fn,args):
    bound=inspect.signature(fn).bind(**args)
    assert type(args['n'])==int and 1<=args['n']<=15
    for k,v in options(fn):
        if k in args:assert type(args[k])==type(v) and args[k] in [v,inspect.signature(fn).parameters[k].default]
    return fn(**args)
def test(k,a):
    return dict(fn=k,args=a,expected=invoke(functions[k],a))
def controls(numeric=(1,2,10),toggle=False):
    for k,fn in functions.items():
        for n in numeric:
            yield test(k,dict(n=n))
            if toggle:
                for flag,v in options(fn):yield test(k,{'n':n,flag:v})
def exhaustive():
    for k,fn in functions.items():
        for n,flags in itertools.product(range(1,16),itertools.product([False,True],repeat=3)):
            yield test(k,dict(n=n,**{f:v for (f,v),on in zip(options(fn),flags) if on}))
def load(name):
    rows=json.loads(Path(name+'.json').read_text())
    assert 0<len(rows)<=12
    for r in rows:
        assert set(r)=={'fn','args','expected'} and r['expected']==invoke(functions[r['fn']],r['args'])
    return rows
names=['amber','jade','indigo']
agents={n:load(n) for n in names}
smoke=list(controls())
rules=list(controls(toggle=True))
def label(r):return r['fn']+'.'+r['expected']
def union(rows):
    out={}
    for r in rows:out.setdefault(label(r),r)
    return list(out.values())
def mutate():
    src=Path('service.py').read_text()
    index={label(t) for t in exhaustive()}
    mutants={}
    for node in ast.walk(ast.parse(src)):
        if not isinstance(node,ast.Return):continue
        tree=ast.parse(src)
        target=next(t for t in ast.walk(tree) if isinstance(t,ast.Return) and t.lineno==node.lineno)
        target.value=ast.Constant('FAULT')
        ns={}
        exec(compile(ast.fix_missing_locations(tree),'mutation','exec'),ns)
        killed={label(t) for t in exhaustive() if ns[t['fn']](**t['args'])!=t['expected']}
        assert len(killed)==1
        mutants[killed.pop()]=ns
    assert set(mutants)==index
    return mutants
def run():
    variants=mutate()
    def killed(rows):
        return {k for k,ns in variants.items() if any(ns[t['fn']](**t['args'])!=t['expected'] for t in rows)}
    discovered=set(variants)-killed(smoke)
    votes={k:sum(k in set(map(label,rows)) for rows in agents.values()) for k in discovered}
    pool=union(sum(agents.values(),[]))
    policies={'smoke':smoke,'one_factor':rules,**{n:smoke+a for n,a in agents.items()},
              'majority':smoke+[r for r in pool if votes.get(label(r),0)>=2],'union':smoke+pool}
    scores={k:dict(tests=len(a),detected=len(killed(a)),missed=sorted(set(variants)-killed(a))) for k,a in policies.items()}
    generated=[r for r in pool if label(r) not in killed(rules)]
    assert len(variants)==20 and scores['union']['detected']==20
    Path('new_tests.json').write_text(json.dumps(generated,indent=2)+'\n')
    return dict(input_space=len(list(exhaustive())),votes=votes,methods=scores,extra_after_rules=len(generated))
if __name__=='__main__': print(json.dumps(run(),indent=2,sort_keys=True))
