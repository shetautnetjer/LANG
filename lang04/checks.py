from suite import *
import base64,gzip
from concurrent.futures import ThreadPoolExecutor
def fail(*args):
    return sp.run(['./persistent',*args],capture_output=True).returncode
with tempfile.TemporaryDirectory() as tmp:
    d=Path(tmp)
    for name,src,dst in [('swan','scan==revision','scan!=-1'),
                         ('spread-wings','promote resolved','promote candidate'),
                         ('greed','accept checked','accept observation')]:
        good=Path(name+'.aya')
        bad=d/'fault.aya'
        bad.write_text(good.read_text().replace(src,dst))
        snap=d/name
        result=call('save',good,snap)
        assert not result['failed']
        bug=call('audit',bad,snap,result['pin'])
        assert bug['failed']
        print(name,bug['trace'])
    race=d/'concurrent'
    with ThreadPoolExecutor(2) as pool:
        assert sorted(pool.map(lambda m:fail('save',m,race),[good,bad])) in ([0,2],[2,12])
    # A later publisher must not overwrite a committed snapshot.
    before=race.read_bytes()
    assert fail('save',good,race)==2 and race.read_bytes()==before
    pin=result['pin']
    original=snap.read_bytes()
    assert fail('resume',good,snap,'0'*64)==2
    for data in (original[:-1], original[:-1]+bytes([original[-1]^1]),b''):
        (d/'partial').write_bytes(data)
        assert fail('resume',good,d/'partial',pin)==2
    assert fail('resume',good,d/'absent',pin)==2
    assert not call('resume',good,snap,pin)['failed']
    print('publication race, overwrite, truncation, corruption, empty, missing, wrong pin passed')
    archive=d/'archived'
    archive.write_bytes(gzip.decompress(base64.b64decode(Path('session.b64').read_bytes())))
    model=d/'reopen.aya'
    model.write_text('\n'.join(list(launch(9))[3][1])+'\n')
    out=call('audit',model,archive,Path('session.pin').read_text().strip())
    assert out['failed'] and out['checked']==514
    print('archived session reopened, late bug found')
