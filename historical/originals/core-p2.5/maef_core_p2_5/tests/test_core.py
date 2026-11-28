from __future__ import annotations
import copy
import json
import shutil
import sqlite3
import subprocess
from concurrent.futures import ThreadPoolExecutor
import pytest
import yaml
from maef.project import load_project,ProjectError,safe_path
from maef.coordinator import Coordinator
from maef.store import Store,Conflict,StaleAttempt,UnsafeReplay
from maef.runners import FakeRunner,CodexCLIRunner,GitWorkspace,RunnerFailure


def make_ready(root):
    p=load_project(root)
    c=Coordinator(p,runner=FakeRunner())
    c.sync();c.plan()
    return c


def test_project_load_and_schema(project_root):
    p=load_project(project_root)
    assert p.id=='p1-project'
    assert p.validate_tasks()['TASK-016']['definition']['kind']=='analysis'


def test_lock_mismatch_fail_closed(project_root):
    path=project_root/'.multiagent'/'framework.lock.yaml'
    data=yaml.safe_load(path.read_text());data['framework']['commit']='a'*40
    path.write_text(yaml.safe_dump(data))
    with pytest.raises(ProjectError,match='pin mismatch'):load_project(project_root)


def test_path_escape(project_root):
    with pytest.raises(ProjectError):safe_path(project_root,'../../secret')
    (project_root/'.multiagent'/'escape').symlink_to(project_root.parent,target_is_directory=True)
    with pytest.raises(ProjectError):safe_path(project_root,'.multiagent/escape/secret')


def test_static_task_digest_guard(project_root):
    p=project_root/'work-items/tasks/TASK-016.yaml'
    obj=yaml.safe_load(p.read_text());obj['definition']['objective']='mutated'
    p.write_text(yaml.safe_dump(obj))
    with pytest.raises(ProjectError,match='digest mismatch'):load_project(project_root)


def test_coordinator_offline_end_to_end(project_root):
    c=make_ready(project_root)
    assert c.store.get('RUN-016')['state']=='ready'
    claim=c.schedule()[0]
    assert claim['state']=='leased'
    assert len(c.store.outbox())==1
    out=c.dispatch_once()
    assert out['state']=='review'
    assert out['result']['outcome']=='completed'
    assert c.store.get('RUN-016')['state']=='review'
    assert [e['sequence'] for e in c.store.events_for('RUN-016')]==[1,2,3,4,5]
    assert c.store.outbox()[0]['state']=='completed'
    c.close()
    c2=Coordinator(load_project(project_root))
    assert c2.store.get('RUN-016')['state']=='review'
    assert c2.plan()==[]
    c2.close()


def test_fake_runner_is_not_delivery_approval(project_root):
    t=project_root/'work-items/tasks/TASK-016.yaml'
    obj=yaml.safe_load(t.read_text());obj['definition']['kind']='development'
    obj['definition']['requirement_refs']=[{'ref':'REQ-003@r2','content_digest':'sha256:'+'b'*64}]
    obj['definition']['baseline_id']='BL-demo-v1.1'
    from maef.contracts import digest
    obj['definition_digest']=digest(obj['definition'])
    t.write_text(yaml.safe_dump(obj,sort_keys=False))
    c=Coordinator(load_project(project_root))
    c.sync()
    assert c.plan()==[]
    assert c.store.get('RUN-016')['state']=='planned'
    c.close()


def test_concurrent_claim_single_winner(project_root):
    c=make_ready(project_root);db=c.store.path;c.close()
    def claim_one(label):
        s=Store(db,'p1-project')
        try:return s.claim('RUN-016',2,label,900,'key:'+label)
        finally:s.close()
    with ThreadPoolExecutor(max_workers=2) as ex:
        fut=[ex.submit(claim_one, n) for n in ('a','b')]
        outcomes=[]
        for f in fut:
            try:outcomes.append(f.result())
            except Conflict:outcomes.append(None)
    assert len([o for o in outcomes if o])==1
    s=Store(db,'p1-project')
    assert s.get('RUN-016')['lease_epoch']==1
    assert len(s.outbox())==1;s.close()


def test_dedup_and_reused_key(project_root):
    c=make_ready(project_root)
    s=c.store
    a=s.claim('RUN-016',2,'worker',900,'same')
    assert s.claim('RUN-016',2,'worker',900,'same')==a
    with pytest.raises(UnsafeReplay):s.claim('RUN-016',2,'different',900,'same')
    assert len(s.outbox())==1
    c.close()


def test_expired_stale_epoch_denied(project_root):
    c=make_ready(project_root);s=c.store
    a=s.claim('RUN-016',2,'worker',900,'claim')
    started=s.started('RUN-016',a['attempt_id'],a['lease_epoch'],3,'started')
    with pytest.raises(StaleAttempt):s.finish('RUN-016',a['attempt_id'],999,started['version'],'finish',{},success=True)
    assert s.get('RUN-016')['state']=='running'
    c.close()


def test_restart_unknown_outbox_never_replayed(project_root):
    c=make_ready(project_root)
    c.schedule()
    op=c.store.claim_outbox();assert op
    c.close()
    c2=Coordinator(load_project(project_root))
    assert c2.store.reconcile_unknown()==1
    assert c2.store.outbox()[0]['state']=='needs_reconciliation'
    assert c2.store.get('RUN-016')['state']=='needs_reconciliation'
    assert c2.store.claim_outbox() is None
    c2.close()


def test_project_db_isolation(project_root,tmp_path):
    c=make_ready(project_root);db=c.store.path;c.close()
    with pytest.raises(Conflict):Store(db,'another-project')


def test_cli_tick(project_root):
    proc=subprocess.run(['python','-m','maef','--project',str(project_root),'tick','--runner','fake'],
        cwd=__import__('pathlib').Path(__file__).resolve().parents[1],capture_output=True,text=True)
    assert proc.returncode==0,proc.stderr
    data=json.loads(proc.stdout)
    assert data['dispatched']['state']=='review'


def test_codex_cli_adapter_mock_and_worktree(project_root,tmp_path):
    from maef.contracts import digest
    mock=tmp_path/'mock_codex'
    mock.write_text('''#!/usr/bin/env python3
import sys,json,pathlib
args=sys.argv[1:]
if args==['--version']:
 print('codex-test 1.0');exit(0)
if args==['exec','--help']:
 print('--output-schema --output-last-message --sandbox');exit(0)
where=pathlib.Path(args[args.index('--output-last-message')+1])
where.write_text(json.dumps({'outcome':'completed','summary':'mock execution','artifacts':[],
'evidence_refs':[],'proposals':[],'unresolved_questions':[]}))
''')
    mock.chmod(0o755)
    p=load_project(project_root)
    runner=CodexCLIRunner(str(mock))
    assert runner.probe()['cli_flags_verified']
    c=Coordinator(p,runner=runner)
    c.sync();c.plan();c.schedule()
    out=c.dispatch_once()
    assert out['state']=='review',out
    assert out['worktree'].endswith(out['attempt_id'])
    assert __import__('pathlib').Path(out['worktree']).exists()
    c.close()


def test_codex_failure_fails_closed(project_root,tmp_path):
    mock=tmp_path/'broken_codex'
    mock.write_text('''#!/usr/bin/env python3
import sys
if '--version' in sys.argv:print('1.0');exit(0)
if '--help' in sys.argv:print('--output-schema --output-last-message --sandbox');exit(0)
exit(99)
''')
    mock.chmod(0o755)
    c=Coordinator(load_project(project_root),runner=CodexCLIRunner(str(mock)))
    c.sync();c.plan();c.schedule()
    out=c.dispatch_once()
    assert out['state']=='needs_reconciliation'
    assert c.store.get('RUN-016')['state']=='needs_reconciliation'
    assert c.store.outbox()[0]['state']=='needs_reconciliation'
    c.close()


def test_event_and_outbox_v1_1_schema(project_root):
    from maef.contracts import validate
    c=make_ready(project_root)
    c.schedule()
    for envelope in c.store.events_for('RUN-016'):
        validate(envelope,'event')
        assert envelope['sequence']==envelope['expected_previous_sequence']+1
    for envelope in c.store.outbox_envelopes():
        validate(envelope,'outbox')
    validate(c.store.snapshot('RUN-016'),'task-execution')
    c.close()


def test_parallel_dispatch_two_tasks(project_root):
    from maef.contracts import digest
    source=project_root/'work-items/tasks/TASK-016.yaml'
    obj=yaml.safe_load(source.read_text());obj['id']='TASK-017'
    obj['definition']['title']='Independent task'
    obj['definition_digest']=digest(obj['definition'])
    (source.parent/'TASK-017.yaml').write_text(yaml.safe_dump(obj,sort_keys=False))
    c=make_ready(project_root)
    assert len(c.schedule(max_tasks=2))==2
    results=c.dispatch_batch(max_workers=2)
    assert len(results)==2
    assert {r['task_id'] for r in results}=={'TASK-016','TASK-017'}
    assert all(r['state']=='review' for r in results)
    c.close()


def test_changed_paths_detected_and_denied(project_root):
    from maef.runners import assert_changed_paths
    p=load_project(project_root)
    w=GitWorkspace(p).create('ATT-test-scope',p.validate_tasks()['TASK-016']['definition']['source_commit'])
    (w/'src/base.py').write_text('STATUS = 2\n')
    paths=GitWorkspace.changed_paths(w)
    assert 'src/base.py' in paths
    assert_changed_paths(paths,['src/**'],['requirements/**'])
    with pytest.raises(RunnerFailure,match='outside contract scope'):
        assert_changed_paths(paths,['tests/**'],['requirements/**'])


def test_runtime_db_must_be_git_ignored(project_root):
    (project_root/'.gitignore').write_text('not-the-runtime/\n')
    with pytest.raises(ProjectError,match='git-ignored'):
        load_project(project_root)
