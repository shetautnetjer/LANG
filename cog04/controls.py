"""Exploratory controls after both audits. No model here is eligible for promotion."""
from pathlib import Path
import sys
import json
import numpy as np
from experiment import splits, load
from research import learning, projection, summarize
from specialists import empirical, require, TARGETS


def ablate(train, rows, task):
    # Compare identical file conditioning with an intercept and target identity alone.
    encoder=learning(train, task, shared=True)
    yp,h=projection(encoder, train, task)
    yq,j=projection(encoder, rows, task)
    truth=np.array([r[task] for r in train])
    def fit(latent):
        pred=yq.copy()
        ix=list(range(h.shape[-1])) if latent else [0]+list(range(13,h.shape[-1]))
        for file in set(r["edit"]["file"] for r in train):
            ids=[i for i,r in enumerate(train) if r["edit"]["file"]==file]
            dest=[i for i,r in enumerate(rows) if r["edit"]["file"]==file]
            z=h[ids][:,:,ix].reshape(-1,len(ix))
            beta=np.linalg.solve(z.T@z+2*np.eye(len(ix)),z.T@(truth-yp)[ids].ravel())
            pred[dest]+=j[dest][:,:,ix]@beta
        return pred.clip(0,1)
    y=np.array([r[task] for r in rows])
    scores={"history":np.array(empirical(train,rows,task)),"shared":yq.clip(0,1),
            "target_only_correction":fit(False),"full_correction":fit(True)}
    return {name:summarize(p,y,task) for name,p in scores.items()}


def main(base,delta):
    (a,s,b,_),seen,_=splits(base)
    train=a+s+b
    gamma,_=load("gamma",base,seen)
    receipt=json.loads((delta/"receipts.json").read_bytes())
    delta_rows=[]
    for edit,r in zip(json.loads((delta/"cases.json").read_bytes()),receipt["rows"],strict=True):
        delta_rows.append(dict(edit=edit,test=[int(r["test"][k][0]!=0) for k in TARGETS],
                               link=[int(receipt["initial"]["binaries"][k]!=r["binaries"][k])
                                     for k in TARGETS[:4]]))
    result={group:{t:ablate(train,rows,t) for t in ("test","link")}
            for group,rows in [("gamma",gamma),("delta",delta_rows)]}
    ref=json.loads(Path("research.json").read_bytes())
    for task in ("test","link"):
        for k,v in ref[task]["context"].items():
            require(abs(result["gamma"][task]["full_correction"][k]-v)<1e-12,"context drift "+k)
    print(json.dumps(result,indent=2))


if __name__=='__main__':
    main(Path(sys.argv[1]),Path(sys.argv[2]))
