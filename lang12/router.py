"""Estimate which return sites a one-factor-at-a-time suite will miss, before running it."""
import ast,inspect,itertools,random,json,csv,subprocess as sp,sys,tempfile,base64,hashlib
from pathlib import Path
from paths import functions,label,agents,union,rules,mutate
names=['depth','flags','uses_n','comparisons','equalities','range_tests','mod','membership','off_grid','prior']
def sites(fn):
    rows={}
    def walk(nodes,ancestors,prior):
        for node in nodes:
            if isinstance(node,ast.If):
                walk(node.body,ancestors+[node.test],prior)
                prior+=1
            elif isinstance(node,ast.Return):
                sub=[x for cond in ancestors for x in ast.walk(cond)]
                count=lambda kind:sum(isinstance(x,kind) for x in sub)
                args={x.id for x in sub if isinstance(x,ast.Name)}
                rows[node.value.value]=[len(ancestors),len(args-{'n'}),int('n' in args),
                    count(ast.Compare),count(ast.Eq),count((ast.Lt,ast.LtE,ast.Gt,ast.GtE)),
                    count(ast.Mod),count(ast.In),sum(type(x.value)==int and x.value not in (1,2,10) for x in sub if isinstance(x,ast.Constant)),prior]
    walk(fn.body,[],0)
    return rows
def examples():
    rng=random.Random(1203)
    for group in range(180):
        n=rng.randrange(1,15)
        guards=['a','b','c','a and b','b and c','a and not c',f'n=={n}',f'n>{n}',f'n<{n}',f'n%3=={n%3}',f'b and n=={n}',f'c and n>={n}',f'n in ({n},{n+1})',f'{n-1}<n<{n+1}']
        sample=rng.sample(guards,4)
        code='def f(n,a,b,c):\n'+''.join(f'    if {test}: return "r{i}"\n' for i,test in enumerate(sample))+'    return "end"'
        ns={};exec(code,ns)
        f=ns['f']
        possible={f(n,*flags) for n in range(1,16) for flags in itertools.product([False,True],repeat=3)}
        seen={f(n,*flags) for n in (1,2,10) for flags in itertools.product([False,True],repeat=3) if sum(flags)<=1}
        for site,x in sites(ast.parse(code).body[0]).items():
            if site in possible:yield x+[group,int(site not in seen)]
def run(*args):
    return json.loads(sp.check_output([sys.executable,'-m','boros','project',*args]))
with tempfile.TemporaryDirectory() as tmp:
    tmp=Path(tmp);data=tmp/'training.csv';net=tmp/'model'
    with data.open('w') as f:
        w=csv.writer(f);w.writerow(names+['group','miss']);w.writerows(examples())
    report=run('train',data,'--features',*names,'--target','miss','--task','regression','--group','group','--engine','portable','--out',net)
    tag=report['report_sha256']
    assert run('verify',net,'--csv',data,'--expect',tag,'--engine','portable')['report_sha256']==tag
    for name in ['transform.json','report.json','recipe.json']:Path(name).write_bytes((net/name).read_bytes())
    raw=(net/'model.bnet').read_bytes()
    assert hashlib.sha256(raw).hexdigest()==report['files']['model.bnet']
    Path('model.bnet.b64').write_bytes(base64.encodebytes(raw))
    features={name+'.'+k:v for name,fn in functions.items() for k,v in sites(ast.parse(inspect.getsource(fn)).body[0]).items()}
    with (tmp/'eval.csv').open('w') as f:
        w=csv.writer(f);w.writerow(names);w.writerows(features.values())
    run('predict',net,tmp/'eval.csv','--expect',tag,'--engine','portable','--out',tmp/'pred.json')
    scores=dict(zip(features,json.load(open(tmp/'pred.json'))['predictions'],strict=True))
# Only now use the measured suite outcomes for scoring.
all_sites=mutate()
assert set(scores)==set(all_sites)
gaps=set(scores)-set(map(label,rules))
pool=union(sum(agents.values(),[]))
def grade(selected):
    proposals=[r for r in pool if label(r) in selected]
    tests=rules+proposals
    killed={k for k,ns in all_sites.items() if any(ns[t['fn']](**t['args'])!=t['expected'] for t in tests)}
    return dict(requests=len(selected),proposals=len(proposals),detected=len(killed),missed=sorted(set(scores)-killed),unneeded=sorted(selected-gaps))
output={'scores':scores,'gaps':sorted(gaps),'boros':grade({k for k,v in scores.items() if v>=0.5}),
        'all_candidates':grade(set(map(label,pool))),'measured_coverage':grade(gaps)}
print(json.dumps(output,indent=2))
