"""P2 full delivery-loop tests using genuine Git, Ed25519 and subprocess tests.

No API credentials / real Codex needed. A tiny local deterministic patch runner is
used only to exercise the control plane and does NOT attest to real Codex execution.
"""
from __future__ import annotations
import base64,copy,json,shutil,subprocess,sys
from pathlib import Path
import pytest,yaml
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives import serialization
from maef.contracts import digest
from maef.project import load_project,ProjectError
from maef.governance import make_signature,AuthorizationError,ApprovalVerifier
from maef.coordinator import Coordinator
from maef.quality import QualityGate
from maef.runners import RunOutput,FakeRunner
from maef.store import Store,Conflict

ROOT=Path(__file__).resolve().parents[1]

def git(root,*args):
    return subprocess.run(['git','-C',str(root),*args],capture_output=True,text=True,check=True).stdout.strip()

def commit(root,message):
    git(root,'add','.');git(root,'-c','user.email=p2@invalid.example','-c','user.name=MAEF Test','commit','-qm',message)
    return git(root,'rev-parse','HEAD')

def put(path,obj):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(yaml.safe_dump(obj,allow_unicode=True,sort_keys=False))


def fixture_project(tmp_path):
    root=tmp_path/'project'
    subprocess.run([sys.executable,str(ROOT/'scripts/create_discovery_demo.py'),str(root),'--project-id','p2-project'],check=True,capture_output=True)
    (root/'tests/test_sample.py').write_text('from src.sample import f\ndef test_increment():\n    assert f(2)==3\n')
    private1=Ed25519PrivateKey.generate();private2=Ed25519PrivateKey.generate()
    keys={'approver':private1,'reviewer':private2}
    def sign(obj,key_id):
        key=keys[key_id]
        return {'schema_version':'p2','key_id':key_id,'subject_digest':digest(obj),
                'signature':base64.b64encode(key.sign(json.dumps(obj,sort_keys=True,ensure_ascii=False,separators=(',',':'),allow_nan=False).encode())).decode()}
    trust={'schema_version':'p2','keys':{},'quality_commands':{'p2-project':[sys.executable,'-m','pytest','-q','-p','no:cacheprovider']}}
    for ident,key in keys.items():
        trust['keys'][ident]={'enabled':True,'principal_id':f'{ident}-person','projects':['p2-project'],
                             'operations':['approve_requirement','seal_baseline','authorize_task'] if ident=='approver' else ['accept_task'],
                             'public_key':base64.b64encode(key.public_key().public_bytes(serialization.Encoding.Raw,serialization.PublicFormat.Raw)).decode()}
    trust_path=tmp_path/'operator-trust.json';trust_path.write_text(json.dumps(trust))
    sample=ROOT/'examples/v1_1_demo_reference'
    req=yaml.safe_load((sample/'requirements/revisions/REQ-003/r2.yaml').read_text())
    req['project_id']='p2-project';req['content_digest']=digest(req['content'])
    dec=yaml.safe_load((sample/'requirements/decisions/DEC-012.yaml').read_text())
    dec['project_id']='p2-project';dec['subject_digest']=req['content_digest'];dec['actor']['principal_id']='approver-person'
    dec['scope']['project_id']='p2-project'
    put(root/'requirements/revisions/REQ-003/r2.yaml',req)
    put(root/'requirements/decisions/DEC-012.yaml',dec)
    attest=root/'.multiagent/attestations';attest.mkdir(exist_ok=True)
    (attest/'DEC-012.json').write_text(json.dumps(sign(dec,'approver')))
    req_commit=commit(root,'add approved requirement and verified signature')
    baseline=yaml.safe_load((sample/'requirements/baselines/BL-demo-v1.1.yaml').read_text())
    baseline['project_id']='p2-project';baseline['manifest']['requirement_source_commit']=req_commit
    baseline['manifest']['requirements'][0]['content_digest']=req['content_digest']
    baseline['manifest_digest']=digest(baseline['manifest'])
    dec2=yaml.safe_load((sample/'requirements/decisions/DEC-014.yaml').read_text())
    dec2['project_id']='p2-project';dec2['subject_digest']=baseline['manifest_digest'];dec2['actor']['principal_id']='approver-person'
    dec2['scope']['project_id']='p2-project'
    put(root/'requirements/baselines/BL-demo-v1.1.yaml',baseline)
    put(root/'requirements/decisions/DEC-014.yaml',dec2)
    (attest/'DEC-014.json').write_text(json.dumps(sign(dec2,'approver')))
    source_commit=commit(root,'seal baseline')
    task={'schema_version':'1.1','project_id':'p2-project','id':'TASK-201',
          'definition':{'kind':'development','title':'Implement recovery sample',
             'objective':'Add a harmless helper while keeping tests green',
             'requirement_refs':[{'ref':'REQ-003@r2','content_digest':req['content_digest']}],
             'bug_refs':[],'baseline_id':'BL-demo-v1.1','depends_on':[],
             'owner_module':'core','expected_outputs':['source_changes','test_results'],
             'source_commit':source_commit},'created_at':'2026-10-20T08:00:00Z'}
    task['definition_digest']=digest(task['definition'])
    put(root/'work-items/tasks/TASK-201.yaml',task)
    task_subject={'schema_version':'p2','project_id':'p2-project','task_id':'TASK-201','definition_digest':task['definition_digest']}
    (attest/'TASK-201.json').write_text(json.dumps(sign(task_subject,'approver')))
    (root/'tests/test_sample.py').write_text('from src.sample import f\ndef test_increment():\n    assert f(2)==3\n')
    commit(root,'development task and quality test')
    return root,trust_path,sign

class PatchRunner:
    def run(self,contract,workdir,timeout=120):
        target=workdir/'src/sample.py'
        target.write_text(target.read_text()+'\n# reviewed P2 implementation\n')
        return RunOutput({'outcome':'completed','summary':'local deterministic patch runner',
                          'artifacts':['src/sample.py'],'evidence_refs':[],
                          'proposals':[],'unresolved_questions':[]},external_ref='test-only')

def start(root,trust,runner=None):
    c=Coordinator(load_project(root),runner=runner or PatchRunner(),trust_file=trust)
    c.sync();c.plan();row=c.store.get('RUN-201')
    assert row['state']=='ready'
    c.store.claim('RUN-201',row['version'],'test-worker',900,'claim:p2')
    result=c.dispatch_once()
    assert result['state']=='review',result
    return c,result


def test_trusted_requirement_and_baseline(tmp_path):
    root,trust,_=fixture_project(tmp_path)
    v=ApprovalVerifier(load_project(root),trust)
    value=v.verify_task(load_project(root).validate_tasks()['TASK-201'])
    assert value['baseline_id']=='BL-demo-v1.1'
    assert value['approved_refs']==['REQ-003@r2']


def test_delivery_without_trust_fails_closed(tmp_path):
    root,trust,_=fixture_project(tmp_path)
    c=Coordinator(load_project(root))
    c.sync();assert not any(r['execution_id']=='RUN-201' for r in c.plan())
    assert c.store.get('RUN-201')['state']=='planned'
    c.close()


def test_fake_runner_cannot_complete(tmp_path):
    root,trust,_=fixture_project(tmp_path)
    c,result=start(root,trust,FakeRunner())
    with pytest.raises(ProjectError,match='fake runner'):
        QualityGate(c.project,c.store,trust).run('RUN-201')
    c.close()


def test_full_p2_signed_approval_quality_integration_acceptance(tmp_path):
    root,trust,sign=fixture_project(tmp_path)
    c,out=start(root,trust)
    gate=QualityGate(c.project,c.store,trust)
    report=gate.run('RUN-201')
    assert report['status']=='passed'
    src_worktree=Path(out['worktree'])/'src/sample.py'
    shutil.copyfile(src_worktree,root/'src/sample.py')
    integration_commit=commit(root,'integrate reviewed implementation')
    subject=gate.acceptance_subject('RUN-201',integration_commit)
    signature=tmp_path/'acceptance.json';signature.write_text(json.dumps(sign(subject,'reviewer')))
    accepted=gate.accept('RUN-201',integration_commit,signature)
    assert accepted['state']=='completed'
    assert c.store.get('RUN-201')['state']=='completed'
    assert c.store.events_for('RUN-201')[-1]['event_type']=='task.accepted'
    assert c.store.latest_gate('RUN-201')['status']=='passed'
    assert c.store.acceptance('RUN-201')['signature']['key_id']=='reviewer'
    assert c.plan()==[]
    c.close()
    reopened=Coordinator(load_project(root),trust_file=trust)
    assert reopened.store.get('RUN-201')['state']=='completed'
    reopened.close()


def test_modified_requirement_denies_start(tmp_path):
    root,trust,_=fixture_project(tmp_path)
    path=root/'requirements/revisions/REQ-003/r2.yaml'
    req=yaml.safe_load(path.read_text());req['content']['statement']='new unapproved scope'
    req['content_digest']=digest(req['content']);put(path,req)
    p=load_project(root)
    with pytest.raises(AuthorizationError): ApprovalVerifier(p,trust).verify_task(p.validate_tasks()['TASK-201'])


def test_forged_signer_and_bad_policy(tmp_path):
    root,trust,_=fixture_project(tmp_path)
    path=root/'.multiagent/attestations/DEC-012.json'
    envelope=json.loads(path.read_text());envelope['signature']='AAAA';path.write_text(json.dumps(envelope))
    p=load_project(root)
    with pytest.raises(AuthorizationError): ApprovalVerifier(p,trust).verify_task(p.validate_tasks()['TASK-201'])


def test_quality_fails_and_cannot_accept(tmp_path):
    root,trust,_=fixture_project(tmp_path)
    c,out=start(root,trust)
    config=json.loads(trust.read_text());config['quality_commands']['p2-project']=[sys.executable,'-c','raise SystemExit(1)']
    trust.write_text(json.dumps(config))
    gate=QualityGate(c.project,c.store,trust)
    assert gate.run('RUN-201')['status']=='failed'
    commit_id=git(root,'rev-parse','HEAD')
    with pytest.raises(AuthorizationError):gate.acceptance_subject('RUN-201',commit_id)
    c.close()


def test_mutated_worktree_fails_integrity(tmp_path):
    root,trust,_=fixture_project(tmp_path)
    c,out=start(root,trust)
    (Path(out['worktree'])/'src/sample.py').write_text('tampered')
    with pytest.raises(ProjectError,match='artifacts changed'):
        QualityGate(c.project,c.store,trust).run('RUN-201')
    c.close()


def test_wrong_integration_and_signer_denied(tmp_path):
    root,trust,sign=fixture_project(tmp_path)
    c,out=start(root,trust)
    gate=QualityGate(c.project,c.store,trust)
    assert gate.run('RUN-201')['status']=='passed'
    with pytest.raises(AuthorizationError,match='differs'):
        gate.acceptance_subject('RUN-201',git(root,'rev-parse','HEAD'))
    shutil.copyfile(Path(out['worktree'])/'src/sample.py',root/'src/sample.py')
    merge=commit(root,'integrate')
    subject=gate.acceptance_subject('RUN-201',merge)
    badsig=tmp_path/'bad.json';badsig.write_text(json.dumps(sign(subject,'approver')))
    with pytest.raises(AuthorizationError,match='operation not authorized'):
        gate.accept('RUN-201',merge,badsig)
    assert c.store.get('RUN-201')['state']=='review'
    c.close()


def test_concurrent_accept_cas_one_winner(tmp_path):
    root,trust,sign=fixture_project(tmp_path)
    c,out=start(root,trust)
    gate=QualityGate(c.project,c.store,trust)
    gate.run('RUN-201')
    shutil.copyfile(Path(out['worktree'])/'src/sample.py',root/'src/sample.py')
    merge=commit(root,'merge')
    subject=gate.acceptance_subject('RUN-201',merge)
    from concurrent.futures import ThreadPoolExecutor
    def complete(label):
        s=Store(c.store.path,'p2-project')
        try:return s.complete('RUN-201',c.store.get('RUN-201')['version'],subject,sign(subject,'reviewer'),trust,'accept:'+label)
        finally:s.close()
    with ThreadPoolExecutor(max_workers=2) as pool:
        fs=[pool.submit(complete,label) for label in ('reviewer','reviewer2')]
        outcomes=[]
        for f in fs:
            try:outcomes.append(f.result())
            except Conflict:outcomes.append(None)
    assert len([x for x in outcomes if x])==1
    c.close()


def test_migration_from_p1_has_backup(tmp_path):
    root,_,_=fixture_project(tmp_path)
    path=root/'.multiagent/runtime/old.sqlite3'
    s=Store(path,'p2-project');s.close()
    import sqlite3
    db=sqlite3.connect(path);db.execute("UPDATE meta SET value='p1.1' WHERE key='schema_version'");db.commit();db.close()
    with pytest.raises(Conflict,match='requires explicit'):
        Store(path,'p2-project')
    backup=Store.migrate(path,'p2-project')
    assert Path(backup).exists()
    s=Store(path,'p2-project');s.close()
    with pytest.raises(Conflict):Store.migrate(path,'p2-project')


def test_unsigned_mutated_task_denied(tmp_path):
    root,trust,_=fixture_project(tmp_path)
    path=root/'work-items/tasks/TASK-201.yaml'
    task=yaml.safe_load(path.read_text())
    task['definition']['objective']='new scope without fresh authorization'
    task['definition_digest']=digest(task['definition'])
    put(path,task)
    p=load_project(root)
    with pytest.raises(AuthorizationError,match='signature digest'):
        ApprovalVerifier(p,trust).verify_task(p.validate_tasks()['TASK-201'])


def test_trust_store_inside_project_denied(tmp_path):
    root,trust,_=fixture_project(tmp_path)
    unsafe=root/'.multiagent/unsafe-trust.json'
    unsafe.write_text(trust.read_text())
    with pytest.raises(AuthorizationError,match='outside'):
        ApprovalVerifier(load_project(root),unsafe)


def test_policy_change_invalidates_old_gate(tmp_path):
    root,trust,_=fixture_project(tmp_path)
    c,out=start(root,trust)
    q=QualityGate(c.project,c.store,trust)
    assert q.run('RUN-201')['status']=='passed'
    settings=json.loads(trust.read_text())
    settings['quality_commands']['p2-project']=[sys.executable,'-c','print(1)']
    trust.write_text(json.dumps(settings))
    shutil.copyfile(Path(out['worktree'])/'src/sample.py',root/'src/sample.py')
    integration=commit(root,'merge')
    with pytest.raises(AuthorizationError,match='policy has changed'):
        q.acceptance_subject('RUN-201',integration)
    c.close()


def test_current_head_undoes_integration(tmp_path):
    root,trust,_=fixture_project(tmp_path)
    c,out=start(root,trust)
    q=QualityGate(c.project,c.store,trust)
    assert q.run('RUN-201')['status']=='passed'
    shutil.copyfile(Path(out['worktree'])/'src/sample.py',root/'src/sample.py')
    integration=commit(root,'merge')
    (root/'src/sample.py').write_text('def f(x):\n    return x\n')
    commit(root,'later change undoes code')
    with pytest.raises(AuthorizationError,match='current HEAD'):
        q.acceptance_subject('RUN-201',integration)
    c.close()
