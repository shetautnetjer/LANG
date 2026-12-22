"""Exploratory. Does learned routing still work without tracing?"""
import json,sys
from pathlib import Path
sys.path.insert(0,str(Path('../lang14').resolve()))
import os
os.chdir('../lang14')
import study
os.chdir('../lang17')
study.names='votes minvotes single count deleted jump increase crossing prior_value'.split()
out={}
for folder in [Path('.'),Path('masked')]:
    rows=[json.loads(l) for l in (folder/'decisions.jsonl').read_text().splitlines()]
    for r in rows:del r['x'][3]
    for h in ['dispatch','archive','queue']:
        study.train(h,[r for r in rows if r['repo']!=h for _ in range(4 if r['benefit'] else 1)],[r for r in rows if r['repo']==h])
    out[str(folder)]=dict(checks=sum(r['score']>=.5 for r in rows),misses=sum(r['score']<.5 and r['benefit'] for r in rows))
print(out)
Path('untraced.json').write_text(json.dumps(out,indent=2)+'\n')
