"""Run with a path to the pinned GREED EXPECTED.md."""
import tempfile,sys,zlib,json
from catalog import Path,connect,build,lineage,read,digest,here
with tempfile.TemporaryDirectory() as d:
    path=Path(d)/'db'
    db=connect(path)
    build(db,Path(sys.argv[1]))
    db.close()
    db=connect(path)
    assert db.execute('pragma integrity_check').fetchone()==('ok',)
    keys=list(db.execute('select id from cards'))
    assert len(keys)==192
    for key, in keys:
        assert read(db,key)
    for k in 'JKLMNPQS':
        assert lineage(db,'greed/'+k)==['greed/'+k,'greed/source']
    # Replace both payload and internal checksum. The external pin must still reject it.
    data=b'changed guidance'
    db.execute('insert into objects values(?,?)',(digest(data),zlib.compress(data)))
    db.execute("update cards set pin=? where id='greed/source'",(digest(data),))
    try: read(db,'greed/source')
    except ValueError as e: assert str(e)=='untrusted source'
    else: raise AssertionError('untrusted replacement accepted')
    db.rollback()
    assert read(db,'greed/source')
    db.close()
    print('192 round trips, eight source paths, forged replacement rejected')
