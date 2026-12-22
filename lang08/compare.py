from replay import cases,Path,sys,check,time,statistics,Counter,json,sha,tree
import tempfile,base64,random
from boros import Sequential,portable,_tabular
def load():
    files=json.load(open('report.json'))['files']
    data=Path('transform.json').read_bytes()
    assert sha(data)==files['transform.json']
    with tempfile.TemporaryDirectory() as d:
        p=Path(d)/'model.bnet'
        p.write_bytes(base64.b64decode(Path('model.bnet.b64').read_bytes()))
        return Sequential.load(p,expect=files['model.bnet']),json.loads(data)
model,transform=load()
def route(c):
    x=_tabular.scale(c.features(),transform['inputs'])
    gain=_tabular.decode(portable.predict(model,[x]),transform)[0]
    return c.delta if gain>0 else c.full
rng=random.Random(708)
rows=[]
for c in cases(Path(sys.argv[1])):
    if c.index<=12:continue
    oracle=c.full()
    chosen=route(c)
    faults=check(c,chosen)
    assert faults==check(c,c.full)==check(c,c.delta)
    methods={'full':c.full,'delta':c.delta,'boros':lambda:route(c)()}
    samples={k:[] for k in methods}
    for trial in range(23):
        for k in rng.sample(list(methods),len(methods)):
            start=time.perf_counter_ns()
            ok=methods[k]()==oracle
            elapsed=(time.perf_counter_ns()-start)/1e6
            assert ok
            if trial>=2:samples[k].append(elapsed)
    rows.append(dict(repo=c.repo,sha=c.newid,route=chosen.__name__,merge=c.merge,faults=faults,
                     ms={k:statistics.median(v) for k,v in samples.items()}))
totals={k:round(sum(r['ms'][k] for r in rows),5) for k in methods}
counts=sum((Counter(r['faults']) for r in rows),Counter())
print(json.dumps(dict(ms=totals,decisions=Counter(r['route'] for r in rows),merges=sum(r['merge'] for r in rows),
                      rejected=counts,rejected_total=sum(counts.values()),rows=rows),indent=2))
