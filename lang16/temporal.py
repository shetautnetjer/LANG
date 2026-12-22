"""Independent last-use oracle vs actual cachetools operations with a simulated restart."""
from cachetools import LRUCache
import itertools,json,re
from pathlib import Path
def oracle(seq):
    last={}
    for i,c in enumerate(seq.replace('|','')):
        if c.isupper() or c.upper() in last:last[c.upper()]=i
        if len(last)>2:del last[min(last,key=last.get)]
    return ''.join(sorted(last))
def actual(seq,mode):
    cache=LRUCache(2)
    for c in seq:
        if c=='|':
            # Test-only snapshot of cachetools 5.3.3 private order, oldest first.
            keys=list(cache._LRUCache__order)
            if mode=='sorted':keys.sort()
            if mode=='lost':keys=[]
            cache=LRUCache(2)
            for k in json.loads(json.dumps(keys)):cache[k]=1
        elif c.isupper():
            if mode!='no_update' or c not in cache:cache[c]=1
        elif mode!='no_read':cache.get(c.upper())
    return ''.join(sorted(cache))
def cases(worker):
    rows=json.load(open(worker+'.json'))['tests']
    assert len(set(s for s,_ in rows))==len(rows)==6
    for s,v in rows:
        assert 4<=len(s)<=8 and re.fullmatch('[ABCabc]+[|][ABCabc]+',s)
        assert v==oracle(s),(s,v,oracle(s))
    return [s for s,v in rows]
def audit():
    domain=[''.join(a[:i])+'|'+''.join(a[i:]) for n in range(3,6) for a in itertools.product('ABCabc',repeat=n) for i in range(1,n)]
    pools={w:cases(w) for w in ['reed','rain','clay']}
    pools['union']=sorted(set(sum(pools.values(),[])))
    pools['bounded']=domain
    result={}
    for name,seqs in pools.items():
        result[name]={'size':len(seqs)}
        for m in ['correct','sorted','lost','no_read','no_update']:
            bad=[s for s in seqs if actual(s,m)!=oracle(s)]
            result[name][m]=[len(bad),next(iter(bad),None)]
        assert not result[name]['correct'][0]
    Path('results.json').write_text(json.dumps(result,indent=2)+'\n')
    print(result)
if __name__=='__main__':audit()
