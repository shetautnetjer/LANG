"""Optional audit simulation. No learned output can authorize publication."""
from pathlib import Path
import base64,csv,hashlib,json,random,subprocess,sys,tempfile
def generate(seed,groups):
    rng=random.Random(seed)
    for group in range(groups):
        drift=rng.random()*.06
        for _ in range(32):
            age=rng.randrange(8)
            changes=rng.randrange(4)
            shared=rng.randint(0,1)
            p=min(0.95,drift+.02*age+.07*changes+.18*shared+.10*(age>=5 and changes>1))
            bad=int(rng.random()<p)
            yield ([age,changes,shared],group,bad,rng.choice([5,10,25,50]),rng.choice([1,2,4,8]),p)
def run(*args):
    return json.loads(subprocess.check_output([sys.executable,'-m','boros','project',*args]))
train=list(generate(701,64))
tests=[list(generate(seed,32)) for seed in range(702,722)]
def evaluate(risk,test):
    checks=errors=fees=loss=0
    for score,(_,_,bad,damage,cost,_) in zip(risk,test,strict=True):
        if score*damage>cost:
            checks+=1
            fees+=cost
        elif bad:
            errors+=1
            loss+=damage
    return dict(checks=checks,misses=errors,fees=fees,loss=loss,total=loss+fees)
with tempfile.TemporaryDirectory() as d:
    root=Path(d)
    data=root/'train.csv'
    inp=root/'test.csv'
    net=root/'model'
    names=['age','changes','shared']
    with data.open('w') as f:
        w=csv.writer(f)
        w.writerow(names+['group','bad'])
        for x,g,b,*_ in train:w.writerow(x+[g,b])
    with inp.open('w') as f:
        w=csv.writer(f)
        w.writerow(names)
        for batch in tests:
            for x,*_ in batch:w.writerow(x)
    report=run('train',data,'--features',*names,'--target','bad','--task','regression','--group','group','--engine','portable','--out',net)
    sha=report['report_sha256']
    assert run('verify',net,'--csv',data,'--expect',sha,'--engine','portable')['report_sha256']==sha
    run('predict',net,inp,'--expect',sha,'--engine','portable','--out',root/'pred.json')
    scores=[max(0,min(1,x)) for x in json.loads((root/'pred.json').read_text())['predictions']]
    for name in ['transform.json','report.json','recipe.json']:
        Path(name).write_bytes((net/name).read_bytes())
    raw=(net/'model.bnet').read_bytes()
    assert hashlib.sha256(raw).hexdigest()==report['files']['model.bnet']
    Path('model.bnet.b64').write_bytes(base64.encodebytes(raw))
    avg=sum(row[2] for row in train)/len(train)
    batches=[]
    for i,test in enumerate(tests):
        policies=dict(always=[2]*len(test),never=[0]*len(test),mean=[avg]*len(test),boros=scores[i*1024:(i+1)*1024],
                      generator=[r[5] for r in test],perfect=[2*r[2] if r[3]>r[4] else 0 for r in test])
        batches.append({k:evaluate(v,test) for k,v in policies.items()})
    totals={k:{f:sum(b[k][f] for b in batches) for f in batches[0][k]} for k in policies}
    print(json.dumps(dict(first=batches[0],totals=totals,lower_than_mean=sum(b['boros']['total']<b['mean']['total'] for b in batches)),indent=2))
