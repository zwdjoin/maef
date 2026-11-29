"""Run from outside checkout in the interpreter being verified (base or wheel)."""
import argparse
import importlib.util
import json
from pathlib import Path
import subprocess
import sys

p=argparse.ArgumentParser()
p.add_argument('--mode',choices=['base','wheel'],required=True)
p.add_argument('--fixture',required=True)
a=p.parse_args()

def invoke(*args):
    proc=subprocess.run([sys.executable,'-m','maef.cli',*args],capture_output=True,text=True)
    return proc.returncode,proc.stdout,proc.stderr

import maef
assert invoke('--version')[0]==0
assert invoke('--help')[0]==0
if a.mode=='base':
    assert all(importlib.util.find_spec(x) is None for x in ('yaml','jsonschema','referencing','rfc3339_validator'))
    code,raw,_=invoke('contract','validate','--path',a.fixture,'--schema-version','1.1')
    obj=json.loads(raw)
    assert code==2 and obj['diagnostics'][0]['code']=='DEPENDENCY_MISSING',obj
    assert '[contracts]' in obj['installation_hint']
    print(json.dumps(dict(status='PASS_BASE_WITHOUT_EXTRAS',python=sys.version,maef_file=maef.__file__,dependency_result=obj)))
else:
    assert not Path.cwd().resolve().is_relative_to(Path(__file__).resolve().parents[3])
    from maef import contract_validation as cv
    assert 'site-packages' in str(Path(maef.__file__).resolve())
    docs,registry,hashes=cv.schema_registry()
    assert len(docs)==len(hashes)==22
    code,raw,err=invoke('contract','validate','--path',a.fixture,'--schema-version','1.1')
    obj=json.loads(raw)
    assert code==0 and obj['status']=='PASS',(obj,err)
    print(json.dumps(dict(status='PASS_WHEEL_OUTSIDE_SOURCE',python=sys.version,maef_file=maef.__file__,schema_sha256=hashes,result=obj)))
