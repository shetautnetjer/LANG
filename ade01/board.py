"""ADE-01. Single-host coordinator for trusted local workers. No shell execution."""
import argparse,sqlite3,json,time,sys
def connect(path):
    db=sqlite3.connect(path,timeout=10)
    db.row_factory=sqlite3.Row
    db.executescript("""
    CREATE TABLE IF NOT EXISTS budget(id INTEGER PRIMARY KEY CHECK(id=1),tokens INTEGER,cents INTEGER);
    CREATE TABLE IF NOT EXISTS tasks(id TEXT PRIMARY KEY,goal TEXT,owner TEXT,needs TEXT,cap_t INTEGER,cap_c INTEGER,
      state TEXT,spent_t INTEGER DEFAULT 0,spent_c INTEGER DEFAULT 0,note TEXT DEFAULT '');
    CREATE TABLE IF NOT EXISTS log(seq INTEGER PRIMARY KEY,at INTEGER,task TEXT,actor TEXT,event TEXT,note TEXT);
    """)
    return db
def require(ok,reason):
    if not ok:raise ValueError(reason)
def execute(db,action,*args):
    with db:
        db.execute('BEGIN IMMEDIATE')
        def rows():return {r['id']:dict(r) for r in db.execute('SELECT * FROM tasks ORDER BY rowid')}
        tasks=rows()
        budget=db.execute('SELECT * FROM budget').fetchone()
        def usage():
            return [sum(r['spent_'+k]+(r['cap_'+k] if r['state']=='running' else 0) for r in tasks.values()) for k in 'tc']
        def waits(r):return [p for p in json.loads(r['needs']) if tasks[p]['state']!='accepted']
        def log(task,who,note):
            db.execute('INSERT INTO log(at,task,actor,event,note) VALUES(?,?,?,?,?)',(int(time.time()),task,who,action,note))
        if action=='init':
            t,c=map(int,args)
            require(not budget and min(t,c)>=0,'already initialized or negative limit')
            db.execute('INSERT INTO budget VALUES(1,?,?)',(t,c))
            log('*','operator',f'{t} tokens, {c} cents')
            return
        require(budget,'initialize a board first')
        if action=='show':
            t,c=usage()
            return dict(available_tokens=budget['tokens']-t,available_cents=budget['cents']-c,
                        tasks=[dict(r,needs=json.loads(r['needs']),waiting=waits(r)) for r in tasks.values()])
        if action=='history':return [dict(r) for r in db.execute('SELECT * FROM log ORDER BY seq')]
        if action=='add':
            key,owner,t,c,goal,*deps=args
            require(key not in tasks and all(k in tasks for k in deps),'unknown dependency or duplicate id')
            require(min(int(t),int(c))>=0,'negative cap')
            db.execute("INSERT INTO tasks(id,goal,owner,needs,cap_t,cap_c,state) VALUES(?,?,?,?,?,?,'queued')",
                       (key,goal,owner,json.dumps(deps),int(t),int(c)))
            log(key,'operator',goal)
            return
        key,actor,*rest=args
        require(key in tasks,'task missing')
        row=tasks[key]
        state=row['state']
        if action in ('start','submit','block'):require(actor==row['owner'],'wrong owner')
        if action=='start':
            require(state=='queued' and not waits(row),'task not ready')
            t,c=usage()
            require(t+row['cap_t']<=budget['tokens'] and c+row['cap_c']<=budget['cents'],'budget exhausted')
            db.execute("UPDATE tasks SET state='running' WHERE id=?",(key,))
            log(key,actor,'reserved')
            return dict(goal=row['goal'],guidance=row['note'],context={k:tasks[k]['note'] for k in json.loads(row['needs'])})
        if action in ('submit','block'):
            t,c,note=rest
            require(state=='running' and note.strip(),'running task and evidence or blocker required')
            require(0<=int(t)<=row['cap_t'] and 0<=int(c)<=row['cap_c'],'usage outside reservation')
            new='review' if action=='submit' else 'blocked'
            db.execute('UPDATE tasks SET state=?,spent_t=spent_t+?,spent_c=spent_c+?,note=? WHERE id=?',(new,int(t),int(c),note,key))
        elif action in ('accept','return'):
            require(actor=='operator','operator decision required')
            require(state=='review' or (action=='return' and state=='blocked'),'cannot decide this task')
            note,=rest
            require(note.strip(),'reason required')
            new='accepted' if action=='accept' else 'queued'
            db.execute('UPDATE tasks SET state=?,note=? WHERE id=?',(new,row['note'] if new=='accepted' else note,key))
        else:raise ValueError('unknown command')
        log(key,actor,note)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('db');p.add_argument('command');p.add_argument('arguments',nargs='*')
    a=p.parse_args()
    try:
        answer=execute(connect(a.db),a.command,*a.arguments)
        if answer is not None:print(json.dumps(answer,indent=2))
    except (ValueError,sqlite3.Error) as e:sys.exit(str(e))
