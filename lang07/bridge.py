"""Instantiate the LANG merge gate with verified evidence, including scope and provenance."""
from packet import pin,make
from audit import decide
from pathlib import Path
import subprocess as sp,tempfile,json
def anchor(cache,manifest):
    # The benchmark author supplies this independent checkpoint before untrusted reads.
    return {k:pin(dict(id=k,scope='global',revision=v['current'],topic=v['topic'],parents=manifest[k])) for k,v in cache.items()}
def classify(k,row,manifest,objects,roots):
    if k not in roots or k not in manifest:return 'missing'
    if anchor({k:row},manifest)[k]!=roots[k]:return 'corrupt'
    return decide(k,row,manifest,objects)
def reachable(status):
    # Encode verification as an external input. Explore publication reachability.
    src=Path('policy.aya').read_text().splitlines()
    src[0]+=' eligible='+str(int(status=='accept'))
    src[1]=src[1].replace('live==0','live==0 & eligible==1')
    src[-1]='invariant probe live==0'
    with tempfile.TemporaryDirectory() as d:
        model=Path(d)/'publish.aya'
        model.write_text('\n'.join(src)+'\n')
        p=sp.run(['../lang04/persistent','fresh',model],text=True,capture_output=True)
        assert p.returncode in (0,12),p.stderr
        return p.returncode==12
if __name__=='__main__':
    # Reconstruct trusted fixture anchors separately from the stored packet.
    roots=anchor(*make()[:2])
    cache,manifest,objects=[json.load(open(n+'.json')) for n in ('cache','manifest','objects')]
    result={}
    for k,row in cache.items():
        status=classify(k,row,manifest,objects,roots)
        result[k]=[status,reachable(status)]
    assert [k for k,v in result.items() if v[1]]==['E','G']
    # Omitting one side of a conflict, rolling back a revision, and replaying another topic.
    assert classify('B',cache['B'],{'B':manifest['B'][:1]},objects,roots)=='corrupt'
    assert classify('F',dict(cache['F'],current=3),manifest,objects,roots)=='corrupt'
    assert classify('G',cache['E'],manifest,objects,roots)=='corrupt'
    print(json.dumps(result,indent=2))
