import sys,json,subprocess as sp, pathlib
versions={'date':['dateutil-2.8.1','dateutil-2.8.2','dateutil-2.9.0.post0/src'],'path':['natsort-8.0.1','natsort-8.0.2','natsort-8.1.0'],'map':['boltons-23.1.1','boltons-24.0.0','boltons-25.0.0'],'width':['wcwidth-0.2.12','wcwidth-0.2.13','wcwidth-0.2.14']}
# smoke and independent contract probes
checks={'date':['12:30:01','01:0203','124500'],'path':[['x2','x1'],['b','.'],['x10','x2']],'map':[['dict',[[3,30]]],['dict',[]],['list',[]]],'width':['a','가','한']}
workers=['river','sky','dune']
def execute(t,p):
    sys.path[:0]=[p,str(pathlib.Path(p.removesuffix('/src')).parent/'six-1.17.0')]
    if t=='date':
        from dateutil.parser import isoparse
        def call(a):return isoparse('2020-04-21T'+a).isoformat()
    if t=='path':
        import natsort as n
        def call(a):return n.natsorted(a,alg=n.ns.PATH)
    if t=='map':
        from boltons.dictutils import OneToOne
        def call(a):
            x=OneToOne({1:10,2:20})
            x.update(dict(a[1]) if a[0]=='dict' else a[1])
            return sorted(x.items()),sorted(x.inv.items())
    if t=='width':
        import wcwidth as w
        def call(a):return w.wcswidth(a)
    def trace(f,e,arg):
        if f.f_code.co_filename.startswith(p+'/'):
            if e=='line':lines.add(f.f_code.co_filename[len(p)+1:]+':'+str(f.f_lineno))
            return trace
    out=[]
    for a in json.load(sys.stdin):
        if t=='width':w.wcwidth.cache_clear()
        lines=set()
        sys.settrace(trace)
        try:v=call(a)
        except Exception as ex:v=type(ex).__name__
        finally:sys.settrace(None)
        assert lines
        out.append([v,sorted(lines)])
    print(json.dumps(out))
if __name__=='__main__':
    if len(sys.argv)==3:execute(*sys.argv[1:]);sys.exit()
    db={}
    for t,paths in versions.items():
        agents=[json.load(open(w+'.json'))[t] for w in workers]
        seq=checks[t]+[a for row in zip(*agents,strict=True) for a in row]
        runs=[json.loads(sp.check_output([sys.executable,'-IB',__file__,t,str((pathlib.Path(sys.argv[1])/p).resolve())],input=json.dumps(seq).encode())) for p in paths]
        ids=sorted(set(l for run in runs for _,ls in run for l in ls))
        db[t]={'lines':ids,'tests':[[a,*[[v,[ids.index(l) for l in ls]] for v,ls in results]] for a,*results in zip(seq,*runs,strict=True)]}
        print(t,[(i,x[0][0],x[1][0],x[2][0]) for i,x in enumerate(zip(*runs)) if x[0][0]!=x[1][0] or x[1][0]!=x[2][0]][:8])
    pathlib.Path('traces.json').write_text(json.dumps(db,separators=(',',':'))+'\n')
