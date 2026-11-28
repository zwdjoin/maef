"""Read-only audit and non-destructive, explicit framework registration."""
from __future__ import annotations
from pathlib import Path
from .common import MAEFError, git, now, exclusive_write, dump_json, json_read, project_root, under
from . import __version__


def audit(path: str) -> dict:
    root = project_root(path)
    items = ['AGENTS.md','CONTEXT.md','HANDOVER.md','PROJECT_STATUS.md',
             'engineering/framework.lock.yaml','engineering/maef_adapter.yaml',
             '.maef/project.json','.maef/framework.lock.json']
    return {
        'root': str(root),
        'branch': git(root, 'branch', '--show-current', required=False),
        'commit': git(root, 'rev-parse', 'HEAD', required=False),
        'dirty': bool(git(root, 'status', '--porcelain', required=False)),
        'remote': git(root, 'remote', 'get-url', 'origin', required=False),
        'files': {item: (root/item).is_file() for item in items},
        'note': '仅盘点文件存在性和 Git 状态，不代表规范完整、框架兼容或 M0 验收通过'
    }


def initialize(path: str, name: str, mode: str = 'strict') -> dict:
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


def integrate(path: str, framework_repo: str, apply: bool) -> dict:
    root = project_root(path)
    framework = project_root(framework_repo)
    source_sha = git(framework, 'rev-parse', 'HEAD')
    lock = under(root, '.maef/framework.lock.json')
    adapter = under(root, '.maef/adapter.json')
    proposal = under(root, '.maef/compatibility/UIM_MAEF_INTEGRATION_PROPOSAL.md')
    fields = {'framework':'maef-core', 'version':__version__, 'commit':source_sha,
              'status':'CANDIDATE_UNVERIFIED', 'approved':False,
              'capabilities':['knowledge-capture','task-state','fencing','sqlite-outbox','handover']}
    mapping = {'schema_version':1,'status':'PROPOSED',
               'static_tasks':'engineering/tasks/', 'framework_task_state':'.maef/runtime/state.sqlite3',
               'existing_lock':'engineering/framework.lock.yaml',
               'existing_adapter':'engineering/maef_adapter.yaml',
               'note':'不修改 UIM 静态任务、规范、验收或已有工程配置'}
    proposal_text = (f'# MAEF → UIM 集成提案\n\n框架 {__version__} @ `{source_sha}`\n\n'
         '- 状态：PROPOSED / UNVERIFIED / NOT_ACCEPTED。\n'
         '- UIM SPEC-001 D1–D9 仅总体方向确认，不是完整规范批准。\n'
         '- M0 审计未通过；不得自动解锁现有 171 个候选任务。\n'
         '- 本适配阶段不修改 `engineering/framework.lock.yaml`、`engineering/maef_adapter.yaml`。\n'
         '- 应由 UIM 负责人审查映射、租约/隔离/恢复/CI 兼容性后再同步已有锁文件。\n'
         '- 仅增加候选项目配置，非正式安装或验收通过声明。\n')
    result = {'project':str(root),'framework_commit':source_sha,'dry_run':not apply,
              'would_create':[str(lock),str(adapter),str(proposal)]}
    if any(p.exists() for p in (lock,adapter,proposal)):
        raise MAEFError('检测到已有 MAEF 集成资产，禁止覆盖；先进行差异审查')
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
