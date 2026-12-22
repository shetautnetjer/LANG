"""Generate local work tickets only when the native harness reports capability missing."""
import json,subprocess as sp,sys,hashlib
from pathlib import Path
example=dict(goal='verify',revision='initial',budget=1,workers=1,jobs=[dict(id='test',needs=[],cost=1)])
def turn(kind,text,att):
    payload=dict(kind=kind,raw_text=text,attachments=att)
    p=sp.run([sys.argv[1],'turn','--no-identity','--max-llm-calls','0','--input',json.dumps(payload)],capture_output=True,env={})
    res=json.loads(p.stdout)['result']
    assert not res['external_actions'] and res['cost']['llm_calls']==0
    return res
initial=turn('EXPLICIT_TASK','Schedule verification work',dict(work_board=example))
contract=hashlib.sha256(Path('CONTRACT.md').read_bytes()).hexdigest()
missing=not initial.get('work_plan')
tickets=[]
if missing:
    for role in ['builder','verifier']:
        r=turn('HYPOTHESIS','Develop and test a missing work planner',dict(role=role,contract=contract))
        if r['ok'] and 'HYPOTHESIS_BRANCH' in r['proposal']['selected_faculties']:
            tickets.append(dict(role=role,contract=contract,ops=r['proposal']['selected_faculties']))
print(json.dumps(dict(missing=missing,tickets=tickets,plan=initial.get('work_plan')),indent=2))
