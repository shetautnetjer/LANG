"""Offline Boros risk regression. No use of target post-state in the features."""
import csv, json, sys, subprocess as sp, hashlib, base64, tempfile
from pathlib import Path
from blind import dev,test

from patch_features import encode
patches = json.loads(Path("hunks.json").read_text())
encoded = {k:encode(lines) for k,lines in patches.items()}

def features(r):
    a,b = r['before'],r['after']
    return dict(edits=min(50,r['lines']),relative=min(3,r['lines']/max(1,r['body'])),
                exception=int(r['prior'].startswith('!')),quoted=int(r['x'].startswith("'")),
                length=min(40,len(r['prior'])),peer_delta=int(a!=b),
                size_delta=min(8,abs(len(a)-len(b))),peer_exception=int(b.startswith('!')),
                prior_peer_equal=int(r['prior']==a), **encoded[str(r['pair'])+":"+r['fn']])

def run(*args):
    return json.loads(sp.check_output([sys.executable,'-m','boros','project',*args]))

def fit(tag, names, group):
    with tempfile.TemporaryDirectory() as d:
        tmp=Path(d)
        net=tmp/'model'
        def write(path,rows,training):
            with path.open('w') as f:
                w=csv.writer(f)
                w.writerow(names+(['group','drift'] if training else []))
                for r in rows:
                    x=features(r)
                    w.writerow([x[k] for k in names]+([r['fn']+str(r['pair']),int(r['prior']!=r['actual'])] if training else []))
        train=tmp/'dev.csv'
        write(train,group,True)
        report=run('train',train,'--features',*names,'--target','drift','--task','regression',
                   '--group','group','--engine','portable','--out',net)
        sha=report['report_sha256']
        info=run('verify',net,'--csv',train,'--expect',sha,'--engine','portable')
        assert info['report_sha256']==sha
        print(tag,report['train_rows'],report['test_rows'],info['replay'])
        write(tmp/'test.csv',test,False)
        run('predict',net,tmp/'test.csv','--expect',sha,'--engine','portable','--out',tmp/'pred.json')
        pred=json.loads((tmp/'pred.json').read_text())['predictions']
        if tag=='boros':
            for filename in ['transform.json','report.json','recipe.json']:
                Path(filename).write_bytes((net/filename).read_bytes())
            data=(net/'model.bnet').read_bytes()
            assert hashlib.sha256(data).hexdigest()==report['files']['model.bnet']
            Path('model.bnet.b64').write_bytes(base64.encodebytes(data))
        return pred

all_names=list(features(dev[0]))
names=all_names[:9]
results={k:fit(k,keys,rows) for k,keys,rows in [
    ('boros',names,dev),('early',names,dev[:200]),('no_peer',names[:5],dev),('peer_only',names[5:8],dev),('patch',all_names,dev)]}
Path('scores.json').write_text(json.dumps(results)+'\n')
