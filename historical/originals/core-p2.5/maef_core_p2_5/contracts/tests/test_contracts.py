from pathlib import Path
import copy,json,shutil,yaml
import pytest
from jsonschema import Draft202012Validator,FormatChecker
from tools.validate import ROOT,validate_project,schema_registry,canonical_digest
from tools.compatibility import check
DEMO=ROOT/'examples/demo-project'

def clone(tmp_path):
 p=tmp_path/'proj';shutil.copytree(DEMO,p);return p

def amend(path,fn):
 x=yaml.safe_load(path.read_text());fn(x);path.write_text(yaml.safe_dump(x,allow_unicode=True,sort_keys=False))

def schema_valid(name,obj):
 docs,reg=schema_registry()
 return Draft202012Validator(docs[name],registry=reg,format_checker=FormatChecker()).is_valid(obj)

def test_all_22_schema_metaschemas():
 docs,_=schema_registry();assert len(docs)==22

def test_demo_v11_is_valid():
 errors,_,n=validate_project(DEMO);assert n>=20;assert errors==[]

def test_historical_baseline_does_not_match_current_lock():
 a=yaml.safe_load((DEMO/'.multiagent/framework.lock.yaml').read_text())
 b=yaml.safe_load((DEMO/'requirements/baselines/BL-demo-v1.1.yaml').read_text())
 assert a['framework']['commit']!=b['manifest']['framework_at_seal']['commit']
 assert not validate_project(DEMO)[0]

def test_r2_pinned_while_r3_is_draft():
 r2=yaml.safe_load((DEMO/'requirements/revisions/REQ-003/r2.yaml').read_text())
 r3=yaml.safe_load((DEMO/'requirements/revisions/REQ-003/r3.yaml').read_text())
 task=yaml.safe_load((DEMO/'work-items/tasks/TASK-014.yaml').read_text())
 assert r2['governance_status']=='approved' and r3['governance_status']=='draft'
 assert task['definition']['requirement_refs']==[{'ref':'REQ-003@r2','content_digest':r2['content_digest']}]

def test_requirement_semantic_change_detected(tmp_path):
 p=clone(tmp_path);f=p/'requirements/revisions/REQ-003/r2.yaml'
 amend(f,lambda x:x['content'].update(statement='不同的行为'))
 assert any('content_digest mismatch' in e for e in validate_project(p)[0])

def test_changing_digest_breaks_previous_approval(tmp_path):
 p=clone(tmp_path);f=p/'requirements/revisions/REQ-003/r2.yaml'
 def mutate(x):
  x['content']['statement']='新行为';x['content_digest']=canonical_digest(x['content'])
 amend(f,mutate)
 assert any('content-mismatched requirement approval' in e for e in validate_project(p)[0])

def test_change_request_content_digest_binds_proposal(tmp_path):
 p=clone(tmp_path);f=p/'requirements/changes/CR-001.yaml'
 amend(f,lambda x:x['proposal'].update(reason='不同的变更理由'))
 assert any('proposal_digest mismatch' in e for e in validate_project(p)[0])

def test_baseline_digest_cannot_be_edited(tmp_path):
 p=clone(tmp_path);f=p/'requirements/baselines/BL-demo-v1.1.yaml'
 amend(f,lambda x:x['manifest'].update(target_release='v2.0'))
 assert any('manifest_digest mismatch' in e for e in validate_project(p)[0])

def test_agent_may_not_approve_requirement():
 x=yaml.safe_load((DEMO/'.multiagent/agent-contract.example.yaml').read_text())
 x['permissions']['approve_requirement']=True
 assert not schema_valid('agent-contract',x)

def test_stale_agent_definition_fails(tmp_path):
 p=clone(tmp_path);f=p/'.multiagent/agent-contract.example.yaml'
 amend(f,lambda x:x.update(task_definition_digest='sha256:'+'0'*64))
 assert any('stale task definition' in e for e in validate_project(p)[0])

def test_agent_result_fencing_mismatch(tmp_path):
 p=clone(tmp_path);f=p/'.multiagent/agent-result.example.yaml'
 amend(f,lambda x:x.update(lease_epoch=0))
 assert any('attempt fencing mismatch' in e for e in validate_project(p)[0])

def test_exploration_task_without_baseline():
 x=yaml.safe_load((DEMO/'work-items/tasks/TASK-015.yaml').read_text());assert schema_valid('task-definition',x)

def test_development_without_baseline_is_invalid():
 x=yaml.safe_load((DEMO/'work-items/tasks/TASK-014.yaml').read_text());x['definition']['baseline_id']=None
 assert not schema_valid('task-definition',x)

def test_task_definition_excludes_runtime_state():
 x=yaml.safe_load((DEMO/'work-items/tasks/TASK-014.yaml').read_text());x['state']='running'
 assert not schema_valid('task-definition',x)

def test_cross_project_isolation(tmp_path):
 p=clone(tmp_path);f=p/'requirements/revisions/REQ-003/r2.yaml'
 amend(f,lambda x:x.update(project_id='other-project'))
 assert any('project mismatch' in e for e in validate_project(p)[0])

def test_policy_semantic_approval_cannot_be_disabled():
 x=yaml.safe_load((DEMO/'.multiagent/policy.yaml').read_text())
 x['requirements']['require_human_semantic_approval']=False
 assert not schema_valid('policy',x)

def test_runner_requires_trusted_probe():
 lock=yaml.safe_load((DEMO/'.multiagent/framework.lock.yaml').read_text())
 runner=yaml.safe_load((DEMO/'.multiagent/runner-capability.example.yaml').read_text())
 installed=lock['framework']
 assert check(lock,installed,runner)[0]=='incompatible'
 runner['probe']['status']='verified' # Still illustrative: test-only simulated trusted attestation
 assert check(lock,installed,runner,observation_trusted=True)[0]=='compatible'
 runner['supported_capabilities']=['structured_result']
 assert check(lock,installed,runner,observation_trusted=True)[0]=='incompatible'

def test_framework_pin_changes_do_not_invalidate_historical_baseline(tmp_path):
 p=clone(tmp_path);f=p/'.multiagent/framework.lock.yaml'
 amend(f,lambda x:x['framework'].update(commit='1'*40))
 # Existing *in-flight* contract will become invalid: remove example contract and result.
 (p/'.multiagent/agent-contract.example.yaml').unlink()
 (p/'.multiagent/agent-result.example.yaml').unlink()
 assert not validate_project(p)[0]

def test_release_must_bind_exact_baseline(tmp_path):
 p=clone(tmp_path);f=p/'releases/RELEASE-demo-v1.1.yaml'
 amend(f,lambda x:x.update(baseline_digest='sha256:'+'0'*64))
 assert any('release baseline digest mismatch' in e for e in validate_project(p)[0])

def test_change_target_must_increase_revision(tmp_path):
 p=clone(tmp_path);f=p/'requirements/changes/CR-001.yaml'
 def change(x):
  x['proposal']['targets'][0]['after']=copy.deepcopy(x['proposal']['targets'][0]['before'])
  x['proposal_digest']=canonical_digest(x['proposal'])
 amend(f,change)
 assert any('increase revision' in e for e in validate_project(p)[0])

def test_invalid_relation_task_dependency(tmp_path):
 p=clone(tmp_path);f=p/'relations/REL-001.yaml'
 def change(x):
  x['relation']='depends_on';x['from']={'type':'task','id':'TASK-014'};x['to']={'type':'task','id':'TASK-015'}
 amend(f,change)
 assert any('task dependency must be stored' in e for e in validate_project(p)[0])
