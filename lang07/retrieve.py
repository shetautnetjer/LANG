"""Synthetic paraphrase test. Compare current facts only. No query text enters the index."""
import sqlite3,os,json,time,re,statistics
from pathlib import Path
import numpy as np,onnxruntime as ort
from tokenizers import Tokenizer
topics=[
('queue capacity','How many tasks can wait in line?'),
('upload limit','What is the largest file I can send?'),
('worker slots','How many jobs run simultaneously?'),
('batch size','How many samples go in a single training group?'),
('retry count','How many times do we try again after failure?'),
('pool size','How many database connections are kept around?'),
('page length','How many records per screen?'),
('timeout seconds','When do we stop waiting for a response?'),
('retention period','How long until old logs are removed?'),
('snapshot frequency','How often are backups taken?'),
('learning rate','What step controls the optimizer update?'),
('token budget','How much text fits in the model context?'),
('replica count','How many identical copies of the service do we keep?'),
('cache expiration','When does stored data become stale?'),
('disk quota','How much storage am I allowed?'),
('merge threshold','How many approvals before combining branches?')]
root=Path(os.getenv('MODEL7','/tmp/model7'))
tok=Tokenizer.from_file(str(root/'tokenizer.json'))
tok.enable_padding()
opts=ort.SessionOptions()
opts.intra_op_num_threads=1
net=ort.InferenceSession(str(root/'model_quantized.onnx'),opts,providers=['CPUExecutionProvider'])
def encode(text):
    codes=tok.encode_batch(text)
    ids=np.array([x.ids for x in codes],dtype=np.int64)
    mask=np.array([x.attention_mask for x in codes],dtype=np.int64)
    vec=net.run(None,dict(input_ids=ids,attention_mask=mask,token_type_ids=np.zeros_like(ids)))[0]
    vec=(vec*mask[:,:,None]).sum(1)
    return vec/np.linalg.norm(vec,axis=1,keepdims=True)
db=sqlite3.connect(':memory:')
db.executescript('''CREATE TABLE cards(id INTEGER PRIMARY KEY,label TEXT,rev INTEGER);
CREATE TABLE edges(old INTEGER PRIMARY KEY,new INTEGER);
CREATE VIRTUAL TABLE words USING fts5(label);''')
for i,(label,_) in enumerate(topics):
    for rev in range(3):
        key=i*3+rev
        db.execute('INSERT INTO cards VALUES(?,?,?)',(key,label,rev))
        if rev:db.execute('INSERT INTO edges VALUES(?,?)',(key-1,key))
    db.execute('INSERT INTO words(rowid,label) VALUES(?,?)',(key,label))
docs=encode([t for t,_ in topics])
def run(mode,text,anchor):
    if mode in ('graph','hybrid') and anchor is not None:
        return [db.execute('''WITH RECURSIVE path(id) AS (SELECT ? UNION SELECT new FROM edges JOIN path ON old=id)
        SELECT cards.id FROM path JOIN cards USING(id) WHERE rev=2''',(anchor,)).fetchone()[0]]
    if mode=='graph':return []
    if mode in ('sql','hybrid'):
        direct=db.execute('SELECT id FROM cards WHERE label=? and rev=2',(text,)).fetchall()
        if direct:return [direct[0][0]]
        if mode=='sql':
            terms=' OR '.join('"'+x+'"' for x in re.findall('[a-zA-Z]+',text))
            return [x[0] for x in db.execute('SELECT rowid FROM words WHERE words MATCH ? ORDER BY rank,rowid LIMIT 3',(terms,))]
    return [int(i)*3+2 for i in (-(docs@encode([text])[0])).argsort()[:3]]
results={}
for group in ('literal','paraphrase','old_link'):
    results[group]={}
    for mode in ('sql','graph','neural','hybrid'):
        times=[];miss=[];hits=0
        for i,(label,q) in enumerate(topics):
            query=label if group=='literal' else q
            t=time.perf_counter_ns()
            ranked=run(mode,query,i*3 if group=='old_link' else None)
            times.append((time.perf_counter_ns()-t)/1000)
            expected=i*3+2
            if ranked[:1]!=[expected]:miss.append(label)
            hits+=int(expected in ranked)
        results[group][mode]=dict(first=len(topics)-len(miss),top3=hits,median_us=round(statistics.median(times),2),miss=miss)
print(json.dumps(results,indent=2))
