"""Score blocked reuse against observed execution, including collateral load errors."""
import sys,json
from collections import Counter,defaultdict
sys.path.insert(0,'../lang09')
from invalidate import invalidate
scores=json.load(open('scores.json'))
observed=json.load(open('observations.json'))
all_counts=defaultdict(Counter)
by_project={}
misses=[]
for project,obs in observed.items():
    by_project[project]={}
    candidates=sorted(obs['faults'])
    for k,table in scores[project].items():
        assert set(table)==set(candidates)
        graph=set(obs['swan'][k])|set(obs['wings'][k])
        compiler=set(obs['compiler'])
        ranked={m:{max(table,key=lambda n:table[n][m])} for m in ['semantic','boros']}
        learned=ranked['boros']|ranked['semantic']
        rules={'graph':graph,'compiler':compiler,**ranked,
               'hybrid':graph|compiler|learned|set(obs['trace'][k]),
               'no_trace':graph|compiler|learned,'no_models':graph|compiler|set(obs['trace'][k])}
        for method,chosen in rules.items():
            r=by_project[project].setdefault(method,Counter())
            edges={('f'+str(candidates.index(f)),'target') for f in chosen}
            for i,f in enumerate(candidates):
                node='f'+str(i)
                for op in ['edit','delete']:
                    actual=k in obs['faults'][f][op]
                    impact=invalidate({node:1},{node:2} if op=='edit' else {},edges,edges,'target')
                    flagged=impact['reopen']
                    assert flagged==(f in chosen)
                    r['pairs']+=1
                    r['bugs']+=int(actual)
                    r['checks']+=int(flagged)
                    r['misses']+=int(actual and not flagged)
                    r['extra']+=int(flagged and not actual)
                    if op=='edit':
                        r['direct']+=int(actual and flagged)
                        r['recovered']+=int(actual and f not in graph and flagged)
                    if actual and not flagged:misses.append([method,project,k,f,op])
    for m,r in by_project[project].items():all_counts[m].update(r)
assert len(observed)==3 and all(r['pairs']==120 for r in all_counts.values())
# Replay a single reader outage for each of the eight dynamic entry points.
outages=[]
for project,obs in observed.items():
    for k,files in obs['trace'].items():
        if not files:continue
        missing=[r for r in misses if r[:3]==['no_trace',project,k]]
        outages.append(dict(project=project,reader=k,hybrid_misses=len(missing),
                      guarded_checks=all_counts['no_models']['checks']+2*(len(obs['faults'])-len(files)),
                      guarded_misses=sum(1 for r in misses if r[0]=='no_models' and r[1:3]!=[project,k])))
print(json.dumps(dict(outages=outages,summary=all_counts,by_project=by_project,misses=misses),indent=2))
