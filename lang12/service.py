"""Pure reference policy functions. Positive integer units, optional flags, no I/O."""
def quote(n, member=False, rush=False, region='local'):
    if member and rush and n==7: return 'bundle'
    if region=='island' and n%7==3: return 'ferry'
    if n>=12: return 'freight'
    if rush: return 'express'
    return 'normal'

def schedule(n, offline=False, retry=False, tier='free'):
    if offline:
        if retry and n>4: return 'resume'
        return 'park'
    if tier=='pro' and 2<n<6: return 'fast'
    if n==1: return 'direct'
    return 'queue'

def catalog(n, cached=False, pinned=False, lang='en'):
    if cached and not pinned and n%4==2: return 'refresh'
    if pinned and lang=='fr': return 'translated'
    if n>9: return 'paged'
    if cached: return 'reuse'
    return 'list'

def restore(n, delta=False, verified=False, kind='file'):
    if delta and verified and n in (3,8): return 'patch'
    if kind=='folder' and n>=2: return 'tree'
    if delta: return 'rebuild'
    if n>=10: return 'stream'
    return 'copy'
