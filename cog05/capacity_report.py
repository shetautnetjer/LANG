"""Offline validation, including all new original and repaired LANG states."""
from pathlib import Path
from statistics import median
import json
import tempfile
from capacity import load, train, new_set, choose, score, med, generate
from race import finish, start
from workflow import require, text, oracle
from workers import iris, jade, topaz
from report import ci


def verify(rows,label,model,path):
    live=label=='cpu-live'
    inputs=generate(False) if label=='cpu-fit' else new_set()
    policies=['wait','closure','cap_rule','cap_boros'] if live else ['wait','eager']
    count=5 if label=='cpu-test' else 3
    stats=dict(trials=0,lang_calls=0)
    require(len(rows)==2*len(inputs),'wrong size')
    for i,ref in enumerate(inputs):
        c=ref['case']
        proposed={'iris':iris,'jade':jade,'topaz':topaz}[ref['worker']].propose(c)
        base=finish(start(path,text(c,c['gate'])))
        fix=finish(start(path,text(c,proposed)))
        bad,size=oracle(c,proposed)
        require(bad==bool(base[0]) and fix==[0,size,[]],'invalid reference')
        for width,r in enumerate(rows[i*2:i*2+2],start=1):
            require({k:r[k] for k in ref}==ref,'wrong input')
            require(r['width']==width==len(set(r['cpus'])),'wrong affinity record')
            require(sorted(t['policy'] for t in r['runs'])==sorted(policies*count),'missing observations')
            early={'wait':False,'eager':True,'closure':choose(c,'closure',None),
                   'cap_boros':score(model,c,width)>0,'cap_rule':width==2 and bad}
            for e in r['runs']:
                on=early[e['policy']]
                require(e['early']==on and e['wall']>0 and e['cpu']>0,'invalid policy')
                require(e['original']==base and e['patch']==(fix if on or bad else None)
                        and e['gate']==(proposed if on or bad else None),'unbound output')
                require(e['status']==('repair' if bad else 'discard' if on else 'keep'),'decision failure')
                stats['trials']+=1
                stats['lang_calls']+=1+int(on or bad)
    return stats


def evaluate(rows,net,live):
    table={}
    vectors={}
    for p in ['wait','closure','cap_rule','cap_boros']:
        choices=[]
        for r in rows:
            c=r['case']
            bad=bool(r['runs'][0]['original'][0])
            early={'wait':False,'closure':bad,'cap_rule':r['width']==2 and bad,
                   'cap_boros':score(net,c,r['width'])>0}[p]
            policy=p if live else ('eager' if early else 'wait')
            events=[e for e in r['runs'] if e['policy']==policy]
            choices.append(dict(early=early,discard=early and not bad,wall=med(r,policy,0),
                                cpu=median(e['cpu'] for e in events),cost=med(r,policy),
                                route=median(e['route_us'] for e in events)))
        vectors[p]=choices
        table[p]={k:round(sum(o[k] for o in choices),3) for k in ['early','discard','wall','cpu','cost']}
        if live:
            table[p]['median_route_us']=round(median(o['route'] for o in choices),3)
        else:
            table[p]['early_wins']=sum(o['early'] and med(r,'eager')<med(r,'wait')
                                       for r,o in zip(rows,choices))
    stats={}
    for baseline in ['wait','cap_rule']:
        for metric in ['wall','cost']:
            x,y=([r[metric] for r in vectors[k]] for k in ('cap_boros',baseline))
            stats[baseline+'_'+metric]=ci(x,y,1)
    return dict(results=table,boros_savings_pct=stats)


if __name__=='__main__':
    net=train()
    output={}
    with tempfile.TemporaryDirectory() as td:
        for name in ('cpu-fit','cpu-test','cpu-live'):
            data=load(name)
            result=verify(data,name,net,Path(td)/'case.aya')
            for w in [1,2]:
                slice_=[r for r in data if r['width']==w]
                result[str(w)]=evaluate(slice_,net,name=='cpu-live')
            output[name]=result
    print(json.dumps(output,indent=2))
