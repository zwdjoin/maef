#!/usr/bin/env python3
"""Make an actual Git-backed, self-contained, runnable P1 discovery project.

Development-fixture framework lock is intentionally NOT a verified signed release.
"""
import argparse
import json
import shutil
import subprocess
from pathlib import Path
import sys
import yaml
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from maef.contracts import digest


def git(root,*args):
    r=subprocess.run(['git','-C',str(root),*args],capture_output=True,text=True,check=True)
    return r.stdout.strip()


def main():
    p=argparse.ArgumentParser()
    p.add_argument('directory',type=Path)
    p.add_argument('--project-id',default='maef-discovery-demo')
    args=p.parse_args()
    root=args.directory.resolve()
    if root.exists() and any(root.iterdir()):
        raise SystemExit('destination must be a new/empty directory')
    root.mkdir(parents=True,exist_ok=True)
    source=Path(__file__).resolve().parents[1]/'examples'/'v1_1_demo_reference'
    (root/'.multiagent').mkdir();(root/'work-items'/'tasks').mkdir(parents=True)
    (root/'src').mkdir();(root/'tests').mkdir();(root/'requirements').mkdir()
    modules={'schema_version':'1.1','project_id':args.project_id,
             'modules':[{'id':'core','description':'Discovery demo core module',
                          'owner_principal':'demo-owner','scope_paths':['src/**'],'depends_on':[]}]}
    (root/'requirements'/'modules.yaml').write_text(yaml.safe_dump(modules,allow_unicode=True,sort_keys=False))
    for name in ('project.yaml','framework.lock.yaml','policy.yaml'):
        obj=yaml.safe_load((source/'.multiagent'/name).read_text(encoding='utf-8'))
        if 'project_id' in obj:obj['project_id']=args.project_id
        if name=='project.yaml':
            obj['display_name']='MAEF P1 Discovery Example'
            obj['max_parallel_agents']=2
        if name=='policy.yaml':obj['execution']['max_parallel_agents']=2
        (root/'.multiagent'/name).write_text(yaml.safe_dump(obj,allow_unicode=True,sort_keys=False),encoding='utf-8')
    (root/'.gitignore').write_text('.multiagent/runtime/\n')
    (root/'README.md').write_text('# Discovery Demo\n\nAnalysis-only tasks; no real requirement approvals.\n')
    (root/'src'/'sample.py').write_text('def f(x):\n    return x + 1\n')
    git(root,'init','-q','-b','main')
    git(root,'add','.')
    git(root,'-c','user.email=demo@invalid.example','-c','user.name=MAEF Demo','commit','-qm','init discovery')
    head=git(root,'rev-parse','HEAD')
    for i,objective in [(101,'Inspect error handling and write a findings summary'),
                        (102,'Inspect code quality and suggest tests')]:
        definition={'kind':'analysis','title':f'Discovery task {i}',
                    'objective':objective,'requirement_refs':[],'bug_refs':[],
                    'baseline_id':None,'depends_on':[],'owner_module':'core',
                    'expected_outputs':['findings'], 'source_commit':head}
        task={'schema_version':'1.1','project_id':args.project_id,'id':f'TASK-{i}',
              'definition':definition,'definition_digest':digest(definition),
              'created_at':'2026-10-20T08:00:00Z'}
        (root/'work-items'/'tasks'/f'TASK-{i}.yaml').write_text(yaml.safe_dump(task,sort_keys=False,allow_unicode=True))
    git(root,'add','.')
    git(root,'-c','user.email=demo@invalid.example','-c','user.name=MAEF Demo','commit','-qm','add discovery tasks')
    print('Project created:',root)
    print('Run: python -m maef --project',root,'tick --max 2 --runner fake')
    print('Then: python -m maef --project',root,'status')

if __name__=='__main__':main()
