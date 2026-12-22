"""Chronological split, one example per transition. Only cost, never a verdict."""
import csv,json,sys,subprocess,tempfile,base64,math,hashlib
from pathlib import Path
def run(*args):
    return json.loads(subprocess.check_output([sys.executable,'-m','boros','project',*args]))
names=['old_count','new_count','old_kib','new_kib','merge']
rows=list(map(json.loads,open('timings.jsonl')))
with tempfile.TemporaryDirectory() as d:
    root=Path(d)
    data=root/'development.csv'
    net=root/'model'
    with data.open('w') as f:
        w=csv.writer(f)
        w.writerow(names+['group','gain'])
        for r in rows:
            if r['index']<=12:
                w.writerow(r['features']+[r['commit'],math.log(r['full']/r['delta'])])
    report=run('train',data,'--features',*names,'--target','gain','--task','regression','--group','group','--engine','portable','--out',net)
    assert run('verify',net,'--csv',data,'--expect',report['report_sha256'],'--engine','portable')['report_sha256']==report['report_sha256']
    for name in ['transform.json','report.json','recipe.json']:
        Path(name).write_bytes((net/name).read_bytes())
    raw=(net/'model.bnet').read_bytes()
    assert hashlib.sha256(raw).hexdigest()==report['files']['model.bnet']
    Path('model.bnet.b64').write_bytes(base64.encodebytes(raw))
    print(report['train_rows'],report['test_rows'],report['score'],report['baseline_score'])
