"""Optional training replay of one Boros 10-12-1 portable recipe in PyTorch."""
import argparse
import json
from pathlib import Path
import torch
from boros import _tabular as table, portable
from boros.data import Phase
from boros.network import Sequential


def compare(work,device):
    if device=="cuda" and not torch.cuda.is_available():
        raise RuntimeError("Requested CUDA device unavailable")
    torch.set_num_threads(1)
    recipe=json.loads((work/'fit/recipe.json').read_text())
    report=json.loads(Path("fit.json").read_text())
    data=table.prepare(recipe,work/'rows.csv')
    if data.data_sha256!=report['data_sha256']:
        raise ValueError("unexpected training data")
    net=Sequential(10,12,1,seed=12345)
    dataset=net._dataset(data.x,data.y)
    l1,l2=portable._decode(net)
    def tensor(value):
        return torch.tensor(value,device=device,dtype=torch.float64)
    params=[tensor(w).reshape(shape).requires_grad_() for w,shape in
            [(l1[2],(10,12)),(l1[3],(12,)),(l2[2],(12,1)),(l2[3],(1,))]]
    def forward(x):
        w,b,v,c=params
        return torch.relu(x@w+b)@v+c
    x,y=tensor(data.x),tensor(data.y)
    # Generate the exact sample order of Boros on the host once. Avoid
    # transferring a different index tensor to the device at every update.
    schedule=list(dataset._batches([Phase(20,.02,32,1709)],0))
    ids=torch.tensor([i for batch,_ in schedule for i in batch],device=device,dtype=torch.long)
    start=0
    for batch,rate in schedule:
        idx=ids[start:start+len(batch)]
        start+=len(batch)
        loss=((forward(x[idx])-y[idx])**2).sum()
        grads=torch.autograd.grad(loss,params)
        with torch.no_grad():
            for p,g in zip(params,grads,strict=True):
                p.sub_(g*rate)
    with torch.no_grad():
        bundle=json.loads((work/'export.json').read_text())
        rows=tensor([r['x'] for r in bundle['cases']])
        expected=tensor([r['raw'] for r in bundle['cases']])
        scale=tensor(bundle['scale'])
        inputs=(rows-tensor(bundle['center']))/torch.where(scale==0,1.,scale)
        center,sd=bundle['output']
        pred=forward(torch.where(scale==0,0.,inputs)).flatten()*sd+center
        delta=(pred-expected).abs().max().item()
        flips=((pred>=.5)!=(expected>=.5)).sum().item()
        weights=torch.cat([p.flatten() for p in params])
        original=tensor(sum([bundle[k] for k in ("w1","b1","w2","b2")],[]))
        drift=(weights-original).abs().max().item()
    if not (delta<1e-9 and drift<1e-9 and flips==0 and len(schedule)==report["updates"]):
        raise RuntimeError((delta,drift,flips,len(schedule)))
    return dict(version=str(torch.__version__),device=device,dtype="float64",updates=len(schedule),
                parameters=weights.numel(),predictions=expected.numel(),max_parameter_difference=drift,
                max_score_difference=delta,decision_flips=flips,absolute_tolerance=1e-9)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('work',type=Path)
    cli.add_argument('--device',choices=['cpu','cuda'],default='cpu')
    args=cli.parse_args()
    print(json.dumps(compare(args.work,args.device),indent=2))
