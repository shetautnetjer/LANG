"""Two widths on the same host. No CUDA, no sleeps and no simulated latency."""
import base64
import hashlib
import json
import os
from pathlib import Path
import random
import sys
import tempfile
from boros.network import Sequential
from boros import portable
from learn import med, load, encode
from race import trial, choose
from workers import iris, jade, topaz
from workflow import digest, features, generate, require
from stress import twins


def extra(case, width):
    return features(case)+[float(width==2), float(choose(case,'closure',None))]


def new_set():
    test=generate(True,seed=505505)
    old={r['id'] for r in generate(False)+generate(True)+twins()}
    require(not old.intersection(r['id'] for r in test),'repeated case')
    return test


def score(network,c,width):
    return portable.predict(network,[extra(c,width)])[0][0]


def train():
    rows=load('cpu-fit')
    x,y=[],[]
    for row in rows:
        x.append(extra(row['case'],row['width']))
        w,e=med(row,'wait'),med(row,'eager')
        y.append([(w-e)/max(w,e)])
    net=portable.fit(Sequential(len(x[0]),12,1,seed=5005),x,y,batch_size=12,
                     epochs=160,lr=.04,shuffle_seed=1709)
    require(portable.replay(net,x,y),'capacity replay')
    raw=net._checkpoint(None)
    sha=hashlib.sha256(raw).hexdigest()
    with tempfile.TemporaryDirectory() as td:
        p=Path(td)/'cap.bnet'
        p.write_bytes(raw)
        net=Sequential.load(p,expect=sha)
    forecasts=[dict(id=r['id'],scores=[score(net,r['case'],w) for w in (1,2)]) for r in new_set()]
    data=dict(model=sha,train=digest(rows),forecast=forecasts)
    for path,body in [('capacity.bnet.b64',base64.encodebytes(raw)),
                      ('capacity.json',(json.dumps(data,indent=2)+'\n').encode())]:
        if Path(path).exists():
            require(Path(path).read_bytes()==body,'capacity drift')
        else:
            Path(path).write_bytes(body)
    return net


def collect(stage,net=None):
    training=stage=='cpu-fit'
    live=stage=='cpu-live'
    rows=generate(False) if training else new_set()
    rng=random.Random(551 if training else (552 if live else 553))
    cpus=sorted(os.sched_getaffinity(0))
    require(len(cpus)>=2,'requires two available logical CPUs')
    records=[dict(**r,width=w,cpus=cpus[:w],runs=[]) for r in rows for w in (1,2)]
    def cap_rule(c):
        return width==2 and choose(c,'closure',None)
    def cap_boros(c):
        return score(net,c,width)>0
    order=['wait','closure',cap_rule,cap_boros] if live else ['wait','eager']
    workers={'iris':iris,'jade':jade,'topaz':topaz}
    try:
        with tempfile.TemporaryDirectory() as tmp:
            folder=Path(tmp)
            for rep in range(3 if training or live else 5):
                idx=list(range(len(records)))
                rng.shuffle(idx)
                for i in idx:
                    r=records[i]
                    width=r['width']
                    os.sched_setaffinity(0,r['cpus'])
                    require(os.sched_getaffinity(0)==set(r['cpus']),'affinity error')
                    offset=(i//2+rep+width)%len(order)
                    for policy in order[offset:]+order[:offset]:
                        e=trial(r,policy,workers[r['worker']].propose,folder)
                        r['runs'].append(e)
    finally:
        os.sched_setaffinity(0,cpus)
    with Path('evidence/'+stage+'.gz.b64').open('xb') as out:
        out.write(encode(records))
    print(stage,len(records),flush=True)


if __name__=='__main__':
    if sys.argv[1:]==['fit']:
        collect('cpu-fit')
        train()
    elif sys.argv[1:]==['test']:
        require(Path('capacity.json').exists(),'freeze first')
        model=train()
        collect('cpu-test',model)
        collect('cpu-live',model)
    else:
        raise ValueError('fit or test')
