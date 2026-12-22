"""Separate verifier process per invocation. All times include process and I/O."""
import json, os, random, subprocess as sp, sys, tempfile, time, hashlib
from pathlib import Path
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'lang03'))
from bench import sequence
os.chdir(here)

def call(mode,model,snap=None,pin=None):
    args=['./persistent',mode,model]
    if snap is not None: args.append(snap)
    if pin is not None: args.append(pin)
    start=time.perf_counter_ns()
    p=sp.run(args,capture_output=True,text=True,timeout=180)
    elapsed=(time.perf_counter_ns()-start)/1e6
    assert p.returncode in [0,12],(args,p.stderr)
    r=json.loads(p.stdout)
    assert r['failed']==(p.returncode==12)
    r['ms']=round(elapsed,3)
    return r

def launch(n):
    # Held-out dispatch protocol. All workers must finish before release.
    workers=[f'x{i}' for i in range(n)]
    ready=' & '.join(x+'==1' for x in workers)
    root='state released=0 '+' '.join(x+'=0' for x in workers)
    steps=[f'step complete_{x} {x}==0 -> {x}=1' for x in workers]
    commit=f'step publish {ready} -> released=1'
    rule='invariant valid released==0 | '+ready
    base=[root,*steps,commit,rule]
    yield 'base',base,False
    yield 'reorder',[root,*reversed(steps),commit,rule],False
    yield 'shallow',[*base[:-1],'invariant valid x1==0 | x0==0'],True
    yield 'late',[root,*steps,commit.replace(' & '+workers[-1]+'==1',''),rule],True
    yield 'early',[root,*steps,'step publish '+' & '.join(x+'==1' for x in workers[:5 if n==20 else 1])+' -> released=1',rule],True
    yield 'cycle',[root,*steps,'step restart released==0 -> x0=0',commit,rule],False
    yield 'prune',[root,*steps[1:],commit,rule],False

def features(old,new,size):
    def actions(lines):
        return {s.split()[1]:s for s in lines[1:-1]}
    a,b=actions(old),actions(new)
    return dict(kb=round(size/1024,3),steps=len(b),changes=sum(a.get(k)!=b.get(k) for k in set(a)|set(b)),
                initial=int(old[0]!=new[0]),rule=int(old[-1]!=new[-1]),
                comparisons=new[-1].count('=='),guards=sum(s.count('==') for s in b.values()),
                guard_delta=sum(s.count('==') for s in b.values())-sum(s.count('==') for s in a.values()))

def work(family,n,rounds,d,audit=True):
    seq=list(launch(n) if family=='launch' else sequence(family,n))
    snap=d/'graph'
    path=d/'check.aya'
    base=seq[0][1]
    path.write_text('\n'.join(base)+'\n')
    saved=call('save',path,snap)
    pin=saved['pin']
    assert not saved['failed']
    if family=='launch': assert saved['checked']==2**n+1
    for i,(case,lines,failed) in enumerate(seq[1:]):
        path.write_text('\n'.join(lines)+'\n')
        row=dict(family=family,n=n,case=case,base=saved,bytes=snap.stat().st_size,
                 features=features(base,lines,snap.stat().st_size),fresh=[],resume=[])
        for trial in range(rounds):
            for mode in (['resume','fresh'] if (i+trial)%2 else ['fresh','resume']):
                rec=call(mode,path,*([snap,pin] if mode=='resume' else []))
                row[mode].append(rec['ms'])
                assert bool(rec['failed'])==failed
                verdict=[rec['checked'],rec['trace']]
                assert row.setdefault('verdict',verdict)==verdict
        if audit:
            both=call('audit',path,snap,pin)
            assert bool(both['failed'])==failed and both['trace']==verdict[1]
            row['reachable']=both['checked']
            row['computed']=both['evaluated']
            if family=='launch':
                expected=dict(reorder=2**n+1,shallow=2**n+1,late=2**n+2,
                              early=2**n+2**(n-(5 if n==20 else 1)),cycle=2**n+1,prune=2**(n-1))
                assert both['checked']==expected[case]
        yield row
    snap.unlink()

if __name__=='__main__':
    mode=sys.argv[1]
    jobs={'train':[(f,n) for n in (5,8,10,12) for f in ('join','refresh','delivery')],
          'test':[('launch',n) for n in (6,9,13,16)],
          'scale':[('launch',20)],'smoke':[('launch',5)]}[mode]
    with tempfile.TemporaryDirectory() as tmp:
        for f,n in jobs:
            for r in work(f,n,1 if mode=='smoke' else 3,Path(tmp)):
                print(json.dumps(r,separators=(',',':')),flush=True)
