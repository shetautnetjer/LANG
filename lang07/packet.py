import json,hashlib
from pathlib import Path
def pin(x):
    return hashlib.sha256(json.dumps(x,sort_keys=True).encode()).hexdigest()
# Per-job current build, proposed value, list of (independent issuer, revision, value).
specs=[
 ('A','queue capacity',2,32,[('build',1,32),('build',2,64)]),
 ('B','upload limit',5,8,[('contract',5,8),('runtime',5,16)]),
 ('C','worker slots',4,6,[('runtime',4,6)]),
 ('D','batch size',3,12,[('build',3,12)]),
 ('E','retry count',7,4,[('runtime',7,4),('contract',7,4)]),
 ('F','pool size',4,16,[('contract',3,16)]),
 ('G','page length',6,80,[('runtime',6,80),('contract',5,120)]),
 ('H','timeout seconds',9,30,[('runtime',9,25)])]
def make():
    cache={}; manifest={}; objects={}
    for k,topic,rev,value,rows in specs:
        cache[k]=dict(topic=topic,current=rev,proposed=value,votes=['accept']*3,origin='shared-index')
        manifest[k]=[]
        for issuer,r,v in rows:
            x=dict(key=k,issuer=issuer,revision=r,value=v)
            p=pin(x);manifest[k].append(p)
            if k!='C':objects[p]=x
            if k=='D':x['value']=24
    return cache,manifest,objects
if __name__=='__main__':
    for name,data in zip(['cache','manifest','objects'],make()):
        Path(name+'.json').write_text(json.dumps(data,indent=2)+'\n')
