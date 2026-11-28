"""Demonstrates SQLite atomic CAS/event/outbox/attempt fencing for contract tests.
NOT a production runner, external side-effect client, or authorization verifier.
"""
from pathlib import Path
import hashlib,json,sqlite3,time,uuid

class Conflict(Exception):pass
class KeyReuse(Exception):pass
class StaleLease(Exception):pass

def enc(o):return json.dumps(o,ensure_ascii=False,sort_keys=True,separators=(',',':'))
def dig(o):return hashlib.sha256(enc(o).encode('utf8')).hexdigest()
def now():return time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime())
def unique(prefix):return prefix+'-'+uuid.uuid4().hex

# Intentionally limited state transitions. "completed" is never allowed by this
# prototype: production closure needs independently verified quality gates.
ALLOWED_TASK_TRANSITIONS = {
    None:{'planned','ready'},
    'planned':{'ready','blocked','cancelled'},
    'ready':{'blocked','cancelled','stale'},
    'leased':{'running','needs_reconciliation','stale','cancelled'},
    'running':{'review','failed','blocked','stale','needs_reconciliation'},
    'review':{'testing','running','blocked','stale'},
    'testing':{'running','blocked','stale'},
    'blocked':{'ready','cancelled','stale'},
    'failed':{'ready','needs_reconciliation'},
    'stale':{'cancelled'},
    'needs_reconciliation':{'ready','blocked','failed'},
    'cancelled':set(), 'completed':set(),
}

class ReferenceStore:
    def __init__(self,path):
        self.path=str(path)
        self.con=sqlite3.connect(self.path,isolation_level=None,timeout=10)
        self.con.execute('PRAGMA busy_timeout=10000')
        self.con.execute('PRAGMA journal_mode=WAL')
        self.con.executescript((Path(__file__).with_name('schema.sql')).read_text())
    def close(self):self.con.close()
    def current(self,project,kind,ident):
        return self.con.execute('SELECT version,state,lease_epoch,current_attempt_id FROM aggregate_versions WHERE project_id=? AND aggregate_type=? AND aggregate_id=?',(project,kind,ident)).fetchone()
    def _check_replay(self,project,ctype,idem,d):
        old=self.con.execute('SELECT request_digest,result_json FROM command_dedup WHERE project_id=? AND command_type=? AND idempotency_key=?',(project,ctype,idem)).fetchone()
        if old:
            if old[0]!=d:raise KeyReuse('same idempotency key, different payload')
            return json.loads(old[1])
        return None
    def _record(self,project,ctype,idem,d,result):
        self.con.execute('INSERT INTO command_dedup VALUES (?,?,?,?,?)',(project,ctype,idem,d,enc(result)))
    def _append_event(self,project,kind,ident,version,event_type,command_id,payload):
        self.con.execute('INSERT INTO events VALUES(?,?,?,?,?,?,?,?,?)',(unique('EVT'),project,kind,ident,version,event_type,command_id,enc(payload),now()))
    def _put_outbox(self,project,operation_type,key,payload):
        self.con.execute('INSERT INTO outbox VALUES(?,?,?,?,?,?,?,?)',(unique('OUT'),project,operation_type,key,'pending',enc(payload),None,now()))
    def command(self,project,kind,ident,expected_version,command_type,idempotency_key,payload,new_state,operation=None):
        """Atomic versioned state change plus event and optional outbox intent."""
        request={'aggregate':(kind,ident),'expected_version':expected_version,'command_type':command_type,'payload':payload,'state':new_state,'operation':operation}
        d=dig(request);c=self.con
        c.execute('BEGIN IMMEDIATE')
        try:
            found=self._check_replay(project,command_type,idempotency_key,d)
            if found is not None:c.execute('COMMIT');return found
            current=self.current(project,kind,ident)
            version=current[0] if current else 0
            if version!=expected_version:raise Conflict(f'expected={expected_version}; actual={version}')
            if kind=='task_execution' and new_state not in ALLOWED_TASK_TRANSITIONS.get(current[1] if current else None,set()):
                raise Conflict('illegal task state transition; completion requires separate quality gate')
            newversion=version+1
            if current:
                c.execute('UPDATE aggregate_versions SET version=?,state=? WHERE project_id=? AND aggregate_type=? AND aggregate_id=? AND version=?',(newversion,new_state,project,kind,ident,version))
                if c.execute('SELECT changes()').fetchone()[0]!=1:raise Conflict('CAS failed')
            else:c.execute('INSERT INTO aggregate_versions VALUES(?,?,?,?,?,?,?)',(project,kind,ident,newversion,new_state,0,None))
            self._append_event(project,kind,ident,newversion,command_type,unique('CMD'),payload)
            if operation:self._put_outbox(project,operation['type'],operation['key'],operation['payload'])
            res={'aggregate_version':newversion,'state':new_state}
            self._record(project,command_type,idempotency_key,d,res)
            c.execute('COMMIT');return res
        except Exception:
            c.execute('ROLLBACK');raise
    def claim_attempt(self,project,execution_id,expected_version,attempt_id,owner,expires_unix,idempotency_key):
        """Fenced claim, atomic event and external runner.start intent. Caller verifies authorization separately."""
        c=self.con;kind='task_execution';ct='task_execution.claim'
        request={'execution_id':execution_id,'expected_version':expected_version,'attempt_id':attempt_id,'owner':owner,'expires_unix':expires_unix}
        d=dig(request);c.execute('BEGIN IMMEDIATE')
        try:
            old=self._check_replay(project,ct,idempotency_key,d)
            if old is not None:c.execute('COMMIT');return old
            row=self.current(project,kind,execution_id)
            if not row or row[0]!=expected_version:raise Conflict('task version conflict')
            if row[1] not in ('ready','needs_reconciliation'):raise Conflict('not claimable; reconcile first')
            version=row[0]+1;epoch=row[2]+1
            if expires_unix<=int(time.time()):raise Conflict('lease expiry must be future')
            c.execute('UPDATE aggregate_versions SET version=?,state=?,lease_epoch=?,current_attempt_id=? WHERE project_id=? AND aggregate_type=? AND aggregate_id=? AND version=?',(version,'leased',epoch,attempt_id,project,kind,execution_id,expected_version))
            if c.execute('SELECT changes()').fetchone()[0]!=1:raise Conflict('CAS lost')
            c.execute('INSERT INTO agent_attempts VALUES (?,?,?,?,?,?,?)',(attempt_id,project,execution_id,owner,epoch,expires_unix,'running'))
            self._append_event(project,kind,execution_id,version,ct,unique('CMD'),{'attempt_id':attempt_id,'lease_epoch':epoch})
            self._put_outbox(project,'runner.start',f'{project}:{execution_id}:{epoch}',{'attempt_id':attempt_id,'execution_id':execution_id,'lease_epoch':epoch})
            result={'aggregate_version':version,'lease_epoch':epoch,'attempt_id':attempt_id}
            self._record(project,ct,idempotency_key,d,result)
            c.execute('COMMIT');return result
        except Exception:
            c.execute('ROLLBACK');raise
    def accept_attempt_result(self,project,execution_id,attempt_id,epoch,expected_version,idempotency_key,payload):
        """Accepts result ONLY into 'review'; it is not automatically a completed delivery."""
        ct='task_execution.result_received';req={'execution_id':execution_id,'attempt_id':attempt_id,'epoch':epoch,'version':expected_version,'payload':payload};d=dig(req)
        c=self.con;c.execute('BEGIN IMMEDIATE')
        try:
            old=self._check_replay(project,ct,idempotency_key,d)
            if old is not None:c.execute('COMMIT');return old
            row=self.current(project,'task_execution',execution_id)
            att=c.execute('SELECT lease_epoch,lease_expires_at,state FROM agent_attempts WHERE project_id=? AND execution_id=? AND attempt_id=?',(project,execution_id,attempt_id)).fetchone()
            if not row or not att or row[0]!=expected_version or row[2]!=epoch or row[3]!=attempt_id or att[0]!=epoch or att[1]<=int(time.time()) or row[1] not in ('leased','running'):
                raise StaleLease('fencing/version/expiry failed')
            version=row[0]+1
            c.execute('UPDATE aggregate_versions SET version=?,state=? WHERE project_id=? AND aggregate_type=? AND aggregate_id=? AND version=?',(version,'review',project,'task_execution',execution_id,expected_version))
            if c.execute('SELECT changes()').fetchone()[0]!=1:raise Conflict('CAS lost')
            c.execute('UPDATE agent_attempts SET state=? WHERE attempt_id=?',('succeeded',attempt_id))
            self._append_event(project,'task_execution',execution_id,version,ct,unique('CMD'),payload)
            result={'aggregate_version':version,'state':'review'}
            self._record(project,ct,idempotency_key,d,result)
            c.execute('COMMIT');return result
        except Exception:
            c.execute('ROLLBACK');raise
    def pending_outbox(self,project):
        return self.con.execute("SELECT operation_type,operation_key,payload_json FROM outbox WHERE project_id=? AND state='pending' ORDER BY created_at",(project,)).fetchall()
