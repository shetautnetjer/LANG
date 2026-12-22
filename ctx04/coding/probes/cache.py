import sys
import sys, os, json
sys.dont_write_bytecode=True
sys.path.insert(0,os.getcwd())
from verify import Session,ROOT
predictions=(
("Will a cold full verification leave both session caches empty?",1),
("Will whole mode after incremental verification reuse the existing Lean proof?",1),
("Will a whole-mode goal match a cached incremental goal for replay.aya?",0),
("Will swapping two independent subtractions preserve every incremental SMT hit?",1),
("Will the same swap preserve the Lean cache hit?",0),
("Will appending a duplicate of total as unused code avoid another Z3 call?",1),
("Will that unused duplicate require a fresh Lean run?",0),
("Will two identical new unused subtractions in one revision count as two misses?",1),
("Will a second check of a counterexample skip Z3?",0),
("Will a failed revision containing a fresh safe subtraction cache that subtraction for a corrected revision?",0),
)
def record(i,obs,*runs):
    q,p=predictions[i]
    proof=' -> '.join(', '.join(f'{k}={v}' for k,v in r.items() if k not in ['ms','diagnostic']) for r in runs)
    rows.append(dict(claim=q, prior=p, observed=int(obs),proof=proof))
    print(i,p,int(obs),proof,flush=True)
rows=[]
base=(ROOT/'LANG-01/replay.aya').read_bytes()
def new():return Session(ROOT/'LANG-01/build/aya')
def append(code):return base.replace(b'return loss',code+b'\nreturn loss')
s=new()
f=s.check(base,full=True)
assert f['result']=='verified'
record(0,not s.proved and not s.lean,f,dict(proved=len(s.proved),lean_cache=len(s.lean)))
s=new()
b=s.check(base)
w=s.check(base,whole=True)
assert w['result']==b['result']=='verified'
record(1,w['lean']=='hit',b,w)
record(2,w['hits']>0,b,w)
lines=base.splitlines(keepends=True)
lines[3],lines[4]=lines[4],lines[3]
r=s.check(b''.join(lines))
assert r['result']=='verified'
record(3,r['hits']==r['goals'],b,w,r)
record(4,r['lean']=='hit',b,w,r)
s=new()
b=s.check(base)
d=s.check(append(b'let extra = add p n'))
assert d['result']=='verified'
record(5,d['z3_calls']==0,b,d)
record(6,d['lean']=='ran',b,d)
e=s.check(append(b'let x = sub p p\nlet y = sub p p'))
assert e['result']=='verified'
record(7,e['goals']-e['hits']==2,b,d,e)
s=new()
b=s.check(base)
good=append(b'let extra = sub n n')
bad=good.replace(b'add p n',b'add p p')
a=s.check(bad)
c=s.check(bad)
g=s.check(good)
assert a['result']==c['result']=='counterexample' and g['result']=='verified'
record(8,c['z3_calls']==0,a,c)
record(9,g['hits']==g['goals'],b,a,c,g)
assert len(rows)==10
with open(sys.argv[1],'w') as out:json.dump(rows,out,indent=2)
