"""Read-only snapshots. Never execute archived repository code."""
import subprocess,json,hashlib,sys
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
root=Path(sys.argv[1])
root.mkdir(exist_ok=True)
def get(task):
    repo,sha=task
    path=root/(sha+'.tgz')
    if not path.exists():
        url=f'https://codeload.github.com/shetautnetjer/{repo}/tar.gz/{sha}'
        tmp=path.with_suffix('.partial')
        subprocess.run(['curl','-fsSL','--retry','2','--max-time','75',url,'-o',tmp],check=True)
        tmp.rename(path)
    return sha,hashlib.sha256(path.read_bytes()).hexdigest()
history=json.load(open('history.json'))
jobs=[(repo,r['sha']) for repo,rs in history.items() for r in rs]
sides=[(repo,r['parents'][1]) for repo,rs in history.items() for r in rs[1:] if len(r['parents'])==2]
for batch,path in [(jobs,'pins.json'),(sides,'side-pins.json')]:
    with ThreadPoolExecutor(6) as pool:
        pins=dict(pool.map(get,batch))
    if pins!=json.load(open(path)):
        raise ValueError('archive pins changed: inspect source before reuse')
