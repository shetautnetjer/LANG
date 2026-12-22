import json,tempfile,subprocess as sp
from pathlib import Path
events=json.loads(Path('events.json').read_text())
def at(task,event):
    return next(r['seq'] for r in events if r['task']==task and r['event']==event)
workers=['amber','jade','indigo']
for t in workers:
    assert at(t,'start')<at(t,'submit')<at(t,'accept')<at('score','start')
assert max(at(t,'start') for t in workers)<min(at(t,'submit') for t in workers)
assert at('score','start')<at('score','submit')<at('score','accept')
model=Path('release.aya').read_text()
with tempfile.TemporaryDirectory() as folder:
    path=Path(folder)/'run.aya'
    output={}
    for key,text in {'normal':model,'stale_score':model.replace('change * -> scored=0','change * ->'),
                     'vote_only':model.replace('publish scored==1','publish amber==1 & jade==1')}.items():
        path.write_text(text)
        r=sp.run(['../lang04/persistent','fresh',path],text=True,capture_output=True)
        assert r.returncode==(0 if key=='normal' else 12),r.stderr
        output[key]=json.loads(r.stdout)
    print(json.dumps(output,indent=2))
