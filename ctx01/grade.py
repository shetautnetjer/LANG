"""Independent grader. Re-run full verification and native checks per distinct source."""
from pack import ROOT, cases, base, report
from verify import Session
from pathlib import Path
import subprocess, tempfile, json, functools

here=Path(__file__).resolve().parent
compiler=ROOT/'LANG-01/build/aya'
@functools.lru_cache(None)
def check(src):
    result=Session(compiler).check(src.encode(),full=True)['result']
    if result!='verified':
        return result
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run([compiler],cwd=tmp,input=src.encode(),check=True)
        for test in ('bounds','test','holdout'):
            subprocess.run(['g++','-O2','-std=c++20','-fsanitize=undefined','-fno-sanitize-recover=all',
                '-I',tmp,(here/'holdout.cpp' if test=='holdout' else ROOT/f'LANG-01/{test}.cpp'),'-o',test],cwd=tmp,check=True)
            subprocess.run(['./'+test],cwd=tmp,check=True,stdout=subprocess.DEVNULL)
    return result

def patch(src,line):
    if line=='KEEP':
        return src
    if len(line.splitlines())!=1 or not line.startswith(('let ','return ')):
        raise ValueError(line)
    key='return ' if line.startswith('return ') else 'let '+line.split()[1]+' '
    rows=src.splitlines()
    matches=[i for i,s in enumerate(rows) if s.startswith(key)]
    if len(matches)!=1 or rows[matches[0]]==line:
        raise ValueError(line)
    rows[matches[0]]=line
    return '\n'.join(rows)+'\n'

def require(cond,msg):
    if not cond: raise AssertionError(msg)
expected=dict(zip(cases,['verified','counterexample','counterexample','verified','counterexample','compile-error','verified','counterexample','counterexample']))
for k,v in cases.items():
    d=report(base.encode(),v.encode())
    require(check(v)==expected[k], k)
    require(d['after']==('passes-z3' if expected[k]=='verified' else expected[k]),k)
    if k!='F':
        require(d['integer_output']==('equivalent' if k in 'ACDG' else 'different'),k)
    if k=='C': require(d['failed']==['cap'],d)
for arm,answers in json.loads((here/'answers.json').read_text()).items():
    require(set(answers)==set(cases),arm)
    outcomes={}
    for key,line in answers.items():
        src=cases[key]
        after=check(patch(src,line))
        correct=after=='verified' and ((line=='KEEP')==(expected[key]=='verified'))
        outcomes[key]=correct
    print(arm,sum(outcomes.values()),'of',len(cases),flush=True)
    require(all(outcomes.values()),outcomes)
print('Distinct candidate sources checked:',check.cache_info().misses)
