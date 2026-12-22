"""Run only after training. No lookahead into the changed execution before routing."""
import argparse
import base64
import collections
import csv
import gzip
import hashlib
import json
from pathlib import Path
import subprocess
from lab import FEATURES, observe, transitions, features, calibrate
from oracle.unseen import evaluate, output


def check(condition, why):
    if not condition:
        raise ValueError(why)


def call(exe, req):
    data=subprocess.check_output([exe,'reopen'],input=json.dumps(req).encode(),env={},timeout=10)
    r=json.loads(data)
    check(r['ok'],'invalid ticket')
    return r['result']


def pack(path, content):
    data=gzip.compress(content.encode(),mtime=0)
    Path(path).write_bytes(base64.encodebytes(data))


def edge_score(sets, truth):
    proposed={(j,i) for j,indices in enumerate(sets) for i in indices}
    relevant={(j,i) for j,indices in enumerate(truth) for i in indices}
    return dict(found=len(proposed & relevant),false=len(proposed-relevant),total=len(relevant))


def audit_agent(domain):
    root=Path('field')/domain
    logs=[json.loads(line) for line in (root/'log.jsonl').read_text().splitlines()]
    edges=json.loads((root/'edges.json').read_text())
    check(len(set(tuple(v) for v,_ in logs))==len(logs)<=96,"probe budget")
    for v,y in logs:
        check(evaluate(domain,v.__getitem__)==y,"probe replay")
    for j,ids in enumerate(edges):
        for k in ids:
            check(any(a[j]!=b[j] and [i for i in range(10) if x[i]!=z[i]]==[k]
                      for x,a in logs for z,b in logs),"missing single-input witness")
    return edges, len(logs)


def inspect(exe, domain, i, before, after, stats, agents, model):
    records=[]
    prior=[]
    for j in range(6):
        value,reads=observe(output,domain,j,before)
        prior.append(value)
        records.append(dict(id=str(j),basis=domain,complete=True,reads=reads,stats=stats[j]))
    # Candidate receives previous observed key-value pairs and a fresh raw
    # snapshot. Neither labels nor a diff are available at this point.
    req=dict(basis=domain,values=after,crystals=records,ranker="boros")
    res=call(exe,req)
    check(res["model"]==model,"wrong model")
    rows=[res['records'][str(j)] for j in range(6)]
    x=[features(rec['reads'],after,stats[j]) for j,rec in enumerate(records)]
    check([r['features'] for r in rows]==x,"C++ feature drift")
    touched=[j for j,r in enumerate(rows) if r['required']]
    check(touched==[j for j,row in enumerate(x) if row[1]],"incorrect read gate")
    def intersects(ids):
        return any(before[k]!=after[k] for k in ids)
    order=sorted(touched,key=lambda j:(-max(0,min(1,rows[j]['raw'])),j))
    by_effect=sorted(touched,key=lambda j:(-x[j][6],-x[j][7],j))
    choices=dict(trust=[],all=list(range(6)),
                 agents=[j for j,ids in enumerate(agents) if intersects(ids)],
                 effects=[j for j,table in enumerate(stats) if intersects([k for k,p in enumerate(table) if p[0]])],
                 reads=touched,boros=[j for j,r in enumerate(rows) if r['recommend']],
                 read_effect=by_effect,guarded=order)
    deterministic=call(exe,dict(basis=domain,values=after,crystals=records))
    check(list(map(int,deterministic['selected']))==by_effect[:2] and
          deterministic['records']==res['records'], "sensitivity order drift")
    # Execute every required check. Reissue only the remaining work to the
    # native two-worker scheduler, replacing each old trace with the new one.
    refreshed=prior.copy()
    done=[]
    waves=[]
    while res['status']=='reopen':
        wave=list(map(int,res['selected']))
        check(bool(wave) and wave==order[len(done):len(done)+2],"unjustified dispatch")
        waves.append(wave)
        for j in wave:
            refreshed[j],records[j]['reads']=observe(output,domain,j,after)
            done.append(j)
        res=call(exe,req)
    check(done==order and res['status']=='stable',"missed work")
    # Independent full recomputation, after routing and refresh.
    now=evaluate(domain,after.__getitem__)
    check(refreshed==now,'stale accepted answer')
    wrong=[j for j in range(6) if now[j]!=prior[j]]
    return dict(domain=domain,index=i,before=before,after=after,x=x,
                scores=[r['raw'] for r in rows],choices=choices,wrong=wrong,waves=waves)


def summarize(rows):
    scores=collections.defaultdict(collections.Counter)
    for row in rows:
        wrong=set(row['wrong'])
        for method, ids in row['choices'].items():
            missed=wrong-set(ids)
            scores[method].update(checks=len(ids),stale=len(missed),unnecessary=len(set(ids)-wrong),
                                  wrong_snapshots=int(bool(missed)),
                                  first_hit=int(bool(ids) and ids[0] in wrong),
                                  first_two_hit=int(bool(set(ids[:2]) & wrong)),
                                  to_first_or_end=next((i for i,j in enumerate(ids,1) if j in wrong),len(ids)))
    return dict(transitions=len(rows),answers=6*len(rows),changed=sum(len(r['wrong']) for r in rows),
                affected=sum(bool(r['wrong']) for r in rows),scores=dict(scores),
                actual_waves=sum(len(r['waves']) for r in rows))


def parity(work, rows):
    from fit import project
    xs=[(x,raw) for row in rows for x,raw in zip(row["x"],row["scores"],strict=True)]
    with (work/'inputs.csv').open('w') as f:
        w=csv.writer(f)
        w.writerow(FEATURES)
        w.writerows(x for x,_ in xs)
    report=json.loads(Path("fit.json").read_text())
    pred=work/'pred.json'
    if pred.exists():
        pred.unlink()
    project('predict',work/'fit',work/'inputs.csv','--expect',report['report_sha256'],
            '--engine','portable','--out',pred)
    expected=json.loads(pred.read_text())['predictions']
    errors=[abs(score-base) for (_,score),base in zip(xs,expected,strict=True)]
    flips=sum((score>=.5)!=(base>=.5) for (_,score),base in zip(xs,expected,strict=True))
    check(max(errors)<1e-10 and flips==0,"C++ score drift")
    bundle=json.loads((work/'weights.json').read_text())
    bundle['cases']=[dict(x=x,raw=base) for (x,_),base in zip(xs,expected,strict=True)]
    content=json.dumps(bundle,separators=(',',':'))
    (work/'export.json').write_text(content)
    pack('export.json.gz.b64',content)
    return dict(compared=len(errors),max_error=max(errors),threshold_flips=flips)


def main(exe,work):
    probe={}
    rows=[]
    model=json.loads(Path("fit.json").read_text())['files']['model.bnet']
    for domain in 'uv':
        agents,n=audit_agent(domain)
        stats=calibrate(output,domain)
        effects=[[k for k,entry in enumerate(table) if entry[0]] for table in stats]
        probe[domain]=(agents,effects,n)
        for i,before,after in transitions(domain):
            rows.append(inspect(exe,domain,i,before,after,stats,agents,model))
    truth=json.loads(Path('oracle/truth.json').read_text())
    ans=dict(parity=parity(work,rows),total=summarize(rows),workflows={})
    for domain,(agent,auto,count) in probe.items():
        ans['workflows'][domain]=dict(agent_calls=count,agents=edge_score(agent,truth[domain]),
            calibration_calls=88,effects=edge_score(auto,truth[domain]),
            **summarize([row for row in rows if row['domain']==domain]))
    content=''.join(json.dumps(r,separators=(',',':'))+'\n' for r in rows)
    pack('records.jsonl.gz.b64',content)
    ans['record_sha256']=hashlib.sha256(content.encode()).hexdigest()
    Path('results.json').write_text(json.dumps(ans,indent=2)+'\n')
    print(ans['parity'],ans['record_sha256'])
    print(json.dumps(ans['total'],indent=1))


if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument("binary",type=Path)
    cli.add_argument("work",type=Path)
    args=cli.parse_args()
    main(args.binary.resolve(),args.work.resolve())
