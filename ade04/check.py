"""Audit locally recorded board events and replay decisions."""
import json,gzip,base64
from pathlib import Path
here=Path(__file__).resolve().parent
root=here.parent/'lang13'
def lines(path):return [json.loads(x) for x in (root/path).read_text().splitlines()]
events=json.loads((here/'events.json').read_text())
start=next(e['seq'] for e in events if e['task']=='replay' and e['event']=='start')
for w in ['coral','iris','lime']:
    job=[e for e in events if e['task']==w]
    assert [e['event'] for e in job]==['add','start','submit','accept']
    assert job[-1]['seq']<start and job[1]['actor']==job[2]['actor']==w
    proposals=json.loads((root/(w+'.json')).read_text())
    for repo,items in proposals.items():
        assert items==[r['args'] for r in lines('pairs.jsonl') if r['worker']==w and r['repo']==repo]
assert len(lines('pairs.jsonl'))==70
train=gzip.decompress(base64.b64decode((root/'train.jsonl.gz.b64').read_bytes()))
assert len(train.splitlines())==1336
if (root/'train.jsonl').exists():assert train==(root/'train.jsonl').read_bytes()
results=json.loads((root/'results.json').read_text())['results']
data=lines('decisions.jsonl')
def route(mismatch,remaining,score):
    if mismatch:return 'review difference'
    if not remaining:return 'pool exhausted'
    return 'continue' if score>=.5 else 'unresolved'
for key,order in [('ranked',0),('reverse',-1)]:
    for strategy,col in [('boros','score'),('weighted','weighted')]:
        counts=[0,0];miss=[]
        for t in ['text','flag','more','packaging']:
            for b in (True,False):
                n=1;found=False
                for row in data:
                    if (row['order'],row['target'],row['bug'])!=(order,t,b):continue
                    if route(found,row['x'][1],row[col])!='continue':break
                    n+=1;found=row['found']
                if b and not found:miss.append(t)
                counts[int(not b)]+=n
        assert counts==results[key][strategy]['pairs']
        assert sorted(miss)==results[key][strategy]['missed']
assert route(False,1,.01)=='unresolved'
assert route(True,0,0)=='review difference'
print('Board dependencies, proposals, training archive and stopping replay passed')
