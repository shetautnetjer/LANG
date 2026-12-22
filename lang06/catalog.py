"""Build a searchable, compressed SQLite evidence store from a pinned GREED fixture and historical timings."""
from pathlib import Path
import hashlib,sqlite3,zlib,json,sys,re,time,statistics
here=Path(__file__).resolve().parent
source_pin='a742fc9088fc630d5f66d498cfe94d4838d26ce8c040feaf58a7eddf329be66a'
def digest(data):
    return hashlib.sha256(data).hexdigest()
def connect(path):
    db=sqlite3.connect(path)
    db.execute('PRAGMA foreign_keys=ON')
    return db
def build(db,source):
    raw=source.read_bytes().rstrip(b'\n')
    if digest(raw)!=source_pin:
        raise ValueError('wrong GREED fixture revision')
    db.executescript('''
    CREATE TABLE objects(pin TEXT PRIMARY KEY, payload BLOB NOT NULL);
    CREATE TABLE cards(id TEXT PRIMARY KEY, summary TEXT NOT NULL, pin TEXT REFERENCES objects, parent TEXT REFERENCES cards);
    CREATE INDEX backlinks ON cards(parent);
    CREATE VIRTUAL TABLE search USING fts5(id UNINDEXED,summary);
    ''')
    def add(key,summary,data,parent=None):
        pin=digest(data)
        db.execute('insert or ignore into objects values(?,?)',(pin,zlib.compress(data,9)))
        db.execute('insert into cards values(?,?,?,?)',(key,summary,pin,parent))
        db.execute('insert into search values(?,?)',(key,summary))
    add('greed/source','GREED c-native expected function body size combine main add mul fixture 41b7f555',raw)
    for k,row in json.loads((here/'claims.json').read_text()).items():
        add('greed/'+k,'GREED c-native report '+k+' main combine automated votes',json.dumps(row).encode(),'greed/source')
    for file in ['lang04/train','lang04/test','lang04/scale','lang05/extra']:
        for line in (here.parent/(file+'.jsonl')).read_bytes().splitlines():
            r=json.loads(line)
            key=f"{r['family']}/{r['n']}/{r['case']}"
            add(key,key.replace('/',' ')+' workers state verification '+str(r['reachable'])+' reachable',line)
    db.commit()
def read(db,key):
    pin,blob=db.execute('select pin,payload from cards join objects using(pin) where id=?',(key,)).fetchone()
    raw=zlib.decompress(blob)
    if digest(raw)!=pin: raise ValueError('corrupt crystal')
    if key=='greed/source' and pin!=source_pin: raise ValueError('untrusted source')
    return raw.decode()
def lineage(db,key):
    return [x[0] for x in db.execute('''WITH RECURSIVE tree(id) AS
        (SELECT id FROM cards WHERE id=? UNION SELECT parent FROM cards JOIN tree USING(id) WHERE parent IS NOT NULL)
        SELECT id FROM tree''',(key,))]
def lexical(db,q):
    terms=re.findall('[a-zA-Z0-9]+',q)
    if not terms:return []
    return [x[0] for x in db.execute('select id from search where search match ? order by rank,id limit 5',(' OR '.join('"'+t+'"' for t in terms),))]
def benchmark(db):
    from sklearn.feature_extraction.text import TfidfVectorizer
    keys,docs=zip(*db.execute('select id,summary from cards order by id'))
    v=TfidfVectorizer(analyzer='char_wb',ngram_range=(3,5))
    mat=v.fit_transform(docs)
    def vector(q):
        scores=(mat@v.transform([q]).T).toarray().ravel()
        return [keys[i] for i in (-scores).argsort()[:5] if scores[i]>0]
    def hybrid(q):
        scores={}
        for results in [lexical(db,q),vector(q)]:
            for rank,key in enumerate(results):
                scores[key]=scores.get(key,0)+1/(10+rank)
        return sorted(scores,key=scores.get,reverse=True)[:5]
    def fallback(q):
        if db.execute('select 1 from cards where id=?',(q.replace(' ','/'),)).fetchone():
            return [q.replace(' ','/')]
        return vector(q)
    metrics={}
    for group,tests in [('clean',[(k.replace('/',' '),k) for k in keys if not k.startswith('greed/')]),
                        ('typo',[(k.replace('/',' ')[:-1]+'z',k) for k in keys if not k.startswith('greed/')]),
                        ('source', [('greed/'+k,'greed/source') for k in 'JKLMNPQS'])]:
        metrics[group]={'n':len(tests)}
        for name,func in [('fts',lambda q:lexical(db,q)),('tfidf',vector),('fusion',hybrid),('exact_then_vector',fallback),('parent',lambda q:lineage(db,q)[1:] if '/' in q else [])]:
            if name=='parent' and group!='source':continue
            times=[];hits=[]
            for q,key in tests:
                start=time.perf_counter_ns()
                result=func(q)
                times.append((time.perf_counter_ns()-start)/1000)
                hits.append(result.index(key)+1 if key in result else 99)
            metrics[group][name]=dict(top1=hits.count(1),top5=sum(i<=5 for i in hits),median_us=round(statistics.median(times),2))
    print(json.dumps(metrics,indent=2))
if __name__=='__main__':
    cmd,path,*args=sys.argv[1:]
    db=connect(path)
    if cmd=='build':build(db,Path(args[0]))
    elif cmd=='bench':benchmark(db)
    elif cmd=='find':print(lexical(db,' '.join(args)))
    elif cmd=='trace':
        for k in lineage(db,args[0]):print(k,read(db,k))
    else:raise SystemExit('build, bench, find or trace')
