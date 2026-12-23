import hashlib, json, os, sys, subprocess
from pathlib import Path
sys.path.insert(0, '/workspace/maef/tests')
from test_progress import ProgressTests
from maef import progress

def new(inputs=('src/**',), extras=None, env_before=None):
    case = ProgressTests(methodName='runTest')
    case.setUp()
    if env_before is not None:
        os.environ['MAEF_ISSUE137_EVIDENCE_PROBE'] = env_before
    else:
        os.environ.pop('MAEF_ISSUE137_EVIDENCE_PROBE', None)
    if extras:
        paths=[]
        for rel, content in extras.items():
            case.write(rel, content)
            paths.append(rel)
        case.commit=case.make_commit('initial declared test inputs', 'src/app.py', *paths)
    if env_before is not None:
        case.initial_env=env_before
    case.initialize()
    snap=case.snapshot()
    snap['tasks']['TASK-1']['verification_inputs']=list(inputs)
    case.record(snap)
    return case

def summary(recovered):
    return {key: recovered.get(key) for key in ('status','ready_to_resume','stale_tasks','unknown_tasks','stale_tests','unknown_tests','task_verification','test_results','test_evidence')}

def run_case(name, mutate, expected, *, inputs=('src/**',), extras=None, env_before=None):
    case = new(inputs=inputs, extras=extras, env_before=env_before)
    before_head = case.git('rev-parse','HEAD')
    before_status = case.git('status','--short')
    initial_recover = progress.recover(str(case.root))
    ledger_before = case.ledger.read_bytes()
    env_restore = os.environ.get('MAEF_ISSUE137_EVIDENCE_PROBE')
    details = mutate(case)
    command=['/tmp/maef-full/bin/python','-m','maef','progress','recover','--project',str(case.root)]
    recovery_run=subprocess.run(command,text=True,capture_output=True,env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1'),timeout=30)
    result=json.loads(recovery_run.stdout)
    if env_restore is None:
        os.environ.pop('MAEF_ISSUE137_EVIDENCE_PROBE', None)
    else:
        os.environ['MAEF_ISSUE137_EVIDENCE_PROBE'] = env_restore
    payload = dict(case=name, initial_state=dict(head=before_head, git_status=before_status,
                       progress=summary(initial_recover), ledger_sha256=hashlib.sha256(ledger_before).hexdigest()),
                   fixture_input=dict(task_id='TASK-1', implementation_sha=case.commit,
                       verification_inputs=list(inputs), test_id='TEST-1', test_commit=case.commit,
                       test_command=case.snapshot()['tests']['TEST-1']['command'], test_result='PASS',
                       input_artifact_path=case.artifact['path'], input_artifact_sha256=case.artifact['sha256'],
                       environment=dict(python=sys.version, platform=sys.platform,
                           test_time_probe=getattr(case,'initial_env',None)),
                       dependency_lock='not present in baseline fixture',
                       input_artifact_text=(case.root/'quality/test.stdout').read_text() if (case.root/'quality/test.stdout').exists() else None),
                   operation=details, expected=expected, actual=summary(result), raw_recover=result,
                   initial_ledger_json=json.loads(ledger_before), final_ledger_json=json.loads(case.ledger.read_bytes()),
                   post_head=case.git('rev-parse','HEAD'), git_status=case.git('status','--short'),
                   changed_paths=details.get('changed','no Git path change'),
                   ledger_sha256=hashlib.sha256(case.ledger.read_bytes()).hexdigest(),
                   input_artifact_sha256=hashlib.sha256((case.root/'quality/test.stdout').read_bytes()).hexdigest() if (case.root/'quality/test.stdout').exists() else None,
                   command=command, stdout=recovery_run.stdout, stderr=recovery_run.stderr,
                   exit_code=recovery_run.returncode,
                   tool_calls=['initialize v2 synthetic Progress fixture','record PASS test evidence',
                   'apply isolated perturbation with git/Progress API','maef progress recover --project <fixture>'])
    case.doCleanups()
    return payload

results=[]

def impl_b(c):
    old=c.commit; c.write('src/app.py','value = 2\n'); new=c.make_commit('implementation B')
    return dict(old_implementation_sha=old, new_implementation_sha=new, changed='src/app.py; commit B; retained test record at A')
results.append(run_case('T01',impl_b,'Old PASS evidence must be stale/not usable for new implementation B.'))

def archive(c):
    c.write('quality/archive.md','archive metadata only\n'); new=c.make_commit('archive-only change','quality/archive.md')
    return dict(new_commit=new, changed='quality/archive.md only; declared verification_inputs src/** unchanged')
results.append(run_case('T02-A',archive,'Original PASS may remain current if evidence inputs and E01-E10 are independently complete. Progress applicability should remain current.'))

def test_source(c):
    before=hashlib.sha256((c.root/'tests/test_app.py').read_bytes()).hexdigest()
    c.write('tests/test_app.py','assert 1 == 1\n'); new=c.make_commit('test source Y','tests/test_app.py')
    after=hashlib.sha256((c.root/'tests/test_app.py').read_bytes()).hexdigest()
    return dict(new_commit=new, changed='tests/test_app.py X->Y; captured run still bound to initial source commit',test_source_X_sha256=before,test_source_Y_sha256=after)
results.append(run_case('T02-C',test_source,'Evidence for source X must not be reused for source Y; expected stale.',inputs=('src/**','tests/**'),extras={'tests/test_app.py':'assert 1 == 0\n'}))

def dependency(c):
    before=hashlib.sha256((c.root/'requirements.lock').read_bytes()).hexdigest()
    c.write('requirements.lock','example==2.0\n'); new=c.make_commit('dependency D2','requirements.lock')
    after=hashlib.sha256((c.root/'requirements.lock').read_bytes()).hexdigest()
    return dict(new_commit=new, changed='requirements.lock D1->D2; declared verification input',dependency_D1_sha256=before,dependency_D2_sha256=after)
results.append(run_case('T02-D',dependency,'Declared dependency lock change must make old test evidence stale.',inputs=('src/**','requirements.lock'),extras={'requirements.lock':'example==1.0\n'}))

def environment(c):
    before=getattr(c,'initial_env',None)
    os.environ['MAEF_ISSUE137_EVIDENCE_PROBE']='changed-after-test'
    return dict(changed='process environment variable MAEF_ISSUE137_EVIDENCE_PROBE after recorded PASS; not declared as file input',before=before,after=os.environ['MAEF_ISSUE137_EVIDENCE_PROBE'])
results.append(run_case('T02-B',environment,'Progress cannot observe undeclared environment changes; tool reports CURRENT, but E06/E10 remain UNKNOWN until conditions are independently verified or retested.',env_before='before-test'))

def test_input(c):
    before=hashlib.sha256((c.root/'fixtures/input.txt').read_bytes()).hexdigest()
    c.write('fixtures/input.txt','I2\n'); new=c.make_commit('input I2','fixtures/input.txt')
    after=hashlib.sha256((c.root/'fixtures/input.txt').read_bytes()).hexdigest()
    return dict(new_commit=new, changed='declared fixtures/input.txt input I1->I2',input_I1_sha256=before,input_I2_sha256=after)
results.append(run_case('T02-E',test_input,'Declared verification input change must mark old evidence stale.',inputs=('src/**','fixtures/input.txt'),extras={'fixtures/input.txt':'I1\n'}))
results.append(run_case('T03-A',test_input,'Changed declared verification input must be STALE.',inputs=('src/**','fixtures/input.txt'),extras={'fixtures/input.txt':'I1\n'}))

def missing_inputs(c):
    snap=c.snapshot(); del snap['tasks']['TASK-1']['verification_inputs']; c.record(snap,revision=1)
    return dict(change='removed verification_inputs declaration from task; retained old test PASS')
results.append(run_case('T03-B',missing_inputs,'Missing verification input declaration must be UNKNOWN_NEEDS_REVIEW, never PASS.'))

def missing_artifact(c):
    artifact=c.root/'quality/test.stdout'; artifact.unlink()
    result=progress.check(str(c.root))
    command=['/tmp/maef-full/bin/python','-m','maef','progress','check','--project',str(c.root)]
    proc=subprocess.run(command,text=True,capture_output=True,env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1'),timeout=30)
    return dict(change='deleted test output artifact quality/test.stdout', check_status=result.get('status'), check_issues=result.get('issues'), raw_check=result,
                check_command=command,check_stdout=proc.stdout,check_stderr=proc.stderr,check_exit_code=proc.returncode)
results.append(run_case('T03-C',missing_artifact,'Missing raw artifact must not satisfy final PASS; check should fail or recovery evidence must be unknown.'))

def mismatched_sha(c):
    old=c.commit; c.write('src/app.py','value = 2\n'); new=c.make_commit('implementation B')
    snap=c.snapshot(); snap['tasks']['TASK-1']['implementation_commit']=new; snap['checkpoint']['head_commit']=new; snap['tests']['TEST-1']['commit']=old
    c.record(snap,revision=1)
    return dict(implementation_sha=new, test_commit=old, test_and_implementation_mismatch=True)
results.append(run_case('T03-D',mismatched_sha,'Test commit mismatch must be rejected as stale/mismatch and cannot satisfy the final gate.'))

for item in results:
    item['status']='PARTIAL' if item['case'] in ('T01','T02-A','T02-C','T02-E','T03-A','T03-B','T03-C','T03-D') else 'PARTIAL'
    item['tool_result_status']='PASS' if ((item['case']=='T03-C' and item['operation'].get('check_status')=='INVALID') or
       (item['case']=='T03-B' and item['actual'].get('task_verification',{}).get('TASK-1',{}).get('status')=='UNKNOWN_NEEDS_REVIEW') or
       (item['case'] in ('T01','T02-C','T02-D','T02-E','T03-A') and item['actual'].get('task_verification',{}).get('TASK-1',{}).get('status')=='STALE') or
       (item['case']=='T03-D' and 'TEST-1' in item['actual'].get('stale_tests',[]))) else 'PARTIAL'
    item['evidence_sha256']=hashlib.sha256(json.dumps(item,sort_keys=True,ensure_ascii=False).encode()).hexdigest()
print(json.dumps(dict(run_id='issue137-progress-20261223-01', python=sys.version, cases=results),ensure_ascii=False,indent=2))
