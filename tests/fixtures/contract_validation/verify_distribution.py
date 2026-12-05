"""Run from outside checkout in the interpreter being verified (base or wheel)."""
import argparse
import importlib.metadata
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile

p=argparse.ArgumentParser()
p.add_argument('--mode',choices=['base','wheel'],required=True)
p.add_argument('--fixture',required=True)
a=p.parse_args()

def invoke(*args):
    proc=subprocess.run([sys.executable,'-m','maef.cli',*args],capture_output=True,text=True)
    return proc.returncode,proc.stdout,proc.stderr

import maef
assert importlib.metadata.version('maef-core') == maef.__version__
assert invoke('--version')[0]==0
assert invoke('--help')[0]==0
assert invoke('project','--help')[0]==0

def deploy_smoke():
    with tempfile.TemporaryDirectory(prefix='maef deploy project with spaces ') as tmp:
        root=Path(tmp)/'target project'; root.mkdir()
        code,raw,err=invoke('project','deploy','--path',str(root),'--profile','codex-collaboration')
        assert code==0,(raw,err)
        plan=json.loads(raw)
        planfile=Path(tmp)/'plan.json'; planfile.write_text(json.dumps(plan),encoding='utf-8')
        code,raw,err=invoke('project','deploy','--path',str(root),'--apply','--plan-file',str(planfile))
        assert code==0,(raw,err)
        applied=json.loads(raw)
        code,raw,err=invoke('project','deployment-audit','--path',str(root))
        assert code==0 and json.loads(raw)['status']=='CLEAN',(raw,err)
        lock=json.loads((root/'.maef/framework.lock.json').read_text())
        assert lock['host_status']=='CONFIGURED_NOT_HOST_VERIFIED'
        code,raw,err=invoke('project','upgrade','--path',str(root))
        assert code==0,(raw,err)
        upgradefile=Path(tmp)/'upgrade.json'; upgradefile.write_text(raw,encoding='utf-8')
        code,raw,err=invoke('project','upgrade','--path',str(root),'--apply','--plan-file',str(upgradefile))
        assert code==0,(raw,err)
        operation=json.loads(raw)['operation']
        code,raw,err=invoke('project','recover','--path',str(root),'--operation',operation,'--action','resume')
        assert code==0 and json.loads(raw)['status']=='complete',(raw,err)
        code,raw,err=invoke('project','deployment-clean','--path',str(root),'--operation',operation)
        assert code==0 and json.loads(raw)['status']=='CLEANED',(raw,err)
        code,raw,err=invoke('project','handover','--path',str(root),'--create','--progress','wheel smoke',
                            '--evidence','wheel CLI','--next','done')
        assert code==0,(raw,err)
        code,raw,err=invoke('project','handover','--path',str(root),'--recover')
        assert code==0 and 'wheel smoke' in raw,(raw,err)
        return {'profile':lock['profile'],'managed_count':len(lock['managed']),
                'host_status':lock['host_status'],'project':str(root)}

smoke=deploy_smoke()
if a.mode=='base':
    assert all(importlib.util.find_spec(x) is None for x in ('yaml','jsonschema','referencing','rfc3339_validator'))
    code,raw,_=invoke('contract','validate','--path',a.fixture,'--schema-version','1.1')
    obj=json.loads(raw)
    assert code==2 and obj['diagnostics'][0]['code']=='DEPENDENCY_MISSING',obj
    assert '[contracts]' in obj['installation_hint']
    print(json.dumps(dict(status='PASS_BASE_WITHOUT_EXTRAS',python=sys.version,maef_file=maef.__file__,dependency_result=obj,deployment=smoke)))
else:
    assert not Path.cwd().resolve().is_relative_to(Path(__file__).resolve().parents[3])
    from maef import contract_validation as cv
    assert 'site-packages' in str(Path(maef.__file__).resolve())
    docs,registry,hashes=cv.schema_registry()
    assert len(docs)==len(hashes)==22
    from importlib import resources
    deployment_resources=resources.files('maef').joinpath('deployment_templates')
    names=sorted(x.name for x in deployment_resources.iterdir() if x.is_file())
    assert names==['AGENTS.md','HANDOVER.md','STATUS.md','TASK.md','WORKLOG.md','codex-config.toml','maef-coordinator.toml'],names
    code,raw,err=invoke('contract','validate','--path',a.fixture,'--schema-version','1.1')
    obj=json.loads(raw)
    assert code==0 and obj['status']=='PASS',(obj,err)
    print(json.dumps(dict(status='PASS_WHEEL_OUTSIDE_SOURCE',python=sys.version,maef_file=maef.__file__,schema_sha256=hashes,
                          deployment_resources=names,deployment=smoke,result=obj)))
