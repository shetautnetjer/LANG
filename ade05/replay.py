import json,subprocess as sp,sys,tempfile
from pathlib import Path
root=Path('../lang14')
db=json.load(open(root/'traces.json'))
rows=json.load(open(root/'decisions.json'))
model=Path('gate.aya').read_text()
with tempfile.TemporaryDirectory() as tmp:
    f=Path(tmp)/'model.aya'
    for s,expected in [(model,0),(model.replace('finish intent==1 & tested==1 & conflict==0','finish intent==1'),12),(model.replace('conflict=0 closed=0\nstep finish','conflict=0\nstep finish'),12)]:
        f.write_text(s)
        assert sp.run(['../lang04/persistent','fresh',f],capture_output=True).returncode==expected
def gate(goal,evidence,rev):
    if not goal or not evidence or any(v[0]!=rev for v in evidence.values()):return 'unresolved'
    if any(v[1] for v in evidence.values()):return 'difference'
    return 'checked' if set(goal)<=evidence.keys() else 'unresolved'
assert gate([0],{0:('old',False)},'current')=='unresolved'
assert gate([0,1],{0:('current',False)},'current')=='unresolved'
assert gate([],{0:(1,False)},1)=='unresolved'
events=[]
results={}
for order in [0,-1]:
    summary={}
    for mode in ['first','all','4','6','8','10','contract','guarded']:
        count=alerts=rescued=0;miss=[]
        for t,d in db.items():
            for k in [1,3]:
                tests=d['tests'];rev=(t,k);evidence={}
                def run(j):
                    evidence[j]=(rev,tests[j][k][0]!=tests[j][2][0])
                run(0)
                if mode!='contract':
                    for r in rows:
                        if (r['repo'],r['k'],r['order'])!=(t,k,order):continue
                        if mode=='first' and len(evidence)>1:break
                        if mode not in ['first','all'] and r['10' if mode=='guarded' else mode]<.5:break
                        run(r['j'])
                        if evidence[r['j']][1]:break
                goal=[0,1,2]
                state=gate(goal,evidence,rev)
                before=len(evidence)
                if mode in ['contract','guarded']:
                    for j in goal[1:]:
                        if state!='unresolved':break
                        run(j);state=gate(goal,evidence,rev)
                    assert state!='unresolved'
                    if mode=='guarded':
                        events.append(dict(task=t,version=k,order=order,exploration=before,checks=list(evidence),status=state))
                        rescued+=int(k==1 and state=='difference' and len(evidence)>before)
                count+=len(evidence)
                if k==1 and state!='difference':miss.append(t)
                if k==3 and state=='difference':alerts+=1
        summary[mode]=dict(checks=count,miss=miss,control_alerts=alerts,recovered=rescued)
    results[str(order)]=summary
print(json.dumps(results))
Path('results.json').write_text(json.dumps(results,indent=2)+'\n')
if len(sys.argv)>1:
    for event in events:
        kind='CONTRADICTION' if event['status']=='difference' else 'OBSERVATION'
        msg=dict(kind=kind,raw_text=event['task']+' '+event['status'],attachments=event)
        p=sp.run([sys.argv[1],'turn','--no-identity','--max-llm-calls','0','--input',json.dumps(msg)],capture_output=True,env={})
        x=json.loads(p.stdout)['result']
        assert not x['external_actions']
        event.update(kind=kind,route=x['proposal']['selected_faculties'],ok=x['ok'],error=x['error'],outcome=x['outcome_kind'])
    Path('routes.json').write_text(json.dumps(events,indent=2)+'\n')
