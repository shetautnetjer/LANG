"""Evaluate deployed C++ scores against Boros portable and held-system labels."""
import collections,json,subprocess,sys
from pathlib import Path
from train import rows
exe=sys.argv[1]
def call(board):
    payload={'raw_text':'Plan checks','kind':'EXPLICIT_TASK','attachments':{'work_board':board}}
    r=json.loads(subprocess.check_output([exe,'turn','--no-identity','--max-llm-calls','0'],input=json.dumps(payload).encode(),env={}))['result']
    assert not r['external_actions'] and r['cost']['llm_calls']==0
    return r['work_plan']
def run():
    expected=json.load(open('parity.json'))['predictions']
    held=[(c,r) for c,r in rows() if r['repo']=='archive']
    groups=collections.defaultdict(list)
    for (c,r),prediction in zip(held,expected,strict=True):
        groups[c,r['order']].append((r,prediction))
    diffs=[];summary={};raw=[]
    for (c,i),group in groups.items():
        def build(policy):
            jobs=[]
            for r,_ in group:
                job=dict(id=r['claim'],cost=1,needs=[])
                if policy=='boros':job['signals']=r['x']
                elif policy=='reads':job['score']=r['x'][3]
                elif policy=='votes':job['score']=r['x'][0]/3
                elif policy=='rule':job['score']=(8*r['x'][3]+4*r['x'][2]+r['x'][0])/15
                jobs.append(job)
            b=dict(goal='Check archive',revision=str(i),jobs=jobs,workers=len(jobs),budget=len(jobs))
            if policy=='boros':b['ranker']='boros-cog01'
            return b
        positives={r['claim'] for r,_ in group if r['benefit']}
        for policy in ('id','votes','reads','rule','boros'):
            board=build(policy)
            plan=call(board)
            assert plan['status']=='dispatch' and sorted(plan['selected'])==sorted(j['id'] for j in board['jobs'])
            if policy=='boros':
                assert plan['model_sha256']==json.load(open('fit.json'))['files']['model.bnet']
                for r,score in group:
                    diffs.append(abs(plan['scores'][r['claim']]-max(0,min(1,score))))
            order=plan['selected']
            first=next((j for j,v in enumerate(order,1) if v in positives),len(order))
            condition='named' if c=='.' else 'masked'
            counts=summary.setdefault(condition,{}).setdefault(policy,collections.Counter())
            counts.update(boards=1,affected=int(bool(positives)),first_hit=int(order[0] in positives),
                          checks_to_first_or_exhaustion=first,all_pairs=len(order))
            raw.append([condition,i,policy,order,sorted(positives)])
    assert max(diffs)<1e-10,(max(diffs),diffs[:8])
    print(json.dumps(dict(compared=len(diffs),max_error=max(diffs),summary=summary),indent=2))
    Path('rankings.jsonl').write_text(''.join(json.dumps(r,separators=(',',':'))+'\n' for r in raw))
if __name__=='__main__':run()
