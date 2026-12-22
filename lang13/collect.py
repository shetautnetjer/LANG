"""Run only declarative inputs on historical and reference releases."""
import json,sys,subprocess,hashlib
from pathlib import Path
workers=['coral','lime','iris']
versions={'click':['click-8.1.7/src','click-8.1.8/src'],
          'packaging':['packaging-24.1/src','packaging-24.2/src'],
          'more':['more-itertools-10.5.0','more-itertools-10.6.0']}
rules={'text':[['text',s,None] for s in ['ok','1',' ','0']],
       'flag':[['flag',d,v] for d in [True,False] for v in [None,d]],
       'packaging':[[s] for s in ['>=1','==1.0rc1','<2','>1']],
       'more':[[a,r,s,'int'] for a,r,s in [([1,2],False,False),([],False,True),([2,1],True,True),([1,1],False,True)]]}
def probe(repo,path):
    sys.path.insert(0,path)
    if repo=='click':
        import click as pkg
        def call(kind,d,v):
            opt=pkg.Option(['--x' if kind=='text' else '--x/--no-x'],default=d,show_default=True)
            return opt.get_help_record(pkg.Context(pkg.Command('cmd'),default_map={} if v is None else {'x':v}))[1]
    elif repo=='more':
        import more_itertools as pkg
        class Key:
            def __init__(self,v):self.v=v
            def __lt__(self,b):return self.v<b.v
        def call(a,r,s,k):return pkg.is_sorted(map(Key,a) if k=='custom' else a,reverse=r,strict=s)
    else:
        import packaging.specifiers as pkg
        def call(spec):return pkg.Specifier(spec).prereleases
    assert Path(pkg.__file__).is_relative_to(path)
    out=[]
    for args in json.load(sys.stdin):
        try:out.append(['value',call(*args)])
        except (TypeError,ValueError) as e:out.append(['raises',type(e).__name__])
    print(json.dumps(out))
def collect(root):
    data=[];hashes={}
    expected=json.load(open("sources.json"))
    for repo,paths in versions.items():
        rows=[]
        for w in ['rules']+workers:
            items=(rules['text']+rules['flag'] if repo=='click' else rules[repo]) if w=='rules' else json.load(open(w+'.json'))[repo]
            if w!='rules':assert len(set(map(str,items)))==len(items)==6
            for i,args in enumerate(items):
                rows.append(dict(repo=repo,target=args[0] if repo=='click' else repo,worker=w,rank=i,args=args))
        for key,p in zip(['old','fixed'],paths):
            path=(Path(root)/p).resolve()
            h=hashlib.sha256()
            for file in sorted(path.rglob('*.py')):
                h.update(str(file.relative_to(path)).encode()+b'\0'+file.read_bytes())
            hashes[p]=h.hexdigest()
            assert hashes[p]==expected[p]
            results=json.loads(subprocess.check_output([sys.executable,'-I','-B',__file__,repo,str(path)],input=json.dumps([r['args'] for r in rows]).encode()))
            for row,result in zip(rows,results,strict=True):row[key]=result
        data+=rows
    if Path('sources.json').exists():assert hashes==json.load(open('sources.json'))
    Path('sources.json').write_text(json.dumps(hashes,indent=2)+'\n')
    Path('pairs.jsonl').write_text(''.join(json.dumps(r)+'\n' for r in data))
if __name__=='__main__':
    if len(sys.argv)==3:probe(*sys.argv[1:])
    else:collect(sys.argv[1])
