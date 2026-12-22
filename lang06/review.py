"""GREED c-native report checks. Inputs are synthetic claims, never executed code."""
import json,subprocess as sp,tempfile,sys,itertools,re
from pathlib import Path
out=Path(sys.argv[1])
out.mkdir(exist_ok=True,parents=True)
# Independent runtime and state implementations. Deliberately imperfect specifications.
cases={'J':[14,46,0,0],'K':[14,45,0,0],'L':[14,45,1,0],'M':[15,45,0,0],
       'N':[14,45,0,1],'P':[14,44,0,0],'Q':[0,45,0,0],'S':[14,45,1,1]}
fixed=len(sys.argv)>2
if fixed:
    from catalog import connect,read,source_pin,digest
    evidence=read(connect(sys.argv[2]),'greed/source')
    if digest(evidence.encode())!=source_pin: raise ValueError('untrusted source')
    sizes={k:int(v) for k,v in re.findall(r'`(\w+)` \| (\d+) bytes',evidence)}
    assert '`add` and `mul`' in evidence.split('MUST NOT be present')[1]
    cases={str(i):x for i,x in enumerate(itertools.product([0,13,14,15],[0,44,45,46],[0,1],[0,1]))}
with tempfile.TemporaryDirectory() as folder:
    root=Path(folder)
    rt=root/'main.rt'
    exe=root/'vote'
    rt.write_text('''#![dialect(Rust)]
fn check(combine:u64, entry:u64, add:bool, mul:bool)->bool {
  combine == 14 && entry > 0 && !add
}
fn main(){
'''+''.join(f'println!("{{}}",check({c},{e},{str(bool(a)).lower()},{str(bool(m)).lower()}));\n' for c,e,a,m in cases.values())+'}\n')
    if fixed:
        rt.write_text(rt.read_text().replace("entry > 0 && !add","entry == 45 && !add && !mul"))
    sp.run(['bash' ,'../lang05/build-rt.sh',rt,exe],check=True)
    votes=sp.check_output([exe],text=True).splitlines()
    assert len(votes)==len(cases) and set(votes)=={'true','false'}
    packet={}
    for (key,(c,e,a,m)),vote in zip(cases.items(),votes):
        model=root/'report.aya'
        model.write_text(f'''state body={c} entry={e} add={a} mul={m} stage=0
step names body!=0 & entry!=0 -> stage=1
step filter stage==1 & add==0 & mul==0 -> stage=2
invariant probe stage!=2
''')
        if fixed:
            model.write_text(model.read_text().replace('body!=0 & entry!=0','body==14 & entry==45'))
        p=sp.run(['../lang04/persistent','fresh',model],capture_output=True,text=True)
        assert p.returncode in (0,12),p.stderr
        packet[key]=dict(combine_bytes=c,main_bytes=e,add_present=bool(a),mul_present=bool(m),rattle=vote=='true',lang=p.returncode==12)
        if fixed:
            expected=(c,e,a,m)==(sizes['combine'],sizes['main'],0,0)
            assert packet[key]['rattle']==packet[key]['lang']==expected
    if fixed:
        print('Verified',len(packet),'pairs against the pinned fixture')
        sys.exit(0)
    (out/'claims.json').write_text(json.dumps(packet,indent=2)+'\n')
