"""Compile old and new dependency edges to LANG's finite state dialect."""
import tempfile,subprocess as sp,json,re
from pathlib import Path
def invalidate(before,after,old,new,target):
    all_edges=old|new
    keys=set(before)|set(after)|{target}|{v for edge in all_edges for v in edge}
    assert all(re.fullmatch('[A-Za-z_][A-Za-z0-9_]*',v) for v in keys)
    dirty={v for v in keys if (v in before)!=(v in after) or before.get(v)!=after.get(v)}
    dirty.update(b for a,b in old^new)
    lines=['state '+' '.join(f'{k}={int(k in dirty)}' for k in sorted(keys))]
    for src,dst in sorted(all_edges):
        lines.append(f'step via_{src}_to_{dst} {src}==1 & {dst}==0 -> {dst}=1')
    if not all_edges:lines.append(f'step idle * -> {target}={target}')
    lines.append(f'invariant reusable {target}==0')
    with tempfile.TemporaryDirectory() as d:
        model=Path(d)/'impact.aya'
        model.write_text('\n'.join(lines)+'\n')
        res=sp.run(['../lang04/persistent','fresh',model],capture_output=True,text=True,timeout=10)
        if res.returncode not in [0,12]:raise RuntimeError(res.stderr)
        answer=json.loads(res.stdout)
        assert bool(answer['failed'])==(res.returncode==12)
    return dict(reopen=bool(answer['failed']),seeds=sorted(dirty),trace=answer['trace'])
if __name__=='__main__':
    edges={('a','b'),('b','a'),('b','c')}
    assert invalidate({'a':1},{},edges,set(),'c')['reopen']
    assert invalidate({'a':1},{'a':2},edges,edges,'c')['reopen']
    assert not invalidate({'a':1},{'a':1},edges,edges,'c')['reopen']
    assert invalidate({},{},set(),{('a','c')},'c')['reopen']
    assert not invalidate({},{'x':1},set(),set(),'c')['reopen']
