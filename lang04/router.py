"""Train only on three LANG-03 generators. Timing features never enter inference."""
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

def table(path,rows,training):
    with path.open('w') as f:
        writer=csv.writer(f)
        writer.writerow(names+(['group','strategy'] if training else []))
        for r in rows:
            values=features(r['features'])
            if training:
                values += [r['family']+str(r['n']), 'R' if med(r['resume'])<med(r['fresh']) else 'F']
            writer.writerow(values)

def train(tmp):
    path=tmp/'data.csv'
    table(path,load('train'),True)
    net=tmp/'model'
    report=run('train',path,'--features',*names,'--target','strategy','--task','classification',
               '--group','group','--engine','portable','--out',net)
    sha=report['report_sha256']
    assert run('verify',net,'--csv',path,'--expect',sha,'--engine','portable')['report_sha256']==sha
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
    table(inp,rows,False)
    run('predict',net,inp,'--expect',sha,'--engine','portable','--out',out)
    return ''.join(json.loads(out.read_text())['predictions'])

if __name__=='__main__':
    with tempfile.TemporaryDirectory() as folder:
        tmp=Path(folder)
        net,sha=train(tmp)
        rows=load('test')
        if '--scale' in sys.argv: rows+=load('scale')
        pred=predict(tmp,net,sha,rows)
        print(pred)
        Path('predictions.txt').write_text(pred+'\n')
