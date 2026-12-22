"""Exploratory follow-up after opening primary results."""
from run import *
from runpy import run_path
oldpath=Path(os.environ.get('HUMPS35','../old.py'))
assert hashlib.sha256(oldpath.read_bytes()).hexdigest()=='ebe3c7bcc7198b44817a71635460d8e14eea667532bb70a4b242aacac2ac6780'
old=run_path(str(oldpath))['decamelize']
keys['stringify']=str
changes=[]
for key,xs in [('stringify',[None,'None',None]),('trim',[' foo ','foo','foo'])]:
    for rev,fn in [('3.5.0',old),('3.8.0',humps.decamelize)]:
        batch=[(x,fn(x)) for x in xs]
        changes.append([key,rev,batch,verify(key,batch),best(key,batch)])
assert [row[-1] for row in changes]==list('KOOK')
del keys['stringify']
# Fresh traces after training, same library functions. No access to future outputs.
stream=[row for j,(name,fn) in enumerate(test) for row in traces(name,fn,8000+j,120)]
random.Random(555).shuffle(stream)
probs=portable.predict(net,[vector(k,v) for _,k,v,h in stream])
policies=['rule','boros','boros_visible','boros_memory','rule_memory','refit','refit_memory']
memory={p:{} for p in policies}
totals={p:Counter() for p in policies}
events=[]
learn_x=list(X);learn_y=list(Y);current=net
for i,(n,k,v,h) in enumerate(stream):
    if i and i%90==0:
        current=portable.fit(Sequential(9,12,3,seed=606),learn_x,learn_y,batch_size=12,epochs=90,lr=.04,shuffle_seed=1709)
        assert portable.replay(current,learn_x,learn_y)
    updated=pred(portable.predict(current,[vector(k,v)])[0])
    visible=verify(k,v)
    later=verify(k,h)
    for p in policies:
        past=memory[p]; t=totals[p]
        a=best(k,v) if p.startswith('rule') else pred(probs[i])
        if p.startswith('refit'):a=updated
        seen=(n,k) in past
        if a=='K' and ((p=='boros_visible' or p.endswith('_memory')) and visible!='pass' or p.endswith('_memory') and seen):
            a='O' if stats(k,v)[1] else 'T'
            t['overrides']+=1
        hits,bad=play(k,h,a)
        t['right']+=a==best(k,h)
        t['valid_hits']+=hits if not bad else 0
        t['unsafe']+=bool(bad)
        t['repeat']+=bool(bad and seen)
        events.append([i,n,k,p,seen,visible,a,later,best(k,h),hits,bad])
        if bad:
            assert later=='counterexample'
            past[n,k]=h
    learn_x.append(vector(k,v))
    learn_y.append([int(a==best(k,h)) for a in actions])
for p,t in totals.items():print(p,t)
write('follow.json',dict(changes=changes,stream=totals,first_errors={p:[r for r in events if r[3]==p and r[-1] and not r[4]] for p in policies}))
