"""Post hoc bound with no SVD on the same follow-up. Compare decisions, never tune."""
from solver import CAP, TOL, N, TRAIN, SEED, draw, fit, run, I, D, np
from pathlib import Path
import json
import sys


def evaluate(cli):
    init=np.random.default_rng(SEED)
    M,_=fit(np.array([draw(init,"same") for _ in range(TRAIN)]))
    rng=np.random.default_rng(40421)
    report=json.loads(Path(__file__).with_name("route.json").read_bytes())
    results=[]
    for row in report["cases"]:
        level=row['level']
        k=rng.uniform(.9,1.1+2*level,N+1)
        A=D.T@(k[:,None]*D)+(.3-.27*level)*I
        b=rng.standard_normal(N)
        b/=np.linalg.norm(b)
        # A is tridiagonal. Form A M without a dense matrix product.
        am=np.diag(A)[:,None]*M
        am[:-1]+=np.diag(A,1)[:,None]*M[1:]
        am[1:]+=np.diag(A,-1)[:,None]*M[:-1]
        E=np.abs(I-am)
        upper=float(np.sqrt(E.sum(axis=1).max()*E.sum(axis=0).max()))
        if upper+1e-12<row["q"]:
            raise ValueError("bound violated")
        learned=bool(upper**CAP*np.linalg.norm(b)<=TOL*(1+np.linalg.norm(b)))
        outcome=run(cli,A,b,"learned_verified",M) if learned else run(cli,A,b,"cg")
        results.append(dict(limit=upper,use=learned,hit=outcome["status"]=="converged",
                            steps=outcome["iterations"]))
    return dict(used=sum(r["use"] for r in results),hits=sum(r["hit"] for r in results),
                total=len(results),cases=results)


if __name__=="__main__":
    print(json.dumps(evaluate(sys.argv[1]),indent=2,allow_nan=False))
