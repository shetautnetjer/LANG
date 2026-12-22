"""Local process-level checkpoint proof of concept. No VM snapshot is assumed."""
import hashlib,sys,sqlite3,tempfile,subprocess as sp,json
from pathlib import Path
base=Path(__file__).resolve().parents[1]/'lang12'
sys.path.insert(0,str(base))
import service
def digest(raw):return hashlib.sha256(raw).hexdigest()
def worker(path,limit):
    data=(base/'new_tests.json').read_bytes()
    pin=digest(data+(base/'service.py').read_bytes())
    rows=json.loads(data)
    with sqlite3.connect(path,timeout=10) as db:
        db.execute('BEGIN IMMEDIATE')
        db.execute('CREATE TABLE IF NOT EXISTS checkpoint(id INTEGER PRIMARY KEY, revision TEXT NOT NULL, result TEXT NOT NULL)')
        prior=db.execute('SELECT * FROM checkpoint ORDER BY id').fetchall()
        for i,(idx,revision,output) in enumerate(prior):
            if idx!=i or revision!=pin or output!=rows[i]['expected']:raise ValueError('stale or invalid checkpoint')
        n=len(prior)
        for idx,r in enumerate(rows[n:n+limit],n):
            result=getattr(service,r['fn'])(**r['args'])
            if result!=r['expected']:raise ValueError('failed assertion')
            db.execute('INSERT INTO checkpoint VALUES(?,?,?)',(idx,pin,result))
        print(json.dumps(dict(reused=n,executed=min(limit,len(rows)-n),pin=pin)))
if len(sys.argv)>1:worker(sys.argv[1],int(sys.argv[2]))
else:
    with tempfile.TemporaryDirectory() as d:
        db=Path(d)/'work.db'
        def run(count):return json.loads(sp.check_output([sys.executable,__file__,db,str(count)]))
        first,resumed,retry=run(2),run(6),run(6)
        assert [(r['reused'],r['executed']) for r in (first,resumed,retry)]==[(0,2),(2,4),(6,0)]
        with sqlite3.connect(db) as c:c.execute("update checkpoint set revision='old' where id=1")
        p=sp.run([sys.executable,__file__,db,'6'],capture_output=True,text=True)
        assert p.returncode and 'stale or invalid checkpoint' in p.stderr
        print(json.dumps(dict(first=first,resumed=resumed,retry=retry,stale_rejected=True),indent=2))
