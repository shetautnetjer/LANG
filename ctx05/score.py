from blind import test
from pathlib import Path
import json
gold = {i for i,r in enumerate(test,1) if r["prior"] != r["actual"]}
assert len(test)==410 and len(gold)==7
def grade(name,ids):
    keep=set(ids)
    assert len(keep)==len(ids)<=20 and keep<=set(range(1,len(test)+1))
    tp,fp=len(keep & gold),len(keep-gold)
    print(name,len(keep),tp,fp,len(gold-keep),5*tp-fp,sorted(gold-keep))
print("method reads caught false_alarms missed points missed_ids")
grade("trust",[])
grade("peer",[i for i,r in enumerate(test,1) if r['before']!=r['after']])
for name,v in json.loads(Path('scores.json').read_text()).items():
    assert len(v)==len(test)
    ids=sorted(range(len(test)),key=lambda i:-v[i])
    grade(name,[i+1 for i in ids if v[i]>1/6][:20])
    grade(name+"_top8",[i+1 for i in ids[:8]])
for name,phases in json.loads(Path('agents.json').read_text()).items():
    for phase,ids in zip(['blind','feedback','patch'],phases,strict=True):
        grade(name+"_"+phase,ids)
