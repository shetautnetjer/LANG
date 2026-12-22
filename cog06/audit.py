from run import *
import base64
packets()
agents={row.split()[0]:''.join(row.split()[1:]) for row in Path('decisions.txt').read_text().splitlines()}
assert len(agents)==6
agents.update(boros=''.join(map(pred,scores)),rule=''.join(best(k,v) for n,k,v,h in target),exact='O'*36,oracle=''.join(best(k,h) for n,k,v,h in target))
assert all(len(s)==36 and set(s)<=set(actions) for s in agents.values())
# Independent oracle: compare partitions of the realized batch by key.
rows=[]
for i,(n,k,v,h) in enumerate(target):
    conflict=verify(k,h)=='counterexample'
    gain,exact,_=stats(k,h)
    desired=('O' if exact else 'T') if conflict else ('K' if gain else 'T')
    assert agents['oracle'][i]==desired
    assert play(k,h,'O')==(exact,0)
    assert bool(play(k,h,'K')[1])==conflict
    assert verify(k,h[::-1])==verify(k,h)
    rows.append(dict(repo=n,key=k,visible=v,challenge=h,conflict=conflict,optimal=desired,boros=scores[i]))
def report(s):
    ok=bad=hits=wrong=0
    per=Counter();miss=[];repeat=Counter()
    for i,(n,k,v,h) in enumerate(target):
        a=s[i]; saved,err=play(k,h,a)
        ok+=a==rows[i]['optimal']
        per[n]+=a==rows[i]['optimal']
        hits+=saved if not err else 0
        bad+=bool(err);wrong+=err
        if err:repeat[n]+=1
        if a!=rows[i]['optimal']:miss.append(i)
    return dict(correct=ok,per=per,unsafe=bad,wrong_outputs=wrong,repeat=bad-len(repeat),valid_hits=hits,miss=miss)
result={arm:report(s) for arm,s in agents.items()}
for arm,r in result.items():print(arm,r)
write('results.json',dict(metrics=result,decisions=agents,rows=rows,versions={p:version(p) for p,f in train+test}))
Path('model.b64').write_text(base64.encodebytes(net._checkpoint(None)).decode())
