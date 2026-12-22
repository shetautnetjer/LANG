"""Use a portable Boros model to choose verification, never the verdict."""
import json,sys,base64,hashlib,tempfile,subprocess
from pathlib import Path
from router import features
from boros import Sequential,portable,_tabular

here=Path(__file__).resolve().parent
def choose(rows):
    report=json.loads((here/'report.json').read_text())
    data=base64.b64decode((here/'model.bnet.b64').read_bytes())
    raw=(here/'transform.json').read_bytes()
    if hashlib.sha256(raw).hexdigest()!=report['files']['transform.json']:
        raise ValueError('invalid preprocessing')
    transform=json.loads(raw)
    with tempfile.TemporaryDirectory() as d:
        path=Path(d)/'model.bnet'
        path.write_bytes(data)
        model=Sequential.load(path,expect=report['files']['model.bnet'])
    x=[_tabular.scale(features(r),transform['inputs']) for r in rows]
    return _tabular.decode(portable.predict(model,x),transform)

if __name__=='__main__':
    base,new,snap,pin=sys.argv[1:]
    base,new,snap=map(lambda s:Path(s).resolve(),[base,new,snap])
    from suite import features as extract
    def lines(p):
        return [s for text in p.read_text().splitlines() if (s:=text.split('#')[0].strip())]
    mode='F'
    if snap.exists():
        mode=choose([extract(lines(base),lines(new),snap.stat().st_size)])[0]
    if mode=='R':
        proc=subprocess.run([here/'persistent','resume',new,snap,pin])
        if proc.returncode in (0,12):
            print('strategy=resume',file=sys.stderr)
            sys.exit(proc.returncode)
        print('resume unsuccessful, retrying fresh',file=sys.stderr)
    print('strategy=fresh',file=sys.stderr)
    sys.exit(subprocess.run([here/'persistent','fresh',new]).returncode)
