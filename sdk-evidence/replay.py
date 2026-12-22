"""Use native Bellman reachability for observed edges and for optional candidate exploration."""
import json,sys,subprocess as sp
from collections import Counter
from pathlib import Path
sdk,harness=sys.argv[1:3]
projects=json.load(open(sys.argv[3]))
scores=json.load(open('../lang10/scores.json'))
totals={};routed=[]
for p,d in projects.items():
    files=sorted(d['faults'])
    outputs=sorted(d['trace'])
    for policy in ['static','observed','explore','outage','fallback']:
        edges=[]
        for i,k in enumerate(outputs):
            links=set(d['swan'][k]+d['wings'][k])
            if policy!='static':links.update(d['compiler'])
            if policy in ('observed','explore'):links.update(d['trace'][k])
            if policy=='fallback':links.update(files)
            predicted=max(files,key=lambda f:scores[p][k][f]['boros'])
            for j,f in enumerate(files):
                if f in links or policy=='explore' and f==predicted:
                    edges.append(dict(action=j,**{'from':i},to=len(outputs)+j,edge_kind='observed' if f in links else 'predicted'))
        row=totals.setdefault(policy,Counter())
        for j,f in enumerate(files):
            req=dict(num_states=len(outputs)+len(files),goal_states=[len(outputs)+j],horizon=1,transitions=edges,allow_predicted_edges=policy=='explore')
            res=json.loads(sp.check_output([sdk,'bellman-reach'],input=json.dumps(req).encode()))['result']
            assert res['ok']
            for i,k in enumerate(outputs):
                for op in ('edit','delete'):
                    hit=k in d['faults'][f][op]
                    test=res['values'][i]>0
                    row.update(checks=int(test),miss=int(hit and not test),affected=int(hit),total=1)
        if policy=='observed':
            stimulus=dict(kind='OBSERVATION',raw_text=p+' dependency inventory',attachments={'relations':edges})
            result=json.loads(sp.check_output([harness,'turn','--no-identity','--max-llm-calls','0','--input',json.dumps(stimulus)],env={}))['result']
            assert result['ok'] and not result['external_actions']
            routed.append(result['proposal']['selected_faculties'])
assert totals['observed']['miss']==0 and totals['observed']['checks']==48
assert totals['static']['miss']==28 and totals['outage']['miss']>0 and totals['fallback']['miss']==0
print(json.dumps(dict(totals=totals,routes=routed),indent=2))
