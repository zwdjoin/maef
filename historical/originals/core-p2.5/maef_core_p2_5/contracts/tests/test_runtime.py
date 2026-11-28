from pathlib import Path
import sqlite3,time
import pytest
from runtime.reference_store import ReferenceStore,Conflict,KeyReuse,StaleLease

def test_competing_coordinators_and_atomic_event_outbox(tmp_path):
 path=tmp_path/'project.db';a=ReferenceStore(path);b=ReferenceStore(path)
 r=a.command('proj','task_execution','RUN-001',0,'task_execution.ready','idem1',{'x':1},'ready',{'type':'git.branch','key':'branch:1','payload':{'branch':'demo'}})
 assert r['aggregate_version']==1
 with pytest.raises(Conflict):b.command('proj','task_execution','RUN-001',0,'task_execution.block','idem2',{'x':1},'blocked')
 assert a.con.execute('SELECT COUNT(*) FROM events').fetchone()[0]==1
 assert a.con.execute('SELECT COUNT(*) FROM outbox').fetchone()[0]==1
 assert b.current('proj','task_execution','RUN-001')[1]=='ready'
 a.close();b.close()

def test_idempotency_replay_and_payload_mismatch(tmp_path):
 db=ReferenceStore(tmp_path/'project.db')
 args=('proj','task_execution','RUN-001',0,'task_execution.ready','idem1',{'x':1},'ready')
 assert db.command(*args)==db.command(*args)
 with pytest.raises(KeyReuse):db.command('proj','task_execution','RUN-001',0,'task_execution.ready','idem1',{'x':2},'ready')
 assert db.con.execute('SELECT COUNT(*) FROM command_dedup').fetchone()[0]==1
 assert db.con.execute('SELECT COUNT(*) FROM events').fetchone()[0]==1
 db.close()

def test_old_agent_is_fenced_even_after_reclaim(tmp_path):
 db=ReferenceStore(tmp_path/'project.db');db.command('proj','task_execution','RUN-001',0,'task_execution.ready','ready',{},'ready')
 lease1=db.claim_attempt('proj','RUN-001',1,'ATT-001','agent-a',int(time.time())+300,'claim-a')
 assert lease1['lease_epoch']==1
 # Authorized reconciliation operation after external inspection (not done by an LLM).
 db.command('proj','task_execution','RUN-001',2,'task_execution.reconcile','reconcile',{},'needs_reconciliation')
 lease2=db.claim_attempt('proj','RUN-001',3,'ATT-002','agent-b',int(time.time())+300,'claim-b')
 assert lease2['lease_epoch']==2
 with pytest.raises(StaleLease):db.accept_attempt_result('proj','RUN-001','ATT-001',1,2,'late-old',{'ok':True})
 r=db.accept_attempt_result('proj','RUN-001','ATT-002',2,4,'new-ok',{'ok':True})
 assert r['state']=='review'  # agent result is NOT automated delivery acceptance
 assert db.con.execute('SELECT COUNT(*) FROM events').fetchone()[0]==5
 db.close()

def test_outbox_replayed_after_restart_and_no_duplicate_intent(tmp_path):
 path=tmp_path/'project.db';db=ReferenceStore(path)
 db.command('proj','task_execution','RUN-001',0,'task_execution.ready','ready',{},'ready',{'type':'git.pull_request','key':'pr-operation-01','payload':{'branch':'a'}})
 assert len(db.pending_outbox('proj'))==1
 db.close()
 other=ReferenceStore(path)
 assert len(other.pending_outbox('proj'))==1
 assert other.command('proj','task_execution','RUN-001',0,'task_execution.ready','ready',{},'ready',{'type':'git.pull_request','key':'pr-operation-01','payload':{'branch':'a'}})['aggregate_version']==1
 assert len(other.pending_outbox('proj'))==1
 other.close()

def test_expired_lease_rejected(tmp_path):
 db=ReferenceStore(tmp_path/'project.db');db.command('proj','task_execution','RUN-001',0,'task_execution.ready','ready',{},'ready')
 # A future lease is granted and then time is advanced by mutating DB for deterministic test.
 lease=db.claim_attempt('proj','RUN-001',1,'ATT-001','agent-a',int(time.time())+300,'claim-a')
 db.con.execute('UPDATE agent_attempts SET lease_expires_at=? WHERE attempt_id=?',(int(time.time())-1,'ATT-001'))
 with pytest.raises(StaleLease):db.accept_attempt_result('proj','RUN-001','ATT-001',lease['lease_epoch'],2,'expired',{})
 db.close()
