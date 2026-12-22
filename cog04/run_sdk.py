"""Build independent C++ revisions in a disposable SDK copy and retain test receipts."""
import json, os, re, resource, shutil, subprocess as sp, sys, time
from hashlib import sha256
from pathlib import Path

def sha(b):
    return sha256(b).hexdigest()

def run(args, cwd, timeout=120):
    return sp.run(args, cwd=cwd,stdout=sp.PIPE,stderr=sp.STDOUT,timeout=timeout,
                  env={"PATH":os.environ["PATH"],"PYTHONPATH":os.getenv("PYTHONPATH",""),"LC_ALL":"C"})

def checked(args, cwd):
    p=run(args,cwd)
    if p.returncode:
        raise RuntimeError(p.stdout.decode(errors="replace")[-1800:])
    return p.stdout

MAIN=["test_adi_cog","adi-cog","test_work_history","test_read_evidence"]

def collect(root,scheduled=None):
    resource.setrlimit(resource.RLIMIT_CORE,(0,0))
    cases=json.loads((root/"cases.json").read_text())
    assert len(cases)==(24 if scheduled is None else 12)
    if scheduled is not None:
        assert len(scheduled)==len(cases)
    base=root/"sdk"
    work=root/"run"
    src=work/"source"
    out=work/"build"
    if not src.exists():
        shutil.copytree(base,src,ignore=shutil.ignore_patterns(".git","build"))
    tests=(src/"tests/test_adi_cog.cpp").read_text()
    names=re.findall(r'^void (test_\w+)\(\)',tests,re.M)
    assert len(names)==11
    driver='#define main original_sdk_main\n#include "tests/test_adi_cog.cpp"\n#undef main\nint main(int argc,char** argv){\nif(argc!=2)return 2;\n'
    for n in names:
        driver+='if(std::string(argv[1])=="'+n+'"){'+n+'();return 0;}\n'
    (work/"driver.cpp").write_text(driver+'return 3;}\n')
    for p in (base/"src").glob("*.cpp"):
        if p.read_bytes()!=(src/"src"/p.name).read_bytes():
            shutil.copyfile(p,src/"src"/p.name)
    checked(["cmake","-S",str(src),"-B",str(out),"-G","Ninja","-DCMAKE_BUILD_TYPE=Debug"],work)
    checked(["c++","-std=c++20","-I",str(src),"-I",str(src/"include"),"-c","driver.cpp","-o","driver.o"],work)
    logs=work/"logs"
    logs.mkdir(exist_ok=True)
    def measure(label,order=None):
        t=time.perf_counter()
        build=run(["cmake","--build",str(out),"-j2"],work)
        (logs/(label+".log")).write_bytes(build.stdout)
        if build.returncode:
            raise RuntimeError("compile failed "+label+": "+build.stdout.decode(errors='replace')[-1000:])
        checked(["c++","driver.o",str(out/"libadi_cog_core.a"),"-o","probe"],work)
        elapsed=time.perf_counter()-t
        checks={k:[str(out/k)]+(["self-test"] if k=="adi-cog" else []) for k in MAIN}
        checks.update({k:["./probe",k] for k in names})
        receipts={}
        if order is None:
            order=list(checks)
        assert sorted(order)==sorted(checks)
        for k in order:
            cmd=checks[k]
            t=time.perf_counter()
            p=run(cmd,work,10)
            receipts[k]=[p.returncode,sha(p.stdout),round(1000*(time.perf_counter()-t),3)]
        return dict(build_seconds=round(elapsed,4),test=receipts,
                    binaries={k:sha((out/k).read_bytes()) for k in MAIN})
    initial=measure("initial")
    assert all(v[0]==0 for v in initial["test"].values())
    rows=[]
    for i,c in enumerate(cases):
        file=c["file"]
        assert re.fullmatch(r'src/[a-z_]+\.cpp',file),file
        old=(base/file).read_text()
        assert old.count(c["old"])==1 and c["old"]!=c["new"], (i,file)
        path=src/file
        change=old.replace(c["old"],c["new"])
        try:
            path.write_text(change)
            row=measure(str(i),None if scheduled is None else scheduled[i])
            rows.append(dict(case=i,source_sha256=sha(change.encode()),**row))
        finally:
            path.write_text(old)
    restored=measure("final")
    assert restored["binaries"]==initial["binaries"]
    assert all(v[0]==0 for v in restored["test"].values())
    (root/"receipts.json").write_text(json.dumps(dict(initial=initial,rows=rows,
        final=restored,compiler=checked(["c++","-dumpfullversion"],work).decode().strip()),separators=(',',':'))+'\n')
    print(len(rows),"revisions",sum(any(v[0]!=0 for v in r["test"].values()) for r in rows),"with failures",file=sys.stderr)
if __name__=="__main__":
    collect(Path(sys.argv[1]).resolve())
