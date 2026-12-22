"""Independent small-model oracle for random action and layout edits."""
import random,subprocess,json,tempfile
from collections import deque
from pathlib import Path
from bench import sequence

def explore(root,actions,condition):
    paths={root:[]}
    q=deque([root])
    bad=None
    while q:
        s=q.popleft()
        if bad is None and s[condition[0]]!=condition[1]:
            bad=paths[s]
        for name,(guard,val,k,y) in actions:
            if s[guard]!=val: continue
            t=s[:k]+(y,)+s[k+1:]
            if t not in paths:
                paths[t]=paths[s]+[name]
                q.append(t)
    return len(paths),bad

with tempfile.TemporaryDirectory() as tmp:
    rng=random.Random(301)
    files=[]
    gold=[]
    edits={f'a{i}':(0,0,i%5,1) for i in range(8)}
    order=list(range(5))
    for i in range(256):
        if i%29==0: rng.shuffle(order)
        name=f'a{rng.randrange(10)}'
        if i%7==1 and len(edits)>1: edits.pop(name,None)
        else: edits[name]=(rng.randrange(5),rng.randrange(2),rng.randrange(5),rng.randrange(2))
        initial=tuple(rng.randrange(2) for _ in range(5)) if i%5==0 else (0,)*5
        rule=(rng.randrange(5),int(i%9==0))
        actions=list(edits.items())
        rng.shuffle(actions)
        gold.append(explore(initial,actions,rule))
        lines=['state '+' '.join(f'x{j}={initial[j]}' for j in order)]
        for key,(g,v,k,y) in actions:
            lines.append(f'step {key} x{g}=={v} -> x{k}={y}')
        lines.append(f'invariant safe x{rule[0]}=={rule[1]}')
        p=Path(tmp)/f'{i}.aya'
        p.write_text('\n'.join(lines)+'\n')
        files.append(p)
    out=subprocess.check_output(['./incremental','--audit',*files],text=True)
    for row,(size,bad) in zip(out.splitlines(),gold,strict=True):
        r=json.loads(row)
        assert r['states']==size and r['failed']==(bad is not None) and r['trace']==(bad or [])
    print('256 seeded revisions, failures:',sum(b is not None for _,b in gold))
    for family in ['join','delivery','refresh']:
        files=[]
        for edit,lines,bug in sequence(family,5):
            p=Path(tmp)/(edit+'.aya')
            p.write_text('\n'.join(lines)+'\n')
            files.append(p)
        out=subprocess.check_output(['./incremental','--audit',*files],text=True)
        for p,row in zip(files,out.splitlines(),strict=True):
            r=json.loads(row)
            ref=subprocess.run(['../lang02/states',p],capture_output=True,text=True)
            assert ref.returncode==(12 if r['failed'] else 0)
            fields=ref.stdout.split()
            if r['failed']: assert r['trace']==fields[3:]
            else: assert r['states']==int(fields[3])
    print('30 LANG-02 CLI comparisons passed')
