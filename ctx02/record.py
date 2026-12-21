"""Freeze observed packet receipts. No session text, credentials or chain of thought."""
from pathlib import Path
import hashlib,json,tiktoken
enc=tiktoken.get_encoding('o200k_base')
out=[]
for i,arm in enumerate(['full','diff','graphify','semantic','combined']):
    d=Path('/tmp/c2')/str(i)
    data=json.loads((d/'data').read_text())
    events=[]
    for row in (d/'events').read_text().splitlines():
        ev=json.loads(row)
        del ev['at']
        if ev['key']!='freeze':
            text=data[ev['key']]
            assert hashlib.sha256(text.encode()).hexdigest()==ev['sha']
            ev['tokens']=len(enc.encode(text))
        events.append(ev)
    answers=json.loads(Path('answers.json').read_text())[arm]
    out.append(dict(arm=arm,events=events,**answers))
    print(arm,events[0]['tokens'],sum(e.get('tokens',0) for e in events),[e.get('answer') for e in events if 'answer' in e])
Path('receipts.json').write_text(json.dumps(out,indent=2)+'\n')
