"""Post-study controls including independent, exhaustive functional dependencies."""
from itertools import product
import json
from pathlib import Path
import sys
from lab import calibrate, observe
from oracle.unseen import output
from study import check, call, edge_score


def causal(domain, j, inputs):
    # Every coordinate not visited on any path was ruled out by oracle/verify.py.
    # Compare all values of each tested coordinate at each fixed setting of the others.
    possible = set()
    count=0
    for assignment in product(range(10), repeat=len(inputs)):
        values=dict(zip(inputs,assignment))
        ans=output(domain,j,values.__getitem__)
        count+=1
        for k in inputs:
            if k in possible or values[k]==0:
                continue
            original=values[k]
            values[k]=0
            if ans!=output(domain,j,values.__getitem__):
                possible.add(k)
            values[k]=original
    return sorted(possible), count


def main(exe):
    truth=json.loads(Path("oracle/truth.json").read_text())
    total=0
    functional={}
    for domain,keys in truth.items():
        results=[causal(domain,j,ks) for j,ks in enumerate(keys)]
        total+=sum(n for _,n in results)
        active=[ids for ids,_ in results]
        edges=json.loads(Path("field",domain,"edges.json").read_text())
        functional[domain]=dict(active=active,agent=edge_score(edges,active))
    # Changing the gate can change reads without changing the answer. A
    # second edit targets a newly active input, invisible to the old trace.
    stats=calibrate(output,'u')[2]
    a=[0]*10
    b=a.copy()
    b[9]=6
    c=b.copy()
    c[5]=4
    def save(v):
        result,reads=observe(output,'u',2,v)
        return result,dict(id="branch",basis="u",reads=reads,complete=True,stats=stats)
    def route(record,v,scope='u'):
        plan=call(exe,dict(basis=scope,values=v,crystals=[record]))
        return plan['status']
    av,ar=save(a)
    bv,br=save(b)
    cv,cr=save(c)
    check(av==bv!=cv and route(ar,b)=='reopen' and route(br,c)=='reopen',"unseen branch")
    # Negative control keeps the original key set, with values advanced to b.
    old_keys=dict(ar,reads={k:b[int(k)] for k in ar['reads']})
    check(route(old_keys,c)=='stable',"negative control")
    check(route(br,b,"new-recipe")=='reopen',"different program")
    check(route(dict(br,complete=False),b)=="reopen","partial trace")
    check(route(dict(br,stats=[]),b)=='reopen',"missing calibration")
    # Two worlds have identical visible snapshots but different external state.
    # Without evidence for the ambient variable, accepting the trace is unsound.
    def external(extra):
        return bv+extra
    check(external(1)!=external(2) and route(br,b)=='stable',"unrecorded external state")
    check(route(dict(br,complete=False),b)=='reopen',"ambient fallback")
    report=dict(assignment_rows=total,functional=functional,
                branch=dict(old_reads=ar['reads'],new_reads=br['reads'],answers=[av,bv,cv],
                            proper_trace=route(br,c),old_keys_only=route(old_keys,c)),
                hidden_ambient=dict(result_before=external(1),result_after=external(2),
                                    falsely_sealed=route(br,b),unknown_coverage=route(dict(br,complete=False),b)),
                changed_program=route(br,b,"new-recipe"),missing_stats=route(dict(br,stats=[]),b))
    print(json.dumps(report,indent=2))


if __name__=="__main__":
    main(Path(sys.argv[1]).resolve())
