"""Unchanged historical reference tests on a temporary copy.

Maintenance-layer validation is tested separately: invalid structures skip semantic checks.
"""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

p=argparse.ArgumentParser()
p.add_argument('--source',required=True)
p.add_argument('--output',required=True)
a=p.parse_args()
out=Path(a.output).resolve();out.mkdir(parents=True,exist_ok=True)
records=[]
for mode in ('original',):
    with tempfile.TemporaryDirectory(prefix='maef reference original ') as tmp:
        root=Path(tmp)/'contracts'
        shutil.copytree(Path(a.source).resolve(),root,ignore=shutil.ignore_patterns('__pycache__','.pytest_cache'))
        command=[sys.executable,'-m','pytest','-q','-p','no:cacheprovider']
        env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1')
        proc=subprocess.run(command,cwd=root,env=env,capture_output=True,text=True)
        (out/(mode+'.txt')).write_text(proc.stdout+proc.stderr)
        records.append(dict(mode=mode,command=command,cwd=str(root),exit_code=proc.returncode,output=mode+'.txt'))
(out/'commands.json').write_text(json.dumps(records,indent=2)+'\n')
print(json.dumps(records,indent=2))
sys.exit(0 if all(r['exit_code']==0 for r in records) else 1)
