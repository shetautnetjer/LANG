"""Check recorded verdicts and calculate wall time and context from CLI transcripts."""
from check import verify,replay
from pathlib import Path
import tiktoken, statistics as stats, json,re
enc=tiktoken.get_encoding("o200k_base")
def tokens(s): return len(enc.encode(s))
paths=sorted(Path("models").glob("*.py"))
checks={p.stem:verify(p) for p in paths}
records=[json.loads(s) for f in Path('.').glob('samples-*.jsonl') for s in f.read_text().splitlines()]
index={(r['name'],r['engine'],r['trial']):r for r in records}
assert len(records)==len(index)==96
print("states, action applications",*[sum(c[i] for c in checks.values()) for i in range(2)])
for e in ('native','python','warm','tlc'):
    medians=[]
    source=raw=compact=0
    for p in paths:
        n=p.stem
        states,_,depth=checks[n]
        runs=[index[n,e,j] for j in range(3)]
        for r in runs:
            if depth is not None:
                replay(p,r['trace'],depth)
            else:
                assert 'No error' in r['out']
                if e!='native':
                    assert int(re.search(r'([0-9,]+) distinct states',r['out']).group(1).replace(',',''))==states
        medians.append(round(stats.median(r['ms'] for r in runs),3))
        source+=tokens((p.with_suffix('.aya') if e=='native' else p).read_text())
        raw+=tokens(runs[0]['out'])
        # The same action-only reporting format can be applied to either engine.
        short=('pass '+str(states) if depth is None else 'fail '+' '.join(runs[0]['trace']))
        compact+=tokens(short)
    print(e,medians)
    print('sum medians ms',round(sum(medians),3),'source',source,'raw',raw,'source+raw',source+raw,'compact',compact,'source+compact',source+compact)
