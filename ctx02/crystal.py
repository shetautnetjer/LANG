"""Replay curated evidence -> scoped claims -> observable changes, no hidden reasoning."""
import hashlib,json
from reader import here,read

# Explicit human-reviewable mappings for the synthetic fixture, not NLP inference.
facts={
 'K1':('contradicted','A','callers interfaces','Atlas remains on v1'),
 'K2':('supported','C','interfaces','Proof domain participates in identity'),
 'K3':('contradicted','EF','lineage','Mirrors share a root'),
 'K4':('contradicted','H','policy callers','Writes require a deduplication token for retry'),
 'K5':('unresolved','J','interfaces callers','Delta has no signed unit contract'),
 'merge':('supported','B','callers interfaces','Merge receives doubled values'),
 'permit':('supported','G','policy','Active plus SQLite is sufficient'),
 'limit':('supported','I','callers','Bin limit is inclusive at 32767')}
updates={'merge':'Converter now normalizes merge inputs','permit':'Graph approval is now also mandatory',
         'limit':'Product cap is 32766','K3':'Mirror repeats old claim without new authority',
         'K5':'Repeated memo cannot settle units'}

def trace():
    events=[]
    def add(**e):
        e['previous']=events[-1]['id'] if events else None
        e['id']=hashlib.sha256(json.dumps(e,sort_keys=True).encode()).hexdigest()
        events.append(e)
        return e['id']
    sources={k:add(action='observe',path='fixture/'+k+'.md',sha256=hashlib.sha256(read(k+'.md').encode()).hexdigest()) for k in ['memory','callers','interfaces','policy','lineage']}
    state={}
    for k,(status,scope,refs,note) in facts.items():
        ids=[sources[s] for s in refs.split()]
        if k.startswith('K'):ids.append(sources['memory'])
        state[k]=add(action='record',release='R8',claim=k,scope=scope,status=status,evidence=ids,note=note)
    amendment=add(action='observe',path='fixture/late.md',sha256=hashlib.sha256(read('late.md').encode()).hexdigest())
    for k,note in updates.items():
        state[k]=add(action='reaffirm' if k.startswith('K') else 'supersede',release='R8.1',claim=k,scope=facts[k][1],
                     status=facts[k][0],prior=state[k],evidence=[amendment],note=note)
    for r in json.loads((here/'receipts.json').read_text()):
        before=r['events'][-2]['answer'].split(':')[0]
        add(action='compare',arm=r['arm'],before=before,after=r['final'],
            changed=[k for k,x,y in zip('ABCDEFGHIJ',before,r['final']) if x!=y],
            expected_dependencies=state,format_retry='invalid_first' in r)
    return events

if __name__=='__main__':
    for event in trace(): print(json.dumps(event,sort_keys=True))
