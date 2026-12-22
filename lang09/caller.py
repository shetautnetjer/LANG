"""Reproduce on the reviewed tiny-ts fixture only. No package scripts or installs."""
from pathlib import Path
import json,sys,tempfile,subprocess as sp,shutil,sqlite3,os,hashlib
from invalidate import invalidate
root,swan,wing,tsc=map(lambda p:Path(p).resolve(),sys.argv[1:])
base=root/'fixtures/tiny-ts'
cases=json.load(open('code.json'))['cases']
def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()
pins=json.load(open('fixture.json'))
assert all(digest(base/'src'/k)==v for k,v in pins.items())
assert digest(Path('code.json'))==json.load(open('edits.json'))['sha']
def cli(*cmd):return json.loads(sp.check_output(cmd))
def oracle(src,out):
    # Compile only the target's transitive imports. Output always goes to a new folder.
    p=sp.run([tsc,'--target','ES2022','--module','commonjs','--strict','--skipLibCheck',
              '--types','empty','--typeRoots',out.parent/'types','--outDir',out,
              '--noEmitOnError',src/'store.test.ts'],capture_output=True,text=True)
    if p.returncode:
        if not any(c in p.stdout for c in ('TS2554','TS2339','TS2307','TS2322','TS2365')):
            raise RuntimeError(p.stdout+p.stderr)
        return 'type_error'
    result=sp.check_output(['node','-e',"console.log(require(process.argv[1]).testSummary())",out/'store.test.js'],text=True)
    assert result.strip() in ['true','false']
    return 'pass' if result.strip()=='true' else 'wrong_output'
def indexed(db):
    edges=set()
    for symbol in ['total','report','summary']:
        for s in cli(wing,'callers',db,symbol)['sites']:
            loc=s.get('defined_in')
            if not loc or not s['in']:continue
            src=Path(loc).stem if symbol=='total' else symbol
            if s['in'] in ('report','summary','testSummary'):edges.add((src,s['in']))
    return edges
def snapshot(src):
    return {p.stem:digest(p) for p in src.glob('*.ts') if p.stem in ('store','format')}
def run(key,edit):
    with tempfile.TemporaryDirectory() as tmp:
        d=Path(tmp)
        (d/'types/empty').mkdir(parents=True)
        (d/'types/empty/index.d.ts').touch()
        project=d/'tiny'
        src=project/'src';src.mkdir(parents=True)
        for name in pins:shutil.copyfile(base/'src'/name,src/name)
        db=d/'s.db';w=d/'w.db'
        shutil.copyfile(root/'rust/tests/data/tiny-ts.swan.db',db)
        stamp=max(p.stat().st_mtime_ns for p in src.glob('*'))
        with sqlite3.connect(db) as c:
            c.execute("update meta set value=? where key='root'",(str(project),))
            c.execute("update meta set value=? where key='scip_time'",(str(stamp),))
        def query(op,s):return cli(swan,'query',db,op,s)
        old=set()
        for sym in ('Store/total','report','summary'):
            for row in query('callers',sym)['callers']:
                if row['distance']==1 and row['name_path'] in ('report','summary','testSummary'):
                    old.add(('store' if sym=='Store/total' else sym,row['name_path']))
        sp.run([wing,'index',project,w],check=True,stdout=sp.DEVNULL)
        assert old==indexed(w)=={('store','report'),('report','summary'),('summary','testSummary')}
        before=snapshot(src)
        if edit is None:(src/'store.ts').unlink()
        elif edit:
            p=src/(edit[0] if len(edit)==3 else 'store.ts')
            a,b=edit[-2:]
            body=p.read_text()
            assert body.count(a)==1
            p.write_text(body.replace(a,b))
            os.utime(p,ns=(stamp+2000000000,)*2)
        assert all(digest(src/n)==pins[n] for n in ('store.test.ts','report.ts'))
        sp.run([wing,'update',project,w],check=True,stdout=sp.DEVNULL)
        latest=indexed(w)
        impact=invalidate(before,snapshot(src),old,latest,'testSummary')
        # Fresh build in a separate output directory cross-checks cached and reopened paths.
        result=oracle(src,d/'incremental') if impact['reopen'] else 'pass'
        observed=oracle(src,d/'full')
        assert result==observed,(key,result,observed)
        # Negative control: strip the same edge from both maps.
        lost={('store','report')}
        blind=invalidate(before,snapshot(src),old-lost,latest-lost,'testSummary')
        return dict(**impact,verdict=result,removed=sorted(old-latest),missing_edge_reopen=blind['reopen'],
            swan_report_stale=bool(query('symbol','report')[0].get('stale')),
            swan_store_stale=bool(query('symbol','Store/total')[0].get('stale')))
if __name__=='__main__':
    results={'base':run('base',[])}
    assert results['base']['verdict']=='pass'
    for k,e in cases.items():
        results[k]=run(k,e)
        print(k,results[k]['verdict'],file=sys.stderr,flush=True)
    assert [v['verdict'] for v in results.values()]==('pass type_error type_error wrong_output pass pass type_error pass type_error pass wrong_output').split()
    print(json.dumps(results,indent=2))
