from __future__ import annotations
import shutil
import subprocess
from pathlib import Path
import pytest
import yaml
from maef.contracts import digest

SOURCE=Path(__file__).resolve().parents[1]/'examples/v1_1_demo_reference'


def git(path,*args):
    proc=subprocess.run(['git','-C',str(path),*args],capture_output=True,text=True,check=True)
    return proc.stdout.strip()

@pytest.fixture
def project_root(tmp_path):
    root=tmp_path/'project-one';root.mkdir()
    (root/'.multiagent').mkdir()
    for name in ('project.yaml','framework.lock.yaml','policy.yaml'):
        shutil.copy2(SOURCE/'.multiagent'/name,root/'.multiagent'/name)
    desc=yaml.safe_load((root/'.multiagent'/'project.yaml').read_text())
    desc['project_id']='p1-project'
    (root/'.multiagent'/'project.yaml').write_text(yaml.safe_dump(desc,sort_keys=False,allow_unicode=True))
    pol=yaml.safe_load((root/'.multiagent'/'policy.yaml').read_text())
    pol['project_id']='p1-project'
    (root/'.multiagent'/'policy.yaml').write_text(yaml.safe_dump(pol,sort_keys=False,allow_unicode=True))
    (root/'work-items'/'tasks').mkdir(parents=True)
    (root/'requirements').mkdir()
    module_doc=yaml.safe_load((SOURCE/'requirements'/'modules.yaml').read_text())
    module_doc['project_id']='p1-project'
    (root/'requirements'/'modules.yaml').write_text(yaml.safe_dump(module_doc,sort_keys=False,allow_unicode=True))

    (root/'src').mkdir();(root/'tests').mkdir()
    (root/'src'/'base.py').write_text('STATUS="ok"\n')
    (root/'.gitignore').write_text('.multiagent/runtime/\n')
    git(root,'init','-q','-b','main')
    git(root,'config','user.email','test@invalid.example')
    git(root,'config','user.name','Fixture')
    git(root,'add','.')
    git(root,'commit','-qm','bootstrap')
    source_commit=git(root,'rev-parse','HEAD')
    definition=dict(kind='analysis',title='Inspect project',objective='Find risks',
        requirement_refs=[],bug_refs=[],baseline_id=None,depends_on=[],
        owner_module='scheduler',expected_outputs=['report'],source_commit=source_commit)
    task=dict(schema_version='1.1',project_id='p1-project',id='TASK-016',
              definition=definition,definition_digest=digest(definition),
              created_at='2026-10-20T08:00:00Z')
    (root/'work-items'/'tasks'/'TASK-016.yaml').write_text(yaml.safe_dump(task,sort_keys=False,allow_unicode=True))
    git(root,'add','.')
    git(root,'commit','-qm','add analysis task')
    return root
