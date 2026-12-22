"""Separate calibration and held-out audit. Add the harness tools folder to PYTHONPATH."""
import argparse
import base64
import gzip
import json
from hashlib import sha256
from pathlib import Path
from specialists import TARGETS, WIDTH, schedule, evaluate, reload_model, digest, require

HERE=Path(__file__).resolve().parent


def load(name,sdk,seen):
    cases=json.loads((HERE/"data"/(name+".json")).read_bytes())
    obs=json.loads(gzip.decompress(base64.b64decode((HERE/"data"/(name+".gz.b64")).read_bytes())))
    require(len(obs["rows"])==len(cases)==24,"incomplete cohort")
    before=obs["initial"]
    require(obs["final"]["binaries"]==before["binaries"],"failed to restore clean build")
    for label in ("initial","final"):
        t=obs[label]["test"]
        require(list(t)==TARGETS and all(v[0]==0 for v in t.values()),"broken control")
    rows=[]
    skipped=[]
    for i,(edit,r) in enumerate(zip(cases,obs["rows"],strict=True)):
        base=(sdk/edit["file"]).read_text()
        require(r["case"]==i and base.count(edit["old"])==1,"patch mismatch")
        changed=base.replace(edit["old"],edit["new"])
        sha=sha256(changed.encode()).hexdigest()
        require(sha==r["source_sha256"] and changed!=base,"bad source receipt")
        require(list(r["test"])==TARGETS and list(r["binaries"])==TARGETS[:4],"missing test suite")
        key=name+str(i+1).zfill(2)
        if sha in seen:
            skipped.append([key,seen[sha]])
            continue
        seen[sha]=key
        rows.append(dict(key=key,position=i+1,edit=edit,
                         link=[int(before['binaries'][k]!=r['binaries'][k]) for k in TARGETS[:4]],
                         test=[int(r['test'][k][0]!=0) for k in TARGETS]))
    return rows,skipped


def splits(sdk):
    seen={}
    a,sa=load("alpha",sdk,seen)
    b,sb=load("beta",sdk,seen)
    cut=lambda r: r['position']<=16
    groups=([r for r in a if cut(r)],[r for r in a if not cut(r)],
            [r for r in b if cut(r)],[r for r in b if not cut(r)])
    return groups,seen,sa+sb


def save(path,data):
    content=json.dumps(data,indent=2,sort_keys=True)+"\n"
    if path.exists():
        require(json.loads(path.read_text())==data,"refusing to overwrite a different "+path.name)
    else:
        path.write_text(content)


def freeze(exe,sdk,out):
    groups,seen,skipped=splits(sdk)
    a,s,b,v=groups
    pooled=a+s+b
    v1=schedule(exe,a,"v1",out,set(WIDTH))
    results={}
    trace={}
    for task in WIDTH:
        results[task]={}
        m1=reload_model(out,v1[task],a)
        for stage,window in (("screen",s),("monitor",b)):
            report,rows=evaluate(exe,task,stage,a,{"v1":m1},window)
            results[task][stage]=report
            trace[task+"_"+stage]=rows
    requested={t for t in WIDTH if any(r["status"]=="retrain" for r in results[t].values())}
    v2=schedule(exe,pooled,"v2",out,requested)
    for task in WIDTH:
        m1=reload_model(out,v1[task],a)
        m2=reload_model(out,v2[task],pooled)
        report,rows=evaluate(exe,task,"select",pooled,{"v1":m1,"v2":m2},v)
        results[task]['select']=report
        trace[task+"_select"]=rows
    record=dict(models=dict(v1=v1,v2=v2),decisions=results,skipped=skipped,
                sizes=list(map(len,groups)),signature=digest(groups),scores=digest(trace))
    save(out/"frozen.json",record)
    save(out/"windows.json",trace)
    print(json.dumps({t:[(k,r["status"],r["route"]) for k,r in stages.items()]
                      for t,stages in results.items()}))


def audit(exe,sdk,out):
    groups,seen,_=splits(sdk)
    a,s,b,v=groups
    pooled=a+s+b
    record=json.loads((out/"frozen.json").read_text())
    require(record["signature"]==digest(groups),"changed development window")
    require(record["scores"]==digest(json.loads((out/"windows.json").read_text())),"changed metrics")
    gamma,skipped=load("gamma",sdk,seen)
    report=dict(skipped=skipped,builds=len(gamma),outcomes={})
    by_task={}
    for task in WIDTH:
        m1=reload_model(out,record["models"]["v1"][task],a)
        m2=reload_model(out,record["models"]["v2"][task],pooled)
        frozen=record["decisions"][task]['select']['route']
        result,observed=evaluate(exe,task,"audit",pooled,{"v1":m1,"v2":m2},gamma,frozen)
        report["outcomes"][task]=dict(result,used=frozen)
        by_task[task]=observed
    save(out/"audit.json",report)
    save(out/"heldout.json",by_task)
    print(json.dumps(report,indent=2))


if __name__=="__main__":
    cli=argparse.ArgumentParser()
    cli.add_argument("stage",choices=["freeze","audit"])
    for key in ("exe","sdk","out"):
        cli.add_argument(key,type=Path)
    args=cli.parse_args()
    (freeze if args.stage=="freeze" else audit)(args.exe.resolve(),args.sdk.resolve(),args.out.resolve())
