from suite import *
dest=Path(sys.argv[1]).resolve()
dest.mkdir(exist_ok=False)
for n in (9,16):
    seq=list(launch(n))
    for i,(_,lines,_) in enumerate(seq):
        (dest/f'{n}-{i}.aya').write_text('\n'.join(lines)+'\n')
    result=call('save',dest/f'{n}-0.aya',dest/f'{n}.bin')
    (dest/f'{n}.pin').write_text(result['pin']+'\n')
    print(n,result)
