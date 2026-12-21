import sys,json,hashlib,subprocess,difflib
from pathlib import Path
from time import time_ns
here=Path(__file__).resolve().parent
root=here.parent
f=here/'fixture'
def read(name):return (f/name).read_text()
def git(*args):return subprocess.check_output(['git',*args],cwd=root,text=True)
def setup(ref,out):
    sources=sorted(p.name for p in f.glob('*.py'))
    def bundle(names):return ''.join('\n'+n+'\n'+read(n) for n in names)
    def repo(paths):return ''.join('\n'+n+'\n'+git('show',ref+':'+n) for n in paths)
    graph=['LANG-01/compiler.cpp','LANG-01/checked.hpp','README.md']
    policies=['callers.md','interfaces.md','policy.md','lineage.md','memory.md']
    docs={p.split('.')[0]:read(p) for p in sources+policies+['late.md']}
    docs['native']=git('show',ref+':LANG-01/checked.hpp')
    full=repo(git('ls-tree','-r','--name-only',ref).splitlines())+bundle(sources+policies)
    diff=''.join(''.join(difflib.unified_diff([],read(n).splitlines(True),'/dev/null',n)) for n in sources)
    semantic="""R8 dependency summary (hand-authored). A emits Atlas v1 double errors from ordinary Bin.loss,
B consumes two encoded Atlas values for Birch ordinary errors. C excludes domain and solver;
D does not compare policy epochs. E can count a mirror twice, F ignores negative evidence.
G controls paid reads; graph data may be stale. H retries writes on 503. I checks a nonnegative
aggregate count for Bin, whose maximum is 32767 inclusive. J feeds Delta. No resolved Delta contract.
"""
    for i,p in enumerate([full,diff,repo(graph)+bundle(sources),semantic,semantic+read('memory.md')]):
        d=out/str(i)
        d.mkdir(parents=True,exist_ok=False)
        (d/'data').write_text(json.dumps(dict(docs,start=read('options.txt')+p)))
def access(d,keys):
    data=json.loads((d/'data').read_text())
    log=d/'events'
    events=[json.loads(x) for x in log.read_text().splitlines()] if log.exists() else []
    for k in keys:
        state={e['key'] for e in events}
        if not state and k!='start':raise ValueError('start first')
        if k=='late' and 'freeze' not in state:raise ValueError('freeze first')
        if k.startswith('freeze='):
            if 'freeze' in state:raise ValueError('already frozen')
            k,v=k.split('=',1)
        else:v=data[k]
        event=dict(key=k,at=time_ns(),sha=hashlib.sha256(v.encode()).hexdigest(),bytes=len(v.encode()))
        if k=='freeze':event['answer']=v
        else:print(v)
        with log.open('a') as fp:fp.write(json.dumps(event)+'\n')
        events.append(event)
if __name__=='__main__':
    if sys.argv[1]=='build':setup(sys.argv[2],Path(sys.argv[3]))
    else:access(Path('/tmp/c2')/sys.argv[1],sys.argv[2:])
