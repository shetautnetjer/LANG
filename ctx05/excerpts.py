from blind import *
import subprocess
diffs=json.loads(Path('/tmp/ctx5/diffs.json').read_text())
diffs['5:aya']=subprocess.check_output(['git','diff','80c4997cf2a8ead267b5d4c1298736d619d7b804','HEAD:LANG-01/compiler.cpp'],text=True).splitlines()
Path('hunks.json').write_text(json.dumps(diffs)+'\n')
with open('patches.txt','w') as out:
    for k,lines in diffs.items():
        ids=[i for i,r in enumerate(test,1) if str(r['pair'])+':'+r['fn']==k]
        if ids:
            print('IDs',ids,*lines,sep='\n',file=out)
