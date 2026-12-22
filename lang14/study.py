import json,random,csv,subprocess,tempfile,sys,concurrent.futures
from pathlib import Path
db=json.load(open('traces.json'))
def shape(a):
    if isinstance(a,list):
        if not a or any(v in ('',[]) for v in a):return 'empty'
        if any(isinstance(v,list) for v in a):return 'nested'
    return 'other'
# Frozen structural traits of eventual failing inputs missed by weighted LANG-13
past=[json.loads(l) for l in open('../lang13/decisions.jsonl')]
miss=set()
for t in ('flag','more','text','packaging'):
    rows=[r for r in past if r['target']==t and r['bug'] and r['order']==-1]
    if any(r['weighted']<.5 for r in rows):miss.add(shape(rows[-1]['args']))
def dep(t,a):
    if t=='date':return min(2,a.count(':'))
    if t=='path':return 0 if any(s in ('.','./','') for s in a) else 1 if any('/' in s for s in a) else 2
    if t=='map':return 0 if not a[1] else 1 if a[0]=='list' else 2
    return 0 if any(0x1160<=ord(c)<=0x11ff for c in a) else 1 if any(ord(c)>127 for c in a) else 2
def trajectory(t,k,o):
    tests=db[t]['tests']
    pool=list(range(3,len(tests)))
    if o<0:pool.reverse()
    if o>0:random.Random(o).shuffle(pool)
    seq=list({str(tests[j][0]):j for j in pool}.values())
    seen=set();done=set();last=0
    def diff(j):return tests[j][k][0]!=tests[j][2][0]
    assert not diff(0)
    for i,j in enumerate(seq):
        old=len(seen);seen.update(tests[last][k][1]);done.add(dep(t,tests[last][0]))
        a=tests[j][0]
        x=[i,len(seq)-i,i/len(seq),sum(tests[z][0]==a for z in pool),
           len(seen),len(seen)-old,3-len(done),int(dep(t,a) not in done),
           int(shape(a) in miss),sum(shape(tests[z][0]) in miss for z in seq[i:])]
        yield dict(repo=t,order=o,k=k,j=j,x=x,benefit=int(any(map(diff,seq[i:]))),hit=diff(j))
        if diff(j):break
        last=j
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
def fit(job):
    global names
    h,n=job
    names='step left fraction support lines gain pending novel prior remaining'.split()[:n]
    def subset(data,training):
        return [dict(r,x=r['x'][:n]) for r in data if (r['repo']!=h)==training for _ in range(10 if training and r['benefit'] else 1)]
    ev=subset(test,False)
    report=train(h,subset(training,True),ev)
    return h,n,report,[r['score'] for r in ev]
def examples(orders):
    return [r for t in db for k in (1,3) for o in orders for r in trajectory(t,k,o)]
if __name__=='__main__':
    training=examples(range(1,13));test=examples([0,-1]);reports={}
    with concurrent.futures.ProcessPoolExecutor(3) as pool:
        for h,n,report,scores in pool.map(fit,[(t,n) for t in db for n in [4,6,8,10]]):
            reports[h+str(n)]=report
            for r,s in zip([r for r in test if r['repo']==h],scores,strict=True):r[str(n)]=s
    for fname,data in [('decisions',test),('training',training),('fits',reports)]:
        Path(fname+'.json').write_text(json.dumps(data,separators=(',',':'))+'\n')
    print(len(training),len(test),miss)
