import json,random,subprocess,os,hashlib,tempfile
from pathlib import Path
from collections import Counter
from importlib.metadata import version
import click,more_itertools as mi,webcolors as web,humps,wcwidth as wc
from packaging.utils import canonicalize_name
from boros import portable
from boros.network import Sequential
actions='KOT'
keys={'case':str.casefold,'trim':str.strip,'first':lambda s:s[:1],'length':len,'ascii':lambda s:s.encode('ascii','ignore'),'alnum':lambda s:''.join(c for c in s if c.isalnum())}
train=[('click',click.unstyle),('packaging',canonicalize_name),('more-itertools',lambda s:tuple(mi.unique_everseen(s)))]
test=[('pyhumps',humps.decamelize),('webcolors',web.html5_parse_legacy_color),('wcwidth',wc.wcswidth)]
def traces(name,fn,seed,count):
    rng=random.Random(seed)
    for i in range(count):
        key=list(keys)[i%6]
        def batch(hidden):
            a,b=rng.sample(['Red','Blue','FooBar','Test','Gray','lime','Mint','Teal','DeepPink','Green','Silver','Azure'],2)
            same=rng.choice([True,False]) if hidden and i%5==1 else i%4<2
            other=rng.choice(['猫','é','A','🌍','\u0301']) if hidden else 'é'
            alt={'case':a.upper() if hidden else a.lower(),'trim':' '+a+' ','first':a+other,'length':a[0]+('猫' if hidden else 'x')+a[2:],'ascii':a+other,'alnum':a+('-' if hidden else '_')}[key]
            xs=[a,alt,b,b+other] if i%7!=3 else [a,b,a+'1',b+'22']
            if same: xs.extend([a,b])
            return [(x,str(fn(x))) for x in xs]
        yield name,key,batch(False),batch(True)
def stats(k,rows):
    groups={}
    for x,y in rows:groups.setdefault(keys[k](x),set()).add(y)
    return [len(rows)-len(groups),len(rows)-len(set(x for x,y in rows)),sum(len(v)>1 for v in groups.values())]
def play(k,rows,a):
    cache={}; hits=bad=0
    for x,y in rows:
        if a=='T':continue
        key=keys[k](x) if a=='K' else x
        if key in cache:
            hits+=1
            bad+=cache[key]!=y
        cache[key]=cache.get(key,y)
    return hits,bad
def best(k,rows):
    outcomes={a:play(k,rows,a) for a in actions}
    return max('TKO',key=lambda a: -1 if outcomes[a][1] else outcomes[a][0])
def vector(k,v):
    return [t/5 for t in stats(k,v)]+[float(k==j) for j in keys]
def verify(k,v):
    # Model two arbitrary calls sharing a cache in either order.
    # Quotient inputs by key and expected result. Unique classes get integer IDs.
    classes=list(dict.fromkeys((keys[k](x),y) for x,y in v))
    lines=['state first=0 wrong=0']
    for i,(a,y) in enumerate(classes,1):
        lines.append(f'step put{i} first==0 -> first={i}')
        for j,(b,z) in enumerate(classes,1):
            if a==b:
                lines.append(f'step read{i}x{j} first=={i} -> wrong={int(y!=z)}')
    with tempfile.NamedTemporaryFile('w') as f:
        f.write('\n'.join(lines+['invariant exact wrong==0'])+'\n');f.flush()
        p=subprocess.run([os.environ.get('LANG_EXE','../persistent'),'fresh',f.name],capture_output=True,timeout=5)
        assert p.returncode in (0,12),(p.stdout,p.stderr)
        assert (p.returncode==12)==bool(stats(k,v)[2])
        return 'counterexample' if p.returncode else 'pass'
def data(pairs,n):
    rows=[r for j,(name,fn) in enumerate(pairs) for r in traces(name,fn,6006+j+(100 if n==12 else 0),n)]
    random.Random(806).shuffle(rows)
    return rows
source=data(train,60)
X=[vector(k,v) for _,k,v,h in source]
Y=[[int(a==best(k,h)) for a in actions] for _,k,v,h in source]
net=portable.fit(Sequential(9,12,3,seed=606),X,Y,batch_size=12,epochs=90,lr=.04,shuffle_seed=1709)
assert portable.replay(net,X,Y)
target=data(test,12)
scores=portable.predict(net,[vector(k,v) for _,k,v,h in target])
def pred(s):return actions[s.index(max(s))]
def write(name,obj):Path(name).write_text(json.dumps(obj,ensure_ascii=False,indent=1)+'\n')
def packets():
    mem=[]
    for name,k,v,h in source:
        a=best(k,v)
        mem.append([name,k,stats(k,v),a,play(k,h,a),best(k,h),verify(k,h)])
    write('history.json',mem)
    checks=[verify(k,v) for name,k,v,h in target]
    for arm in range(6):
        lines=['Choose cache disposition for each independent trace. K keep proposed transform key, O reopen by switching to exact input caching, T retire caching. On an unseen subsequent batch from that library avoid any wrong outputs first, then maximize calls saved. Prefer T at zero savings or K on a positive tie. Key names case=casefold, trim=strip, ascii=drop nonASCII, length=len, first=first char, alnum=keep alphanumeric. Pairs are input and uncached output. Each batch starts empty.']
        if arm:lines+=['Profile columns are proposed hits, exact hits, number of proposed keys mapping to conflicting outputs.']
        if arm>=2:lines+=['Past diagnoses include lossy merges, zero reuse and shifts between visible and later input distributions.']
        if arm>=3:
            lines+=['History columns project, key, profile, past action, [later hits, wrong outputs], best later action'+(', LANG result on proposed later key' if arm>=4 else '')]
            if arm<5:lines.extend(json.dumps(m if arm==4 else m[:-1]) for m in mem[:36])
            else:lines+=['Each row includes Boros advice trained on other projects followed by one retrieved attempt matching that recommended outcome. Advice may err.']
        if arm>=4:lines+=['LANG checks all pairs on the visible batch only.']
        for i,(name,k,v,h) in enumerate(target):
            r=[i,name,k,v]
            if arm:r.append(stats(k,v))
            if arm>=4:r.append(checks[i])
            if arm==5:
                a=pred(scores[i])
                r.extend([a,min((m for m in mem if m[5]==a),key=lambda m:4*(m[1]!=k)+sum(abs(x-y) for x,y in zip(m[2],r[4])))])
            lines.append(json.dumps(r,ensure_ascii=False))
        Path(f'arm{arm}.txt').write_text('\n'.join(lines)+'\n')
if __name__=='__main__':packets()
