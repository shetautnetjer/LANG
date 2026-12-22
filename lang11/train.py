import sys,json,csv,subprocess as sp,tempfile,base64,hashlib
from source import training,suite,features,Path
def run(*args):
    return json.loads(sp.check_output([sys.executable,'-m','boros','project',*args]))
names='literal direct in_registry alias_count read_count concat registry_size key_alias'.split()
rows=list(training())
with tempfile.TemporaryDirectory() as tmp:
    data=Path(tmp)/'probes.csv'; net=Path(tmp)/'net'
    with data.open('w') as f:
        w=csv.writer(f); w.writerow(names+['group','failure'])
        for r,o in zip(rows,suite(rows),strict=True): w.writerow(features(r)+[r['group'],int(bool(o['fails']))])
    report=run('train',data,'--features',*names,'--target','failure','--task','regression','--group','group','--engine','portable','--out',net)
    assert run('verify',net,'--csv',data,'--expect',report['report_sha256'],'--engine','portable')['report_sha256']==report['report_sha256']
    for name in ['transform.json','report.json','recipe.json']:
        Path(name).write_bytes((net/name).read_bytes())
    raw=(net/'model.bnet').read_bytes()
    assert hashlib.sha256(raw).hexdigest()==report['files']['model.bnet']
    Path('model.bnet.b64').write_bytes(base64.encodebytes(raw))
