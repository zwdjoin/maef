"""Read-only audit and non-destructive, explicit framework registration."""
from __future__ import annotations
from pathlib import Path
import re
from .common import MAEFError, git, now, exclusive_write, dump_json, json_read, project_root, under
from . import __version__


def audit(path: str) -> dict:
    root = project_root(path)
    items = ['AGENTS.md','CONTEXT.md','HANDOVER.md','PROJECT_STATUS.md',
             '.maef/project.json','.maef/integration.json','.maef/framework.lock.json','.maef/adapter.json']
    return {
        'root': str(root),
        'branch': git(root, 'branch', '--show-current', required=False),
        'commit': git(root, 'rev-parse', 'HEAD', required=False),
        'dirty': bool(git(root, 'status', '--porcelain', required=False)),
        'remote': git(root, 'remote', 'get-url', 'origin', required=False),
        'files': {item: (root/item).is_file() for item in items},
        'note': '仅盘点通用项目入口文件和 Git 状态，不代表规范完整、框架兼容或产品验收通过'
    }


def initialize(path: str, name: str, mode: str = 'standard') -> dict:
    root = project_root(path)
    if mode not in ('simple','standard','strict'):
        raise MAEFError('模式必须为 simple / standard / strict')
    cfg = under(root, '.maef/project.json')
    if cfg.exists():
        existing = json_read(cfg)
        if existing.get('name') == name and existing.get('mode') == mode:
            return {'already_initialized': True, 'project': str(root)}
        raise MAEFError('项目已初始化，禁止覆盖已有配置')
    data = {'schema_version': 1,'name': name,'mode': mode, 'initialized': now(),
            'knowledge_policy': 'capture-first-approval-required', 'release_gate': 'manual'}
    exclusive_write(cfg, dump_json(data))
    for directory in ('knowledge/inbox','knowledge/sessions','.maef/feedback','.maef/runtime'):
        under(root, directory).mkdir(parents=True, exist_ok=True)
    ignore = under(root, '.maef/runtime/.gitignore')
    if not ignore.exists():
        exclusive_write(ignore, '*\n!.gitignore\n')
    return {'created': str(cfg), 'mode': mode}


def _project_name(root: Path) -> str:
    config = root / '.maef/project.json'
    if config.is_file():
        value = json_read(config).get('name')
        if isinstance(value, str) and value.strip():
            return value.strip()
    return root.name


def _project_slug(name: str) -> str:
    slug = re.sub(r'[^a-z0-9]+', '-', name.lower()).strip('-')
    return slug or 'project'


def integrate(path: str, framework_repo: str, apply: bool) -> dict:
    root = project_root(path)
    framework = project_root(framework_repo)
    source_sha = git(framework, 'rev-parse', 'HEAD')
    name = _project_name(root)
    lock = under(root, '.maef/integration.json')
    legacy_lock = under(root, '.maef/framework.lock.json')
    adapter = under(root, '.maef/adapter.json')
    proposal = under(root, f'.maef/compatibility/{_project_slug(name).upper()}_MAEF_INTEGRATION_PROPOSAL.md')
    fields = {'framework':'maef-core', 'version':__version__, 'commit':source_sha,
              'status':'CANDIDATE_UNVERIFIED', 'approved':False,
              'capabilities':['knowledge-capture','task-state','fencing','sqlite-outbox','handover']}
    mapping = {'schema_version':1,'status':'PROPOSED','project':name,
               'static_tasks':None, 'framework_task_state':'.maef/runtime/state.sqlite3',
               'existing_lock':None, 'existing_adapter':None,
               'note':'候选映射不修改消费项目需求、任务、规范、验收或已有工程配置'}
    proposal_text = (f'# MAEF 集成提案：{name}\n\n框架 {__version__} @ `{source_sha}`\n\n'
         '- 状态：PROPOSED / UNVERIFIED / NOT_ACCEPTED。\n'
         '- 项目需求、业务规则、任务范围、授权和正式验收均由消费项目自行维护。\n'
         '- 此提案只记录候选框架版本，不修改项目配置、任务、规范或验收状态。\n'
         '- 请由项目维护者审查所需能力、接口映射、权限及验证方案后，再决定是否接受。\n')
    result = {'project':str(root),'project_name':name,'framework_commit':source_sha,'dry_run':not apply,
              'would_create':[str(lock),str(adapter),str(proposal)]}
    if any(p.exists() for p in (lock,adapter,proposal)):
        raise MAEFError('检测到已有 MAEF 集成资产，禁止覆盖；先进行差异审查')
    if legacy_lock.exists():
        try:
            old = json_read(legacy_lock)
        except Exception as exc:
            raise MAEFError('检测到旧版或无法识别的 MAEF 锁文件，禁止覆盖') from exc
        if not (isinstance(old, dict) and old.get('schema') == 1
                and old.get('profile') in ('single-agent', 'codex-collaboration', 'project-sidecar')
                and isinstance(old.get('managed'), dict)):
            raise MAEFError('检测到旧版集成锁，禁止覆盖；请先审查现有集成资产')
    if not apply:
        return result
    if not (root/'.maef/project.json').is_file():
        raise MAEFError('请先 maef project init')
    exclusive_write(lock, dump_json(fields))
    exclusive_write(adapter, dump_json(mapping))
    exclusive_write(proposal, proposal_text)
    result['created'] = result['would_create']
    return result


PROJECT_DIRECTORIES = (
    '.agents/roles','.agents/workflows','.agents/policies',
    'knowledge/inbox','knowledge/sessions',
    'docs/vision','docs/requirements','docs/research','docs/architecture',
    'docs/design','docs/decisions','docs/verification','docs/operations',
    'management/roadmap','management/tasks','management/changes',
    'management/baselines','management/releases',
    'tests/unit','tests/integration','tests/system',
    'quality/reports','quality/metrics',
)


def scaffold(path: str, apply: bool) -> dict:
    """Create missing directory markers only. Never changes existing project files."""
    root = project_root(path)
    missing = []
    for rel in PROJECT_DIRECTORIES:
        directory = under(root, rel)
        if not directory.is_dir():
            missing.append(rel)
    result = {'project':str(root), 'dry_run':not apply, 'missing_directories':missing}
    if not apply:
        return result
    for rel in missing:
        directory = under(root, rel)
        directory.mkdir(parents=True, exist_ok=True)
        marker = directory / '.gitkeep'
        if not marker.exists():
            exclusive_write(marker, '# 由 MAEF 创建的空目录标识，允许后续替换为实际工程资料。\n')
    result['created'] = missing
    return result
