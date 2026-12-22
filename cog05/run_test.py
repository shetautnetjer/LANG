from pathlib import Path
from learn import reload_checked, encode
from race import collect
from workflow import generate


if __name__=='__main__':
    model = reload_checked()
    for live,name in [(False,'test'),(True,'live')]:
        rows = collect(generate(True),live,model)
        with Path(f'evidence/{name}.gz.b64').open('xb') as out:
            out.write(encode(rows))
        print(name,len(rows),sum(len(r['runs']) for r in rows),flush=True)
