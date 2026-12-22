from paths import *
from collections import Counter
import time,statistics,random
# Independently replay the chosen extensions under real mutations.
variants=mutate()
def detected(rows):
    return {k for k,ns in variants.items() if any(ns[t['fn']](**t['args'])!=t['expected'] for t in rows)}
extra=load('new_tests')
assert len(extra)==6 and len(detected(rules+extra))==20
assert not detected(rules)&detected(extra)
for i,t in enumerate(extra):
    assert len(detected(rules+extra[:i]+extra[i+1:]))==19
# Include one independently checked candidate per observed outcome; one-hot labels only in this service.
pool=union(sum(agents.values(),[]))
scores=json.loads(Path('routing.json').read_text())['scores']
def prioritized():
    for t in sorted(pool,key=lambda r:-scores[label(r)]):
        yield t
seen=detected(rules)
def curve(proposals):
    covered=set(seen); counts=[len(covered)]
    for t in proposals:
        covered.update(detected([t]))
        counts.append(len(covered))
    return counts
methods=dict(smoke=smoke,one_factor=rules,union=smoke+pool,augmented=rules+extra,exhaustive=list(exhaustive()))
def replay(rows):
    for r in rows:
        if functions[r['fn']](**r['args'])!=r['expected']:raise ValueError('wrong output')
samples={k:[] for k in methods}
rng=random.Random(12)
for trial in range(32):
    for key in rng.sample(list(methods),len(methods)):
        start=time.process_time_ns()
        for _ in range(300):replay(methods[key])
        if trial>=2:samples[key].append((time.process_time_ns()-start)/300000)
print(json.dumps(dict(boros_curve=curve(prioritized()),agent_order=curve(pool),
                      cpu_us={k:round(statistics.median(v),3) for k,v in samples.items()}),indent=2))
