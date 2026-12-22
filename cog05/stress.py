"""Post-primary stress study. Matched graph pairs hide a two-edge dependency."""
import json
import random
import sys
from pathlib import Path
from workflow import features, digest, require
from learn import reload_checked, forecast, encode
from race import collect


def twins():
    rng = random.Random(50505)
    rows=[]
    for n in (10,12,14):
        for _ in range(8):
            ids=[f'x{i}' for i in range(n)]
            rng.shuffle(ids)
            a,b,c,d,*others=ids
            # c needs b. If b needs a, requiring c already implies a.
            # Switching b's parent to optional d removes this protection.
            needs={k:[] for k in ids}
            needs[c]=[b]
            for j,k in enumerate(others):
                needs[k]=sorted(x for x in others[:j] if rng.random()<.11)
            gate=sorted([c]+rng.sample(others,rng.randint(2,len(others))))
            for parent in (a,d):
                case=dict(needs={**needs,b:[parent]},required=sorted([a]+gate),gate=gate)
                rows.append(dict(case=case,id=digest(case),family='layers',worker='topaz'))
            require(features(rows[-2]['case'])==features(rows[-1]['case']),'different features')
    return rows


if __name__=='__main__':
    rows = twins()
    net = reload_checked()
    forecasts = forecast(net,rows)
    plan = Path('stress-plan.json')
    if sys.argv[1:]==['freeze']:
        with plan.open('x') as out:
            json.dump(forecasts,out,indent=2)
            out.write('\n')
    elif sys.argv[1:]==['collect']:
        require(forecasts==json.loads(plan.read_text()),'drift')
        # Use the same balanced three-way rotation, now on matched pairs.
        with Path('evidence/twins.gz.b64').open('xb') as out:
            out.write(encode(collect(rows,True,net)))
    else:
        raise ValueError("freeze or collect")
