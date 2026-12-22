"""Measure separate CLI processes. No network setup or tokenization on the clock."""
import subprocess as sp, os, time, json, sys, random, re
from pathlib import Path
os.chdir(Path(__file__).resolve().parent)
def run(p,engine):
    native=engine=='native'
    cmd=(['./states',str(p.with_suffix('.aya'))] if native else
         ['tla-py',str(p)]+(['--engine','python'] if engine=='python' else []))
    start=time.perf_counter_ns()
    r=sp.run(cmd,env=dict(os.environ,TLA_PY_TLC_CACHE=str(int(engine=='warm'))),
             capture_output=True,text=True,timeout=90)
    ms=(time.perf_counter_ns()-start)/1e6
    out=r.stdout+r.stderr
    bug=p.stem.endswith('_bug')
    if r.returncode!=(12 if bug else 0) or ('violated' if bug else 'No error') not in out:
        raise RuntimeError((p,engine,r.returncode,out[:1000]))
    trace=re.findall(r'^State \d+: <(\w+)\(\)>',out,re.M) if not native else out.split()[3:] if bug else []
    return dict(name=p.stem,engine=engine,ms=round(ms,4),trace=trace,out=out)
if __name__=='__main__':
    engines=sys.argv[1:] or ['native','python','tlc','warm']
    files=sorted(Path('models').glob('*.py'))
    if 'warm' in engines:
        for p in files: run(p,'warm')
    rng=random.Random(502)
    with open('samples-'+engines[0]+'.jsonl','w') as f:
        for k in range(3):
            jobs=[(p,e) for p in files for e in engines]
            rng.shuffle(jobs)
            for p,e in jobs:
                rec=run(p,e)
                print(json.dumps(dict(trial=k,**rec)),file=f,flush=True)
