"""Harness selects the faculty. A local adapter maps hypothesis branches to worker slots."""
import json,subprocess as sp,sys,hashlib
from pathlib import Path
goal=Path('goal.md').read_bytes()
def board(*args):
    sp.check_call([sys.executable,'../../ade01/board.py',sys.argv[2],*args])
board('init','0','0')
jobs=[]
for name,focus in [('arch','independent discovery'),('snow','independent discovery'),('bay','independent discovery')]:
    message=dict(kind='HYPOTHESIS',stimulus_id=name,raw_text='Test '+focus,attachments={'goal':goal.decode()})
    x=json.loads(sp.check_output([sys.argv[1],'turn','--max-llm-calls','0','--no-identity','--input',json.dumps(message)],env={}))['result']
    ops=x['proposal']['selected_faculties']
    if x['ok'] and not x['external_actions'] and 'HYPOTHESIS_BRANCH' in ops:
        board('add',name,name,'0','0',focus)
        jobs.append(dict(name=name,focus=focus,ops=ops,goal=hashlib.sha256(goal).hexdigest()))
if len(jobs)!=3:raise RuntimeError('unresolved schedule')
board('add','score','aya','0','0','verify finite goals',*[j['name'] for j in jobs])
Path('../../ade08/masked.json').write_text(json.dumps(jobs,indent=2)+'\n')
print(jobs)
