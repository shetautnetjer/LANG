"""Regress signed savings in ms on prior and additional development timings."""
import base64,csv,hashlib,json,math,os,statistics,subprocess as sp,sys,tempfile
from pathlib import Path
med=statistics.median
def load(setname):
    return list(map(json.loads,Path(setname+'.jsonl').read_text().splitlines()))

def features(x):
    return [math.log2(1+x['kb']), x['changes'], x['initial'], x['rule'],
            x['comparisons']/x['steps'], x['guard_delta']/x['steps']]
names='size edits root property rule_density guard_delta'.split()

def run(*args):
    return json.loads(sp.check_output([sys.executable,'-m','boros','project',*args]))

def table(path,rows,training,task='regression'):
    with path.open('w') as f:
        writer=csv.writer(f)
        writer.writerow(names+(['group','strategy'] if training else []))
        for r in rows:
            values=features(r['features'])
            if training:
                delta=med(r['fresh'])-med(r['resume'])
                target=delta if task=='regression' else ('R' if delta>0 else 'F')
                values += [r['family']+str(r['n']), target]
            writer.writerow(values)

def train(tmp,task='regression'):
    path=tmp/'data.csv'
    table(path,dev,True,task)
    net=tmp/'model'
    report=run('train',path,'--features',*names,'--target','strategy','--task',task,
               '--group','group','--engine','portable','--out',net)
    sha=report['report_sha256']
    assert run('verify',net,'--csv',path,'--expect',sha,'--engine','portable')['report_sha256']==sha
    if task=="classification": return net,sha
    for name in ['transform.json','report.json','recipe.json']:
        Path(name).write_bytes((net/name).read_bytes())
    data=(net/'model.bnet').read_bytes()
    assert hashlib.sha256(data).hexdigest()==report['files']['model.bnet']
    Path('model.bnet.b64').write_bytes(base64.encodebytes(data))
    print(report['train_rows'],report['test_rows'],report['score'],report['baseline_score'])
    return net,sha

def predict(tmp,net,sha,rows):
    inp=tmp/'input.csv'
    out=tmp/'output.json'
    out.unlink(missing_ok=True)
    table(inp,rows,False)
    run('predict',net,inp,'--expect',sha,'--engine','portable','--out',out)
    return json.loads(out.read_text())['predictions']

if __name__=='__main__':
    with tempfile.TemporaryDirectory() as folder:
        tmp=Path(folder)
        sys.path.insert(0,str(Path("../lang04").resolve()))
        from auto import choose
        extra=load("extra")
        dev=load("../lang04/train")+[r for r in extra if r["family"]!="launch"]
        net,sha=train(tmp)
        baseline=tmp/'baseline'
        baseline.mkdir()
        classifier,tag=train(baseline,'classification')
        result={}
        for group,rows in [('new',[r for r in extra if r['family']=='launch']),('previous',load('../lang04/test')),('scale',load('../lang04/scale'))]:
            estimates=predict(tmp,net,sha,rows)
            costs=[dict(F=med(r['fresh']),R=med(r['resume'])) for r in rows]
            best=[min(c,key=c.get) for c in costs]
            floor=sum(min(c.values()) for c in costs)
            result[group]={'predicted_ms':estimates}
            for method,p in dict(cost=['R' if x>0 else 'F' for x in estimates],matched=predict(baseline,classifier,tag,rows),previous=choose([r['features'] for r in rows]),resume='R'*len(rows),fresh='F'*len(rows),oracle=best).items():
                assert len(p)==len(rows)
                total=sum(c[x] for c,x in zip(costs,p))
                result[group][method]=dict(route=''.join(p),ms=round(total,3),regret_ms=round(total-floor,3),errors=sum(a!=b for a,b in zip(p,best)))
                print(group,method,result[group][method])
        Path('cost.json').write_text(json.dumps(result,indent=2)+'\n')
