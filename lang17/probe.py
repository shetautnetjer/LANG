import json,sys,pathlib
base={'dispatch':dict(cap=8,need=6,reserve=2,bonus=0,load=5,limit=7,theme=1),
      'archive':dict(age=4,ttl=5,local=1,remote=9,trust=6,mintrust=5,view=3),
      'queue':dict(batch=3,work=8,slots=4,errors=0,retry=2,cost=2,color=6)}
def run(t,s):
    if t=='dispatch':
        room=max(0,s['cap']-s['reserve'])
        if s['load']>s['limit']:room+=s['bonus']
        take=min(room,s['need'])
        return dict(space=room,served=take,waiting=s['need']-take,full=int(take==room))
    if t=='archive':
        valid=int(s['age']<=s['ttl'])
        value=s['local'] if valid else s['remote']
        ok=int(valid or s['trust']>=s['mintrust'])
        return dict(fresh=valid,chosen=value,allowed=ok,published=value if ok else -1)
    size=max(1,s['batch'])
    jobs=(s['work']+size-1)//size
    active=min(jobs,s['slots']) if s['errors']<=s['retry'] else 0
    return dict(jobs=jobs,active=active,backlog=jobs-active,charge=active*s['cost'])
if __name__=='__main__':
    name=sys.argv[1]
    assert name in ('lake','elm','flint')
    print({t:(s,run(t,s)) for t,s in base.items()})
    if not sys.stdin.isatty():
        raw=sys.stdin.read().strip()
        requests=json.loads(raw or '[]')
        p=pathlib.Path(name+'.log')
        prev=p.read_text().splitlines() if p.exists() else []
        assert len(prev)+len(requests)<=36
        for t,d in requests:
            assert set(d)<=base[t].keys() and all(type(v)==int and 0<=v<=12 for v in d.values())
            out=run(t,base[t]|d)
            with p.open('a') as f:f.write(json.dumps([t,d,out])+'\n')
            print(t,d,out)
