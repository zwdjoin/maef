"""Read-only audit and non-destructive, explicit framework registration."""
from __future__ import annotations
from pathlib import Path
import json
import re
import os
import tempfile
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


def framework_status(path: str, runtime_version: str) -> dict:
    """Compare the running CLI with project-pinned MAEF and local Skill metadata."""
    root = project_root(path)
    lock_path = root / '.maef' / 'framework.lock.json'
    result = {
        'runtime_cli': {'status': 'AVAILABLE', 'version': runtime_version},
        'project_lock': {'status': 'UNKNOWN', 'path': '.maef/framework.lock.json', 'version': None},
        'project_skills': [],
        'host_plugin': {'status': 'UNKNOWN', 'reason': 'The CLI cannot inspect Codex host plugin activation or loaded copies.'},
        'comparisons': {},
    }
    if not lock_path.is_file() or lock_path.is_symlink():
        result['project_lock']['status'] = 'NOT_CONFIGURED'
    else:
        try:
            lock = json.loads(lock_path.read_text(encoding='utf-8'))
            version = lock.get('framework_version') if isinstance(lock, dict) else None
            if isinstance(version, str) and version.strip():
                result['project_lock'].update(status='AVAILABLE', version=version)
            else:
                result['project_lock'].update(status='INVALID', reason='framework_version is missing')
        except (OSError, ValueError, TypeError) as exc:
            result['project_lock'].update(status='INVALID', reason=str(exc))

    skill_roots = ('.agents/skills/maef-native-development', '.codex/skills/maef-native-development')
    for relative in skill_roots:
        version_path = root / relative / 'MAEF_VERSION.json'
        if not version_path.is_file() or version_path.is_symlink():
            continue
        entry = {'path': relative, 'status': 'UNKNOWN', 'version': None, 'git_commit': None}
        try:
            metadata = json.loads(version_path.read_text(encoding='utf-8'))
            if not isinstance(metadata, dict) or not isinstance(metadata.get('maef_version'), str):
                entry.update(status='INVALID', reason='maef_version is missing')
            else:
                entry.update(status='AVAILABLE', version=metadata['maef_version'],
                             git_commit=metadata.get('git_commit'),
                             plugin_version=metadata.get('plugin_version'))
        except (OSError, ValueError, TypeError) as exc:
            entry.update(status='INVALID', reason=str(exc))
        result['project_skills'].append(entry)

    lock_version = result['project_lock'].get('version')
    result['comparisons']['cli_vs_lock'] = (
        'MATCH' if lock_version == runtime_version else
        'MISMATCH' if lock_version and result['project_lock']['status'] == 'AVAILABLE' else 'UNKNOWN')
    for skill in result['project_skills']:
        result['comparisons'][f"cli_vs_skill:{skill['path']}"] = (
            'MATCH' if skill.get('version') == runtime_version and skill['status'] == 'AVAILABLE' else
            'MISMATCH' if skill.get('version') and skill['status'] == 'AVAILABLE' else 'UNKNOWN')
        result['comparisons'][f"lock_vs_skill:{skill['path']}"] = (
            'MATCH' if lock_version and skill.get('version') == lock_version and skill['status'] == 'AVAILABLE' else
            'MISMATCH' if lock_version and skill.get('version') and skill['status'] == 'AVAILABLE' else 'UNKNOWN')
    comparisons = list(result['comparisons'].values())
    incomplete = (result['project_lock']['status'] != 'AVAILABLE' or not result['project_skills'] or
                  any(skill['status'] != 'AVAILABLE' for skill in result['project_skills']))
    result['status'] = ('MISMATCH' if 'MISMATCH' in comparisons else
                        'UNKNOWN' if incomplete else
                        'MATCH' if comparisons and all(value == 'MATCH' for value in comparisons) else 'UNKNOWN')
    return result


def initialize(path: str, name: str, mode: str = 'standard') -> dict:
    root = project_root(path)
    if mode not in ('simple','standard','strict'):
        raise MAEFError('模式必须为 simple / standard / strict')
    cfg, directories, ignore = _init_targets(root)
    existing = _valid_project_config(cfg) if cfg.exists() else None
    if existing and (existing['name'] != name or existing['mode'] != mode):
        raise MAEFError('项目已初始化，禁止覆盖已有配置')

    # Preflight every target first, then create and verify directories before
    # writing the initialization record. A failed attempt can be retried.
    _prepare_init_directories(root, directories)
    if ignore.exists():
        if ignore.is_symlink() or not ignore.is_file():
            raise MAEFError('运行目录 .gitignore 不是普通文件，禁止覆盖')
    else:
        try:
            exclusive_write(ignore, '*\n!.gitignore\n')
        except OSError as exc:
            raise MAEFError(f'无法创建运行目录 .gitignore: {exc}') from exc
    if existing:
        if not cfg.is_file() or cfg.is_symlink():
            raise MAEFError('项目初始化配置不可用，禁止覆盖')
        _valid_project_config(cfg)
        return {'already_initialized': True, 'project': str(root)}
    data = {'schema_version': 1,'name': name,'mode': mode, 'initialized': now(),
            'knowledge_policy': 'capture-first-approval-required', 'release_gate': 'manual'}
    _write_config_exclusively(cfg, dump_json(data))
    _valid_project_config(cfg)
    if any(not directory.is_dir() or directory.is_symlink() for directory in directories):
        raise MAEFError('项目初始化未完成：必需目录缺失或不可用')
    return {'created': str(cfg), 'mode': mode}


def _init_targets(root: Path) -> tuple[Path, tuple[Path, ...], Path]:
    cfg = under(root, '.maef/project.json')
    directories = tuple(under(root, rel) for rel in
                        ('knowledge/inbox', 'knowledge/sessions', '.maef/feedback', '.maef/runtime'))
    ignore = under(root, '.maef/runtime/.gitignore')
    targets = [(path, True) for path in directories] + [(cfg, False), (ignore, False)]
    for target, final_is_directory in targets:
        current = root
        parts = target.relative_to(root).parts
        for index, part in enumerate(parts):
            current = current / part
            if not current.exists() and not current.is_symlink():
                continue
            if current.is_symlink():
                raise MAEFError(f'初始化路径不允许符号链接: {current.relative_to(root)}')
            final = index == len(parts) - 1
            expected_directory = not final or final_is_directory
            if expected_directory and not current.is_dir():
                raise MAEFError(f'初始化目录路径被普通文件占用: {current.relative_to(root)}')
            if not expected_directory and current.is_dir():
                raise MAEFError(f'初始化文件路径被目录占用: {current.relative_to(root)}')
            if not expected_directory and not current.is_file():
                raise MAEFError(f'初始化目标不是普通文件: {current.relative_to(root)}')
    return cfg, directories, ignore


def _valid_project_config(path: Path) -> dict:
    try:
        existing = json_read(path)
    except (OSError, ValueError, TypeError) as exc:
        raise MAEFError('项目初始化配置损坏，禁止自动重建') from exc
    if (not isinstance(existing, dict)
            or not isinstance(existing.get('name'), str) or not existing['name'].strip()
            or existing.get('mode') not in ('simple', 'standard', 'strict')
            or ('schema_version' in existing
                and (type(existing['schema_version']) is not int or existing['schema_version'] != 1))):
        raise MAEFError('项目初始化配置无效或版本不受支持，禁止自动重建')
    return existing


def _prepare_init_directories(root: Path, directories: tuple[Path, ...]) -> None:
    for directory in directories:
        try:
            directory.mkdir(parents=True, exist_ok=True)
        except OSError as exc:
            raise MAEFError(f'无法创建初始化目录 {directory.relative_to(root)}: {exc}') from exc
        if directory.is_symlink() or not directory.is_dir():
            raise MAEFError(f'初始化目录不可用: {directory.relative_to(root)}')


def _write_config_exclusively(path: Path, content: str) -> None:
    """Install a complete config atomically without replacing a racing file."""
    temporary = None
    try:
        fd, temporary = tempfile.mkstemp(prefix=f'.{path.name}.', suffix='.tmp', dir=path.parent)
        with os.fdopen(fd, 'w', encoding='utf-8') as handle:
            handle.write(content)
            handle.flush()
            os.fsync(handle.fileno())
        # A hard link creates the final path only if it does not already exist.
        # This keeps concurrent or user-created configs intact.
        os.link(temporary, path)
    except FileExistsError as exc:
        raise MAEFError(f'文件已存在，禁止覆盖: {path}') from exc
    except OSError as exc:
        raise MAEFError(f'无法安全写入项目初始化配置: {exc}') from exc
    finally:
        if temporary is not None:
            try:
                os.unlink(temporary)
            except FileNotFoundError:
                pass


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
