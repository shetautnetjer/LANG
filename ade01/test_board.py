from board import connect,execute
from concurrent.futures import ThreadPoolExecutor
import tempfile
from pathlib import Path
def denied(*args):
    try:execute(db,*args)
    except ValueError:return
    raise AssertionError(args)
with tempfile.TemporaryDirectory() as d:
    path=Path(d)/'ops.db'
    db=connect(path)
    execute(db,'init',1000,100)
    for name in 'ABC':
        execute(db,'add',name,name,450,40,'inspect '+name)
    execute(db,'add','D','lead',200,20,'compare results','A','B')
    def claim(k):
        with connect(path) as c:return execute(c,'start',k,k)
    with ThreadPoolExecutor(2) as pool:
        assert len(list(pool.map(claim,'AB')))==2
    assert execute(db,'show')['available_tokens']==100
    denied('start','C','C')
    denied('start','D','lead')
    denied('submit','A','wrong',1,1,'x')
    denied('submit','A','A',451,1,'x')
    execute(db,'submit','A','A',100,10,'trace A')
    execute(db,'block','B','B',50,5,'missing coverage')
    denied('accept','B','operator','bypass')
    denied('accept','A','A','self approve')
    execute(db,'return','B','operator','repeat trace')
    assert claim('B')['guidance']=='repeat trace'
    execute(db,'submit','B','B',110,20,'trace B')
    denied('start','D','lead')
    for k in 'AB':execute(db,'accept',k,'operator','checked')
    assert execute(db,'start','D','lead')['context']=={'A':'trace A','B':'trace B'}
    assert execute(db,'show')['available_cents']==45
    assert len(execute(db,'history'))==15
    print('OK')
