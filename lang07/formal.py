import z3,json,tempfile,subprocess as sp
from pathlib import Path
base=Path('policy.aya').read_text()
mutants={'baseline':base,
         'merge':base.replace('checked==revision & agreed==1 ->','* ->'),
         'edit':base.replace('revision=1 live=0','revision=1'),
         'delete':base.replace('delete * -> live=0','delete * ->'),
         'dispute':base.replace('dispute * -> live=0','dispute * ->')}
report={}
with tempfile.TemporaryDirectory() as d:
    src=Path(d)/'test.aya'
    for name,model in mutants.items():
        src.write_text(model)
        smt=sp.check_output(['./smt'],input=model,text=True)
        solver=z3.Solver()
        solver.from_string(smt)
        check=solver.check()
        p=sp.run(['../lang04/persistent','fresh',src],capture_output=True,text=True)
        assert p.returncode==(0 if name=='baseline' else 12),p.stderr
        assert check==(z3.unsat if name=='baseline' else z3.sat)
        report[name]={'induction_counterexample':str(check),'native':json.loads(p.stdout)}
print(json.dumps(report,indent=2))
