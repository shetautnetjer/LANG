"""Collect real release pairs in independent Python processes."""
from pathlib import Path
import ast, difflib, hashlib, json, os, subprocess as sp, sys, tempfile
from itertools import product

versions = '4.0.0 4.4.0 4.8.0 4.10.0 4.12.3 4.14.0'.split()
funcs = 'ordinal intcomma intword apnumber fractional scientific clamp naturaldelta naturalsize precisedelta'.split()
# Different inputs for the feature probes and for the oracle.
cases = [('1','2'),('-3','-4'),('1.25','2.75'),('-1.75','-2.25'),('1000','2000'),
         ('-1200','-1300'),('1000000','2000000'),('0.001','0.002'),
         ('1e15','2e15'),('86399','86398'),('999999','999998'),
         ("'1.20'","'2.70'"),("'1,000'","'2,000'"),("'abc'","'xyz'"),("''","' '"),
         ('None','[]'),('False','True'),("float('nan')","float('inf')"),
         ('0','0.5'),('1e30','2e30')]

def collect(v, root):
    # Source trees lack wheel version metadata. Supply only the missing version.
    import importlib.metadata, types
    src = root / ('humanize-'+v) / 'src'
    sys.path.insert(0,str(src))
    module = types.ModuleType('humanize._version')
    module.__version__ = v
    sys.modules[module.__name__] = module
    real = importlib.metadata.version
    importlib.metadata.version = lambda name: v if name=='humanize' else real(name)
    import humanize as h
    assert Path(h.__file__).resolve().is_relative_to(src.resolve())
    import inspect
    def run(fn, x):
        # x is a literal from the fixed cases above.
        value = float(x[7:-2]) if x.startswith('float') else ast.literal_eval(x)
        try:
            return repr(fn(value))
        except Exception as e:
            return '!'+type(e).__name__
    out = {}
    for name in funcs:
        fn = getattr(h,name)
        tree = ast.parse(inspect.getsource(fn)).body[0]
        body = tree.body[1:] if ast.get_docstring(tree) else tree.body
        out[name] = [ast.unparse(body).splitlines(), [[run(fn,x) for x in pair] for pair in cases]]
    print(json.dumps(out))

def build(root):
    Path("/tmp/ctx5").mkdir(exist_ok=True)
    data = [json.loads(sp.check_output([sys.executable,__file__,v,str(root)])) for v in versions]
    rows = []
    diffs = {}
    for t,(a,b) in enumerate(zip(data,data[1:])):
        for name in funcs:
            src,pre = a[name]
            dst,post = b[name]
            diff = [line for line in difflib.unified_diff(src,dst,n=0) if line[0] in '+-'][2:]
            diffs[str(t)+":"+name] = list(difflib.unified_diff(src,dst,n=2,lineterm=""))
            for j,((old,left),(new,right)) in enumerate(zip(pre,post)):
                rows.append(dict(pair=t,fn=name,x=cases[j][0],prior=old,peer=cases[j][1],
                                 before=left,after=right,lines=len(diff),body=len(src),
                                 actual=new))
    Path('/tmp/ctx5/diffs.json').write_text(json.dumps(diffs))
    Path('telemetry.jsonl').write_text(''.join(json.dumps(r)+'\n' for r in rows))

if __name__ == '__main__':
    if len(sys.argv)==3:
        collect(sys.argv[1],Path(sys.argv[2]))
    else:
        build(Path(sys.argv[1]).resolve())
