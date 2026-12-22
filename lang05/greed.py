"""GREED c-native publication contract. Native runtime checks and finite-state search."""
import itertools,subprocess as sp,tempfile,json
from pathlib import Path
bits=list(itertools.product([0,1],repeat=4))
names=['combine','main_seen','add','mul']
wanted=[x==(1,1,0,0) for x in bits]
guard='combine==1 & main_seen==1 & add==0 & mul==0'
def lang(text):
    src.write_text(text)
    p=sp.run(['../lang04/persistent','fresh',src],capture_output=True,text=True)
    assert p.returncode in (0,12),p.stderr
    v=json.loads(p.stdout)
    assert bool(v['failed'])==(p.returncode==12)
    return v
def native(mutate):
    body='combine && main_seen && !add && !mul'
    if mutate: body=body.replace(' && !mul','')
    rt.write_text('#![dialect(Rust)]\nfn valid(combine:bool,main_seen:bool,add:bool,mul:bool)->bool { '+body+' }\nfn main(){\n'+
        ''.join('println!("{}",valid('+','.join(str(bool(i)).lower() for i in x)+'));\n' for x in bits)+'}\n')
    sp.run(['bash','build-rt.sh',rt,exe],check=True)
    values=sp.check_output([exe],text=True).splitlines()
    assert len(values)==16 and set(values)=={'true','false'}
    return [v=='true' for v in values]
def table(rule):
    return [bool(lang('state '+' '.join(f'{k}={v}' for k,v in zip(names,x))+' accepted=0\nstep publish '+rule+
                      ' -> accepted=1\ninvariant probe accepted==0\n')['failed']) for x in bits]
def lifecycle(unsafe):
    return lang('state revision=0 inspected=-1 published=-1\nstep inspect * -> inspected=revision\n'
        'step revise revision==0 -> revision=1 published=-1\nstep publish '+
        ('inspected==0' if unsafe else 'inspected==revision')+' -> published=inspected\ninvariant current published==-1 | published==revision\n')
with tempfile.TemporaryDirectory() as d:
    src,rt,exe=[Path(d)/n for n in ['case.aya','main.rt','oracle']]
    r,l=native(False),table(guard)
    assert r==l==wanted
    rm,lm=native(True),table(guard.replace(' & mul==0',''))
    assert rm==lm and sum(rm)==2
    safe,bug=lifecycle(False),lifecycle(True)
    assert not safe['failed'] and bug['failed']
    def misses(a,b):
        return sum((x and y)!=z for x,y,z in zip(a,b,wanted))
    print(json.dumps(dict(order=names,cases=bits,rattle=r,lang=l,combined=[a and b for a,b in zip(r,l)],
        errors=dict(rattle_fault=misses(rm,rm),lang_fault=misses(lm,lm),paired_rattle_fault=misses(rm,l),
                    paired_lang_fault=misses(r,lm),paired_shared_fault=misses(rm,lm)),safe=safe,stale_write=bug),indent=2))
