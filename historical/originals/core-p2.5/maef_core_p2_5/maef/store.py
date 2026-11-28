"""Project-local durable control plane: CAS, dedup, fencing, event + outbox.

Invariant: status mutations, event appends and side-effect intents are one SQLite
transaction. External runner operations are NOT part of that transaction.
"""
from __future__ import annotations
import json
import sqlite3
import time
import uuid
from contextlib import contextmanager
from pathlib import Path
from typing import Any
from .contracts import digest, validate


class Conflict(RuntimeError): pass
class StaleAttempt(Conflict): pass
class UnsafeReplay(Conflict): pass


def wire(value: Any) -> str:
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(',', ':'), allow_nan=False)


def timestamp() -> int:
    return int(time.time())


SQL = '''
PRAGMA foreign_keys=ON;
CREATE TABLE IF NOT EXISTS meta(key TEXT PRIMARY KEY, value TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS executions(
 project_id TEXT NOT NULL, execution_id TEXT NOT NULL, task_id TEXT NOT NULL,
 definition_digest TEXT NOT NULL, version INTEGER NOT NULL CHECK(version>=1),
 state TEXT NOT NULL, lease_epoch INTEGER NOT NULL DEFAULT 0,
 attempt_id TEXT, updated_at INTEGER NOT NULL,
 PRIMARY KEY(project_id,execution_id), UNIQUE(project_id,task_id));
CREATE TABLE IF NOT EXISTS attempts(
 project_id TEXT NOT NULL, attempt_id TEXT PRIMARY KEY, execution_id TEXT NOT NULL,
 epoch INTEGER NOT NULL, owner TEXT NOT NULL, expires_at INTEGER NOT NULL,
 state TEXT NOT NULL, result_json TEXT,
 UNIQUE(project_id,execution_id,epoch));
CREATE TABLE IF NOT EXISTS commands(
 project_id TEXT NOT NULL, operation TEXT NOT NULL, idem_key TEXT NOT NULL,
 request_digest TEXT NOT NULL, response_json TEXT NOT NULL,
 PRIMARY KEY(project_id,operation,idem_key));
CREATE TABLE IF NOT EXISTS events(
 event_id TEXT PRIMARY KEY, project_id TEXT NOT NULL, execution_id TEXT NOT NULL,
 sequence INTEGER NOT NULL, event_type TEXT NOT NULL, payload_json TEXT NOT NULL, envelope_json TEXT NOT NULL,
 created_at INTEGER NOT NULL,
 UNIQUE(project_id,execution_id,sequence));
CREATE TABLE IF NOT EXISTS outbox(
 operation_id TEXT PRIMARY KEY, project_id TEXT NOT NULL, execution_id TEXT NOT NULL,
 operation_key TEXT NOT NULL, kind TEXT NOT NULL,
 payload_json TEXT NOT NULL, state TEXT NOT NULL,
 external_ref TEXT, created_at INTEGER NOT NULL, updated_at INTEGER NOT NULL,
 UNIQUE(project_id,operation_key));
CREATE INDEX IF NOT EXISTS outbox_state_idx ON outbox(project_id,state,created_at);
CREATE TABLE IF NOT EXISTS review_candidates(
 project_id TEXT NOT NULL, execution_id TEXT NOT NULL PRIMARY KEY,
 attempt_id TEXT NOT NULL, runner_type TEXT NOT NULL, worktree TEXT NOT NULL,
 changed_paths_json TEXT NOT NULL, artifact_digest TEXT NOT NULL,
 candidate_digest TEXT NOT NULL, result_digest TEXT NOT NULL,
 FOREIGN KEY(attempt_id) REFERENCES attempts(attempt_id));
CREATE TABLE IF NOT EXISTS quality_gates(
 project_id TEXT NOT NULL, execution_id TEXT NOT NULL, gate_id TEXT PRIMARY KEY,
 candidate_digest TEXT NOT NULL, status TEXT NOT NULL, gate_digest TEXT NOT NULL,
 report_json TEXT NOT NULL, created_at INTEGER NOT NULL);
CREATE INDEX IF NOT EXISTS quality_gates_eid_idx ON quality_gates(project_id,execution_id,created_at);
CREATE TABLE IF NOT EXISTS acceptance_proofs(
 project_id TEXT NOT NULL, execution_id TEXT PRIMARY KEY, subject_json TEXT NOT NULL,
 signature_json TEXT NOT NULL, accepted_by TEXT NOT NULL, recorded_at INTEGER NOT NULL);


'''


class Store:
    def __init__(self, path: str | Path, project_id: str):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(self.path, isolation_level=None, timeout=15, check_same_thread=False)
        self.db.row_factory = sqlite3.Row
        self.db.execute('PRAGMA journal_mode=WAL')
        self.db.execute('PRAGMA foreign_keys=ON')
        self.db.execute('PRAGMA busy_timeout=15000')
        self.db.execute('PRAGMA synchronous=FULL')
        self.db.executescript(SQL)
        self.project_id = project_id
        found = self.db.execute("SELECT value FROM meta WHERE key='project_id'").fetchone()
        if found and found['value'] != project_id:
            raise Conflict('database belongs to another project')
        self.db.execute("INSERT OR IGNORE INTO meta VALUES('project_id',?)", (project_id,))
        self.db.execute("INSERT OR IGNORE INTO meta VALUES('schema_version','p2.0')")
        if self.db.execute("SELECT value FROM meta WHERE key='schema_version'").fetchone()['value'] != 'p2.0':
            raise Conflict('P1 database requires explicit maef migrate before P2 writes')

    def close(self): self.db.close()

    @contextmanager
    def tx(self):
        self.db.execute('BEGIN IMMEDIATE')
        try:
            yield
            self.db.execute('COMMIT')
        except BaseException:
            self.db.execute('ROLLBACK')
            raise

    def _row(self, execution_id: str):
        return self.db.execute('SELECT * FROM executions WHERE project_id=? AND execution_id=?',
                               (self.project_id, execution_id)).fetchone()

    def get(self, execution_id: str) -> dict:
        row = self._row(execution_id)
        if not row: raise KeyError(execution_id)
        return dict(row)

    def all(self) -> list[dict]:
        return [dict(x) for x in self.db.execute('SELECT * FROM executions WHERE project_id=? ORDER BY task_id', (self.project_id,))]

    def _replay(self, operation: str, idem: str, request: dict):
        d = digest(request)
        old = self.db.execute('SELECT * FROM commands WHERE project_id=? AND operation=? AND idem_key=?',
                              (self.project_id, operation, idem)).fetchone()
        if old:
            if old['request_digest'] != d: raise UnsafeReplay('idempotency key reused with different request')
            return json.loads(old['response_json'])
        return None

    def _record(self, operation: str, idem: str, request: dict, result: dict):
        self.db.execute('INSERT INTO commands VALUES(?,?,?,?,?)',
                        (self.project_id,operation,idem,digest(request),wire(result)))

    def _event(self, execution_id: str, version: int, event_type: str, payload: dict):
        at=timestamp()
        envelope={
            'schema_version':'1.1','event_id':f'EVT-{uuid.uuid4().hex}',
            'project_id':self.project_id,'aggregate':{'type':'task_execution','id':execution_id},
            'sequence':version,'event_type':event_type,
            'occurred_at':time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime(at)),
            'actor':{'kind':'service','principal_id':'coordinator'},
            'correlation_id':execution_id,'causation_id':None,
            'idempotency_key':f'{execution_id}:{version}:{event_type}',
            'expected_previous_sequence':version-1,'payload':payload,
            'command_id':'CMD-'+uuid.uuid4().hex}
        validate(envelope,'event')
        self.db.execute('INSERT INTO events VALUES(?,?,?,?,?,?,?,?)',
                        (envelope['event_id'],self.project_id,execution_id,version,event_type,
                         wire(payload),wire(envelope),at))

    def register(self, task_id: str, definition_digest: str, idem: str | None = None) -> dict:
        eid = 'RUN-' + task_id.removeprefix('TASK-')
        idem = idem or f'register:{task_id}:{definition_digest}'
        request = dict(task_id=task_id, definition_digest=definition_digest)
        with self.tx():
            old = self._replay('register',idem,request)
            if old: return old
            collision = self._row(eid)
            if collision:
                if collision['definition_digest'] != definition_digest:
                    raise Conflict('task definition was altered; require new task ID or governed invalidation')
                raise Conflict('task already registered using different request key')
            self.db.execute('INSERT INTO executions VALUES(?,?,?,?,?,?,?,?,?)',
                            (self.project_id,eid,task_id,definition_digest,1,'planned',0,None,timestamp()))
            self._event(eid,1,'task.registered',request)
            res=dict(execution_id=eid,version=1,state='planned')
            self._record('register',idem,request,res)
            return res

    def transition(self, eid: str, expected: int, target: str, idem: str,
                   *, command: str, allowed: tuple[str,...], payload: dict | None = None) -> dict:
        request = dict(eid=eid,expected=expected,target=target,command=command,payload=payload or {})
        with self.tx():
            old = self._replay(command,idem,request)
            if old: return old
            row = self._row(eid)
            if not row or row['version']!=expected: raise Conflict('task CAS version conflict')
            if row['state'] not in allowed: raise Conflict(f'illegal transition {row["state"]}->{target}')
            ver = expected + 1
            self.db.execute('UPDATE executions SET version=?,state=?,updated_at=? WHERE project_id=? AND execution_id=? AND version=?',
                            (ver,target,timestamp(),self.project_id,eid,expected))
            if self.db.execute('SELECT changes()').fetchone()[0]!=1:raise Conflict('CAS lost')
            self._event(eid,ver,command,payload or {})
            res=dict(execution_id=eid,version=ver,state=target)
            self._record(command,idem,request,res)
            return res

    def claim(self,eid: str,expected: int,owner: str,lease_seconds: int,idem: str) -> dict:
        request=dict(eid=eid,expected=expected,owner=owner,lease_seconds=lease_seconds)
        if lease_seconds < 15: raise ValueError('lease_seconds must be >=15')
        with self.tx():
            old=self._replay('claim',idem,request)
            if old: return old
            row=self._row(eid)
            if not row or row['version']!=expected or row['state']!='ready':
                raise Conflict('cannot claim: state or version changed')
            epoch=row['lease_epoch']+1
            att='ATT-'+uuid.uuid4().hex
            expiry=timestamp()+lease_seconds
            ver=expected+1
            self.db.execute('UPDATE executions SET version=?,state=?,lease_epoch=?,attempt_id=?,updated_at=? WHERE project_id=? AND execution_id=? AND version=?',
                            (ver,'leased',epoch,att,timestamp(),self.project_id,eid,expected))
            if self.db.execute('SELECT changes()').fetchone()[0]!=1:raise Conflict('CAS lost')
            self.db.execute('INSERT INTO attempts VALUES(?,?,?,?,?,?,?,?)',
                            (self.project_id,att,eid,epoch,owner,expiry,'created',None))
            payload=dict(execution_id=eid,attempt_id=att,lease_epoch=epoch)
            self._event(eid,ver,'task.claimed',payload)
            operation_key=f'{self.project_id}:{eid}:runner.start:{epoch}'
            self.db.execute('INSERT INTO outbox VALUES(?,?,?,?,?,?,?,?,?,?)',
                            ('OUT-'+uuid.uuid4().hex,self.project_id,eid,operation_key,'runner.start',wire(payload),'pending',None,timestamp(),timestamp()))
            result=dict(execution_id=eid,version=ver,state='leased',attempt_id=att,lease_epoch=epoch)
            self._record('claim',idem,request,result)
            return result

    def claim_outbox(self) -> dict | None:
        with self.tx():
            item=self.db.execute("SELECT * FROM outbox WHERE project_id=? AND state='pending' ORDER BY created_at,operation_key LIMIT 1",(self.project_id,)).fetchone()
            if not item:return None
            self.db.execute("UPDATE outbox SET state='in_flight',updated_at=? WHERE operation_id=? AND state='pending'",(timestamp(),item['operation_id']))
            if self.db.execute('SELECT changes()').fetchone()[0]!=1:raise Conflict('outbox CAS lost')
            return dict(item)

    def mark_outbox(self,operation_id: str,state: str,external_ref: str|None=None):
        if state not in ('completed','needs_reconciliation'):
            raise ValueError('invalid final outbox status')
        with self.tx():
            self.db.execute("UPDATE outbox SET state=?,external_ref=?,updated_at=? WHERE operation_id=? AND project_id=? AND state='in_flight'",
                            (state,external_ref,timestamp(),operation_id,self.project_id))
            if self.db.execute('SELECT changes()').fetchone()[0]!=1:raise Conflict('outbox not in flight')

    def _check_attempt(self,row,attempt_id,epoch,*,accept_expired=False):
        att=self.db.execute('SELECT * FROM attempts WHERE project_id=? AND attempt_id=?',(self.project_id,attempt_id)).fetchone()
        if not row or not att or row['attempt_id']!=attempt_id or row['lease_epoch']!=epoch or att['epoch']!=epoch:
            raise StaleAttempt('outdated attempt or fencing epoch')
        if not accept_expired and att['expires_at']<=timestamp():
            raise StaleAttempt('expired attempt')
        return att

    def started(self,eid: str,attempt_id: str,epoch: int,expected: int,idem: str):
        request=dict(eid=eid,attempt=attempt_id,epoch=epoch,expected=expected)
        with self.tx():
            old=self._replay('runner.started',idem,request)
            if old:return old
            row=self._row(eid)
            if not row or row['version']!=expected or row['state']!='leased':raise Conflict('not leased at expected version')
            self._check_attempt(row,attempt_id,epoch)
            ver=expected+1
            self.db.execute('UPDATE executions SET version=?,state=?,updated_at=? WHERE project_id=? AND execution_id=?',
                            (ver,'running',timestamp(),self.project_id,eid))
            self.db.execute("UPDATE attempts SET state='running' WHERE attempt_id=?",(attempt_id,))
            self._event(eid,ver,'runner.started',dict(attempt_id=attempt_id,epoch=epoch))
            result=dict(version=ver,state='running')
            self._record('runner.started',idem,request,result)
            return result

    def heartbeat(self,eid: str,att: str,epoch: int,seconds: int):
        with self.tx():
            row=self._row(eid)
            if not row or row['state'] not in ('leased','running'):
                raise StaleAttempt('attempt no longer active')
            found=self._check_attempt(row,att,epoch)
            self.db.execute('UPDATE attempts SET expires_at=? WHERE attempt_id=?',
                            (max(found['expires_at'],timestamp()+seconds),att))

    def finish(self,eid: str,att: str,epoch: int,expected: int,idem: str,result: dict, *, success: bool, candidate: dict | None = None):
        request=dict(eid=eid,attempt=att,epoch=epoch,expected=expected,result=result,success=success,candidate=candidate)
        with self.tx():
            old=self._replay('runner.finished',idem,request)
            if old:return old
            row=self._row(eid)
            if not row or row['version']!=expected or row['state']!='running':raise Conflict('task no longer running')
            self._check_attempt(row,att,epoch)
            new_state='review' if success else 'failed'
            ver=expected+1
            self.db.execute('UPDATE executions SET version=?,state=?,updated_at=? WHERE project_id=? AND execution_id=?',
                            (ver,new_state,timestamp(),self.project_id,eid))
            self.db.execute('UPDATE attempts SET state=?,result_json=? WHERE attempt_id=?',
                            ('succeeded' if success else 'failed',wire(result),att))
            if success and candidate:
                candidate_digest=digest(candidate)
                self.db.execute('INSERT INTO review_candidates VALUES(?,?,?,?,?,?,?,?,?)',
                    (self.project_id,eid,att,candidate['runner_type'],candidate['worktree'],
                     wire(candidate['changed_paths']),candidate['artifact_digest'],candidate_digest,digest(result)))
            self._event(eid,ver,'runner.finished',dict(attempt_id=att,outcome=new_state,result=result))
            response=dict(version=ver,state=new_state)
            self._record('runner.finished',idem,request,response)
            return response

    @staticmethod
    def migrate(path: str | Path, project_id: str) -> str:
        """Explicit additive P1->P2 migration with SQLite backup; never implicit."""
        import shutil
        path=Path(path)
        if not path.exists():raise Conflict('migration DB does not exist')
        backup=path.with_suffix('.pre-p2.bak')
        if backup.exists():raise Conflict('backup already exists; refuse overwrite')
        db=sqlite3.connect(path,isolation_level=None,timeout=15)
        try:
            row=db.execute("SELECT value FROM meta WHERE key='project_id'").fetchone()
            version=db.execute("SELECT value FROM meta WHERE key='schema_version'").fetchone()
            if not row or row[0]!=project_id or not version or version[0]!='p1.1':
                raise Conflict('only P1 database of same project may be migrated')
            dest=sqlite3.connect(backup)
            try:db.backup(dest)
            finally:dest.close()
            db.executescript(SQL)
            db.execute('BEGIN IMMEDIATE')
            try:
                db.execute("UPDATE meta SET value='p2.0' WHERE key='schema_version' AND value='p1.1'")
                db.execute('COMMIT')
            except BaseException:
                db.execute('ROLLBACK');raise
            return str(backup)
        finally:db.close()

    def candidate(self,eid:str) -> dict|None:
        row=self.db.execute('SELECT * FROM review_candidates WHERE project_id=? AND execution_id=?',(self.project_id,eid)).fetchone()
        return dict(row) if row else None

    def latest_gate(self,eid:str) -> dict|None:
        row=self.db.execute('SELECT * FROM quality_gates WHERE project_id=? AND execution_id=? ORDER BY created_at DESC, rowid DESC LIMIT 1',(self.project_id,eid)).fetchone()
        return dict(row) if row else None

    def record_gate(self,eid:str,report:dict)->dict:
        with self.tx():
            row=self._row(eid)
            candidate=self.db.execute('SELECT * FROM review_candidates WHERE project_id=? AND execution_id=?',(self.project_id,eid)).fetchone()
            if not row or row['state']!='review' or not candidate or candidate['candidate_digest']!=report['candidate_digest']:
                raise Conflict('gate must target exact active review candidate')
            gate_digest=digest(report)
            existing=self.db.execute('SELECT * FROM quality_gates WHERE project_id=? AND execution_id=? AND gate_digest=?',(self.project_id,eid,gate_digest)).fetchone()
            if existing:return {'gate_id':existing['gate_id'],'status':existing['status'],'gate_digest':gate_digest}
            gate_id='GATE-'+uuid.uuid4().hex
            self.db.execute('INSERT INTO quality_gates VALUES(?,?,?,?,?,?,?,?)',
                    (self.project_id,eid,gate_id,candidate['candidate_digest'],report['status'],gate_digest,wire(report),timestamp()))
            version=row['version']+1
            self.db.execute('UPDATE executions SET version=?,updated_at=? WHERE project_id=? AND execution_id=?',
                            (version,timestamp(),self.project_id,eid))
            self._event(eid,version,'quality.gate_checked',{'gate_id':gate_id,'status':report['status'],'gate_digest':gate_digest})
            return {'gate_id':gate_id,'status':report['status'],'gate_digest':gate_digest,'version':version}

    def complete(self,eid:str,expected:int,subject:dict,signature:dict,trust_file:str|Path|None,idem:str)->dict:
        # Authorization is checked INSIDE the state transition API, not merely
        # in CLI / QualityGate wrappers. Never accept an unverified reviewer ID.
        from .governance import TrustStore
        reviewer_key_id=TrustStore(trust_file,project_root=self.path.resolve().parents[2]).verify(subject,signature,project_id=self.project_id,operation='accept_task')
        request={'execution_id':eid,'expected':expected,'subject':subject,'reviewer_key_id':reviewer_key_id}
        with self.tx():
            old=self._replay('task.accepted',idem,request)
            if old:return old
            row=self._row(eid)
            if not row or row['state']!='review' or row['version']!=expected:
                raise Conflict('task cannot be accepted: state/CAS conflict')
            candidate=self.db.execute('SELECT * FROM review_candidates WHERE project_id=? AND execution_id=?',(self.project_id,eid)).fetchone()
            gate=self.db.execute('SELECT * FROM quality_gates WHERE project_id=? AND execution_id=? ORDER BY created_at DESC, rowid DESC LIMIT 1',(self.project_id,eid)).fetchone()
            if not candidate or not gate or gate['status']!='passed' or gate['candidate_digest']!=candidate['candidate_digest']:
                raise Conflict('valid passing independent gate required')
            if subject['candidate_digest']!=candidate['candidate_digest'] or subject['gate_digest']!=gate['gate_digest'] or subject['definition_digest']!=row['definition_digest'] or subject['attempt_id']!=row['attempt_id']:
                raise Conflict('acceptance signature is bound to stale execution')
            ver=expected+1
            self.db.execute("UPDATE executions SET version=?,state='completed',updated_at=? WHERE project_id=? AND execution_id=? AND version=?",(ver,timestamp(),self.project_id,eid,expected))
            if self.db.execute('SELECT changes()').fetchone()[0]!=1:raise Conflict('task acceptance CAS lost')
            self.db.execute('INSERT INTO acceptance_proofs VALUES(?,?,?,?,?,?)',
                            (self.project_id,eid,wire(subject),wire(signature),reviewer_key_id,timestamp()))
            self._event(eid,ver,'task.accepted',{'reviewer_key_id':reviewer_key_id,'acceptance_digest':digest(subject),'integration_commit':subject['integration_commit']})
            result={'execution_id':eid,'state':'completed','version':ver,'integration_commit':subject['integration_commit']}
            self._record('task.accepted',idem,request,result)
            return result

    def acceptance(self,eid:str) -> dict|None:
        row=self.db.execute('SELECT * FROM acceptance_proofs WHERE project_id=? AND execution_id=?',(self.project_id,eid)).fetchone()
        if not row:return None
        item=dict(row)
        item['subject']=json.loads(item.pop('subject_json'))
        item['signature']=json.loads(item.pop('signature_json'))
        return item

    def reconcile_unknown(self) -> int:
        """Fail closed: unknown external side effects are never re-dispatched automatically."""
        with self.tx():
            candidates=self.db.execute("SELECT * FROM outbox WHERE project_id=? AND state='in_flight'",(self.project_id,)).fetchall()
            for op in candidates:
                self.db.execute("UPDATE outbox SET state='needs_reconciliation',updated_at=? WHERE operation_id=?",(timestamp(),op['operation_id']))
                row=self._row(op['execution_id'])
                if row and row['state'] in ('leased','running'):
                    ver=row['version']+1
                    self.db.execute("UPDATE executions SET version=?,state='needs_reconciliation',updated_at=? WHERE project_id=? AND execution_id=?",(ver,timestamp(),self.project_id,op['execution_id']))
                    self._event(op['execution_id'],ver,'runner.unknown_after_restart',{'operation_key':op['operation_key']})
            return len(candidates)

    def events_for(self,eid: str) -> list[dict]:
        return [json.loads(r['envelope_json']) for r in self.db.execute('SELECT envelope_json FROM events WHERE project_id=? AND execution_id=? ORDER BY sequence', (self.project_id,eid))]

    def outbox(self) -> list[dict]:
        return [dict(r) for r in self.db.execute('SELECT * FROM outbox WHERE project_id=? ORDER BY created_at,operation_key',(self.project_id,))]

    def mark_ambiguous(self,eid:str,att:str,epoch:int,reason:str):
        with self.tx():
            row=self._row(eid)
            if not row or row['attempt_id']!=att or row['lease_epoch']!=epoch:return
            if row['state'] not in ('leased','running'):return
            ver=row['version']+1
            self.db.execute("UPDATE executions SET version=?,state='needs_reconciliation',updated_at=? WHERE project_id=? AND execution_id=?",(ver,timestamp(),self.project_id,eid))
            self.db.execute("UPDATE attempts SET state='needs_reconciliation' WHERE attempt_id=?",(att,))
            self._event(eid,ver,'runner.ambiguous',{'attempt_id':att,'reason':reason[:500]})

    def snapshot(self,eid:str) -> dict:
        row=self.get(eid)
        at=time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime(row['updated_at']))
        obj={'schema_version':'1.1','project_id':self.project_id,
             'execution_id':eid,'task_id':row['task_id'],
             'task_definition_digest':row['definition_digest'],
             'state':row['state'],'aggregate_version':row['version'],
             'lease_epoch':row['lease_epoch'],'current_attempt_id':row['attempt_id'],
             'started_at':None,'updated_at':at}
        validate(obj,'task-execution')
        return obj

    def outbox_envelopes(self) -> list[dict]:
        items=[]
        for row in self.outbox():
            obj={'schema_version':'1.1','outbox_id':row['operation_id'],
                 'project_id':row['project_id'],'operation_key':row['operation_key'],
                 'operation_type':row['kind'],'state':row['state'],
                 'payload':json.loads(row['payload_json']),'external_ref':row['external_ref'],
                 'created_at':time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime(row['created_at']))}
            validate(obj,'outbox')
            items.append(obj)
        return items
