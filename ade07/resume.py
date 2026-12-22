"""Run from lang16. Durable local derived evidence under a single trusted scheduler."""
import sqlite3,sys,subprocess,json,tempfile,hashlib,os
from pathlib import Path
sys.path.insert(0,os.getcwd())
from temporal import actual,cases,oracle
import cachetools
def digest(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True).encode()).hexdigest()
def run(path,mode,limit):
    db=sqlite3.connect(path)
    db.execute('CREATE TABLE IF NOT EXISTS results(name PRIMARY KEY, revision, payload, checksum)')
    def file(p):return digest(Path(p).read_text())
    base=[mode,file('goal.md'),file('temporal.py'),file(__file__),file(cachetools.__file__)]
    log=[];evidence={}
    for name in ['reed','rain','clay','goal']:
        revision=digest([base,file(name+'.json')] if name!='goal' else [base,evidence])
        row=db.execute('SELECT revision,payload,checksum FROM results WHERE name=?',(name,)).fetchone()
        if row and row[0]==revision and digest(row[:2])==row[2]:
            payload=row[1]
        else:
            if len(log)>=limit:return dict(ran=log,status='pending')
            if name=='goal':
                failures=sorted(set(sum([json.loads(v[1]) for v in evidence.values()],[])))
            else:
                failures=[s for s in cases(name) if actual(s,mode)!=oracle(s)]
            payload=json.dumps(failures)
            with db:
                db.execute('REPLACE INTO results VALUES(?,?,?,?)',(name,revision,payload,digest([revision,payload])))
            log.append(name)
        evidence[name]=[revision,payload]
    return dict(ran=log,status='reopen' if json.loads(payload) else 'sample_agrees',failures=json.loads(payload))
if len(sys.argv)>1:
    print(json.dumps(run(sys.argv[1],sys.argv[2],int(sys.argv[3]))))
else:
    with tempfile.TemporaryDirectory() as tmp:
        db=tmp+'/jobs.db'
        def call(mode='correct',limit=4):
            return json.loads(subprocess.check_output([sys.executable,__file__,db,mode,str(limit)]))
        out=[call(limit=2),call(),call()]
        with sqlite3.connect(db) as conn:conn.execute("UPDATE results SET payload='broken' WHERE name='rain'")
        out.extend([call(),call('no_update',1),call('no_update'),call()])
        assert [len(r['ran']) for r in out]==[2,2,0,1,1,3,4]
        assert [r['status'] for r in out]==['pending','sample_agrees','sample_agrees','sample_agrees','pending','reopen','sample_agrees']
        Path('../ade07/recovery.json').write_text(json.dumps(out,indent=2)+'\n')
        print(out)
