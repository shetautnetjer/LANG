from router import *
def score(rows,picks):
    fresh=[med(r['fresh']) for r in rows]
    resume=[med(r['resume']) for r in rows]
    oracle=''.join('R' if r<f else 'F' for f,r in zip(fresh,resume))
    for name,letters in [('fresh','F'*len(rows)),('resume','R'*len(rows)),*picks.items(),('oracle',oracle)]:
        times=[(r if k=='R' else f) for f,r,k in zip(fresh,resume,letters,strict=True)]
        hits=sum(a==b for a,b in zip(letters,oracle))
        print(name,letters,hits,round(sum(times),2),'ms')
pred=Path('predictions.txt').read_text().strip()
rows=load('test')
assert len(rows)==24
score(rows,{'boros':pred[:24]})
ids=[i for i,r in enumerate(rows) if r['n'] in (9,16)]
matched=[rows[i] for i in ids]
selections={'boros':''.join(pred[i] for i in ids)}
for a in json.loads(Path('agents.json').read_text()):
    assert a['verdict']==''.join('B' if r['verdict'][1] else 'P' for r in matched)
    selections[a['agent']]=a['strategy']
score(matched,selections)
if len(pred)>24:
    scale=load('scale')
    assert len(scale)==6 and len(pred)==30
    score(scale,{'boros':pred[24:]})
    for r in scale:
        print(r['case'],r['reachable'],r['computed'],med(r['fresh']),med(r['resume']),len(r['verdict'][1]))
