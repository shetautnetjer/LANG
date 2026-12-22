"""Follow-up on new matrices, preselect before running any solver. Not a speed test."""
from solver import CAP, TOL, N, TRAIN, SEED, draw, fit, run, I, D, np
from collections import Counter
import json
import sys


def assess(cli):
    init=np.random.default_rng(SEED)
    M,_=fit(np.array([draw(init,"same") for _ in range(TRAIN)]))
    rng=np.random.default_rng(40421)
    records=[]
    for level in np.linspace(0,1,9):
        for rep in range(8):
            k=rng.uniform(.9,1.1+2*level,N+1)
            A=D.T@(k[:,None]*D)+(.3-.27*level)*I
            b=rng.standard_normal(N)
            b/=np.linalg.norm(b)
            # For x' = x+Mr, r' = (I-AM)r. Check the sufficient condition
            # before execution. Numerical SVD is not a certified upper bound.
            q=float(np.linalg.norm(I-A@M,2))
            bound=q**CAP*np.linalg.norm(b)
            use=bool(bound<=TOL*(1+np.linalg.norm(b)))
            primary="learned_verified" if use else "cg"
            other="cg" if use else "learned_verified"
            results={name:run(cli,A,b,name,M if name=="learned_verified" else None)
                     for name in [primary,other]}
            records.append(dict(level=float(level),rep=rep,q=q,chosen=primary,
                                accepted=results[primary]["status"]=="converged",
                                iterations=results[primary]["iterations"],
                                residual=results[primary]["residual"],
                                learned_hit=results["learned_verified"]["status"]=="converged",
                                cg_hit=results["cg"]["status"]=="converged"))
    return dict(seed=40421,count=len(records),routes=dict(Counter(r["chosen"] for r in records)),
                converged=sum(r["accepted"] for r in records),
                learned_converged=sum(r["learned_hit"] for r in records),
                cg_converged=sum(r["cg_hit"] for r in records),
                conservative_fallbacks=sum(r["learned_hit"] and r["chosen"]=="cg" for r in records),
                cases=records)


if __name__=="__main__":
    print(json.dumps(assess(sys.argv[1]),indent=2,allow_nan=False))
