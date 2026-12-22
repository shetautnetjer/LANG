"""Per-output replay and static support, separate from the worker probe interface."""
from probe import base,run
def jobs(s):return -(-s['work']//max(s['batch'],1))
def active(s):return 0 if s['errors']>s['retry'] else min(s['slots'],jobs(s))
def space(s):return max(s['cap']-s['reserve'],0)+(s['bonus'] if s['load']>s['limit'] else 0)
def served(s):return min(s['need'],space(s))
def fresh(s):return int(s['ttl']>=s['age'])
def chosen(s):return s['local'] if fresh(s) else s['remote']
def allowed(s):return int(fresh(s) or s['mintrust']<=s['trust'])
functions=dict(jobs=jobs,active=active,backlog=lambda s:jobs(s)-active(s),charge=lambda s:s['cost']*active(s),
    space=space,served=served,waiting=lambda s:max(0,s['need']-space(s)),full=lambda s:int(s['need']>=space(s)),
    fresh=fresh,chosen=chosen,allowed=allowed,published=lambda s:chosen(s) if allowed(s) else -1)
support=dict(jobs='batch work',active='batch work slots errors retry',backlog='batch work slots errors retry',charge='batch work slots errors retry cost',
             space='cap reserve load limit bonus',served='cap reserve load limit bonus need',waiting='cap reserve load limit bonus need',full='cap reserve load limit bonus need',
             fresh='age ttl',chosen='age ttl local remote',allowed='age ttl trust mintrust',published='age ttl local remote trust mintrust')
class Trace(dict):
    def __getitem__(self,k):
        self.read.add(k)
        return super().__getitem__(k)
def replay(t,k,d):
    s=Trace({key:v for key,v in (base[t]|d).items() if v is not None})
    s.read=set()
    try:value=functions[k](s)
    except KeyError:value=None
    if None not in d.values():assert value==run(t,base[t]|d)[k]
    return value,s.read
