"""Verify the resolved merge tree, without assuming either parent's facts prevail."""
from replay import *
from dataclasses import replace
def both(c,other):
    # Inputs are the pinned parent archives, never an unverified working directory.
    if seal(c.oldid,c.prior)!=c.anchor or seal(other.oldid,other.prior)!=other.anchor:
        return c.full()
    return {k:c.prior[k] if c.old.get(k)==v else other.prior[k] if other.old.get(k)==v
            else sha(v) for k,v in c.new.items()}
def sample(old,new):
    return Case('toy',0,'old','resolved',old,new,tree(old),seal('old',tree(old)),True)
def edges():
    for old,new in [({'x':b'a'},{}),({},{'y':b'b'}),({},{}),({'x':b'a'},{'X':b'a'})]:
        c=sample(old,new)
        bugs=check(c,c.delta)
        assert bugs['resurrect']==len(old.keys()-new.keys())
        assert bugs['omit_new']==len(new.keys()-old.keys())
        assert both(c,sample({'x':b'other'},new))==tree(new)
    c=sample({'x':b'left'},{'x':b'resolved'})
    side=sample({'x':b'right'},c.new)
    assert both(c,side)==tree(c.new)
    assert both(c,replace(side,prior={}))==tree(c.new)
if __name__=='__main__':
    edges()
    pins.update(json.load(open('side-pins.json')))
    root=Path(sys.argv[1])
    results=[]
    for c in cases(root):
        if not c.merge:continue
        otherid=history[c.repo][c.index]['parents'][1]
        other=load(root,otherid)
        right=replace(c,old=other,oldid=otherid,prior=tree(other),anchor=seal(otherid,tree(other)))
        expected=c.full()
        assert both(c,right)==expected==right.delta()==c.delta()
        isolated=check(right,right.delta)
        candidates={'left':c.prior,'right':right.prior,'union':{**c.prior,**right.prior}}
        classification={k:('valid' if v==expected else 'reject') for k,v in candidates.items()}
        for name,candidate in candidates.items():
            assert (candidate==both(c,right))==(classification[name]=='valid')
        results.append(dict(repo=c.repo,commit=c.newid,outcomes=classification,
                            deleted_left=len(c.old.keys()-c.new.keys()),deleted_right=isolated['resurrect'],
                            new_to_both=sum(c.old.get(k)!=v and other.get(k)!=v for k,v in c.new.items())))
    print(json.dumps(dict(merges=len(results),rejected=Counter(k for r in results for k,v in r['outcomes'].items() if v=='reject'),rows=results),indent=2))
