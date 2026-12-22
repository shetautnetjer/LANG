"""Replay LANG for unique workflows, inspect decisions, exercise malformed proposals."""
from pathlib import Path
import json
import tempfile
from learn import load, reload_checked, forecast
from race import start, finish, board, choose, trial
from workflow import digest, text, generate, require, oracle
from stress import twins
from workers import iris,jade,topaz


def check_protocol(path):
    s=Path('protocol.aya').read_text()
    report={}
    for label,remove in [('intact',''),('stale','ticket==current & '),
                         ('unneeded','need==1 & '),('unchecked',' & proof==1')]:
        lines=[l.replace(remove,'') if l.startswith('step apply ') else l for l in s.splitlines()]
        result=finish(start(path,'\n'.join(lines)+'\n'))
        require(result[0]==int(bool(remove)),'bad mutation')
        report[label]=result
    # Reachability witness by falsifying the claim that no commit is possible.
    report['reachable']=finish(start(path,s.split('invariant')[0]+'invariant none committed==0\n'))
    require(report['reachable'][0]==1,'vacuous protocol')
    return report


def direct(path, rows, pred):
    early={r['id'][:12]:r['case'] for r,p in zip(rows,pred) if p['score']>0}
    late={r['id'][:12]:r['case'] for r,p in zip(rows,pred) if p['score']<=0}
    cases=dict(list(early.items())[:6]+list(late.items())[:6])
    reports=json.loads(Path('direct/verdicts.json').read_text())
    require(reports.keys()==cases.keys(),'direct inputs')
    for key,c in cases.items():
        require(finish(start(path,text(c,c['gate'])))==reports[key],'direct verdict')
    results={}
    for worker in ['amber','opal']:
        replies=json.loads(Path(f'direct/{worker}.json').read_text())
        require(set(replies)==set(list(early)[:6]),'missing reply')
        results[worker]={}
        for k,gate in replies.items():
            c=cases[k]
            verdict=finish(start(path,text(c,gate)))
            bad,count=oracle(c,gate)
            require(verdict==[0,count,[]],'wrong reply')
            results[worker][k]=dict(verdict=verdict,needed=bad)
    return results


def inspect(folder):
    model=reload_checked()
    test=generate(True)
    sets={'train':generate(False),'test':test,'live':test,'twins':twins()}
    unique=[r['id'] for k in ['train','test','twins'] for r in sets[k]]
    require(len(set(unique))==len(unique),'duplicate workflow')
    require(forecast(model,sets['twins'])==json.loads(Path('stress-plan.json').read_text()),'stress drift')
    path=folder/'verify.aya'
    report=dict(protocol=check_protocol(path),direct=direct(path,test,forecast(model,test)),sets={})
    for name,inputs in sets.items():
        rows=load(name)
        policies=['wait','boros','closure'] if name in ['live','twins'] else ['wait','eager']
        repeats=5 if name=='test' else 3
        checks=work=repairs=discarded=0
        for r,ref in zip(rows,inputs,strict=True):
            require({k:r[k] for k in ref}==ref,'workload drift')
            c=r['case']
            proposal={'iris':iris,'jade':jade,'topaz':topaz}[r['worker']].propose(c)
            bad,count=oracle(c,proposal)
            base=finish(start(path,text(c,c['gate'])))
            patch=finish(start(path,text(c,proposal)))
            require(bool(base[0])==bad and patch==[0,count,[]],'oracle mismatch')
            runs=r['runs']
            require(sorted(t['policy'] for t in runs)==sorted(policies*repeats),'missing trials')
            for e in runs:
                early=choose(c,e['policy'],model)
                require(e['early']==early and e['wall']>0 and e['cpu']>0,'routing mismatch')
                require(e['original']==base and e['patch']==(patch if early or bad else None)
                        and e['gate']==(proposal if early or bad else None),'unbound verification')
                require(e['status']==('repair' if bad else 'discard' if early else 'keep'),'commit mismatch')
                checks+=1+int(early or bad)
                work+=1
                discarded+=int(early and not bad)
            repairs+=int(bad)
        report['sets'][name]=dict(inputs=len(inputs),unsafe=repairs,decisions=work,
                                  lang_calls=checks,discarded=discarded)
    # Negative controls use only synthetic substitutions, never change the worker.
    key=next(r for r in test if any(k not in r['case']['required'] and not any(k in a for a in r['case']['needs'].values()) for k in r['case']['needs'])
             and oracle(r['case'])[0] and len(r['case']['required'])>len(topaz.propose(r['case'])))
    c=key['case']
    weak=finish(start(path,text(c,c['gate'])))
    blocked=finish(start(path,text(c,sorted(c['needs']))))
    require(weak[0]==1 and blocked[0]==0,'controls')
    report['controls']={}
    for name,prop in [('unsafe',c['gate']),('redundant',c['required']),
                      ('overrestricted',sorted(c['needs'])),('empty',[]),('unknown',['xx'])]:
        try:
            trial(key,'eager',lambda _:prop,folder)
        except ValueError as e:
            report['controls'][name]=str(e)
        else:
            raise ValueError('accepted '+name)
    require(report['controls']['overrestricted']=='inexact release','overrestriction coverage')
    return report


if __name__=='__main__':
    with tempfile.TemporaryDirectory() as d:
        print(json.dumps(inspect(Path(d)),indent=2,sort_keys=True))
