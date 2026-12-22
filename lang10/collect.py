"""Only use the local fixtures, without ground truth in indexed directories."""
from pathlib import Path
import sqlite3,json,subprocess as sp,tempfile,shutil,os,re
root=Path.cwd()
def cmd(*args,cwd=None):
    p=sp.run(args,cwd=cwd,stdout=sp.PIPE,stderr=sp.PIPE,text=True,timeout=40)
    if p.returncode:raise RuntimeError((args,p.stdout[:500],p.stderr[:500]))
    return p.stdout
def cli(*args):return json.loads(cmd(*args))
def collect(project,temp):
    src=root/project
    d=temp/'fixture';d.mkdir()
    truth=json.loads((src/'ground.json').read_text())
    expected=json.loads((src/'verify.json').read_text())
    for p in src.iterdir():
        if p.suffix in ('.ts','.json') and p.stem not in ('verify','ground'):shutil.copyfile(p,d/p.name)
    candidates=sorted(p.name for p in d.iterdir() if p.name!='main.ts')
    assert len(candidates)==5
    (d/'tsconfig.json').write_text('{"compilerOptions":{"target":"ES2022","module":"commonjs","strict":true},"include":["*.ts"]}')
    (d/'package.json').write_text(json.dumps(dict(name=project,version='1.0.0')))
    cmd('scip-typescript','index',cwd=d)
    cmd('swan-flatten','--root',d,d/'index.scip',temp/'flat')
    cmd('swan','index',temp/'flat',temp/'s.db',d)
    cmd('spread-wings','index',d,temp/'w.db')
    static={k:set() for k in expected};sw={k:set() for k in expected}
    for k in expected:
        data=cli('swan','query',temp/'s.db','callees',k)
        assert data['targets']
        sw[k].update(c['relative_path'] for c in data['callees'] if c.get('relative_path') in candidates)
    # Inspect stored edges directly: the CLI may report aliases as unlinked.
    with sqlite3.connect(temp/'w.db') as db:
        for owner,path in db.execute('''SELECT a.name,f.path FROM call_edges e
                JOIN symbols a ON a.id=e.caller JOIN symbols b ON b.id=e.callee
                JOIN files f ON f.id=b.file_id'''):
            if owner in static and path in candidates:static[owner].add(path)
    compile_args=['tsc','--strict','--target','es2022','--module','commonjs','--skipLibCheck','main.ts']
    inventory={Path(f).name for f in cmd(*compile_args,'--listFilesOnly',cwd=d).splitlines()}&set(candidates)
    cmd(*compile_args,*(n for n in candidates if n.endswith(".ts")),cwd=d)
    def run():return cli('node',root/'probe.cjs',d,*expected)
    base=run()
    assert {k:r['value'] for k,r in base.items()}==expected
    faults={}
    for item in candidates:
        artifact=(d/item).with_suffix('.js') if item.endswith('.ts') else d/item
        original=artifact.read_text()
        if item.endswith('.ts'):
            assert original.count('"BASE"')==1
            artifact.write_text(original.replace('"BASE"','"CHANGED"'))
        else:artifact.write_text('{"value":"CHANGED"}')
        changed=run()
        artifact.unlink()
        deleted=run()
        artifact.write_text(original)
        faults[item]={key:[k for k in expected if trial[k]['value']!=expected[k]]
                      for key,trial in [('edit',changed),('delete',deleted)]}
        assert set(faults[item]['edit'])=={k for k,v in truth.items() if v==item}
    return dict(swan={k:sorted(v) for k,v in sw.items()},wings={k:sorted(v) for k,v in static.items()},
                compiler=sorted(inventory),trace={k:sorted(set(r['reads'])) for k,r in base.items()},faults=faults)
out={}
for project in ('cargo','desk','orbit'):
    with tempfile.TemporaryDirectory() as folder:out[project]=collect(project,Path(folder))
print(json.dumps(out,indent=2))
