import base64
import gzip
import hashlib
import json
from pathlib import Path
from statistics import median
from tempfile import TemporaryDirectory

from boros.network import Sequential
from boros import portable
from workflow import digest, features, generate, require


def encode(rows):
    raw = json.dumps(rows,separators=(',',':')).encode()+b'\n'
    return base64.encodebytes(gzip.compress(raw,mtime=0))


def load(name):
    return json.loads(gzip.decompress(base64.b64decode(Path(f'evidence/{name}.gz.b64').read_bytes())))


def med(r,policy,weight=.5):
    return median(e['wall']+weight*e['cpu'] for e in r['runs'] if e['policy']==policy)


def samples(rows):
    x,y = [],[]
    for r in rows:
        wait,eager = med(r,'wait'),med(r,'eager')
        x.append(features(r['case']))
        y.append([(wait-eager)/max(wait,eager)])
    return x,y


def fit(rows):
    x,y = samples(rows)
    net = portable.fit(Sequential(len(x[0]),12,1,seed=5005),x,y,
                       batch_size=12,epochs=160,lr=.04,shuffle_seed=1709)
    require(portable.replay(net,x,y),'Boros replay')
    return net._checkpoint(None)


def forecast(net,rows):
    return [dict(id=r['id'],score=portable.predict(net,[features(r['case'])])[0][0]) for r in rows]


def reload_checked():
    spec = json.loads(Path('frozen.json').read_text())
    raw = base64.b64decode(Path('adviser.bnet.b64').read_bytes())
    require(hashlib.sha256(raw).hexdigest()==spec['model'],'checkpoint drift')
    with TemporaryDirectory() as tmp:
        path=Path(tmp)/'a.bnet'
        path.write_bytes(raw)
        net=Sequential.load(path,expect=spec['model'])
    rows = load('train')
    require(digest(rows)==spec['train'] and portable.replay(net,*samples(rows)),'training drift')
    require(forecast(net,generate(True))==spec['forecast'],'forecast drift')
    return net


if __name__=='__main__':
    rows = load('train')
    test = generate(True)
    require(not {r['id'] for r in rows}&{r['id'] for r in test},'pre-existing inputs')
    raw = fit(rows)
    sha = hashlib.sha256(raw).hexdigest()
    with TemporaryDirectory() as tmp:
        path=Path(tmp)/'a.bnet'
        path.write_bytes(raw)
        net=Sequential.load(path,expect=sha)
    spec = dict(model=sha,train=digest(rows),threshold=0,weight=.5,
                forecast=forecast(net,test))
    for file,body in [('adviser.bnet.b64',base64.encodebytes(raw)),
                      ('frozen.json',(json.dumps(spec,indent=2)+'\n').encode())]:
        if Path(file).exists():
            require(Path(file).read_bytes()==body,'freeze conflict')
        else:
            Path(file).write_bytes(body)
    reload_checked()
    print(sha,sum(x['score']>0 for x in spec['forecast']),'early')
