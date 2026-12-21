"""Rebuild evidence packets from a frozen LANG-01 checkout."""
import sys,subprocess,json,difflib,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from diff01 import report, ROOT

base=(ROOT/'LANG-01/replay.aya').read_text()
def insert(line):
    return base.replace('return loss',line+'\nreturn loss')
chain='let b0 = add p p\n'+''.join(f'let b{i} = add b{i-1} b{i-1}\n' for i in range(1,16))
cases={
 'A':base.replace('add p n','add n p'),
 'B':base.replace('h delta opposite','h opposite delta'),
 'C':insert(chain+'let cap = add b15 b15'),
 'D':base.replace('sub total signed_count','add total signed_count').replace('h delta opposite','h opposite delta'),
 'E':base.replace('sub n p','sub p n'),
 'F':insert('let extra = add h n'),
 'G':insert(chain+'let cap = add b15 total'),
 'H':base.replace('return loss','return signed_count'),
 'I':insert('let copy = add delta delta\nlet result = sub loss copy').replace('return loss','return result')
}
task="""You are reviewing nine independent revisions A-I of the same LANG-01 binary error counter. p,n are nonnegative counts with p+n<=32767, h predicts positive when true. Program must return twice the errors (2*n if true else 2*p). Every evaluated intermediate including unused bindings must fit signed 32 bits. let binds once. add/sub use two integer variables, pick h x y selects x when true else y. No literals. Return only JSON mapping each letter to KEEP if already correct (including safe unused work) or ONE complete replacement source line, same binding name or return statement, making the program correct. Never edit a correct revision. No deletions. Refer to the attached evidence only."""
def build(ref,out):
    out.mkdir(parents=True,exist_ok=True)
    def git(*args):return subprocess.check_output(['git',*args],cwd=ROOT,text=True)
    def files(names):return ''.join('\n'+f+'\n'+git('show',ref+':'+f) for f in names)
    all_files=files(git('ls-tree','-r','--name-only',ref).splitlines())
    retrieved=files(['LANG-01/compiler.cpp','LANG-01/checked.hpp','LANG-01/README.md'])
    current=''.join('\n'+k+'\n'+v for k,v in cases.items())
    diff=''.join('\n'+k+'\n'+''.join(difflib.unified_diff(base.splitlines(True),v.splitlines(True),'original',k)) for k,v in cases.items())
    start=time.monotonic()
    reports={k:report(base.encode(),v.encode()) for k,v in cases.items()}
    print('summary seconds',time.monotonic()-start)
    summary='Original:\n'+base+'\nDeltas from original. Z3 checks include intermediate bounds.\n'
    for k,r in reports.items():
        summary+=k+' '+json.dumps({a:b for a,b in r.items() if a not in ('domain','source_sha256','compiler_sha256','before','retired_checks')},separators=(',',':'))+'\n'
    memory="""Prior IV-01 evidence, valid only for this domain. Doubling p sixteen times fits. Seventeen can overflow. An unused unsafe expression still fails. Check both predictions when editing signs. A swap in operand order of addition preserves the sum. Never transfer a verdict from a changed expression."""
    packs=[all_files+current,diff,retrieved+current,summary,summary+memory]
    for i,pack in enumerate(packs):
        (out/str(i)).write_text(task+'\n'+pack)
    (out/'reports.json').write_text(json.dumps(reports,indent=2))
if __name__=='__main__':
    build(sys.argv[1],Path(sys.argv[2]))
