import sys
"""Run with python3 ctx04/coding/probes/compiler.py OUTPUT from the Aya-Cloud checkout."""
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess, os, json

predictions = [
    ('Does a 64-binding chain end in return v66 in the header?',1),
    ('Does a 65th binding leave a previously generated header intact on rejection?',1),
    ('Can a binding named return be returned successfully?',1),
    ('Does an embedded NUL make a binding name invalid?',0),
    ('Is a UTF-8 BOM accepted before return?',0),
    ('Is a bare carriage return recognized as a statement separator?',0),
    ('Does return p with no bindings generate exactly one split query?',1),
    ('Is an unused binding absent from the final equivalence query but checked separately?',1),
    ('Does blocking the header path still cause three empty sibling files to appear?',1),
    ('Does the compiler report failure if stdout is closed during split output?',0),
]
aya = Path('LANG-01/build/aya').resolve(strict=True)
results=[]
def record(value, proof):
    q, prior = predictions[len(results)]
    results.append(dict(claim=q, prior=prior, observed=int(value), proof=proof))
def close_stdout():
    os.close(1)
def run(src, split=False, closed=False):
    return subprocess.run([aya]+['--obligations']*split, cwd=d, input=src.encode(),
                          capture_output=True, timeout=5, preexec_fn=close_stdout if closed else None)
def chain(n):
    prev='p'
    lines=[]
    for i in range(n):
        lines.append(f'let x{i} = add {prev} n')
        prev=f'x{i}'
    return '\n'.join(lines+[f'return {prev}'])

with TemporaryDirectory() as t:
    d=Path(t)
    h=d/'loss.hpp'
    r=run(chain(64))
    before=h.read_bytes() if h.exists() else b''
    tail=[s for s in before.decode().splitlines() if 'return' in s]
    record(r.returncode==0 and b'return v66;' in before,f'exit {r.returncode}, {tail}')
    r=run(chain(65))
    same=h.exists() and h.read_bytes()==before and bool(before)
    record(r.returncode==1 and same,f'exit {r.returncode}, unchanged={same}, {r.stderr.strip()!r}')
for src,expected_status in [('let return = sub p n\nreturn return',0),
                            ('let t\0x = add p n\nreturn t\0x',1),
                            ('\ufeffreturn p',0), ('let x = add p n\rreturn x',0)]:
    with TemporaryDirectory() as t:
        d=Path(t)
        r=run(src)
        record(r.returncode==expected_status, f'{src!r} exit {r.returncode}, stderr={r.stderr.strip()!r}')
with TemporaryDirectory() as t:
    d=Path(t)
    r=run('return p',True)
    count=r.stdout.count(b'(check-sat)')
    record(r.returncode==0 and count==1,f'exit {r.returncode}, check-sat count={count}')
    r=run('let dead = add p p\nreturn n',True)
    parts=[p for p in r.stdout.split(b'(reset)') if p.strip()]
    flags=[b'(define-fun v3' in p for p in parts]
    record(r.returncode==0 and flags==[True,False] and b'(< v3' in parts[0] and b'(distinct n' in parts[1],f'exit {r.returncode}, v3 definition by query={flags}')
with TemporaryDirectory() as t:
    d=Path(t)
    (d/'loss.hpp').mkdir()
    r=run('return n')
    sizes={p.name:p.stat().st_size for p in d.iterdir() if p.is_file()}
    record(sizes=={'Loss.lean':0,'loss.aln':0,'check.smt2':0},f'exit {r.returncode}, bytes={sizes}')
with TemporaryDirectory() as t:
    d=Path(t)
    r=run(chain(64), True, True)
    record(r.returncode!=0, f'fd 1 closed, exit {r.returncode}, stderr={r.stderr.strip()!r}')
assert len(results)==len(predictions)
Path(sys.argv[1]).write_text(json.dumps(results,indent=2)+'\n')
