"""Shadow comparisons. No variant can override the primary lifecycle."""
import argparse
import json
from pathlib import Path
import math
import numpy as np
from boros import portable
from boros.data import Phase
from boros.network import Sequential
from experiment import splits, load, save
from specialists import (inputs, labels, require, digest, predict, reload_model, empirical,
                         EPOCHS, RATE, FILES, WIDTH)
from optimizer import fit_proxy


def learning(train,task,shared=False,bounded=False):
    x,y=inputs(train,task),labels(train,task)
    if shared:
        x=mask(x)
    initial=Sequential(len(x[0]),12,1,seed=12345)
    batches=initial._dataset(x,y)
    layers=portable._decode(initial)
    for ids,rate in batches._batches([Phase(EPOCHS,RATE,32,1709)],0):
        a,b=[x[j] for j in ids],[y[j] for j in ids]
        if bounded:
            # Detached targets yield gradient 2*tanh(error) in a squared-error step.
            preds=portable._forward(layers,a)[-1]
            b=[[p[0]-math.tanh(p[0]-v[0])] for p,v in zip(preds,b,strict=True)]
        portable._step(layers,a,b,rate)
    return layers


def mask(x):
    # No explicit source ID or hand-set source affinity in the shared encoder.
    return [[0.]*7+row[7:22]+[0.]+row[23:] for row in x]


def projection(layers,rows,task):
    x=mask(inputs(rows,task))
    _,h,y=portable._forward(layers,x)
    latent=np.column_stack((np.ones(len(x)),np.asarray(h),np.asarray(x)[:,7:22]))
    return np.array(y).reshape(len(rows),-1),latent.reshape(len(rows),WIDTH[task],-1)


def residual_fit(rows, task, shared):
    y,h=projection(shared,rows,task)
    label=np.array([r[task] for r in rows])
    by_file={}
    for file in FILES:
        ids=[i for i,r in enumerate(rows) if Path(r["edit"]["file"]).stem==file]
        if not ids:
            continue
        z=h[ids].reshape(-1,h.shape[2])
        err=(label-y)[ids].ravel()
        # Fit a context-specific residual without altering the common encoder.
        by_file[file]=np.linalg.solve(z.T@z+2*np.eye(z.shape[1]),z.T@err)
    return by_file


def head_scores(shared,corrections,rows,task):
    y,h=projection(shared,rows,task)
    z=y.copy()
    for i,row in enumerate(rows):
        coef=corrections.get(Path(row['edit']['file']).stem)
        if coef is not None:
            z[i]+=h[i]@coef
    return y.clip(0,1),z.clip(0,1)


def design(rows):
    x=np.array(inputs(rows,"test")).reshape(len(rows),15,-1)
    interaction=(x[:,:,:7,None]*x[:,:,None,7:22]).reshape(len(rows),15,-1)
    return np.concatenate((x,interaction),axis=-1)


def ranking(scores,y):
    indices=np.argsort(-scores,kind='stable',axis=1)
    failed=np.take_along_axis(y,indices,axis=1)
    first=np.argmax(failed,axis=1)[y.any(axis=1)]
    require(len(first)>0,"no failure observations")
    return dict(failing=int(len(first)),first_hits=int((first==0).sum()),
                mean_checks_to_failure=float(first.mean()+1),
                passing_before_failure=int(first.sum()))


def summarize(scores,y,task):
    metrics=dict(brier=float(((scores-y)**2).mean()),
                 false_negative=int(((scores<.5)&(y==1)).sum()),
                 false_positive=int(((scores>=.5)&(y==0)).sum()))
    if task=="test":
        metrics.update(ranking(scores,y))
    return metrics


def study(sdk,folder,final):
    (a,s,b,v),seen,_=splits(sdk)
    train=a+s+b
    freeze=json.loads((folder/'frozen.json').read_text())
    require(freeze["signature"]==digest([a,s,b,v]),"changed training set")
    y=np.array([row["test"] for row in train])
    weights,diag=fit_proxy(design(train),y,steps=8)
    require(diag["gradient_check_passed"],"gradient check")
    xv=design(v)
    yv=np.array([r["test"] for r in v])
    steps=[ranking(xv@w,yv) for w in weights]
    accepted=[0]
    for i in range(1,len(steps)):
        if steps[i]["passing_before_failure"]<steps[accepted[-1]]["passing_before_failure"]:
            accepted.append(i)
    chosen=accepted[-1]
    config=dict(selected_step=chosen,accepted=accepted,development_steps=steps,diagnostics=diag)
    # Preserve post-selection boundaries on replay despite possible BLAS rounding.
    if final:
        stored=json.loads((folder/"proxy.json").read_text())
        require(stored["accepted"]==accepted and stored["development_steps"]==steps,"proxy drift")
        rows,_=load("gamma",sdk,seen)
    else:
        save(folder/"proxy.json",config)
        rows=v
    result={}
    for task in WIDTH:
        m2=reload_model(folder,freeze["models"]["v2"][task],train)
        y=np.array([r[task] for r in rows])
        ref=np.array(predict(m2,rows,task))
        layers=learning(train,task,bounded=True)
        bounded=np.array(portable._forward(layers,inputs(rows,task))[-1]).reshape(y.shape).clip(0,1)
        shared=learning(train,task,shared=True)
        residuals=residual_fit(train,task,shared)
        common,context=head_scores(shared,residuals,rows,task)
        variants=dict(history=np.array(empirical(train,rows,task)),boros=ref,
                      bounded=bounded,shared=common,context=context)
        result[task]={k:summarize(z,y,task) for k,z in variants.items()}
        if task=="test":
            x=design(rows)
            for k,i in [("static",0),("proxy_last",8),("proxy_checked",chosen)]:
                result[task][k]=dict(step=i,**ranking(x@weights[i],y))
    print(json.dumps(result,indent=2))


if __name__=="__main__":
    cli=argparse.ArgumentParser()
    cli.add_argument("sdk",type=Path)
    cli.add_argument("folder",type=Path)
    cli.add_argument("--final",action="store_true")
    args=cli.parse_args()
    study(args.sdk,args.folder,args.final)
