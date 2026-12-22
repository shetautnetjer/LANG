"""Separate training vocabulary. No expected outputs, manifests or runtime traces enter the models."""
import re,csv,sys,json,hashlib,base64,tempfile,subprocess as sp
from pathlib import Path
import numpy as np,onnxruntime as ort,os
from tokenizers import Tokenizer
folder=Path(os.getenv('MODEL7','/tmp/model7'))
tok=Tokenizer.from_file(str(folder/'tokenizer.json'))
tok.enable_padding()
opt=ort.SessionOptions()
opt.intra_op_num_threads=1
net=ort.InferenceSession(str(folder/'model_quantized.onnx'),opt,providers=['CPUExecutionProvider'])
def encode(items):
    codes=tok.encode_batch(items)
    ids=np.array([x.ids for x in codes],dtype=np.int64)
    mask=np.array([x.attention_mask for x in codes],dtype=np.int64)
    out=net.run(None,dict(input_ids=ids,attention_mask=mask,token_type_ids=np.zeros_like(ids)))[0]
    vec=(out*mask[:,:,None]).sum(1)
    return vec/np.linalg.norm(vec,axis=1,keepdims=True)
def clean(s):
    return ' '.join(re.findall(r'[a-z0-9]+',re.sub(r'([a-z])([A-Z])',r'\1 \2',s).lower()))
def features(queries,files):
    docs=[clean(t) for t in queries.values()]+[clean(k+' '+v) for k,v in files.items()]
    vectors=encode(docs)
    for i,k in enumerate(queries):
        for j,name in enumerate(files,len(queries)):
            q,d=map(lambda t:set(t.split()),(docs[i],docs[j]))
            yield k,name,[float(vectors[i]@vectors[j]),len(q&d)/len(q|d),int(Path(name).stem.lower() in q)]
vocab=['rain weather forecast','book library novel','piano musical concert','train railway station','meal dining restaurant','ocean waves water','sleep bedroom rest','forest trees wildlife','dog puppy pet','doctor clinic medicine','bike cycling helmet','price invoice payment','camera photo portrait','school teacher classroom','winter snow ice','fruit apple banana','mountain hiking trail','painting canvas art','garden flowers plants','clock hour minute']
names=['cosine','overlap','stem']
def run(*args):
    return json.loads(sp.check_output([sys.executable,'-m','boros','project',*args]))
with tempfile.TemporaryDirectory() as temp:
    tmp=Path(temp)
    data=tmp/'examples.csv'
    with data.open('w') as f:
        w=csv.writer(f);w.writerow(names+['group','match'])
        for i,topic in enumerate(vocab):
            topic=topic.split()
            for mode in range(3):
                choices={}
                for j in range(5):
                    first,*other=vocab[(i+j*3)%len(vocab)].split()
                    key=first if mode==0 else 'id'+str((i+j)%20)
                    choices[key+'.json']=' '.join(other+([first] if mode==1 else []))
                for _,file,x in features({'target':'show '+topic[0]},choices):
                    w.writerow(x+[i,int(file==next(iter(choices)))])
    dest=tmp/'model'
    report=run('train',data,'--features',*names,'--target','match','--task','regression','--group','group','--engine','portable','--out',dest)
    sha=report['report_sha256']
    assert run('verify',dest,'--csv',data,'--expect',sha,'--engine','portable')['report_sha256']==sha
    for name in ['transform.json','report.json','recipe.json']:
        Path(name).write_bytes((dest/name).read_bytes())
    raw=(dest/'model.bnet').read_bytes()
    assert hashlib.sha256(raw).hexdigest()==report['files']['model.bnet']
    Path('model.bnet.b64').write_bytes(base64.encodebytes(raw))
    rows=[]
    for project in ['cargo','desk','orbit']:
        p=Path(project)
        queries={name:name+' '+body for name,body in re.findall(r'export function (\w+)\(\).*?\{([^}]+)\}',(p/'main.ts').read_text(),re.S)}
        files={x.name:x.read_text() for x in sorted(p.iterdir()) if x.name not in {'main.ts','verify.json','ground.json'} and x.suffix in ('.ts','.json')}
        assert (len(queries),len(files))==(4,5)
        rows.extend((project,k,n,x) for k,n,x in features(queries,files))
    with (tmp/'eval.csv').open('w') as f:
        w=csv.writer(f);w.writerow(names);w.writerows(r[3] for r in rows)
    run('predict',dest,tmp/'eval.csv','--expect',sha,'--engine','portable','--out',tmp/'pred.json')
    scores=json.load(open(tmp/'pred.json'))['predictions']
    ranks={}
    for (project,k,n,x),score in zip(rows,scores,strict=True):
        ranks.setdefault(project,{}).setdefault(k,{})[n]=dict(semantic=x[0],boros=score)
    Path('scores.json').write_text(json.dumps(ranks,indent=2)+'\n')
