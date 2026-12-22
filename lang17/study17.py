import csv,json,sys,subprocess,tempfile,itertools,collections
from pathlib import Path
from reference import base,run,support,replay
workers=['lake','elm','flint']
agents={w:json.load(open(w+'.json')) for w in workers}
logs={w:[json.loads(l) for l in open(w+'.log')] for w in workers}
prefix=''
if '--masked' in sys.argv:
    from decode import load
    agents,logs=load()
    prefix='masked/'
signals=set();probed=set();edges={}
def key(t,d):return (t,tuple(sorted((k,v) for k,v in d.items() if base[t][k]!=v)))
for w,art in agents.items():
    assert set(art)==set(base) and len(logs[w])<=36
    for t,d,out in logs[w]:
        assert run(t,base[t]|d)==out
        probed.add(key(t,d))
        if len(key(t,d)[1])==1:
            for k,v in out.items():
                if v!=run(t,base[t])[k]:signals.add((k,key(t,d)[1][0][0]))
    edges[w]=set()
    for t,claims in art.items():
        assert set(claims)==set(run(t,base[t]))
        for k,(v,fields) in claims.items():
            assert v==run(t,base[t])[k] and set(fields)<=base[t].keys()
            edges[w].update((k,x) for x in fields)
truth={(k,x) for k,s in support.items() for x in s.split()}
votes=collections.Counter(e for a in edges.values() for e in a)
edges['union']=set(votes);edges['majority']={e for e,v in votes.items() if v>=2}
edges['single_effect']=signals
names='votes minvotes single read count deleted jump increase crossing prior_value'.split()
data=[]
for t,b in base.items():
    edits=[{x:v} for x in b for v in [*range(13),None] if v!=b[x]]
    edits.extend(dict(zip(pair,vs)) for pair in itertools.combinations(b,2) for vs in itertools.product([0,12],repeat=2))
    seen=set()
    for d in edits:
        tag=key(t,d)
        if not tag[1] or tag in seen:continue
        seen.add(tag);d=dict(tag[1])
        for k,v in run(t,b).items():
            _,reads=replay(t,k,{})
            count=[votes[k,x] for x in d]
            delta=[z-b[x] for x,z in d.items() if z!=None] or [0]
            features=[max(count),min(count),int(any((k,x) in signals for x in d)),int(bool(reads&d.keys())),len(d),int(None in d.values()),max(map(abs,delta)),int(max(delta)>0),int(0 in d.values()),v]
            after,_=replay(t,k,d)
            data.append(dict(repo=t,claim=k,edit=d,order=len(seen),x=features,benefit=int(after!=v),after=after,unseen=tag not in probed))
def boros(*args):
    return json.loads(subprocess.check_output([sys.executable,'-m','boros','project',*args]))
def train(hold,trainset,test,key="score"):
    with tempfile.TemporaryDirectory() as temp:
        root=Path(temp);data=root/'train.csv';net=root/'net'
        with data.open('w') as f:
            w=csv.writer(f);w.writerow(names+['group','benefit'])
            for r in trainset:
                assert r['repo']!=hold
                w.writerow(r['x']+[r['order'],r['benefit']])
        report=boros('train',data,'--features',*names,'--target','benefit','--task','regression','--group','group','--engine','portable','--out',net)
        tag=report['report_sha256']
        assert boros('verify',net,'--csv',data,'--expect',tag,'--engine','portable')['report_sha256']==tag
        with (root/'eval.csv').open('w') as f:
            w=csv.writer(f);w.writerow(names);w.writerows(r['x'] for r in test)
        boros('predict',net,root/'eval.csv','--expect',tag,'--engine','portable','--out',root/'p')
        for r,v in zip(test,json.load(open(root/'p'))['predictions'],strict=True):r[key]=v
        return dict(rows=len(trainset),report=tag,model=report['files']['model.bnet'])
reports={}
for h in base:
    reports[h]=train(h,[r for r in data if r['repo']!=h for _ in range(4 if r['benefit'] else 1)],[r for r in data if r['repo']==h])
def decide(r):
    v,_,e,b=r['x'][:4];m=r['score']>=.5
    return dict(full=True,effects=e,majority=v>=2,union=v>0,reads=b,boros=m,guarded=m or b)
def score(rows):
    out={}
    for name in decide(rows[0]):
        checks=[r for r in rows if decide(r)[name]]
        missed=[r for r in rows if r['benefit'] and not decide(r)[name]]
        out[name]=dict(checks=len(checks),misses=len(missed),extra=sum(not r['benefit'] for r in checks))
    return out
summary=dict(probes={w:len(a) for w,a in logs.items()},structural={w:dict(found=len(a&truth),false=len(a-truth),missing=sorted(truth-a)) for w,a in edges.items()},total=len(truth),
             all=score(data),unseen=score([r for r in data if r['unseen']]),deletes=score([r for r in data if r['after']==None or r['x'][5]]),fits=reports)
Path(prefix+'results.json').write_text(json.dumps(summary,indent=2)+'\n')
Path(prefix+'decisions.jsonl').write_text(''.join(json.dumps(r,separators=(',',':'))+'\n' for r in data))
print(summary['all'],summary['unseen'])
