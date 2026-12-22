"""Immutable zstd transport, with plain content identity retained."""
import hashlib, json, os, subprocess, sys, tempfile, time
from pathlib import Path
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'lang04'))

def encode(source, target, level):
    with tempfile.TemporaryDirectory(dir=target.parent) as d:
        stage=Path(d)/'z'
        subprocess.run(['zstd','-q','-T1','-'+str(level),source,'-o',stage],check=True)
        os.link(stage,target)

def unpack(source, target, pin):
    with tempfile.TemporaryDirectory(dir=target.parent) as d:
        stage=Path(d)/'plain'
        with stage.open('wb') as f:
            with subprocess.Popen(['zstd','-q','-d','-c','-M512MB',source],stdout=subprocess.PIPE) as p:
                while block:=p.stdout.read(1<<20):
                    if f.tell()+len(block)>512<<20:
                        p.kill()
                        raise ValueError('size limit')
                    f.write(block)
            if p.returncode: raise ValueError('invalid archive')
        with stage.open('rb') as f:
            if hashlib.file_digest(f,'sha256').hexdigest()!=pin: raise ValueError('wrong identity')
        os.link(stage,target)

def bench(n):
    from suite import call, launch
    with tempfile.TemporaryDirectory() as d:
        folder=Path(d)
        base=folder/'source.aya'
        family=list(launch(n))
        base.write_text('\n'.join(family[0][1])+'\n')
        raw=folder/'snapshot'
        r=call('save',base,raw)
        pin=r['pin']
        base.write_text('\n'.join(family[1][1])+'\n')
        for level in [1,3,9]:
            packed=folder/str(level)
            start=time.perf_counter()
            encode(raw,packed,level)
            enc=(time.perf_counter()-start)*1000
            dec=[]; resume=[]
            for i in range(3):
                path=folder/f'restored-{level}-{i}'
                start=time.perf_counter()
                unpack(packed,path,pin)
                dec.append(round(1000*(time.perf_counter()-start),2))
                v=call('resume',base,path,pin)
                assert not v['failed'] and v['evaluated']==0 and v['checked']==2**n+1
                resume.append(v['ms'])
                path.unlink()
            print(json.dumps(dict(n=n,level=level,raw=raw.stat().st_size,packed=packed.stat().st_size,
                 encode_ms=round(enc,2),decode_check_ms=dec,resume_ms=resume,pin=pin)),flush=True)
        corrupt=folder/'bad'
        corrupt.write_bytes(packed.read_bytes()[:150])
        for src,key in [(corrupt,pin),(packed,'0'*64)]:
            try: unpack(src,folder/'invalid',key)
            except ValueError: pass
            else: raise AssertionError('bad artifact published')
            assert not (folder/'invalid').exists()
if __name__=='__main__':
    for n in map(int,sys.argv[1:]): bench(n)
