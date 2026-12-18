import json
import os
import subprocess
from pathlib import Path
import pytest
from maef import deployment as d, reference_review as r
from maef.common import MAEFError

@pytest.fixture
def project(tmp_path):
    root=tmp_path/'project';root.mkdir()
    subprocess.run(['git','init',str(root)],check=True,capture_output=True)
    subprocess.run(['git','-C',str(root),'-c','user.name=Test','-c','user.email=test@example.invalid','commit','--allow-empty','-m','init'],check=True,capture_output=True)
    (root/'AGENTS.md').write_text('project rules')
    p=tmp_path/'deploy.json';p.write_text(json.dumps(d.plan(str(root),'project-sidecar')));d.apply(str(root),str(p))
    (root/'review.txt').write_text('human review evidence; no authenticated identity')
    return root

def save(tmp_path,p):
    f=tmp_path/'review-plan.json';f.write_text(json.dumps(p));return str(f)

def snapshot(root):
    return {str(p.relative_to(root)):(p.read_bytes(),p.stat().st_mode,p.stat().st_mtime_ns) for p in root.rglob('*') if p.is_file()}

def test_plan_readonly_apply_preserves_project_metadata(project,tmp_path):
    root=project;(root/'AGENTS.md').write_text('updated project rules')
    before=snapshot(root);p=r.plan(str(root),['AGENTS.md'],'review.txt');assert snapshot(root)==before
    op=r.apply(str(root),save(tmp_path,p));assert op['status']=='complete'
    for rel,value in before.items():
        if rel!=d.LOCK: assert snapshot(root)[rel]==value
    assert d.audit(str(root))['status']=='CLEAN'
    assert r.recover(str(root),op['operation'],'resume')['status']=='complete'
    assert r.recover(str(root),op['operation'],'rollback')['status']=='rolled_back'
    assert r.recover(str(root),op['operation'],'rollback')['status']=='rolled_back'
    assert (root/'AGENTS.md').read_text()=='updated project rules'

def test_legacy_sidecar_plan_apply_resume_and_rollback_preserve_project_files(tmp_path):
    root=tmp_path/'legacy-project';root.mkdir()
    subprocess.run(['git','init',str(root)],check=True,capture_output=True)
    subprocess.run(['git','-C',str(root),'-c','user.name=Test','-c','user.email=test@example.invalid','commit','--allow-empty','-m','init'],check=True,capture_output=True)
    (root/'AGENTS.md').write_text('project rules')
    _apply_path=tmp_path/'deploy.json'
    _apply_path.write_text(json.dumps(d.plan(str(root),'project-sidecar')))
    d.apply(str(root),str(_apply_path))
    legacy_paths=d.LEGACY_PROJECT_OWNED_REFERENCE_PATHS_V1
    for rel in legacy_paths:
        if rel.startswith('engineering/'):
            target=root/rel;target.parent.mkdir(parents=True,exist_ok=True)
            target.write_text('project-owned legacy contract\n')
    lock_path=root/d.LOCK
    lock=d._current_lock(root)
    lock['external_references']=d._external_references(root,'project-sidecar',legacy_paths)
    lock_path.write_bytes(d._json(lock))
    (root/'engineering/project.yaml').write_text('updated project contract\n')
    (root/'review.txt').write_text('human review evidence')
    owned_before={rel:(root/rel).read_bytes() for rel in legacy_paths
                  if (root/rel).is_file()}
    plan=r.plan(str(root),['engineering/project.yaml'],'review.txt')
    assert set(plan['observed'])==set(legacy_paths)
    operation=r.apply(str(root),save(tmp_path,plan))
    assert operation['status']=='complete'
    assert r.recover(str(root),operation['operation'],'resume')['status']=='complete'
    assert (root/'engineering/project.yaml').read_text()=='updated project contract\n'
    assert {rel:(root/rel).read_bytes() for rel in owned_before}==owned_before
    r.recover(str(root),operation['operation'],'rollback')
    assert lock_path.read_bytes()==d._json(lock)
    assert {rel:(root/rel).read_bytes() for rel in owned_before}==owned_before

def test_legacy_sidecar_interrupted_after_lock_write_resumes_then_rolls_back(tmp_path,monkeypatch):
    root=tmp_path/'legacy-interrupted';root.mkdir()
    subprocess.run(['git','init',str(root)],check=True,capture_output=True)
    subprocess.run(['git','-C',str(root),'-c','user.name=Test','-c','user.email=test@example.invalid','commit','--allow-empty','-m','init'],check=True,capture_output=True)
    (root/'AGENTS.md').write_text('project rules')
    deployment=tmp_path/'deploy.json';deployment.write_text(json.dumps(d.plan(str(root),'project-sidecar')))
    d.apply(str(root),str(deployment))
    legacy_paths=d.LEGACY_PROJECT_OWNED_REFERENCE_PATHS_V1
    for rel in legacy_paths:
        if rel.startswith('engineering/'):
            target=root/rel;target.parent.mkdir(parents=True,exist_ok=True)
            target.write_text('legacy project data\n')
    lock_path=root/d.LOCK;before_lock=d._current_lock(root)
    before_lock['external_references']=d._external_references(root,'project-sidecar',legacy_paths)
    lock_path.write_bytes(d._json(before_lock))
    (root/'engineering/project.yaml').write_text('updated legacy project data\n')
    (root/'review.txt').write_text('human review evidence')
    project_bytes={rel:(root/rel).read_bytes() for rel in legacy_paths if (root/rel).is_file()}
    filename=save(tmp_path,r.plan(str(root),['engineering/project.yaml'],'review.txt'))
    original=d._persist;interrupted=False
    def fail_complete_journal(path,value):
        nonlocal interrupted
        if Path(path).name=='journal.json' and value.get('state')=='complete':
            interrupted=True
            raise OSError('injected journal commit failure')
        return original(path,value)
    with monkeypatch.context() as patch:
        patch.setattr(d,'_persist',fail_complete_journal)
        with pytest.raises(OSError):r.apply(str(root),filename)
    assert interrupted
    journal=next(json.loads(path.read_text()) for path in (root/'.maef/deployments').glob('*/journal.json')
                 if json.loads(path.read_text()).get('kind')=='reference-review')
    operation=journal['operation']
    assert r.recover(str(root),operation,'resume')['status']=='complete'
    assert {rel:(root/rel).read_bytes() for rel in project_bytes}==project_bytes
    r.recover(str(root),operation,'rollback')
    assert lock_path.read_bytes()==d._json(before_lock)
    assert {rel:(root/rel).read_bytes() for rel in project_bytes}==project_bytes

def test_first_deploy_without_lock_is_not_reference_update(tmp_path):
    root=tmp_path/'empty';root.mkdir()
    with pytest.raises(MAEFError):r.plan(str(root),['AGENTS.md'],'review.txt')
    assert list(root.iterdir())==[]

@pytest.mark.parametrize('mutation',['reference','evidence','managed','head'])
def test_stale_plan_rejected(project,tmp_path,mutation):
    root=project;(root/'AGENTS.md').write_text('new')
    p=r.plan(str(root),['AGENTS.md'],'review.txt')
    if mutation=='reference':(root/'AGENTS.md').write_text('newer')
    if mutation=='evidence':(root/'review.txt').write_text('changed review')
    if mutation=='managed':(root/'.maef/templates/TASK.md').write_text('drift')
    if mutation=='head':subprocess.run(['git','-C',str(root),'-c','user.name=Test','-c','user.email=test@example.invalid','commit','--allow-empty','-m','new'],check=True,capture_output=True)
    before=(root/d.LOCK).read_bytes()
    with pytest.raises(MAEFError):r.apply(str(root),save(tmp_path,p))
    assert (root/d.LOCK).read_bytes()==before

@pytest.mark.parametrize('rel',['review.txt','../escape','/tmp/escape'])
def test_unregistered_paths_rejected(project,rel):
    with pytest.raises(MAEFError):r.plan(str(project),[rel],'review.txt')

def test_symlink_rejected(project):
    f=project/'AGENTS.md';f.unlink();f.symlink_to('review.txt')
    with pytest.raises(MAEFError):r.plan(str(project),['AGENTS.md'],'review.txt')

def test_unlisted_change_rejected(project):
    (project/'.maef/HANDOVER.md').write_text('normal user handover')
    with pytest.raises(MAEFError):r.plan(str(project),['AGENTS.md'],'review.txt')

def test_external_lock_modification_blocks_recovery(project,tmp_path):
    root=project;(root/'AGENTS.md').write_text('new')
    op=r.apply(str(root),save(tmp_path,r.plan(str(root),['AGENTS.md'],'review.txt')))
    p=root/d.LOCK;obj=json.loads(p.read_text());obj['external']='external edit';p.write_text(json.dumps(obj));before=p.read_bytes()
    for action in ['resume','rollback']:
        with pytest.raises(MAEFError):r.recover(str(root),op['operation'],action)
        assert p.read_bytes()==before

def test_repeated_apply_same_operation_and_no_lock_rewrite(project,tmp_path):
    root=project;(root/'AGENTS.md').write_text('new')
    planfile=save(tmp_path,r.plan(str(root),['AGENTS.md'],'review.txt'))
    first=r.apply(str(root),planfile);stat=(root/d.LOCK).stat();before=(root/d.LOCK).read_bytes()
    second=r.apply(str(root),planfile)
    assert first['operation']==second['operation']
    assert (root/d.LOCK).read_bytes()==before
    assert (root/d.LOCK).stat().st_mtime_ns==stat.st_mtime_ns

def test_resume_after_rollback_rejected(project,tmp_path):
    root=project;(root/'AGENTS.md').write_text('new')
    op=r.apply(str(root),save(tmp_path,r.plan(str(root),['AGENTS.md'],'review.txt')))
    r.recover(str(root),op['operation'],'rollback');before=(root/d.LOCK).read_bytes()
    with pytest.raises(MAEFError):r.recover(str(root),op['operation'],'resume')
    assert (root/d.LOCK).read_bytes()==before

def test_concurrent_same_plan_one_operation(project,tmp_path):
    from concurrent.futures import ThreadPoolExecutor
    root=project;(root/'AGENTS.md').write_text('new')
    planfile=save(tmp_path,r.plan(str(root),['AGENTS.md'],'review.txt'))
    with ThreadPoolExecutor(max_workers=2) as pool:
        results=list(pool.map(lambda _:r.apply(str(root),planfile),range(2)))
    assert results[0]['operation']==results[1]['operation']
    operations=list((root/'.maef/deployments').iterdir())
    assert len([p for p in operations if json.loads((p/'journal.json').read_text()).get('kind')=='reference-review'])==1

def test_lock_written_journal_interruption_reconciles_without_rewrite(project,tmp_path,monkeypatch):
    root=project;(root/'AGENTS.md').write_text('new')
    planfile=save(tmp_path,r.plan(str(root),['AGENTS.md'],'review.txt'))
    original=d._persist;lock_written=False
    def interrupted(path,value):
        nonlocal lock_written
        if Path(path).name=='journal.json' and value.get('state')=='complete':
            lock_written=True
            raise OSError('injected journal commit failure')
        return original(path,value)
    with monkeypatch.context() as m:
        m.setattr(d,'_persist',interrupted)
        with pytest.raises(OSError):r.apply(str(root),planfile)
    assert lock_written
    journals=[p for p in (root/'.maef/deployments').glob('*/journal.json') if json.loads(p.read_text()).get('kind')=='reference-review']
    assert len(journals)==1
    operation=journals[0].parent.name;before=(root/d.LOCK).read_bytes();mtime=(root/d.LOCK).stat().st_mtime_ns
    assert r.recover(str(root),operation,'resume')['status']=='complete'
    assert (root/d.LOCK).read_bytes()==before
    assert (root/d.LOCK).stat().st_mtime_ns==mtime

def test_rehashed_forged_journal_cannot_expand_managed_write(project,tmp_path):
    root=project;(root/'AGENTS.md').write_text('new')
    op=r.apply(str(root),save(tmp_path,r.plan(str(root),['AGENTS.md'],'review.txt')))
    jp=root/'.maef/deployments'/op['operation']/'journal.json';j=json.loads(jp.read_text())
    after=json.loads(j['after']);after['managed']['outside.txt']='0'*64
    j['after']=d._json(after).decode();j['after_sha256']=d._sha(j['after'].encode());jp.write_text(json.dumps(j))
    before=(root/d.LOCK).read_bytes()
    for action in ('resume','rollback'):
        with pytest.raises(MAEFError):r.recover(str(root),op['operation'],action)
        assert (root/d.LOCK).read_bytes()==before

@pytest.mark.parametrize('payload',[[],None,{'plan_sha256':'fake'},{'schema':1}])
def test_malformed_plan_cli_no_traceback(project,tmp_path,payload):
    import sys
    file=tmp_path/'malformed.json';file.write_text(json.dumps(payload))
    env=dict(os.environ,PYTHONPATH=str(Path(__file__).resolve().parents[1]/'src'),PYTHONDONTWRITEBYTECODE='1')
    result=subprocess.run([sys.executable,'-m','maef.cli','project','reference-review','--path',str(project),'--apply','--plan-file',str(file)],env=env,text=True,capture_output=True)
    assert result.returncode==2
    assert 'Traceback' not in result.stderr

@pytest.mark.parametrize('payload',[[],None,{'schema':1}])
def test_malformed_journal_cli_no_traceback(project,tmp_path,payload):
    import sys
    operation='deadbeef';folder=project/'.maef/deployments'/operation;folder.mkdir();(folder/'journal.json').write_text(json.dumps(payload))
    env=dict(os.environ,PYTHONPATH=str(Path(__file__).resolve().parents[1]/'src'),PYTHONDONTWRITEBYTECODE='1')
    result=subprocess.run([sys.executable,'-m','maef.cli','project','reference-review-recover','--path',str(project),'--operation',operation,'--action','resume'],env=env,text=True,capture_output=True)
    assert result.returncode==2
    assert 'Traceback' not in result.stderr


def test_empty_evidence_deleted_after_apply_is_rejected(project,tmp_path):
    (project/'review.txt').write_bytes(b'')
    (project/'AGENTS.md').write_text('new')
    filename=save(tmp_path,r.plan(str(project),['AGENTS.md'],'review.txt'))
    operation=r.apply(str(project),filename)['operation']
    (project/'review.txt').unlink()
    before=(project/d.LOCK).read_bytes()
    for action in ('resume','rollback'):
        with pytest.raises(MAEFError): r.recover(str(project),operation,action)
    with pytest.raises(MAEFError): r.apply(str(project),filename)
    assert (project/d.LOCK).read_bytes()==before


def test_staged_lock_interruption_reconciles(project,tmp_path,monkeypatch):
    (project/'AGENTS.md').write_text('new')
    filename=save(tmp_path,r.plan(str(project),['AGENTS.md'],'review.txt'))
    replace=os.replace
    def fail(source,target):
        if Path(source).name=='lock.tmp': raise OSError('injected before replace')
        return replace(source,target)
    with monkeypatch.context() as patch:
        patch.setattr(os,'replace',fail)
        with pytest.raises(OSError): r.apply(str(project),filename)
    journals=list((project/'.maef/deployments').glob('*/journal.json'))
    journal=next(json.loads(x.read_text()) for x in journals if json.loads(x.read_text()).get('kind')=='reference-review')
    assert r.recover(str(project),journal['operation'],'resume')['status']=='complete'
    assert d.audit(str(project))['status']=='CLEAN'


@pytest.mark.parametrize('evidence',[d.LOCK,'.maef/deploy.lock','.maef/deployments/anything'])
def test_evidence_cannot_be_operation_owned_metadata(project,evidence):
    with pytest.raises(MAEFError): r.plan(str(project),['AGENTS.md'],evidence)
