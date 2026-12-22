import sys
import sys, os, json
sys.dont_write_bytecode=True
sys.path.insert(0,os.getcwd())
from diff01 import snapshot,compare_outputs
from pathlib import Path
# Pre-run expectations
cases=[
("Does snapshot report a compile error for empty input?",1),
("Does a direct return of p produce a counterexample for $return only?",1),
("Does snapshot accept CRLF line endings for the doubled loss?",1),
("Does the doubled loss pass with no trailing newline?",1),
("Does snapshot accept a trailing inline # comment on a let?",0),
("Does snapshot accept tabs as let separators in the doubled loss?",1),
("Does snapshot accept a local called v0 for the selected count?",0),
("Can compare_outputs prove two direct returns of p equivalent?",1),
("Does comparing p with n return a witness where p and n differ?",1),
("Can compare_outputs prove equivalence after distributing doubling over pick?",1)]
s=b'let x = pick h n p\nlet y = add x x\nreturn y\n'
t=b'let a = add n n\nlet b = add p p\nlet c = pick h a b\nreturn c\n'
rows=[]
def check(i,fn,test):
    q,prior=cases[i]
    try:
        r=fn()
        proof=json.dumps({k:v for k,v in r.items() if k!='goals'},sort_keys=True)
        yes=test(r)
    except (ValueError,RuntimeError,IndexError) as exc:
        proof=type(exc).__name__+' '+str(exc)
        yes=False
    rows.append(dict(claim=q,prior=prior,observed=int(yes),proof=proof[:240]))
for i,data in enumerate([b'',b'return p\n',s.replace(b'\n',b'\r\n'),s.rstrip(),s.replace(b'n p',b'n p # count'),s.replace(b' ',b'\t'),s.replace(b'x',b'v0')]):
    check(i,lambda:snapshot(data),lambda r:r['status']=='compile-error' if i==0 else r.get('failed')==['$return'] if i==1 else r['status']=='passes-z3')
p=b'return p\n'
for i,(a,b) in enumerate([(p,p),(p,b'return n\n'),(s,t)],7):
    check(i,lambda:compare_outputs(snapshot(a),snapshot(b)),lambda r:r['integer_output']=='different' and r['output_example']['p']!=r['output_example']['n'] if i==8 else r['integer_output']=='equivalent')
Path(sys.argv[1]).write_text(json.dumps(rows,indent=2)+'\n')
for x in rows: print(x['prior'],x['observed'],x['proof'])
