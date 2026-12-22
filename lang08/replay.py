"""Replay pinned first-parent trees. No code from the tarballs is executed."""
import sys,json,hashlib,tarfile,random,time,statistics
from pathlib import Path
from collections import Counter
from dataclasses import dataclass
pins=json.load(open('pins.json'))
history=json.load(open('history.json'))
def sha(data):return hashlib.sha256(data).hexdigest()
def load(root,commit):
    path=root/(commit+'.tgz')
    assert sha(path.read_bytes())==pins[commit]
    files={}
    with tarfile.open(path) as t:
        assert t.pax_headers['comment']==commit
        for entry in t:
            if not (entry.isfile() or entry.issym()):continue
            k=entry.name.split('/',1)[1]
            assert k not in files
            header=f'{entry.type!r}:{entry.mode}:'.encode()
            files[k]=header+(t.extractfile(entry).read() if entry.isfile() else entry.linkname.encode())
    return files
def tree(files):return {k:sha(v) for k,v in files.items()}
def seal(commit,table):
    return sha(json.dumps([commit,table],sort_keys=True,separators=(',',':')).encode())
@dataclass
class Case:
    repo:str
    index:int
    oldid:str
    newid:str
    old:dict
    new:dict
    prior:dict
    anchor:str
    merge:bool
    def full(self):return tree(self.new)
    def delta(self):
        # Parent identity and mapping are verified on every reuse. Deletions
        # disappear by reconstruction over the exact new key set.
        if seal(self.oldid,self.prior)!=self.anchor:return self.full()
        return {k:self.prior[k] if self.old.get(k)==v else sha(v) for k,v in self.new.items()}
    def features(self):
        # Cached inventory sizes available at snapshot ingestion.
        return [len(self.old),len(self.new),sum(map(len,self.old.values()))/1024,
                sum(map(len,self.new.values()))/1024,int(self.merge)]
    def faults(self,expected):
        # Corrupt proposed output crystals, independently of the verifier.
        gone=sorted(self.old.keys()-self.new.keys())
        added=sorted(self.new.keys()-self.old.keys())
        changed=sorted(k for k in self.old.keys() & self.new.keys() if self.old[k]!=self.new[k])
        if gone:
            for k in gone:
                bad=expected.copy();bad[k]=self.prior[k];yield 'resurrect',bad
        for k in changed:
            bad=expected.copy();bad[k]=self.prior[k];yield 'old_value',bad
        for k in added:
            bad=expected.copy();del bad[k];yield 'omit_new',bad
        stable=sorted(k for k in self.new if self.old.get(k)==self.new[k])
        if stable:
            bad=expected.copy();del bad[stable[0]];yield 'drop_unchanged',bad
        bad=expected.copy();bad[min(bad,default='phantom')]='0'*64;yield 'corrupt',bad
        if self.prior!=expected:yield 'old_tree',self.prior
def cases(root):
    for repo,rows in history.items():
        oldid=rows[0]['sha'];old=load(root,oldid)
        for i,row in enumerate(rows[1:],1):
            assert row['parents'][0]==oldid
            new=load(root,row['sha'])
            prior=tree(old)
            yield Case(repo,i,oldid,row['sha'],old,new,prior,seal(oldid,prior),len(row['parents'])>1)
            oldid=row['sha'];old=new
def check(c,method):
    expected=c.full()
    rebuilt=method()
    assert rebuilt==expected
    bugs=Counter()
    for kind,bad in c.faults(expected):
        assert bad!=expected and rebuilt!=bad
        bugs[kind]+=1
    original=c.prior
    try:
        c.prior=original.copy()
        c.prior[min(original,default='phantom')]='f'*64
        assert method()==expected
    finally:c.prior=original
    return bugs
def timing(c):
    expected=c.full()
    samples={'full':[],'delta':[]}
    for i in range(11):
        for name in (['full','delta'] if i%2 else ['delta','full']):
            fn=getattr(c,name)
            start=time.perf_counter_ns()
            ok=fn()==expected
            samples[name].append((time.perf_counter_ns()-start)/1e6)
            assert ok
    return {k:round(statistics.median(v),6) for k,v in samples.items()}
if __name__=='__main__':
    for c in cases(Path(sys.argv[1])):
        bugs=check(c,c.delta)
        print(json.dumps(dict(repo=c.repo,index=c.index,commit=c.newid,features=c.features(),bugs=bugs,**timing(c))),flush=True)
