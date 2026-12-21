"""DIFF-01: compare two LANG-01 sources using one fixed compiler."""
import argparse, difflib, hashlib, json, re, subprocess, tempfile
from pathlib import Path
from verify import ROOT, Z3, RESET, run

COMPILER = ROOT/'LANG-01/build/aya'
DOMAIN = 'p,n >= 0; p+n <= 32767; h Boolean; signed int32 intermediates'
def digest(data):
    return hashlib.sha256(data).hexdigest()

def solve(text):
    p = run([Z3, '-in'], ROOT, text.encode())
    lines = p.stdout.decode().splitlines()
    if p.returncode or not lines or any(x not in ('sat','unsat') for x in lines):
        raise RuntimeError((p.stdout,p.stderr))
    return lines

def witness(query):
    p = run([Z3,'-in'],ROOT,(query+'\n(get-value (p n h))\n').encode())
    pairs = re.findall(r'\(([pnh]) (true|false|[0-9]+)\)',p.stdout.decode())
    if p.returncode or len(pairs)!=3:
        raise RuntimeError(p.stdout)
    return {k:json.loads(v) for k,v in pairs}

def snapshot(data):
    with tempfile.TemporaryDirectory() as tmp:
        p = run([COMPILER,'--obligations'],tmp,data)
        if p.returncode == 1:
            return {'status':'compile-error','error':p.stderr.decode().strip()}
        if p.returncode:
            raise RuntimeError(p.stderr)
        goals = p.stdout.decode().split(RESET.decode())
        if goals.pop() or not goals:
            raise ValueError('missing goals')
        names = [s.split()[1] for s in data.decode().splitlines()
                 if s.split()[:1]==['let']]
        if len(goals)!=len(names)+1:
            raise ValueError('source map mismatch')
        answers = solve(p.stdout.decode())
        if len(answers)!=len(goals):
            raise ValueError('incomplete results')
        bad = [i for i,v in enumerate(answers) if v=='sat']
        info = {'status':'counterexample' if bad else 'passes-z3',
                'names':names+['$return'],'goals':goals}
        if bad:
            info['failed']=[info['names'][i] for i in bad]
            info['example']=witness(goals[bad[0]])
        return info

def compare_outputs(a,b):
    # The compiler only emits v<number> local identifiers in this SMT fragment.
    def parts(s,prefix):
        g=s['goals'][-1]
        match=re.fullmatch(r'(.*?)(\(define-fun .*?)?\(assert \(distinct (\w+) \(\* 2 \(ite h n p\)\)\)\)\n\(check-sat\)\n',g,re.S)
        if not match:
            raise ValueError('unsupported compiler format')
        domain,defs,ret=match.groups()
        rename=lambda x:re.sub(r'\bv(\d+)\b',prefix+r'\1',x)
        return domain,rename(defs or ''),rename(ret)
    d,x,u=parts(a,'old')
    e,y,v=parts(b,'new')
    if d!=e:
        raise ValueError('domain changed')
    query=d+x+y+f'(assert (distinct {u} {v}))\n(check-sat)\n'
    answer=solve(query)
    if answer==['unsat']:
        return {'integer_output':'equivalent'}
    if answer!=['sat']:
        raise ValueError('unexpected solver response')
    return {'integer_output':'different','output_example':witness(query)}

def report(before,after):
    a,b=map(snapshot,(before,after))
    delta=[x for x in difflib.ndiff(before.decode().splitlines(),after.decode().splitlines())
           if x.startswith(('+ ','- '))]
    r={'domain':DOMAIN,'source_sha256':[digest(before),digest(after)],
       'compiler_sha256':digest(COMPILER.read_bytes()),'changes':delta,
       'before':a['status'],'after':b['status']}
    for k in ('failed','example','error'):
        if k in b: r[k]=b[k]
    if 'goals' in a and 'goals' in b:
        r.update(compare_outputs(a,b))
        r['changed_checks']=[n for n,q in zip(b['names'],b['goals']) if q not in a['goals']]
        r['retired_checks']=[n for n,q in zip(a['names'],a['goals']) if q not in b['goals']]
    return r

def revision(ref,path):
    sha=subprocess.check_output(['git','rev-parse','--verify','--end-of-options',ref+'^{commit}'],cwd=ROOT,text=True).strip()
    return sha,subprocess.check_output(['git','show',sha+':'+path],cwd=ROOT)

if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('before')
    cli.add_argument('after')
    cli.add_argument('--git-path',help='interpret inputs as Git revisions and read this path')
    opt=cli.parse_args()
    if opt.git_path:
        x,a=revision(opt.before,opt.git_path)
        y,b=revision(opt.after,opt.git_path)
        result=dict(report(a,b),commits=[x,y],path=opt.git_path)
    else:
        result=report(Path(opt.before).read_bytes(),Path(opt.after).read_bytes())
    print(json.dumps(result,indent=2))
    raise SystemExit(int(result['after']!='passes-z3'))
