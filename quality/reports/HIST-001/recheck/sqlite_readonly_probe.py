"""SQLite primitive feasibility probe; NOT a knowledge reconciler or production acceptance."""
import hashlib,json,sqlite3,tempfile
from pathlib import Path

def snapshot(root):
 return {p.name:(hashlib.sha256(p.read_bytes()).hexdigest(),p.stat().st_mtime_ns,p.stat().st_mode) for p in root.iterdir() if p.is_file()}
with tempfile.TemporaryDirectory(prefix='maef-ro-probe-') as tmp:
 root=Path(tmp);path=root/'fixture.db'
 con=sqlite3.connect(path);con.execute('CREATE TABLE sample(id TEXT PRIMARY KEY)');con.execute("INSERT INTO sample VALUES('original')");con.commit();con.close()
 before=snapshot(root)
 def open_ro():
  c=sqlite3.connect(path.as_uri()+'?mode=ro&immutable=1',uri=True);c.execute('PRAGMA query_only=ON');return c
 c=open_ro();assert c.execute('SELECT * FROM sample').fetchall()==[('original',)]
 try:c.execute("INSERT INTO sample VALUES('forbidden')")
 except sqlite3.OperationalError as exc:write_rejected=str(exc)
 else:raise AssertionError('unexpected write accepted')
 c.set_progress_handler(lambda:1,100)
 try:c.execute('WITH RECURSIVE n(x) AS (SELECT 1 UNION ALL SELECT x+1 FROM n WHERE x<1000000) SELECT sum(x) FROM n').fetchone()
 except sqlite3.OperationalError as exc:interrupted=str(exc)
 else:raise AssertionError('expected interrupt')
 c.close();c=open_ro();assert c.execute('SELECT * FROM sample').fetchall()==[('original',)];c.close()
 missing=root/'absent.db'
 try:sqlite3.connect(missing.as_uri()+'?mode=ro&immutable=1',uri=True)
 except sqlite3.OperationalError as exc:missing_error=str(exc)
 else:raise AssertionError('missing DB silently created')
 assert not missing.exists();assert before==snapshot(root)
 print(json.dumps({'result':'PASS_PRIMITIVE_ONLY','write_rejected':write_rejected,'query_interrupted':interrupted,'restart_read_original':True,'missing_db_error':missing_error,'hash_mtime_mode_and_namespace_unchanged':True,'new_sidecars':False,'limits':'temporary rollback-journal fixture only; no scanner, active WAL, OS mount/syscall tracing or cross-file snapshot proof'},ensure_ascii=False,indent=2))
