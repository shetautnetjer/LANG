"""Replay CTX-04 compiler session probes across the actual IV-01 change."""
from pathlib import Path
import json, subprocess as sp, tempfile

base = Path(__file__).resolve().parent
root = base.parent
probe = root/'ctx04/coding/probes/compiler.py'
old = '80c4997cf2a8ead267b5d4c1298736d619d7b804'
def git(*args):
    return sp.check_output(['git',*args],cwd=root)
src = git('cat-file','blob',old)
dst = (root/'LANG-01/compiler.cpp').read_bytes()
ref = json.loads(probe.with_suffix('.json').read_text())
with tempfile.TemporaryDirectory() as d:
    tmp = Path(d)
    binary = tmp/'LANG-01/build/aya'
    binary.parent.mkdir(parents=True)
    snapshots = []
    for text in [src,dst]:
        sp.run(['g++','-std=c++20','-O2','-x','c++','-','-o',binary],input=text,check=True)
        sp.run(['python',probe,tmp/'receipt.json'],cwd=tmp,check=True)
        receipts = json.loads((tmp/'receipt.json').read_text())
        if text == dst:
            assert receipts == ref
        peer = []
        for i in range(10):
            args = ['--obligations'] if i in (6,7,9) else []
            p = sp.run([binary,*args],cwd=tmp,input=f'let a{i} = sub n p\nreturn a{i}\n'.encode(),capture_output=True)
            peer.append(f'exit={p.returncode},checks={p.stdout.count(b"(check-sat)")}')
        snapshots.append((receipts,peer))
    import difflib
    diff = list(difflib.unified_diff(src.decode().splitlines(),dst.decode().splitlines(),n=0))
    size = sum(line[0] in '+-' for line in diff[2:])
    rows = [dict(pair=5,fn='aya',x=r['claim'],prior=str(r['observed']),peer='sibling CLI invocation '+str(i),
                 before=snapshots[0][1][i],after=snapshots[1][1][i],lines=size,body=len(src.splitlines()),
                 actual=str(ref[i]['observed'])) for i,r in enumerate(snapshots[0][0])]
    Path('cli.jsonl').write_text(''.join(json.dumps(r)+'\n' for r in rows))
