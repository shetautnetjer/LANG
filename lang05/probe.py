"""Run against pinned checkouts with built debug binaries. Never edit the checked-in map."""
from pathlib import Path
import tempfile,sqlite3,shutil,json,subprocess as sp,sys
s,w=map(Path,sys.argv[1:3])
swan=s/'rust/target/debug/swan'
wings=w/'target/debug/spread-wings'
before='--before' in sys.argv
fixture=(s/'fixtures/tiny-ts').resolve()
def read(*cmd):
    return json.loads(sp.check_output(cmd))
with tempfile.TemporaryDirectory() as folder:
    db=Path(folder)/'s.db'
    graph=Path(folder)/'w.db'
    shutil.copyfile(s/'rust/tests/data/tiny-ts.swan.db',db)
    with sqlite3.connect(db) as c:
        c.execute("UPDATE meta SET value=? WHERE key='root'",(str(fixture),))
        assert c.execute("UPDATE meta SET value='invalid' WHERE key='scip_time'").rowcount==1
    symbol=read(swan,'query',db,'symbol','Store/total')[0]
    assert bool(symbol.get('stale'))!=before
    sp.run([wings,'index',fixture,graph],check=True,stdout=sp.DEVNULL)
    sites=read(wings,'callers',graph,'total')['sites']
    targets={(r['path'],r['line']):r.get('defined_in') for r in sites}
    assert len(sites)==4 and targets=={('src/main.ts',8):'src/store.ts',('src/main.ts',10):'src/format.ts',
        ('src/kinds.ts',23):'src/kinds.ts' if before else 'src/store.ts',('src/report.ts',5):'src/store.ts'}
    print(json.dumps(dict(before=before,stale=bool(symbol.get('stale')),sites=sites)))
