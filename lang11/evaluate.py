"""Boros proposes alternate-mode probes. A conservative rule independently covers uncertainty."""
from source import *
import resource,time,tempfile,hashlib,base64,statistics,random
from boros import Sequential,portable,_tabular
report=json.load(open('report.json'))
with tempfile.TemporaryDirectory() as d:
    p=Path(d)/'net.bnet'
    p.write_bytes(base64.b64decode(Path('model.bnet.b64').read_bytes()))
    model=Sequential.load(p,expect=report['files']['model.bnet'])
raw=Path('transform.json').read_bytes()
assert hashlib.sha256(raw).hexdigest()==report['files']['transform.json']
transform=json.loads(raw)
rows=heldout()
def scores():
    x=[_tabular.scale(features(r),transform['inputs']) for r in rows]
    return _tabular.decode(portable.predict(model,x),transform)
def guard(r):
    # Without executing the alternate input: literal calls, possible aliases or computed keys.
    body=''.join(r['body'].split());key=r['changed']
    return (key in re.findall(r"read\('([a-z]+)'\)",body) or
            ('lookup(' in body and key in r['registry'].values()) or
            bool(re.search(r"read\('[a-z]+'\s*\+",body)))
assert guard(dict(body="read ( 'abc' )",changed="abc",registry={}))
assert guard(dict(body="read( 'a' + 'bc' )",changed="abc",registry={}))
def select(name):
    pred=scores() if name in ['boros','hybrid'] else [0]*len(rows)
    return [i for i,(r,v) in enumerate(zip(rows,pred,strict=True)) if
        name=='all' or (name=='literal' and r['changed'] in r['body']) or
        (name in ('boros','hybrid') and v>=0.5) or
        (name in ('guard','hybrid') and guard(r))]
def cpu():
    child=resource.getrusage(resource.RUSAGE_CHILDREN)
    return time.process_time_ns()/1e6+1000*(child.ru_utime+child.ru_stime)
def probe(name):
    cpu_start=cpu()
    start=time.perf_counter_ns()
    chosen=select(name)
    middle=time.perf_counter_ns()
    observations=suite([rows[i] for i in chosen]) if chosen else []
    tests=[dict(id=rows[i]['id'],input=rows[i]['input'],expected=o['output'],detected=o['fails']) for i,o in zip(chosen,observations,strict=True)]
    stop=time.perf_counter_ns()
    return tests,[(middle-start)/1e6,(stop-start)/1e6,cpu()-cpu_start]
methods=['none','literal','boros','guard','hybrid','all']
# Recommendations are fixed before scoring with the full oracle.
decisions={n:select(n) for n in methods}
oracle=suite(rows)
assert len(rows)==24 and len({r['id'] for r in rows})==24
positives={r['id'] for r,o in zip(rows,oracle) if o['fails']}
assert len(positives)==12
rng=random.Random(11)
latencies={k:[] for k in methods}
outputs={}
def warm(batch):
    proc.stdin.write(json.dumps(batch)+'\n')
    proc.stdin.flush()
    return json.loads(proc.stdout.readline())
cold=suite
for trial in range(12):
    for key in rng.sample(methods,len(methods)):
        tests,timing=probe(key)
        assert [r['id'] for r in tests]==[rows[i]['id'] for i in decisions[key]]
        assert outputs.setdefault(key,tests)==tests
        if trial:latencies[key].append(timing)
results={}
warmed={k:[] for k in methods}
with subprocess.Popen(['node','runner.cjs','--warm'],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True) as proc:
    suite=warm
    for trial in range(111):
        for name in rng.sample(methods,len(methods)):
            tests,stats=probe(name)
            assert tests==outputs[name]
            if trial>=10:warmed[name].append(stats[1])
    proc.stdin.close()
    assert proc.wait(timeout=5)==0
suite=cold
for key in methods:
    tests=outputs[key]
    hits={t['id'] for t in tests if t['detected']}
    results[key]=dict(warm_wall_ms=round(statistics.median(warmed[key]),4),probes=len(tests),wasted=len(tests)-len(hits),caught=sum(len(t['detected']) for t in tests),
                      missed=sorted(positives-hits),median_ms=[round(statistics.median(v),4) for v in zip(*latencies[key])])
for k in ['guard','boros']:
    Path(k+'-tests.json').write_text(json.dumps([{a:t[a] for a in ('id','input','expected')} for t in outputs[k]],indent=2)+'\n')
Path('results.json').write_text(json.dumps(results,indent=2)+'\n')
print(json.dumps(results,indent=2))
