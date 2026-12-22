import subprocess as sp,json,tempfile
from pathlib import Path
gate=Path('gate.aya').read_text()
with tempfile.TemporaryDirectory() as tmp:
    path=Path(tmp)/'test.aya'
    for code,rc in [(gate,0),(gate.replace('accept goal==1 & complete==1 & conflict==0','accept stop==1'),12),(gate.replace('stale * -> goal=0 complete=0 conflict=0 accepted=0','stale * -> goal=0'),12)]:
        path.write_text(code)
        test=sp.run(['../lang04/persistent','fresh',path],capture_output=True)
        assert test.returncode==rc
for order in ['results','reverse']:
    runs=json.load(open('../lang15/'+order+'.json'))['runs']
    assert len(runs)==12 and len(set((r['project'],r['fault']) for r in runs))==12
    for r in runs:
        n,status,witness=r['guarded']
        if status=='verified':
            assert n==r['size'] and not r['failures'] and witness is None
        else:
            assert status=='difference' and r['failures'] and 0<=witness<r['size']
        assert r['agents'][1]!='verified' and r['boros'][1]!='verified'
    print(order,'verified bounded run. Boros missed',[(r['project'],r['fault']) for r in runs if r['failures'] and r['boros'][1]=='unresolved'])
