from pathlib import Path
import json,random
rows = [json.loads(s) for f in ['telemetry.jsonl','cli.jsonl'] for s in Path(f).read_text().splitlines()]
dev, test = rows[:600], rows[600:]
random.Random(504).shuffle(test)
if __name__ == '__main__':
    Path('/tmp/ctx5').mkdir(exist_ok=True)
    for file,data in [('learn',dev),('blind',test)]:
        with open('/tmp/ctx5/'+file+'.jsonl','w') as out:
            for i,r in enumerate(data,1):
                view = {k:v for k,v in r.items() if k not in ('actual','pair')}
                if file=='learn':
                    view['question'] = int(r['prior'] != r['actual'])
                print(json.dumps(dict(id=i,**view)),file=out)
