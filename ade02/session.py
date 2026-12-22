"""Initialize a local runner board, or export a completed native-worker run."""
import json,sys,hashlib
from pathlib import Path
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'ade01'))
from board import execute,connect
def setup(db):
    execute(db,'init',0,0)
    for key in ['garden','travel']:
        execute(db,'add',key,key,0,0,f'Author held-out {key} routing fixture under lang11/{key}.json. Submit path and coverage note. Unmetered context.')
    execute(db,'add','reviewer','review',0,0,'Independently evaluate fixture validity and runtime evidence','garden','travel')
def export(db):
    events=execute(db,'history')
    assert all(r['state']=='accepted' for r in execute(db,'show')['tasks'])
    def seq(task,event):
        return next(r['seq'] for r in events if r['task']==task and r['event']==event)
    for k in ('garden','travel'):
        assert seq(k,'start')<seq(k,'submit')<seq(k,'accept')<seq('reviewer','start')
    assert seq('reviewer','start')<seq('reviewer','submit')<seq('reviewer','accept')
    assert max(seq(t,'start') for t in ['garden','travel'])<min(seq(t,'submit') for t in ['garden','travel'])
    evidence={f:hashlib.sha256((root/'lang11'/f).read_bytes()).hexdigest() for f in ('garden.json','travel.json')}
    return dict(tokens=None,billing=None,artifacts=evidence,history=events)
if __name__=='__main__':
    cmd,path=sys.argv[1:]
    db=connect(path)
    if cmd=='init':setup(db)
    elif cmd=='export':print(json.dumps(export(db),indent=2))
    else:raise SystemExit('init or export')
