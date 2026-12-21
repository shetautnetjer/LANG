"""Replay repair selections against an independent two-release test oracle."""
from types import SimpleNamespace as Row
from itertools import product
import hashlib,json
from reader import read,here,setup
import tempfile
from pathlib import Path

# The selections only index these fixed expressions. Never evaluate agent output.
choices={
'A':('bin_loss','raw_loss2*2'),
'B':('(a+b)//2','(a+b)*2'),
'C':('(r.source,r.compiler,r.domain,r.solver)','(r.source,r.compiler,r.domain,r.solver,r.valid_epoch)'),
'D':('a.verified and key(a)==key(b) and a.valid_epoch==b.valid_epoch','key(a)==key(b)'),
'E':('len({x.root for x in rows if x.live and x.positive})','len({x.root for x in rows if x.positive})'),
'F':("'accept' if votes(rows)>=2 and not any(x.live and not x.positive for x in rows) else 'hold'",
     "'accept' if votes(rows)>=2 and all(x.positive for x in rows) else 'hold'"),
'G':('r.active and r.sqlite_ok','r.active and r.sqlite_ok and r.graph_ok'),
'H':('response.code==503 and response.token','response.code in (503,429) and response.token'),
'I':('n<=32767','n<=32768')}
def require(x):
    if not x: raise AssertionError('CTX-02 regression')

def grade(answer,late):
    require(len(answer)==10 and answer[-1]=='?' and set(answer[:-1])<=set('012'))
    env={}
    for module in ['wire','cache','evidence','service']:
        lines=read(module+'.py').splitlines()
        for i,s in enumerate(lines):
            if '  # ' in s and s.strip().startswith('return '):
                k=s.split()[-1]
                pick=answer[ord(k)-65]
                if pick in '12':
                    lines[i]='    return '+choices[k][int(pick)-1]
        exec('\n'.join(lines),env)
    for x,y in product([0,1,17,32767],repeat=2):
        if x+y>32767:continue
        a,b=[env['encode'](i,2*i) for i in [x,y]]
        require((a,b)==(2*x,2*y))
        require(env['merge'](a//2,b//2)==x+y if late else env['merge'](a,b)==x+y)
    for bits in product([False,True],repeat=6):
        verified,*delta=bits
        fields='source compiler domain solver valid_epoch'.split()
        a=Row(verified=verified,**dict.fromkeys(fields,False))
        b=Row(**dict(zip(fields,delta)))
        require((env['key'](a)==env['key'](b))== (not any(delta[:4])))
        require(env['reusable'](a,b)==(verified and not any(delta)))
    examples=[Row(root=x,path=i,positive=p,live=l) for i,(x,p,l) in enumerate(
        [('a',1,1),('a',1,1),('b',1,1),('c',1,0),('a',0,1),('c',0,0)])]
    for mask in product([False,True],repeat=6):
        rows=[x for x,m in zip(examples,mask) if m]
        n=int(mask[0] or mask[1])+int(mask[2])
        require(env['votes'](rows)==n)
        require(env['resolve'](rows)==('accept' if n==2 and not mask[4] else 'hold'))
    for a,s,g in product([False,True],repeat=3):
        require(env['eligible'](Row(active=a,sqlite_ok=s,graph_ok=g))==(a and s and (g or not late)))
    for code,t in product([200,429,500,503],[False,True]):
        require(env['retry'](Row(code=code,token=t))==(code==503 and t))
    for n in [0,32765,32766,32767,32768,2**31]:
        require(env['reserve'](n)==(n<=32767-int(late)))

def main():
    records=json.loads((here/'receipts.json').read_text())
    require([x['arm'] for x in records]==['full','diff','graphify','semantic','combined'])
    for r in records:
        events=r['events']
        require([e['key'] for e in events][-2:]==['freeze','late'])
        require(events[0]['key']=='start')
        for e in events:
            if e['key'] in ['start','native']:continue
            text=e['answer'] if e['key']=='freeze' else read(e['key']+('.py' if e['key'] in ('wire','cache','evidence','service') else '.md'))
            require(hashlib.sha256(text.encode()).hexdigest()==e['sha'])
        old,labels=events[-2]['answer'].split(':')
        require(labels==r['cards']=='FTFF?')
        grade(old,False)
        grade(r['final'],True)
        changed=''.join(k for k,a,b in zip('ABCDEFGHIJ',old,r['final']) if a!=b)
        require(changed=='BGI')
        print(r['arm'],sum(x.get('tokens',0) for x in events),changed)
    for late,correct in [(False,'011111111?'),(True,'001111210?')]:
        for i in range(10):
            for wrong in '012':
                if wrong==correct[i]:continue
                try:grade(correct[:i]+wrong+correct[i+1:],late)
                except AssertionError:continue
                raise AssertionError((late,i,wrong))
    print('Replay and single-choice negative controls passed')
if __name__=='__main__':main()
