import sys,json,itertools as it,base64,gzip,hashlib,subprocess as sp,tempfile
from pathlib import Path
sys.path.insert(0,str(Path('../lang14').resolve()))
import os
os.chdir("../lang14")
import study
os.chdir("../lang15")
from toolz import partition_all
from sortedcontainers import SortedList
from cachetools import LRUCache
from importlib.metadata import version
import toolz,sortedcontainers,cachetools
assert (toolz.__version__,sortedcontainers.__version__,cachetools.__version__)==('0.12.1','2.4.0','5.3.3')
domains={'chunk':[[l,n] for l in range(11) for n in range(1,5)],
         'sorted':[[list(v),x] for length in range(4) for v in it.product(range(-1,2),repeat=length) for x in range(-1,2)],
         'cache':[''.join(w) for n in range(1,5) for w in it.product('ABCabc',repeat=n)]}
def expected(t,a):
    if t=='chunk':
        l,n=a
        return [list(range(i,min(l,i+n))) for i in range(0,l,n)]
    if t=='sorted':
        v,x=a
        b=sorted(v+[x])
        if 0 in b:b.remove(0)
        return [b,sum(y<x for y in b)]
    keys=[]
    for c in a:
        k=c.upper()
        if k in keys:keys.remove(k)
        elif c.islower():continue
        keys=(keys+[k])[-2:]
    return sorted(keys)
def actual(t,a,f):
    if t=='chunk':
        l,n=a
        r=list(map(list,partition_all(n,iter(range(l)))))
        if f==1 and l%n:r.pop()
        if f==2 and not l:r.append([])
        if f==3 and l==2*n and n>1:r.reverse()
        return r
    if t=='sorted':
        v,x=a
        b=SortedList(v);b.add(x)
        if f!=1:b.discard(0)
        if f==2:
            while 0 in b:b.discard(0)
        return [list(b),b.bisect_right(x) if f==3 else b.bisect_left(x)]
    cache=LRUCache(maxsize=3 if f==1 else 2)
    for c in a:
        if c.isupper():
            if f!=2 or c not in cache:cache[c]=1
        elif f!=3:cache.get(c.upper())
    return sorted(cache)
def classes(t,a):
    if t=='chunk':return 0 if not a[0] else 1 if a[0]%a[1] else 2
    if t=='sorted':return min(2,(a[0]+[a[1]]).count(0))
    return 0 if a.isupper() else 1 if a.islower() else 2
def observe(t,a,f):
    lines=set()
    def trace(frame,event,arg):
        if frame.f_globals.get('__name__','').split('.')[0] in ('cachetools','sortedcontainers','toolz'):
            if event=='line':lines.add((frame.f_code.co_filename,frame.f_lineno))
            return trace
    sys.settrace(trace)
    try:value=actual(t,a,f)
    finally:sys.settrace(None)
    assert lines
    return value!=expected(t,a),lines
def train(ev):
    training=json.loads(gzip.decompress(base64.b64decode(Path('../lang14/training.json.gz.b64').read_bytes())))
    study.names='step left fraction support lines gain pending novel prior remaining'.split()
    return study.train('heldout',[r for r in training for _ in range(10 if r['benefit'] else 1)],ev)
jobs=json.load(open('../ade06/jobs.json'))
assert len(jobs)==3 and all(j['goal']==hashlib.sha256(Path('goal.md').read_bytes()).hexdigest() for j in jobs)
agents=[json.load(open(j['name']+'.json')) for j in jobs]
plans={};evaluation=[]
for t,domain in domains.items():
    for agent in agents:
        assert len(set(map(str,agent[t])))==len(agent[t])==8 and all(a in domain for a in agent[t])
    pool=[domain.index(a) for group in zip(*(agent[t] for agent in agents)) for a in group]
    seq=list(dict.fromkeys(pool))
    if "--reverse" in sys.argv:seq.reverse()
    for f in range(4):
        seen=set();covered=set();gain=0;steps=[]
        for i,j in enumerate(seq):
            x=[i,len(seq)-i,i/len(seq),pool.count(j),len(seen),gain,3-len(covered),int(classes(t,domain[j]) not in covered),
               int(study.shape(domain[j]) in study.miss),sum(study.shape(domain[z]) in study.miss for z in seq[i:])]
            if i:
                row=dict(x=x,j=j)
                evaluation.append(row);steps.append(row)
            hit,ls=observe(t,domain[j],f)
            gain=len(ls-seen);seen.update(ls);covered.add(classes(t,domain[j]))
        plans[t,f]=(seq,steps)
report=train(evaluation)
results=[]
for (t,f),(seq,steps) in plans.items():
    domain=domains[t]
    # Independent audit over all cases, even after the first counterexample.
    failures=[j for j,a in enumerate(domain) if actual(t,a,f)!=expected(t,a)]
    def check(order):
        for i,j in enumerate(order):
            if j in failures:return [i+1,'difference',j]
        return [len(order),'verified' if set(order)==set(range(len(domain))) else 'unresolved',None]
    prefix=[seq[0]]
    for row in steps:
        if row['score']<.5:break
        prefix.append(row['j'])
    full=list(range(len(domain)))
    r=dict(project=t,fault=f,size=len(domain),failures=len(failures),full=check(full),agents=check(seq),boros=check(prefix),
        guarded=check(prefix+[j for j in full if j not in prefix]),agent_full=check(seq+[j for j in full if j not in seq]),order=seq,scores=[round(row['score'],6) for row in steps])
    assert r['guarded'][1]==r['full'][1]
    results.append(r)
Path('reverse.json' if '--reverse' in sys.argv else 'results.json').write_text(json.dumps(dict(report=report,runs=results),indent=2)+'\n')
for p in ('full','agents','boros','guarded','agent_full'):
    print(p,sum(r[p][0] for r in results),[r[p][1] for r in results].count('difference'),[r[p][1] for r in results].count('verified'))
