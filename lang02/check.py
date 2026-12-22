"""Exhaustive transition parity against separately executable Python models."""
from pathlib import Path
import subprocess as sp, runpy, os, tempfile
from collections import deque
os.chdir(Path(__file__).resolve().parent)

def model(path):
    ns=runpy.run_path(str(path))
    names=[k for k,v in ns.items() if type(v) is int]
    actions={k:v for k,v in ns.items() if callable(v) and not k.startswith('_')}
    rule=actions.pop(next(k for k,f in actions.items() if f.__annotations__.get('return') is bool))
    env=rule.__globals__
    def state():
        return tuple(env[k] for k in names)
    def step(s,a=None):
        env.update(zip(names,s,strict=True))
        if a: actions[a]()
        return state(),rule()
    return state(),actions,step,rule.__name__

def verify(path):
    init,actions,step,rule=model(path)
    aya=path.with_suffix('.aya')
    output=sp.check_output(['./states',aya,'--graph'],text=True)
    lines=iter(output.splitlines())
    seen={init}
    q=deque([(init,0)])
    failure=None
    while q:
        s,depth=q.popleft()
        _,safe=step(s)
        if not safe and failure is None: failure=depth
        assert next(lines).split()==['state',str(int(safe)),*map(str,s)]
        for a in actions:
            new,_=step(s,a)
            assert next(lines).split()==[a,*map(str,new)],(s,a,new)
            if new not in seen:
                seen.add(new)
                q.append((new,depth+1))
    assert next(lines,None) is None
    assert (failure is None)==path.stem.endswith('_ok')
    proc=sp.run(['./states',aya],capture_output=True,text=True)
    assert proc.returncode==(0 if failure is None else 12)
    if failure is not None:
        words=proc.stdout.split()
        assert words[:3]==['violated',rule,str(failure)]
        replay(path,words[3:],failure)
    else:
        assert proc.stdout.strip()==f'No error {rule} {len(seen)} states'
    return len(seen),len(seen)*len(actions),failure

def replay(p,trace,depth):
    s,_,step,_=model(p)
    assert len(trace)==depth
    for a in trace:
        assert step(s)[1]
        s,ok=step(s,a)
    assert not ok

if __name__=='__main__':
    for p in sorted(Path('models').glob('*.py')):
        print(p.stem,*verify(p))
    with tempfile.TemporaryDirectory() as d:
        f=Path(d)/'test.aya'
        for update in ['x=z','x=1 x=2','x=2147483648','y=0','']:
            f.write_text(f'state x=0\nstep a * -> {update}\ninvariant safe x==0\n')
            assert sp.run(['./states',f],capture_output=True).returncode==2
        f.write_text('state a=0 b=1\nstep swap * -> a=b b=a\ninvariant distinct a!=b\n')
        assert sp.check_output(['./states',f],text=True).strip()=='No error distinct 2 states'
        f.write_text('state a=0\nstep reset * -> a=0\ninvariant wrong a==1\n')
        r=sp.run(['./states',f],capture_output=True,text=True)
        assert r.returncode==12 and r.stdout.strip()=='violated wrong 0'
