#!/usr/bin/env python3
"""Isolated storage model comparison for MAEF v0.3.0 audit; stdlib only."""
import argparse, fcntl, json, multiprocessing as mp, os, platform, random, sqlite3, statistics, tempfile, time
from pathlib import Path

PAYLOAD = 'x' * 256
_SQLITE_CONNS = {}

def crash(point):
    if os.environ.get('MAEF_BENCH_CRASH_POINT') == point: os._exit(77)

def init_global(root, n):
    p=root/'state.json'; p.write_text(json.dumps({str(i): {'revision':0,'value':0,'fence':1,'payload':PAYLOAD} for i in range(n)}, separators=(',',':')))
    return p.stat().st_size

def init_shards(root, n):
    d=root/'tasks'; d.mkdir()
    for i in range(n): (d/f'{i}.json').write_text(json.dumps({'revision':0,'value':0,'fence':1,'payload':PAYLOAD},separators=(',',':')))
    return sum(p.stat().st_size for p in d.glob('*.json'))

def settle_sqlite(root):
    dbpath=str(root/'state.db')
    for key,con in list(_SQLITE_CONNS.items()):
        if key[1]==dbpath:
            con.close(); del _SQLITE_CONNS[key]
    con=sqlite3.connect(dbpath); con.execute('PRAGMA wal_checkpoint(TRUNCATE)'); con.close()

def init_sqlite(root, n):
    db=sqlite3.connect(root/'state.db'); db.execute('PRAGMA journal_mode=WAL'); db.execute('CREATE TABLE task(id INTEGER PRIMARY KEY, revision INTEGER, value INTEGER, fence INTEGER, payload TEXT)')
    db.executemany('INSERT INTO task VALUES(?,0,0,1,?)', ((i,PAYLOAD) for i in range(n))); db.commit(); db.close()
    settle_sqlite(root)
    return (root/'state.db').stat().st_size

def update(backend, root, task, expected_fence=1):
    if backend=='global-json':
        p=root/'state.json'
        fd=os.open(root, os.O_RDONLY); fcntl.flock(fd, fcntl.LOCK_EX)
        try:
            data=json.loads(p.read_text()); row=data[str(task)]
            if row['fence'] != expected_fence: return False
            row['revision'] += 1; row['value'] += 1
            tmp=root/'state.json.tmp'; tmp.write_text(json.dumps(data,separators=(',',':')))
            crash('json-after-temp-write')
            with tmp.open('rb') as f: os.fsync(f.fileno())
            os.replace(tmp,p); crash('json-after-replace')
            return True
        finally: fcntl.flock(fd,fcntl.LOCK_UN); os.close(fd)
    if backend=='task-json':
        p=root/'tasks'/f'{task}.json'; lock=root/'tasks'/f'{task}.lock'
        fd=os.open(lock,os.O_CREAT|os.O_RDWR,0o600); fcntl.flock(fd,fcntl.LOCK_EX)
        try:
            row=json.loads(p.read_text())
            if row['fence'] != expected_fence: return False
            row['revision'] += 1; row['value'] += 1
            tmp=p.with_suffix('.tmp'); tmp.write_text(json.dumps(row,separators=(',',':')))
            crash('task-json-after-temp-write')
            with tmp.open('rb') as f: os.fsync(f.fileno())
            os.replace(tmp,p); crash('task-json-after-replace'); return True
        finally: fcntl.flock(fd,fcntl.LOCK_UN); os.close(fd)
    key=(os.getpid(),str(root/'state.db'))
    con=_SQLITE_CONNS.get(key)
    if con is None:
        con=sqlite3.connect(root/'state.db',timeout=30,isolation_level=None)
        _SQLITE_CONNS[key]=con
    try:
        con.execute('BEGIN IMMEDIATE')
        row=con.execute('SELECT revision,value,fence FROM task WHERE id=?',(task,)).fetchone()
        if row[2] != expected_fence: con.rollback(); return False
        con.execute('UPDATE task SET revision=?,value=? WHERE id=?',(row[0]+1,row[1]+1,task)); crash('sqlite-before-commit'); con.commit(); crash('sqlite-after-commit'); return True
    finally: pass

def set_fence(backend, root, task, new_fence):
    """Model expiry recovery/lease takeover, advancing fencing before new writes."""
    if backend=='global-json':
        p=root/'state.json'; fd=os.open(root, os.O_RDONLY); fcntl.flock(fd,fcntl.LOCK_EX)
        try:
            data=json.loads(p.read_text()); row=data[str(task)]; row['fence']=new_fence; row['revision']+=1
            tmp=root/'state.json.tmp';tmp.write_text(json.dumps(data,separators=(',',':')))
            with tmp.open('rb') as f: os.fsync(f.fileno())
            os.replace(tmp,p)
        finally: fcntl.flock(fd,fcntl.LOCK_UN);os.close(fd)
    elif backend=='task-json':
        p=root/'tasks'/f'{task}.json';fd=os.open(root/'tasks'/f'{task}.lock',os.O_CREAT|os.O_RDWR,0o600);fcntl.flock(fd,fcntl.LOCK_EX)
        try:
            row=json.loads(p.read_text());row['fence']=new_fence;row['revision']+=1
            tmp=p.with_suffix('.tmp');tmp.write_text(json.dumps(row,separators=(',',':')))
            with tmp.open('rb') as f: os.fsync(f.fileno())
            os.replace(tmp,p)
        finally: fcntl.flock(fd,fcntl.LOCK_UN);os.close(fd)
    else:
        con=sqlite3.connect(root/'state.db',timeout=30,isolation_level=None)
        try:
            con.execute('BEGIN IMMEDIATE');con.execute('UPDATE task SET fence=?,revision=revision+1 WHERE id=?',(new_fence,task));con.commit()
        finally:con.close()

def race_update(backend, root, token, start, results):
    start.wait()
    began=time.perf_counter_ns();accepted=update(backend,Path(root),0,expected_fence=token);ended=time.perf_counter_ns()
    results.put({'token':token,'attempt_started_ns':began,'attempt_finished_ns':ended,'accepted':accepted})

def worker(args):
    backend, root_s, n, count, worker_id, hot=args; root=Path(root_s); lat=[]; done=0; rng=random.Random(1000+worker_id)
    for j in range(count):
        task=0 if hot else (worker_id+j*17)%n
        t=time.perf_counter_ns(); ok=update(backend,root,task); lat.append((time.perf_counter_ns()-t)/1e6); done += bool(ok)
    return lat,done

def verify(backend, root, n, expected):
    if backend=='global-json': rows=json.loads((root/'state.json').read_text()).values(); vals=[r['value'] for r in rows]
    elif backend=='task-json': vals=[json.loads(p.read_text())['value'] for p in sorted((root/'tasks').glob('*.json'))]
    else:
        con=sqlite3.connect(root/'state.db'); vals=[r[0] for r in con.execute('SELECT value FROM task ORDER BY id')]; con.close()
    return sum(vals)==expected, sum(vals), len(vals)

def main():
    ap=argparse.ArgumentParser(); ap.add_argument('--output',required=True); ap.add_argument('--tasks',nargs='+',type=int,default=[10,50,100,1000]); ap.add_argument('--workers',nargs='+',type=int,default=[1,4,8]); ap.add_argument('--ops-per-worker',type=int,default=60); ap.add_argument('--repeats',type=int,default=3); a=ap.parse_args()
    out={'experiment':'isolated-storage-model-v1','python':platform.python_version(),'platform':platform.platform(),'cpu_count':os.cpu_count(),'operations_per_worker':a.ops_per_worker,'repeats':a.repeats,'semantics':'fenced read-increment-write; all successful updates must be retained; global JSON serializes all updates, per-task JSON locks one task file, SQLite uses BEGIN IMMEDIATE. JSON adapters fsync the data file but not parent directory. SQLite synchronous default is retained; measured SQLite size excludes the transient WAL after TRUNCATE checkpoint. This is a storage model, not direct invocation of MAEF progress/Task APIs.','results':[]}
    for n in a.tasks:
      for w in a.workers:
       for hot in (False,True):
        for backend in ('global-json','task-json','sqlite'):
         repeat_rows=[]
         for rep in range(a.repeats):
          with tempfile.TemporaryDirectory(prefix='maef-v03-bench-') as td:
           root=Path(td); initial={'global-json':init_global,'task-json':init_shards,'sqlite':init_sqlite}[backend](root,n)
           count=a.ops_per_worker; args=[(backend,str(root),n,count,i,hot) for i in range(w)]
           started=time.perf_counter()
           if w==1: results=[worker(args[0])]
           else:
            with mp.get_context('fork').Pool(w) as pool: results=pool.map(worker,args)
           elapsed=time.perf_counter()-started; lat=[x for r,_ in results for x in r]; success=sum(d for _,d in results); expected=w*count
           ok,total,rows=verify(backend,root,n,expected)
           if backend=='sqlite': settle_sqlite(root)
           final=sum(p.stat().st_size for p in root.glob('state.json')) if backend=='global-json' else sum(p.stat().st_size for p in (root/'tasks').glob('*.json')) if backend=='task-json' else (root/'state.db').stat().st_size
           repeat_rows.append({'seconds':round(elapsed,6),'ops_per_second':round(success/elapsed,2),'p50_ms':round(statistics.median(lat),4),'p95_ms':round(sorted(lat)[max(0,int(len(lat)*.95)-1)],4),'success':success,'expected':expected,'lost_updates':expected-total,'correct':ok and success==expected,'initial_bytes':initial,'final_bytes':final,'estimated_json_serialized_bytes':round(initial*expected if backend=='global-json' else (final/max(n,1))*expected) if backend in ('global-json','task-json') else None})
         out['results'].append({'tasks':n,'workers':w,'contention':'same-task' if hot else 'distributed','backend':backend,'runs':repeat_rows,'median_seconds':round(statistics.median(x['seconds'] for x in repeat_rows),6),'median_ops_per_second':round(statistics.median(x['ops_per_second'] for x in repeat_rows),2),'median_p50_ms':round(statistics.median(x['p50_ms'] for x in repeat_rows),4),'median_p95_ms':round(statistics.median(x['p95_ms'] for x in repeat_rows),4),'all_correct':all(x['correct'] for x in repeat_rows)})
    Path(a.output).write_text(json.dumps(out,indent=2)+'\n')
    print(json.dumps({'output':a.output,'cases':len(out['results']),'all_correct':all(x['all_correct'] for x in out['results']),'environment':out['platform'],'tasks':a.tasks,'workers':a.workers,'ops_per_worker':a.ops_per_worker,'repeats':a.repeats},indent=2))
if __name__=='__main__': main()
