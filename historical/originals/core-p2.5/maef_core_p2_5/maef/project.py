"""Project isolation and framework compatibility checks.

All paths are project-root relative; never accept paths escaping that root.
`check_static` is NOT proof of real Git approvals.
"""
from __future__ import annotations
import json
import subprocess
from dataclasses import dataclass
from pathlib import Path
import yaml
from .contracts import validate, digest


class ProjectError(RuntimeError):
    pass


def safe_path(root: Path, rel: str) -> Path:
    p = Path(rel)
    if p.is_absolute() or '..' in p.parts or '\\' in rel:
        raise ProjectError(f'unsafe relative path: {rel}')
    dest = (root / p).resolve()
    if not dest.is_relative_to(root.resolve()):
        raise ProjectError(f'path escapes project root: {rel}')
    return dest


def read_yaml(path: Path) -> dict:
    obj = yaml.safe_load(path.read_text(encoding='utf-8'))
    if not isinstance(obj, dict):
        raise ProjectError(f'expected YAML mapping: {path}')
    return obj


def git(root: Path, *args: str, check: bool = True) -> str:
    proc = subprocess.run(['git', '-C', str(root), *args], capture_output=True, text=True)
    if check and proc.returncode:
        raise ProjectError(f'git {args[0]} failed: {proc.stderr.strip()}')
    return proc.stdout.strip()


@dataclass(frozen=True)
class Project:
    root: Path
    descriptor: dict
    lock: dict
    policy: dict

    @property
    def id(self) -> str:
        return self.descriptor['project_id']

    @property
    def runtime(self) -> Path:
        rel = self.descriptor['paths']['runtime']
        return safe_path(self.root, rel)

    def task_files(self) -> dict[str, dict]:
        result = {}
        for path in sorted((self.root / 'work-items' / 'tasks').glob('TASK-*.yaml')):
            task = read_yaml(path)
            validate(task, 'task-definition')
            if task['project_id'] != self.id or task['definition_digest'] != digest(task['definition']):
                raise ProjectError(f'task project/digest mismatch: {path}')
            if task['id'] in result:
                raise ProjectError(f'duplicate task: {task["id"]}')
            result[task['id']] = task
        return result

    def validate_tasks(self) -> dict[str, dict]:
        tasks = self.task_files()
        modules_file = self.root / 'requirements' / 'modules.yaml'
        if not modules_file.exists():
            raise ProjectError('missing requirements/modules.yaml (v1.1 project contract)')
        modules_doc = read_yaml(modules_file)
        validate(modules_doc,'module-registry')
        if modules_doc['project_id'] != self.id:
            raise ProjectError('module registry project mismatch')
        known = {m['id'] for m in modules_doc['modules']}
        if len(known)!=len(modules_doc['modules']):
            raise ProjectError('duplicate module ID')
        for m in modules_doc['modules']:
            if any(dep not in known for dep in m['depends_on']):
                raise ProjectError(f'unknown dependency in module {m["id"]}')
        for ident, task in tasks.items():
            if task['definition']['owner_module'] not in known:
                raise ProjectError(f'{ident}: owner_module unknown')

            deps = task['definition']['depends_on']
            if ident in deps or any(d not in tasks for d in deps):
                raise ProjectError(f'invalid task dependency: {ident}')
        visiting, visited = set(), set()
        def walk(n: str) -> None:
            if n in visiting:
                raise ProjectError(f'cyclic task dependency: {n}')
            if n in visited:
                return
            visiting.add(n)
            for dependency in tasks[n]['definition']['depends_on']:
                walk(dependency)
            visiting.remove(n)
            visited.add(n)
        for n in tasks:
            walk(n)
        return tasks

    def assert_source(self, task: dict) -> None:
        head = task['definition']['source_commit']
        git(self.root, 'cat-file', '-e', f'{head}^{{commit}}')
        # Only commits from this project's Git history are permitted.
        reachable = subprocess.run(['git','-C',str(self.root),'merge-base','--is-ancestor',head,'HEAD'])
        if reachable.returncode:
            raise ProjectError('task source_commit is not reachable from project HEAD')

    def assert_delivery_ready(self, task: dict) -> None:
        """Fail closed until a real approval attestor is integrated.

        Static demo approvals and YAML `approved` flags are NOT trusted evidence.
        """
        if task['definition']['kind'] not in ('analysis', 'spike'):
            raise ProjectError('delivery execution needs trusted approval/baseline attestor (P2); P1 denies it')


def load_project(root: str | Path, *, framework_identity: dict | None = None) -> Project:
    root = Path(root).expanduser().resolve()
    if not root.is_dir():
        raise ProjectError(f'project not found: {root}')
    descriptor = read_yaml(root / '.multiagent' / 'project.yaml')
    lock = read_yaml(root / '.multiagent' / 'framework.lock.yaml')
    policy = read_yaml(root / '.multiagent' / 'policy.yaml')
    for kind, item in [('project', descriptor), ('framework-lock', lock), ('policy', policy)]:
        validate(item, kind)
    if any(x['project_id'] != descriptor['project_id'] for x in (policy,)):
        raise ProjectError('project ID mismatch in policy')
    if lock['contracts']['schema_version'] != '1.1':
        raise ProjectError('unsupported schema; P1 accepts only v1.1')
    if framework_identity is None:
        manifest = Path(__file__).resolve().parent / 'framework-build.json'
        framework_identity = json.loads(manifest.read_text(encoding='utf-8'))
    for key in ('commit', 'artifact_digest'):
        if lock['framework'][key] != framework_identity[key]:
            raise ProjectError(f'framework pin mismatch: {key}')
    for key in ('requirements', 'source', 'tests', 'runtime'):
        safe_path(root, descriptor['paths'][key])
    if (root / '.git').exists():
        relative=descriptor['paths']['runtime'].rstrip('/')+'/maef.sqlite3'
        ignored=subprocess.run(['git','-C',str(root),'check-ignore','-q',relative],capture_output=True)
        if ignored.returncode!=0:
            raise ProjectError(f'runtime DB must be git-ignored: {relative}')
        tracked=subprocess.run(['git','-C',str(root),'ls-files','--error-unmatch',relative],capture_output=True)
        if tracked.returncode==0:
            raise ProjectError('runtime DB is tracked by Git; refuse execution')
    proj = Project(root, descriptor, lock, policy)
    proj.validate_tasks()
    # No implicit mutation in loader; caller can explicitly initialize runtime.
    return proj
