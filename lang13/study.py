import json, csv, tempfile, subprocess, sys, random
from pathlib import Path
from collect import workers,rules
rows=[json.loads(s) for s in open('pairs.jsonl')]
repos=sorted({r['repo'] for r in rows})
def cases(t):
    base=[r for r in rows if r['target']==t and r['worker']=='rules']
    assert len(base)==4 and base[0]['old']==base[0]['fixed']
    pool=sorted([r for r in rows if r['target']==t and r['worker']!='rules'],key=lambda r:r['rank'])
    return base,pool
def hit(r,bug):return bug and r['old']!=r['fixed']
def unique(pool):
    seen=set()
    for r in pool:
        key=str(r['args'])
        if key not in seen:
            seen.add(key)
            yield r
names=['completed','left','fraction','support']
def trajectory(t,order,bug):
    base,pool=cases(t)
    if order==-1:pool.reverse()
    if order>0:random.Random(order).shuffle(pool)
    seq=list(unique(pool))
    for i,r in enumerate(seq):
        x=[i,len(seq)-i,i/len(seq),sum(a['args']==r['args'] for a in pool)]
        yield dict(repo=r['repo'],target=t,order=order,bug=bug,x=x,benefit=int(any(hit(a,bug) for a in seq[i:])),found=hit(r,bug),args=r['args'])
        if hit(r,bug):break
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
def run():
    trainset=[r for t in rules for order in range(1,33) for b in [True,False] for r in trajectory(t,order,b)]
    test=[r for t in rules for order in [0,-1] for b in [True,False] for r in trajectory(t,order,b)]
    reports={h:train(h,[r for r in trainset if r['repo']!=h],[r for r in test if r['repo']==h]) for h in repos}
    weighted=[r for r in trainset for _ in range(10 if r['benefit'] else 1)]
    for h in repos:
        reports[h+'-weighted']=train(h,[r for r in weighted if r['repo']!=h],[r for r in test if r['repo']==h],'weighted')
    for name,data in [('train',trainset),('decisions',test)]:
        Path(name+'.jsonl').write_text(''.join(json.dumps(r)+'\n' for r in data))
    results={}
    for order in [0,-1]:
        out={}
        for policy in ['smoke','rules','coral','majority','union','boros','first-only','weighted']:
            counts=[0,0];found=[]
            for t in rules:
                base,pool=cases(t)
                if order:pool.reverse()
                for b in [True,False]:
                    n=1;detected=False
                    if policy in ('boros','weighted'):
                        for r in test:
                            if (r['target'],r['bug'],r['order'])!=(t,b,order):continue
                            if r['weighted' if policy=='weighted' else 'score']<.5:break
                            n+=1
                            if r['found']:detected=True;break
                    elif policy=='majority':
                        votes=set()
                        for a in pool:
                            if a['worker'] in votes:continue
                            n+=1
                            if hit(a,b):votes.add(a['worker'])
                            if len(votes)>=2:detected=True;break
                    else:
                        seq={'smoke':[],'rules':base[1:],'coral':[a for a in pool if a['worker']=='coral'],'union':list(unique(pool)),'first-only':pool[:1]}[policy]
                        for a in seq:
                            n+=1
                            if hit(a,b):detected=True;break
                    counts[int(not b)]+=n
                    if detected:assert b;found.append(t)
            out[policy]=dict(pairs=counts,detected=len(found),missed=sorted(set(rules)-set(found)))
        results['reverse' if order else 'ranked']=out
    result=dict(reports=reports,results=results)
    Path('results.json').write_text(json.dumps(result,indent=2)+'\n')
    print(result)
if __name__=='__main__':run()
