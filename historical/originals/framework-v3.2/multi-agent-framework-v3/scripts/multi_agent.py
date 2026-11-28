#!/usr/bin/env python3
"""Multi-project Codex framework deployment helper; standard library only."""
import argparse, hashlib, json, pathlib, shutil, sys
ROOT = pathlib.Path(__file__).resolve().parents[1]
ROLES = ('requirements','architect','developer','tester','reviewer','build','integration','platform_driver')

def sha(b): return hashlib.sha256(b).hexdigest()
def read_json(p): return json.loads(p.read_text(encoding='utf-8'))
def dump(p, obj):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, indent=2, ensure_ascii=False)+'\n', encoding='utf-8')
def generated(template):
    cfg='[features]\nmulti_agent = true\n\n[agents]\nmax_threads = 6\n'
    for role in ROLES:
        cfg += f'\n[agents.{role}]\ndescription = "{role} specialist"\nconfig_file = "agents/{role}.toml"\n'
    return cfg.encode()
def payloads(template):
    d={'.codex/config.toml':generated(template), 'AGENTS.md':(ROOT/'templates/AGENTS.md').read_bytes(),
       'docs/MULTI_AGENT_WORKFLOW.md':(ROOT/'docs/MULTI_AGENT_WORKFLOW.md').read_bytes(),
       'docs/MULTI_AGENT_QUALITY.md':(ROOT/'docs/QUALITY.md').read_bytes(),
       '.multi-agent/bin/engine.py':(ROOT/'scripts/engine.py').read_bytes(),
       '.multi-agent/bin/ci_project.py':(ROOT/'scripts/ci_project.py').read_bytes(),
       '.multi-agent/bin/github_gate.py':(ROOT/'scripts/github_gate.py').read_bytes(),
       '.multi-agent/bin/github_sync.py':(ROOT/'scripts/github_sync.py').read_bytes(),
       '.multi-agent/bin/metrics_ingest.py':(ROOT/'scripts/metrics_ingest.py').read_bytes(),
       '.github/workflows/multi-agent-quality.yml':(ROOT/'templates/multi-agent-quality.yml').read_bytes(),
       '.github/CODEOWNERS':(ROOT/'templates/CODEOWNERS').read_bytes(),
       '.multi-agent/policy.json':(ROOT/'gates/policy.json').read_bytes()}
    for role in ROLES:d[f'.codex/agents/{role}.toml']=(ROOT/f'agents/{role}.toml').read_bytes()
    return d

def init(project, template):
    if template not in ('standard','bugfix','embedded'): raise ValueError('bad template')
    files=payloads(template)
    extra={'.multi-agent/project.json','.multi-agent/state.json','.multi-agent/framework.lock',
           'tasks/TASK-TEMPLATE.md','docs/decisions/ADR-TEMPLATE.md'}
    for name in list(files)+list(extra):
        if (project/name).exists():raise ValueError(f'existing file; refusing overwrite: {project/name}')
    project.mkdir(parents=True,exist_ok=True)
    for name,data in files.items():
        p=project/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(data)
    proj=read_json(ROOT/'templates/project.json');proj['project']={'id':project.name,'type':template};proj['framework']['workflow']=template
    dump(project/'.multi-agent/project.json',proj)
    dump(project/'.multi-agent/state.json',read_json(ROOT/'templates/state.json'))
    lock={'version':read_json(ROOT/'framework.json')['version'],'mode':'pinned','managed':{name:sha(data) for name,data in files.items()}}
    dump(project/'.multi-agent/framework.lock',lock)
    (project/'tasks').mkdir(parents=True,exist_ok=True)
    (project/'docs/decisions').mkdir(parents=True,exist_ok=True)
    (project/'tasks/TASK-TEMPLATE.md').write_bytes((ROOT/'templates/task.md').read_bytes())
    (project/'docs/decisions/ADR-TEMPLATE.md').write_bytes((ROOT/'templates/ADR.md').read_bytes())
    for d in ('logs','reports/test','reports/review','reports/build','reports/integration'):(project/d).mkdir(parents=True,exist_ok=True)
    ignore=project/'.gitignore'
    ignore_txt='\n# multi-agent temporary data\n.multi-agent/runtime/\n'
    if ignore.exists():
        if '.multi-agent/runtime/' not in ignore.read_text(encoding='utf-8'):
            with ignore.open('a',encoding='utf-8') as fh:fh.write(ignore_txt)
    else:ignore.write_text(ignore_txt,encoding='utf-8')
    print('Initialized',project)

def validate(project, strict=True):
    errors=[]
    try:
        import tomllib
        lock=read_json(project/'.multi-agent/framework.lock')
        pj=read_json(project/'.multi-agent/project.json')
        if not pj['project']['id']:errors.append('project id missing')
        for name,expect in lock['managed'].items():
            f=project/name
            if not f.exists(): errors.append(f'missing: {name}')
            elif sha(f.read_bytes())!=expect:errors.append(f'modified managed file: {name}')
            if f.suffix=='.toml' and f.exists():
                try:tomllib.loads(f.read_text(encoding='utf-8'))
                except Exception as e:errors.append(f'invalid TOML {name}: {e}')
        for name in ('state.json','project.json'):
            read_json(project/'.multi-agent'/name)
    except Exception as e:errors.append(str(e))
    if errors:
        print('INVALID: '+'; '.join(errors),file=sys.stderr)
        if strict:sys.exit(1)
        return False
    print('VALID:',project)
    return True

def upgrade(project):
    """Forward-only migration from older managed sets; no overwrite of diverged files."""
    lock=read_json(project/'.multi-agent/framework.lock')
    for name,digest in lock['managed'].items():
        p=project/name
        if not p.exists() or sha(p.read_bytes())!=digest:
            raise ValueError(f'local modification or deletion: {name}; resolve manually before upgrade')
    fresh=payloads(read_json(project/'.multi-agent/project.json')['framework']['workflow'])
    # Removed upstream paths stay in project as unmanaged for safe migration.
    additions=set(fresh)-set(lock['managed'])
    for name in additions:
        if (project/name).exists():raise ValueError(f'new managed file already exists: {name}; resolve manually')
    for name,blob in fresh.items():
        file=project/name;file.parent.mkdir(parents=True,exist_ok=True)
        temp=file.with_name(file.name+'.upgrade.tmp')
        temp.write_bytes(blob);temp.replace(file)
    lock['version']=read_json(ROOT/'framework.json')['version']
    lock['managed']={name:sha(data) for name,data in fresh.items()}
    dump(project/'.multi-agent/framework.lock',lock)
    print('Upgraded:',project, 'to',lock['version'])

def install(dest):
    dest.mkdir(parents=True,exist_ok=True)
    target=dest/'multi-agent'
    if target.exists():raise ValueError(f'exists: {target}')
    target.write_text('#!/bin/sh\nexec python3 '+repr(str(ROOT/'scripts/multi_agent.py'))+' "$@"\n')
    target.chmod(0o755)
    print('Installed launcher:',target)

def main():
    ap=argparse.ArgumentParser(description='Codex multi-agent framework project manager')
    sub=ap.add_subparsers(dest='cmd',required=True)
    a=sub.add_parser('init');a.add_argument('--project',type=pathlib.Path,required=True);a.add_argument('--template',choices=('standard','bugfix','embedded'),default='standard')
    for name in ('validate','upgrade'):
        p=sub.add_parser(name);p.add_argument('--project',type=pathlib.Path,required=True)
    a=sub.add_parser('install');a.add_argument('--dest',type=pathlib.Path,default=pathlib.Path.home()/'.local/bin')
    x=ap.parse_args()
    try:
        if x.cmd=='init':init(x.project.resolve(),x.template)
        if x.cmd=='validate':validate(x.project.resolve())
        if x.cmd=='upgrade':upgrade(x.project.resolve())
        if x.cmd=='install':install(x.dest.expanduser().resolve())
    except Exception as e:print('ERROR:',e,file=sys.stderr);sys.exit(1)
if __name__=='__main__':main()
