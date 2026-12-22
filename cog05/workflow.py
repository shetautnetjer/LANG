"""Build finite release protocols. The proposal can change ONLY the gate."""
import hashlib
import json
import random


def require(ok, why):
    if not ok:
        raise ValueError(why)


def digest(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def closure(c, ids):
    seen = set(ids)
    for _ in c['needs']:
        old = len(seen)
        seen.update(p for x in list(seen) for p in c['needs'][x])
        if old == len(seen):
            break
    return seen


def generate(test, seed=None):
    rng = random.Random(seed if seed is not None else (502001 if test else 501001))
    rows = []
    for family in (['layers'] if test else ['edges','chains']):
        for n in ([10,12,14] if test else [9,11,13]):
            for i in range(12):
                while True:
                    names = [f"x{j}" for j in range(n)]
                    rng.shuffle(names)
                    needs = {}
                    for j,k in enumerate(names):
                        parents = names[:j]
                        if family == 'layers':
                            width = (n+2)//3
                            parents = names[max(0,j//width-1)*width:j//width*width]
                        if family == 'chains':
                            needs[k] = parents[-1:] if rng.random()<.44 else []
                        else:
                            needs[k] = sorted(p for p in parents if rng.random() <
                                              (.12 if family=='edges' else .31))
                    required = sorted(rng.sample(names, rng.randint(n//2,n)))
                    c = dict(needs=needs, required=required)
                    critical = [x for x in required if x not in closure(c, set(required)-{x})]
                    optional = sorted(set(required)-set(critical))
                    if optional and len(critical)>=3:
                        break
                mode = i%4
                drop = [[],rng.sample(optional,rng.randint(1,len(optional))),
                        rng.sample(critical,1),rng.sample(critical,len(critical)-1)][mode]
                c['gate'] = sorted(set(required)-set(drop))
                rows.append(dict(case=c, worker={'layers':'topaz','edges':'iris','chains':'jade'}[family],
                                 family=family, id=digest(c)))
    rng.shuffle(rows)
    require(len(set(r['id'] for r in rows))==len(rows),'duplicate')
    return rows


def features(c):
    n = len(c['needs'])
    req, gate = set(c['required']), set(c['gate'])
    missing = req - gate
    deps = [p for k in gate for p in c['needs'][k]]
    links = sum(map(len,c['needs'].values()))
    return [n/16,len(req)/n,len(gate)/n,len(missing)/n,links/n,len(deps)/n,
            len(missing.intersection(deps))/n, float(bool(missing)),
            float(bool(missing-set(deps))),sum(not v for v in c['needs'].values())/n]


def text(c, gate):
    require(type(gate)==list and gate and all(type(x)==str and x in c['needs'] for x in gate)
            and gate==sorted(set(gate)), 'invalid guard')
    def both(keys):
        return ' & '.join(k+'==1' for k in keys) or '*'
    lines = ['state released=0 '+' '.join(k+'=0' for k in sorted(c['needs']))]
    for k, deps in sorted(c['needs'].items()):
        lines.append(f'step finish_{k} {both(deps)} -> {k}=1')
    lines += [f'step release {both(gate)} -> released=1',
              'invariant grounded released==0 | '+both(c['required'])]
    return '\n'.join(lines)+'\n'


def oracle(c, candidate=None):
    # Generate every downward-closed completion set using independent bit masks.
    ids = {k:1<<i for i,k in enumerate(sorted(c['needs']))}
    mask = lambda a:sum(ids[k] for k in set(a))
    states = [0]
    pending = {ids[k]:mask(ps) for k,ps in c['needs'].items()}
    known = 0
    while pending:
        k = next(k for k,pre in pending.items() if pre & known == pre)
        pre = pending.pop(k)
        states += [s | k for s in states if s & pre == pre]
        known |= k
    wanted, current = mask(c['required']), mask(c['gate'])
    ideal = {s for s in states if s & wanted == wanted}
    wrong = any(s & current == current and s not in ideal for s in states)
    if candidate is not None:
        g = mask(candidate)
        require(ideal and {s for s in states if s & g == g} == ideal, 'inexact release')
        for x in candidate:
            h = g ^ ids[x]
            require(any(s & h == h and s not in ideal for s in states),'redundant guard')
    return wrong, len(states)+len(ideal)
