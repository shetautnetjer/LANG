"""Run from lang17. Exercise a dependency switch with same-value results."""
import sys,os,json,sqlite3,tempfile,subprocess
from pathlib import Path
sys.path.insert(0,os.getcwd())
from reference import base,replay,run
changes=[{},dict(age=8),dict(remote=4),dict(local=3),dict(trust=1),dict(remote=7),dict(age=1),dict(local=6)]
def step(path,i,refresh):
    db=sqlite3.connect(path)
    db.execute('CREATE TABLE IF NOT EXISTS claims(id PRIMARY KEY,val,reads)')
    state={k:v for d in changes[:i+1] for k,v in d.items()}
    expected=run('archive',base['archive']|state)
    checked=[];wrong=[];deps={}
    with db:
        for k in expected:
            old=db.execute('SELECT val,reads FROM claims WHERE id=?',(k,)).fetchone()
            if not old or set(json.loads(old[1]))&changes[i].keys():
                val,read=replay('archive',k,state)
                checked.append(k)
                fields=sorted(read) if refresh or not old else json.loads(old[1])
                db.execute('REPLACE INTO claims VALUES(?,?,?)',(k,val,json.dumps(fields)))
            else:val,fields=old[0],json.loads(old[1])
            if val!=expected[k]:wrong.append(k)
            deps[k]=fields
    return dict(edit=changes[i],checked=checked,wrong=wrong,published_reads=deps['published'])
if len(sys.argv)>1:print(json.dumps(step(sys.argv[1],int(sys.argv[2]),sys.argv[3]=='refresh')))
else:
    with tempfile.TemporaryDirectory() as tmp:
        for mode in ('refresh','frozen'):
            trace=[json.loads(subprocess.check_output([sys.executable,__file__,tmp+'/'+mode,str(i),mode])) for i in range(len(changes))]
            print(mode,sum(len(s['checked']) for s in trace),sum(len(s['wrong']) for s in trace))
            assert any(s['wrong'] for s in trace)==(mode=='frozen')
            Path('../ade08/'+mode+'.json').write_text(json.dumps(trace,indent=2)+'\n')
