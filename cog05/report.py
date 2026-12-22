"""Time units are milliseconds. All intervals resample whole tasks or graph pairs."""
import json
import random
from statistics import median
from learn import load, med
from workflow import closure, require


def ratio(a,b):
    return round(100*(1-sum(a)/sum(b)),2)


def ci(a,b,step):
    rng=random.Random(500537)
    blocks=[(sum(a[i:i+step]),sum(b[i:i+step])) for i in range(0,len(a),step)]
    est=[]
    for _ in range(5000):
        x,y=zip(*rng.choices(blocks,k=len(blocks)))
        est.append(ratio(x,y))
    est.sort()
    return [ratio(a,b),est[124],est[4874]]


def evaluate(name):
    data=load(name)
    real=name!='test'
    live=['wait','closure','boros']
    names=live if real else ['wait','eager','missing','closure','boros','hindsight']
    allrows={}
    stats={}
    goal=[bool(r['runs'][0]['original'][0]) for r in data]
    pred=json.load(open('frozen.json'))['forecast']
    for strategy in names:
        record=[]
        for i,r in enumerate(data):
            c=r['case']
            if real:
                p=strategy
            else:
                rule={'wait':False,'eager':True,
                      'missing':set(c['gate'])!=set(c['required']),
                      'closure':not set(c['required'])<=closure(c,c['gate']),
                      'boros':pred[i]['score']>0,
                      'hindsight':med(r,'eager')<med(r,'wait')}
                p='eager' if rule[strategy] else 'wait'
            obs=[x for x in r['runs'] if x['policy']==p]
            record.append(dict(early=obs[0]['early'],wall=med(r,p,0),cost=med(r,p),
                               cpu=median(x['cpu'] for x in obs),route_us=median(x['route_us'] for x in obs),
                               weight1=med(r,p,1),weight2=med(r,p,2)))
        allrows[strategy]=record
        on=[r['early'] for r in record]
        discard=sum(x and not y for x,y in zip(on,goal))
        delay=sum(y and not x for x,y in zip(on,goal))
        stats[strategy]=dict(early=sum(on),discard=discard,delayed=delay,wrong_need=discard+delay,
                             route_us=round(median(r['route_us'] for r in record),3) if real else None,
                             **{k:round(sum(r[k] for r in record),3)
                                for k in ('wall','cpu','cost','weight1','weight2')})
    if not real:
        for k in names:
            early=[r['early'] for r in allrows[k]]
            best=[r['early'] for r in allrows['hindsight']]
            stats[k]['matched_best']=sum(x==y for x,y in zip(early,best))
            stats[k]['early_wins']=sum(x and y for x,y in zip(early,best))
    interval={}
    for base in ['wait','closure']:
        for metric in ['wall','cost']:
            x,y=([r[metric] for r in allrows[k]] for k in ['boros',base])
            interval[base+'_'+metric]=ci(x,y,2 if name=='twins' else 1)
    return dict(results=stats,boros_savings_pct=interval)


if __name__=="__main__":
    print(json.dumps({name:evaluate(name) for name in ('test','live','twins')},indent=2))
