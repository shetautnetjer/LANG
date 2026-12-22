"""Validate the crystal chain and aggregate per-edit medians."""
from bench import digest,sequence
from pathlib import Path
from statistics import median
import json
rows=list(map(json.loads,Path('receipts.jsonl').read_text().splitlines()))
assert len(rows)==30
for family,n in [('join',16),('refresh',13),('delivery',14)]:
    prev=[]
    last=None
    for r,(edit,src,bug) in zip([x for x in rows if x['family']==family],sequence(family,n),strict=True):
        assert r['parent']==last and r['edit']==edit and r['failed']==bug
        lines=[]
        for op in r['patch']:
            lines.extend([op] if isinstance(op,str) else prev[op[0]:sum(op)])
        last=digest('\n'.join(lines)+'\n')
        assert r['model']==last and lines==src
        prev=lines

def show(name,data):
    full,inc,early=[sum(median(r[k]) for r in data) for k in ('full_ms','incremental_ms','early_ms')]
    edges=sum(r['edges'] for r in data)
    miss=sum(r['evaluated'] for r in data)
    src,delta,verdict=map(sum,zip(*(r['tokens'] for r in data)))
    print(name,len(data),'cases',sum(r['failed'] for r in data),'failures')
    print(f'full {full:.2f} ms inc {inc:.2f} ms early {early:.2f} ms ratio {full/inc:.2f}x saved {100*(1-inc/full):.2f}%')
    print(f'evaluated {miss}/{edges} reused {100*(1-miss/edges):.2f}%')
    print(f'tokens {src} -> {delta} saved {100*(1-delta/src):.2f}% verdict only {verdict}')
show('all',rows)
edits=[r for r in rows if r['edit']!='base']
show('edits',edits)
show('failures',[r for r in rows if r['failed']])
for f in ['join','refresh','delivery']:
    show(f,[r for r in edits if r['family']==f])
