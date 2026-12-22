"""Exploratory next-author check. Write forecasts before building, then run in frozen order."""
from pathlib import Path
import argparse
import json
from hashlib import sha256
import numpy as np
from experiment import save, splits, load
from specialists import TARGETS,empirical,reload_model,predict,digest,require
from run_sdk import collect
from research import design,fit_proxy,ranking


def predict_before(base,root):
    (a,s,b,v),seen,_=splits(base)
    load("gamma",base,seen)
    train=a+s+b
    checkpoint=json.loads(Path("models/frozen.json").read_text())
    require(checkpoint["decisions"]["test"]["select"]["route"]=="baseline","unexpected route")
    m=reload_model(Path("models"),checkpoint["models"]["v2"]["test"],train)
    edits=json.loads((root/"cases.json").read_text())
    ids=[]
    for i,e in enumerate(edits):
        old=(base/e["file"]).read_text()
        require(old.count(e["old"])==1 and e["old"]!=e["new"],"bad patch")
        sha=sha256(old.replace(e["old"],e["new"]).encode()).hexdigest()
        require(sha not in seen,"repeated source "+str(i))
        seen[sha]=i
        ids.append(sha)
    unlabeled=[dict(edit=e) for e in edits]
    y=np.array([r["test"] for r in train])
    ws,_=fit_proxy(design(train),y)
    chosen=json.loads(Path("models/proxy.json").read_text())["selected_step"]
    scores={"history":empirical(train,unlabeled,"test"),"boros":predict(m,unlabeled,"test"),
            "proxy":(design(unlabeled)@ws[chosen]).tolist()}
    order=np.argsort(-np.array(scores["history"]),axis=1,kind="stable")
    return dict(source=ids,scores=scores,run_order=[[TARGETS[j] for j in js] for js in order],
                binding=digest([edits,checkpoint]))


def verify(plan,report):
    require(report["initial"]["binaries"]==report["final"]["binaries"],"control drift")
    for c in ("initial","final"):
        checks=report[c]["test"]
        require(list(checks)==TARGETS and all(v[0]==0 for v in checks.values()),"control failure")
    require(len(report["rows"])==len(plan["source"])==12,"missing revision")
    for i,row in enumerate(report["rows"]):
        require(i==row["case"] and list(row["binaries"])==TARGETS[:4],"receipt mismatch")
        require(row["source_sha256"]==plan["source"][i],"change drift")
        require(list(row["test"])==plan["run_order"][i],"execution order mismatch")
    y=np.array([[int(row["test"][j][0]!=0) for j in TARGETS] for row in report["rows"]])
    return {name:ranking(np.array(scores),y) for name,scores in plan["scores"].items()}


if __name__=="__main__":
    cli=argparse.ArgumentParser()
    cli.add_argument("mode",choices=["plan","build","report"])
    cli.add_argument("base",type=Path)
    cli.add_argument("root",type=Path)
    args=cli.parse_args()
    root=args.root.resolve()
    path=Path("prospective.json")
    if args.mode=="plan":
        save(path,predict_before(args.base,root))
    else:
        plan=json.loads(path.read_text())
        fresh=predict_before(args.base,root)
        require(fresh==plan,"plan drift")
        if args.mode=="build":
            collect(root,plan["run_order"])
        print(json.dumps(verify(plan,json.loads((root/"receipts.json").read_text())),indent=2))
