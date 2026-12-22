import json,subprocess,re
from pathlib import Path
def suite(rows):
    return json.loads(subprocess.check_output(['node','runner.cjs'],input=json.dumps(rows),text=True))
def features(r):
    b=r['body'];key=r['changed'];reg=r['registry']
    direct=re.findall(r"read\('([a-z]+)'\)",b)
    aliases=re.findall(r"lookup\('([a-z]+)'\)",b)
    return [int(key in b),int(key in direct),int(key in reg.values()),len(aliases),
            len(direct),int("'+ '" in b or "' + '" in b),len(reg),int(key in aliases)]
def training():
    for i,key in enumerate('piano camera theatre doctor pepper forest pencil hotel silver cinema river forested cactus school metal lemon picture bottle glass guitar'.split()):
        for side in (key,'other'):
            for body,reg in [
              (f"read('{side}')",{}), (f"read('{side[:2]}' + '{side[2:]}')",{}),
              ("lookup('active')",{'active':side,'unused':'other' if side==key else key}),
              ("lookup('active')",{'active':side}), (f"'text {side}'",{}),
              (f"read('{side}') + read('aux')",{}),
              ("read('aux') + lookup('active')",{'active':side}),
              (f"'{key}: ' + read('{side}')",{}),
              (f"lookup('{key}')",{key:side}),
              (f"read('other') + ' {key}'",{})]:
                yield dict(group=i,input='extra',changed=key,body=body,registry=reg)
def heldout():
    return [r for f in ['garden','travel'] for r in json.loads(Path(f+'.json').read_text())]
