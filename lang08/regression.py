"""Independent known-answer probes. Only user-owned built tools run on inert fixtures."""
import tempfile,sys,subprocess as sp,sqlite3,json,shutil
from pathlib import Path
swan,old_s,new_s,old_w,new_w=sys.argv[1:]
def query(*args):
    return json.loads(sp.check_output(args))
def maps(binary,root):
    src=Path(swan)/'fixtures/tiny-ts'
    result=[]
    for missing in [(),('root',),('scip_time',),('root','scip_time')]:
        db=root/'map.db'
        shutil.copyfile(Path(swan)/'rust/tests/data/tiny-ts.swan.db',db)
        with sqlite3.connect(db) as conn:
            conn.execute("UPDATE meta SET value=? WHERE key='root'",(str(src.resolve()),))
            conn.execute("UPDATE meta SET value=? WHERE key='scip_time'",(str((src/'src/store.ts').stat().st_mtime_ns+10**9),))
            for k in missing:conn.execute('delete from meta where key=?',(k,))
        row=query(binary,'query',db,'symbol','Store/total')[0]
        result.append(bool(row.get('stale')))
    return result
def links(binary,root):
    src=root/'example'
    src.mkdir()
    child=src/'child.ts'
    child.write_text("import {Base} from './parent'; class Child extends Base { total() { return super.total(); } }\n")
    parent=src/'parent.ts'
    db=root/'graph.db'
    links=[]
    for i in range(3):
        if i==1:parent.unlink()
        else:parent.write_text('export class Base { total() { return 1; } }\n')
        def run(cmd,path):
            sp.run([binary,cmd,src,path],check=True,stdout=sp.DEVNULL)
            sites=query(binary,'callers',path,'total')['sites']
            assert len(sites)==1
            return sites[0].get('defined_in') or sites[0]['resolution']
        current=run('index' if i==0 else 'update',db)
        assert current==run('index',root/f'fresh{i}.db')
        links.append(current)
    return links
out={}
for label,fn,old,new,expected in [('swan',maps,old_s,new_s,[False,True,True,True]),('wings',links,old_w,new_w,['parent.ts','unlinked','parent.ts'])]:
    out[label]={'expected':expected}
    for key,binary in [('old',old),('patched',new)]:
        with tempfile.TemporaryDirectory() as d:
            out[label][key]=fn(binary,Path(d))
    assert out[label]['old']!=expected and out[label]['patched']==expected,out
print(json.dumps(out,indent=2))
