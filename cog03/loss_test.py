"""Exploratory CPU loss comparison. No Boros checkpoint is modified or certified."""
import base64
import gzip
import json
import math
from pathlib import Path
import sys
from boros import _tabular as table, portable
from boros.data import Phase
from boros.network import Sequential


def run(work):
    spec=json.loads((work/'fit/recipe.json').read_text())
    data=table.prepare(spec,work/'rows.csv')
    log=gzip.decompress(base64.b64decode(Path('records.jsonl.gz.b64').read_bytes()))
    cases=[json.loads(line) for line in log.splitlines()]
    test=[table.scale(x,data.transform['inputs']) for case in cases for x in case['x']]
    center,scale=data.transform['output']
    stored=[s for case in cases for s in case['scores']]
    truth=[int(j in case['wrong']) for case in cases for j in range(6)]
    out=[]
    for seed in (12345,2718,31415):
        net=Sequential(10,12,1,seed=seed)
        dataset=net._dataset(data.x,data.y)
        for loss in ('squared','twice_log_cosh'):
            layers=portable._decode(net)
            for indices,rate in dataset._batches([Phase(20,0.02,32,1709)],0):
                x=[data.x[i] for i in indices]
                y=[data.y[i] for i in indices]
                if loss=='twice_log_cosh':
                    # The portable SGD kernel computes 2*(prediction-target).
                    # A detached pseudo-target gives 2*tanh(residual) per update.
                    current=portable._forward(layers,x)[-1]
                    y=[[a[0]-math.tanh(a[0]-b[0])] for a,b in zip(current,y,strict=True)]
                portable._step(layers,x,y,rate)
            pred=[center+scale*v[0] for v in portable._forward(layers,test)[-1]]
            if seed==12345 and loss=='squared' and max(abs(a-b) for a,b in zip(pred,stored,strict=True))>1e-10:
                raise ValueError("Boros reference run drifted")
            if not all(math.isfinite(x) for x in pred):
                raise ValueError("nonfinite result")
            checks=sum(p>=.5 for p in pred)
            missed=sum(y and p<.5 for p,y in zip(pred,truth,strict=True))
            rmse=math.sqrt(math.fsum((p-y)**2 for p,y in zip(pred,truth,strict=True))/len(pred))
            first=0
            for i,case in enumerate(cases):
                order=sorted(case['choices']['reads'],key=lambda j:(-min(1,max(0,pred[i*6+j])),j))
                first+=int(bool(order) and order[0] in case['wrong'])
            out.append(dict(seed=seed,loss=loss,rmse=rmse,checks=checks,missed=missed,guarded_first_hit=first))
    return out


if __name__=='__main__':
    print(json.dumps(run(Path(sys.argv[1])),indent=2))
