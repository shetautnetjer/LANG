"""Run with python3 bench.py [rounds] after bash check.sh."""
from verify import ROOT, Session
import json
import sys

base = (ROOT/'LANG-01/replay.aya').read_bytes()
def insert(code):
    return base.replace(b'return loss', code+b'\nreturn loss')

chain = b'let x0 = add p p\n' + b''.join(
    f'let x{i} = add x{i-1} x{i-1}\n'.encode() for i in range(1,17))
cases = [
    ('cold', base, 'verified'),
    ('unchanged', base, 'verified'),
    ('rename', base.replace(b'delta', b'difference'), 'verified'),
    ('leaf', base.replace(b'add p n', b'add n p'), 'verified'),
    ('unused', insert(b'let spare = sub total total'), 'verified'),
    ('wrong-parent', base.replace(b'add p n', b'add p p'), 'counterexample'),
    ('wrong-branch', base.replace(b'h delta opposite', b'h opposite delta'), 'counterexample'),
    ('overflow', insert(chain), 'counterexample'),
    ('rebind', insert(b'let total = add p n'), 'compile-error'),
    ('bad-type', insert(b'let z = add p h'), 'compile-error'),
    ('restore', base, 'verified'),
]
for trial in range(int(sys.argv[1]) if len(sys.argv)>1 else 1):
    whole = Session(ROOT/'LANG-01/build/aya')
    session = Session(ROOT/'LANG-01/build/aya')
    for name, src, expected in cases:
        pair = {}
        for mode in (['full','whole','incremental'] if trial%2==0 else ['incremental','whole','full']):
            pair[mode] = whole.check(src, whole=True) if mode=='whole' else session.check(src, full=mode=='full')
        inc = pair['incremental']
        if any(x['result']!=expected for x in pair.values()):
            raise SystemExit((name,pair))
        if name in ('restore','rename','unchanged') and (inc['lean']!='hit' or inc['z3_calls']):
            raise SystemExit('expected full reuse')
        if name in ('leaf','wrong-parent') and (inc['hits']!=3 or inc['goals']!=6):
            raise SystemExit('dependency invalidation error')
        print(json.dumps(dict(trial=trial, case=name, **pair)), flush=True)
