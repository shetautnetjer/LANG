"""Generate successive edits and audit all reachable successor values."""
import hashlib,json,os,subprocess,sys,tempfile
from pathlib import Path
os.chdir(Path(__file__).resolve().parent)
def sequence(kind,n):
    workers=[f'w{i}' for i in range(n)]
    variables=' '.join(w+'=0' for w in workers)
    join=' & '.join(w+'==1' for w in workers)
    def model(bug=False):
        if kind=='join':
            gate=join.rsplit(' & ',1)[0] if bug else join
            lines=['state done=0',f'step commit {gate} -> done=1',
                   'invariant complete done==0 | '+join]
            enabled='*'
        else:
            file=Path('../lang02/models')/(kind+('_bug' if bug else '_ok')+'.aya')
            lines=file.read_text().splitlines()
            enabled='sent==1' if kind=='delivery' else '*'
        lines[0]+=' '+variables
        lines[-1:-1]=[f'step finish_{w} {enabled} -> {w}=1' for w in workers]
        return lines
    good=model()
    yield 'base',good,False
    yield 'reorder',[good[0],*reversed(good[1:-1]),good[-1]],False
    yield 'regression',model(True),True
    yield 'repair',good,False
    cyclic=good[:-1]+['step reset_first w0==1 -> w0=0',good[-1]]
    if kind=='join':
        cyclic[-2]='step reset_first done==0 & w0==1 -> w0=0'
    yield 'cycle',cyclic,False
    yield 'rule',cyclic[:-1]+['invariant serialized w0==0 | w1==0'],True
    yield 'prune',[x for x in good if not x.startswith('step finish_w1 ')],False
    yield 'restore',good,False
    yield 'initial',[good[0].replace('w0=0','w0=1')]+good[1:],False
    yield 'repeat',good,False

def digest(s):
    return hashlib.sha256(s.encode()).hexdigest()

def patch(prev,lines):
    # Compact exact reconstruction with runs of lines from previous model.
    codes=[]
    index={v:i for i,v in enumerate(prev)}
    for line in lines:
        if line not in index:
            codes.append(line)
            continue
        k=index[line]
        if codes and isinstance(codes[-1],list) and sum(codes[-1])==k:
            codes[-1][1]+=1
        else:
            codes.append([k,1])
    restored=[]
    for op in codes:
        restored.extend([op] if isinstance(op,str) else prev[op[0]:sum(op)])
    assert restored==lines
    return codes

def run(kind,n,trials,folder,measure):
    seq=list(sequence(kind,n))
    files=[]
    for edit,lines,bug in seq:
        path=folder/(kind+'_'+edit+'.aya')
        path.write_text('\n'.join(lines)+'\n')
        files.append(path)
    samples=[]
    for trial in range(trials):
        output=subprocess.check_output(['./incremental','--audit',*files],text=True)
        samples.append([json.loads(line) for line in output.splitlines()])
    prev=[]
    for i,(edit,lines,bug) in enumerate(seq):
        runs=[s[i] for s in samples]
        times={k:[r.pop(k) for r in runs] for k in ('full_ms','incremental_ms','early_ms')}
        r=runs[0]
        assert all(x==r for x in runs) and r['failed']==bug
        if i and edit in ('rule','reorder','initial','repeat'): assert r['evaluated']==(n+4 if (kind,edit)==('delivery','initial') else 0)
        old='\n'.join(prev)+'\n'
        src=files[i].read_text()
        delta=patch(prev,lines)
        identity=digest(src)
        parent=digest(old) if prev else None
        verdict='fail '+' '.join(r['trace']) if bug else f"pass {r['states']}"
        rec=dict(family=kind,workers=n,edit=edit,model=identity,parent=parent,
                 patch=delta,**r,**times)
        if measure:
            # Equal verdicts, full identity in both; delta also pays for parent and fallback.
            full=identity+'\n'+src+verdict
            update=(parent+'\n'+identity+'\n'+json.dumps(delta,separators=(',',':'))+'\n'+verdict) if prev else full
            rec['tokens']=[measure(x) for x in (full,update,verdict)]
        yield rec
        prev=lines

if __name__=='__main__':
    small='--small' in sys.argv
    count=None
    if not small:
        import tiktoken
        enc=tiktoken.get_encoding('o200k_base')
        count=lambda x:len(enc.encode(x))
    with tempfile.TemporaryDirectory() as d:
        for kind,n in [('join',16),('refresh',13),('delivery',14)]:
            for r in run(kind,4 if small else n,1 if small else 3,Path(d),count):
                print(json.dumps(r,separators=(',',':')),flush=True)
