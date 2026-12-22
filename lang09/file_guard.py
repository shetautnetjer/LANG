"""Independent file coverage fallback for missing symbol links."""
from pathlib import Path
import json,subprocess as sp,sys
import tempfile,shutil
src=Path(sys.argv[1]).resolve()/'fixtures/tiny-ts/src'
def inventory(path):
    listing=sp.check_output([sys.argv[2],'--target','ES2022','--module','commonjs',
                          '--listFilesOnly',path/'store.test.ts'],text=True)
    return {Path(f).name for f in listing.splitlines() if Path(f).parent==path}
closure=inventory(src)
assert closure=={'store.ts','report.ts','store.test.ts'}
cases=json.load(open('code.json'))['cases']
rows=json.load(open('caller.json'))
def fallback(impacted,changes,old_closure,new_closure):
    # Missing inventories cannot attest independence.
    return impacted or old_closure is None or new_closure is None or bool(changes & (old_closure|new_closure))
assert fallback(False,{'a'},None,set())
assert fallback(False,{'deleted'},{'deleted'},set())
out={}
for k,case in cases.items():
    file=case[0] if case and len(case)==3 else 'store.ts'
    r=rows[k]
    with tempfile.TemporaryDirectory() as tmp:
        edited=Path(tmp)/'src'
        shutil.copytree(src,edited)
        path=edited/file
        if case is None:path.unlink()
        else:path.write_text(path.read_text().replace(case[-2],case[-1]))
        after=inventory(edited)
    reopen=fallback(r['missing_edge_reopen'],{file},closure,after)
    out[k]=dict(files=sorted(after),raw=r['missing_edge_reopen'],fallback=reopen,unsafe_reuse=not reopen and r['verdict']!='pass')
assert not any(r['unsafe_reuse'] for r in out.values())
print(json.dumps(dict(baseline_files=sorted(closure),decisions=out),indent=2))
