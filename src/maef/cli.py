"""Small, dependency-free MAEF CLI. Explicit actions only; no unattended model calls."""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

from . import __version__
from .choices import FEEDBACK_KINDS, KNOWLEDGE_CATEGORIES
from .common import MAEFError, project_root


def make_parser():
    p = argparse.ArgumentParser(prog='maef', description='MAEF 项目知识与任务治理 CLI')
    p.add_argument('--version', action='version', version=f'maef {__version__}')
    sub = p.add_subparsers(dest='area', required=True)
    usage = sub.add_parser('usage', help='离线统计结构化用量文件或本地 Codex 会话')
    us = usage.add_subparsers(dest='cmd', required=True)
    v = us.add_parser('report', help='生成确定性 Token、费用与活动报告')
    source = v.add_mutually_exclusive_group()
    source.add_argument('--source', action='append', help='明确指定 JSONL 事件文件，可重复')
    source.add_argument('--auto-codex', action='store_true', help='从本地 Codex Session 索引按需发现近期会话')
    v.add_argument('--source-format', choices=['maef', 'codex-native', 'codex-exec-json'],
                   help='显式输入格式；Exec JSON 只作累计快照统计，不能与 rollout 相加')
    v.add_argument('--codex-home', help='Codex 数据根目录；默认使用 CODEX_HOME 或 ~/.codex')
    v.add_argument('--project', help='本地 Codex 会话的项目目录筛选；默认当前目录')
    v.add_argument('--all-projects', action='store_true', help='自动发现时取消项目目录过滤')
    v.add_argument('--session-id', action='append', help='自动发现时只选择明确 Session ID，可重复')
    v.add_argument('--lookback-days', type=int, default=30, help='自动发现最近更新时间窗口（1–3650天，默认30）')
    v.add_argument('--links', help='可选活动关联 JSON')
    v.add_argument('--rates', help='可选版本化官方费率快照 JSON')
    v.add_argument('--from', dest='start', help='UTC 起始时间（ISO-8601，含）')
    v.add_argument('--until', help='UTC 结束时间（ISO-8601，不含）')
    v.add_argument('--group-by', help='分组维度；支持 source_type、project_id、session/thread/turn/agent、model 等')
    v.add_argument('--format', choices=['text', 'json'], default='text')
    project = sub.add_parser('project'); ps = project.add_subparsers(dest='cmd', required=True)
    v = ps.add_parser('scope-audit')
    for flag in ('path', 'base', 'head'): v.add_argument('--' + flag)
    v.add_argument('--task-id', action='append', default=[])
    v = ps.add_parser('audit'); v.add_argument('--path', required=True)
    v = ps.add_parser('init'); v.add_argument('--path', required=True); v.add_argument('--name', required=True)
    v.add_argument('--mode', default='standard', choices=['simple','standard','strict'],
                   help='记录项目协作强度标签；当前仅保存元数据，不切换工具或质量门禁（默认：standard）')
    v = ps.add_parser('scaffold'); v.add_argument('--path', required=True); v.add_argument('--apply', action='store_true')
    v = ps.add_parser('integrate'); v.add_argument('--path', required=True)
    v.add_argument('--framework-repo', required=True); v.add_argument('--apply', action='store_true')
    for cmd in ('deploy','upgrade'):
        v = ps.add_parser(cmd); v.add_argument('--path', required=True)
        v.add_argument('--profile', choices=['single-agent','codex-collaboration','project-sidecar'], default='single-agent' if cmd == 'deploy' else None)
        v.add_argument('--apply', action='store_true'); v.add_argument('--plan-file')
    v = ps.add_parser('reference-review'); v.add_argument('--path', required=True)
    v.add_argument('--reference', action='append', default=[]); v.add_argument('--evidence')
    v.add_argument('--apply', action='store_true'); v.add_argument('--plan-file')
    v = ps.add_parser('reference-review-recover'); v.add_argument('--path', required=True)
    v.add_argument('--operation', required=True); v.add_argument('--action', required=True, choices=['resume','rollback'])
    v = ps.add_parser('deployment-audit'); v.add_argument('--path', required=True)
    v = ps.add_parser('recover'); v.add_argument('--path', required=True)
    v.add_argument('--operation', required=True); v.add_argument('--action', required=True, choices=['resume','rollback'])
    v = ps.add_parser('deployment-clean'); v.add_argument('--path', required=True); v.add_argument('--operation', required=True)
    v = ps.add_parser('handover'); v.add_argument('--path', required=True)
    mode = v.add_mutually_exclusive_group(required=True); mode.add_argument('--create', action='store_true'); mode.add_argument('--recover', action='store_true')
    v.add_argument('--progress'); v.add_argument('--evidence'); v.add_argument('--next')

    progress = sub.add_parser('progress'); gs = progress.add_subparsers(dest='cmd', required=True)
    for cmd in ('init', 'record', 'check', 'recover'):
        v = gs.add_parser(cmd); v.add_argument('--project', required=True)
        if cmd == 'init':
            v.add_argument('--project-id', required=True)
            v.add_argument('--schema-version', type=int, choices=[2, 3], default=3,
                           help='新账本格式（默认3；已有v1/v2账本不会被转换）')
        if cmd == 'record':
            v.add_argument('--input', required=True)
            v.add_argument('--expected-revision', type=int, required=True)
            v.add_argument('--note', required=True)
        if cmd == 'recover':
            v.add_argument('--remote', action='store_true', help='显式查询远程分支及 GitHub PR/CI；失败时保留本地恢复结果并标记未知')
            v.add_argument('--evidence-path', action='append', default=[], help='重复指定仓库内已有证据文件或目录')
            v.add_argument('--evidence-commit', help='指定归档快照的完整 Git SHA')
            v.add_argument('--pr', type=int, action='append', default=[], help='与 --remote 一起指定需恢复提交列表的 PR')
            v.add_argument('--summary', action='store_true', help='只输出恢复决策所需摘要；详细证据仍可不加此选项读取')
    v = gs.add_parser('tasks', help='只读查询进度账本中的结构化任务和测试证据')
    v.add_argument('--project', required=True)
    v.add_argument('--task-id', action='append', default=[], help='重复指定任务ID以筛选结果')
    v.add_argument('--format', choices=['json'], default='json')
    v.add_argument('--limit', type=int, default=50)
    v.add_argument('--offset', type=int, default=0)
    v.add_argument('--evidence-limit', type=int, default=50,
                    help='每个任务最多返回的关联测试记录数（默认50，最大100）')
    v.add_argument('--max-bytes', type=int, default=1048576,
                    help='最大JSON输出字节数（默认1MiB，最大4MiB）')
    v = gs.add_parser('task-record'); v.add_argument('--project', required=True); v.add_argument('--task-id', required=True)
    v.add_argument('--input', required=True); v.add_argument('--expected-revision', type=int, required=True)
    v = gs.add_parser('test-record'); v.add_argument('--project', required=True); v.add_argument('--test-id', required=True)
    v.add_argument('--input', required=True)
    v = gs.add_parser('project-record'); v.add_argument('--project', required=True); v.add_argument('--input', required=True)
    v.add_argument('--expected-revision', type=int, required=True); v.add_argument('--note', required=True)
    v = gs.add_parser('migrate'); v.add_argument('--project', required=True)
    v.add_argument('--to', type=int, choices=[2, 3], required=True)
    v.add_argument('--expected-revision', type=int, required=True)
    v = gs.add_parser('rollback'); v.add_argument('--project', required=True)

    contract = sub.add_parser('contract'); cs = contract.add_subparsers(dest='cmd', required=True)
    v = cs.add_parser('validate'); v.add_argument('--path'); v.add_argument('--schema-version')

    requirement = sub.add_parser('requirement', help='在项目自有 Markdown 需求注册表中查重和核验状态')
    rs = requirement.add_subparsers(dest='cmd', required=True)
    v = rs.add_parser('check'); v.add_argument('--registry', required=True)

    k = sub.add_parser('knowledge'); ks = k.add_subparsers(dest='cmd', required=True)
    v = ks.add_parser('capture'); v.add_argument('--project', required=True)
    v.add_argument('--category', required=True, choices=sorted(KNOWLEDGE_CATEGORIES))
    v.add_argument('--source', required=True); v.add_argument('--source-ref', required=True)
    inp = v.add_mutually_exclusive_group(required=True)
    inp.add_argument('--input'); inp.add_argument('--text')
    for cmd in ('show','propose','approve','publish'):
        v = ks.add_parser(cmd); v.add_argument('--project', required=True); v.add_argument('--id', required=True)
        if cmd == 'propose': v.add_argument('--target', required=True)
        if cmd == 'approve': v.add_argument('--actor', required=True); v.add_argument('--evidence', required=True)
    v = ks.add_parser('reconcile'); v.add_argument('--project', required=True)

    task = sub.add_parser('task'); ts = task.add_subparsers(dest='cmd', required=True)
    for cmd in ('create','show','transition','lease','start','verify','finish','recover'):
        v = ts.add_parser(cmd); v.add_argument('--project', required=True); v.add_argument('--id', required=True)
        if cmd == 'create': v.add_argument('--title', required=True); v.add_argument('--requirement', default='')
        if cmd == 'transition':
            v.add_argument('--to', required=True); v.add_argument('--expected-revision', type=int, required=True)
            v.add_argument('--reason', required=True)
            v.add_argument('--owner'); v.add_argument('--token', type=int)
            v.add_argument('--recovery-evidence')
        if cmd == 'lease':
            v.add_argument('--owner', required=True); v.add_argument('--ttl', type=int, default=300)
            v.add_argument('--expected-revision', type=int, required=True)
        if cmd in ('start','verify','finish'):
            v.add_argument('--token', type=int, required=True); v.add_argument('--owner', required=True)
            v.add_argument('--expected-revision', type=int, required=True)
        if cmd in ('verify','finish'): v.add_argument('--test-id', required=True,
                                                       help='Progress 中关联到当前任务的有效 PASS Test Record ID')
        if cmd == 'finish': v.add_argument('--evidence', required=True,
                                           help='必须与 Test Record 的 artifact 路径一致')
        if cmd == 'recover':
            v.add_argument('--reason', required=True,
                           help='说明恢复原因；只允许过期的 LEASED / RUNNING / VERIFYING 任务，恢复后进入 BLOCKED')
            v.add_argument('--expected-revision', type=int, required=True)
            v.add_argument('--recovered-by', required=True)

    v = sub.add_parser('context'); vs = v.add_subparsers(dest='cmd', required=True)
    v = vs.add_parser('build'); v.add_argument('--project', required=True); v.add_argument('--task')
    v.add_argument('--limit', type=int, default=16000)

    v = sub.add_parser('session'); vs = v.add_subparsers(dest='cmd', required=True)
    v = vs.add_parser('archive'); v.add_argument('--project', required=True); v.add_argument('--input', required=True)
    v.add_argument('--source', required=True, choices=['chatgpt','codex','other'])
    v.add_argument('--source-ref', required=True)

    v = sub.add_parser('feedback'); vs = v.add_subparsers(dest='cmd', required=True)
    v = vs.add_parser('capture'); v.add_argument('--project', required=True)
    v.add_argument('--kind', required=True, choices=FEEDBACK_KINDS)
    v.add_argument('--summary', required=True); v.add_argument('--evidence', required=True)
    v = vs.add_parser('import'); v.add_argument('--project', required=True)
    v.add_argument('--framework-repo', required=True); v.add_argument('--id', required=True)

    v = sub.add_parser('doctor'); v.add_argument('--project')
    v = sub.add_parser('events'); v.add_argument('--project', required=True); v.add_argument('--limit', type=int, default=20)
    return p


def execute(a):
    if a.area == 'usage':
        from . import usage, usage_codex
        dimensions = ([item for item in a.group_by.split(',') if item] if a.group_by else None)
        if a.auto_codex:
            if a.source_format is not None:
                raise MAEFError('--source-format cannot be combined with --auto-codex')
            result = usage_codex.auto_report(
                codex_home=a.codex_home, project_path=a.project, all_projects=a.all_projects,
                session_ids=a.session_id, since=a.start, lookback_days=a.lookback_days,
                links=a.links, rates=a.rates,
                group_by=dimensions or ['source_type', 'model_id', 'session_id'],
                start=a.start, until=a.until)
        else:
            if not a.source:
                raise MAEFError('provide --source or use --auto-codex')
            if a.codex_home or a.project or a.all_projects or a.session_id:
                raise MAEFError('Codex discovery options require --auto-codex')
            source_format = a.source_format or 'maef'
            if source_format == 'codex-native':
                reporter = usage_codex.report
            elif source_format == 'codex-exec-json':
                reporter = usage_codex.report_exec_json
            else:
                reporter = usage.report
            result = reporter(a.source, links=a.links, rates=a.rates,
                              group_by=dimensions, start=a.start, until=a.until)
        return usage.render_text(result) if a.format == 'text' else result
    if a.area == 'progress':
        from . import progress
        if a.cmd == 'init': return progress.initialize(a.project, a.project_id, a.schema_version)
        if a.cmd == 'record': return progress.record(a.project, a.input, a.expected_revision, a.note)
        if a.cmd == 'task-record': return progress.task_record(a.project, a.task_id, a.input, a.expected_revision)
        if a.cmd == 'test-record': return progress.test_record(a.project, a.test_id, a.input)
        if a.cmd == 'project-record': return progress.project_record(a.project, a.input, a.expected_revision, a.note)
        if a.cmd == 'check': return progress.check(a.project)
        if a.cmd == 'tasks':
            return progress.tasks(a.project, task_ids=a.task_id, limit=a.limit, offset=a.offset,
                                  evidence_limit=a.evidence_limit, max_bytes=a.max_bytes)
        if a.cmd == 'migrate': return progress.migrate(a.project, a.to, a.expected_revision)
        if a.cmd == 'rollback': return progress.rollback(a.project)
        result = progress.recover(a.project, remote=a.remote, evidence_paths=a.evidence_path, pr_numbers=a.pr,
                                  evidence_commit=a.evidence_commit)
        return _progress_recovery_summary(result) if a.summary else result
    if a.area == 'requirement':
        from . import requirements
        return requirements.check_registry(a.registry)
    if a.area == 'contract':
        from .contract_validation import validate_project
        return validate_project(a.path, a.schema_version)
    if a.area == 'project':
        from . import projects
        if a.cmd == 'scope-audit':
            from .scope_audit import audit
            return audit(a.path, a.base, a.head, a.task_id)
        if a.cmd == 'audit': return projects.audit(a.path)
        if a.cmd == 'init': return projects.initialize(a.path, a.name, a.mode)
        if a.cmd == 'integrate': return projects.integrate(a.path, a.framework_repo, a.apply)
        if a.cmd == 'scaffold': return projects.scaffold(a.path, a.apply)
        if a.cmd in ('deploy','upgrade'):
            from . import deployment
            if a.apply:
                if not a.plan_file: raise MAEFError('--apply requires --plan-file')
                return deployment.apply(a.path, a.plan_file)
            if a.plan_file: raise MAEFError('--plan-file is valid only with --apply')
            return deployment.plan(a.path, a.profile)
        if a.cmd == 'reference-review':
            from . import reference_review
            if a.apply:
                if not a.plan_file or a.reference or a.evidence: raise MAEFError('--apply requires only --plan-file')
                return reference_review.apply(a.path, a.plan_file)
            if a.plan_file or not a.reference or not a.evidence: raise MAEFError('plan requires --reference and --evidence')
            return reference_review.plan(a.path, a.reference, a.evidence)
        if a.cmd == 'reference-review-recover':
            from .reference_review import recover
            return recover(a.path, a.operation, a.action)
        if a.cmd == 'deployment-audit':
            from .deployment import audit
            return audit(a.path)
        if a.cmd == 'recover':
            from .deployment import recover
            return recover(a.path, a.operation, a.action)
        if a.cmd == 'deployment-clean':
            from .deployment import clean
            return clean(a.path, a.operation)
        if a.cmd == 'handover':
            from .deployment import handover
            return handover(a.path, 'recover' if a.recover else 'create', a.progress, a.evidence, a.next)

    if a.area == 'doctor':
        codex = shutil.which('codex')
        version = None
        if codex:
            res = subprocess.run([codex,'--version'],capture_output=True,text=True,timeout=10)
            version = res.stdout.strip() if res.returncode == 0 else '未验证'
        info = {'maef':__version__, 'python':sys.version.split()[0], 'codex':codex,
                'codex_version':version, 'note':'仅检测可执行文件，不代表 CLI runner 已通过端到端验证'}
        if a.project:
            from . import projects
            info['project'] = projects.audit(a.project)
            info['framework_compatibility'] = projects.framework_status(a.project, __version__)
        return info

    if a.area == 'context':
        from . import context
        return context.build(a.project,a.task,a.limit)

    if a.area == 'feedback':
        from . import feedback
        if a.cmd == 'capture': return feedback.capture(a.project,a.kind,a.summary,a.evidence)
        return feedback.import_feedback(a.project,a.framework_repo,a.id)

    from .storage import Store
    if a.area == 'knowledge' or a.area == 'session':
        from . import knowledge
    if a.area == 'task':
        from . import tasks
    root = project_root(a.project)
    store = Store(root)
    try:
        if a.area == 'knowledge':
            if a.cmd == 'capture':
                body = Path(a.input).read_text(encoding='utf-8') if a.input else a.text
                return knowledge.capture(store,root,body,category=a.category,source=a.source,source_ref=a.source_ref)
            if a.cmd == 'show': return knowledge.get(store,a.id)
            if a.cmd == 'propose': return knowledge.propose(store,a.id,a.target)
            if a.cmd == 'approve': return knowledge.approve(store,root,a.id,a.actor,a.evidence)
            if a.cmd == 'publish': return knowledge.publish(store,root,a.id)
            if a.cmd == 'reconcile': return knowledge.reconcile(store,root)
        if a.area == 'session':
            return knowledge.capture(store,root,Path(a.input).read_text(encoding='utf-8'),
                                     category='session',source=a.source,source_ref=a.source_ref)
        if a.area == 'task':
            if a.cmd == 'create': return tasks.create(store,a.id,a.title,a.requirement)
            if a.cmd == 'show': return tasks.get(store,a.id)
            if a.cmd == 'transition':
                return tasks.transition(store,a.id,a.to,a.expected_revision,a.reason,a.owner,a.token,a.recovery_evidence)
            if a.cmd == 'lease': return tasks.lease(store,a.id,a.owner,a.ttl,a.expected_revision)
            if a.cmd == 'start': return tasks.start(store,a.id,a.token,a.owner,a.expected_revision)
            if a.cmd == 'verify': return tasks.verify(store,a.id,a.token,a.owner,a.expected_revision,a.test_id)
            if a.cmd == 'finish': return tasks.finish(store,root,a.id,a.token,a.owner,a.expected_revision,a.evidence,a.test_id)
            if a.cmd == 'recover': return tasks.recover(store,a.id,a.reason,a.expected_revision,a.recovered_by)
        if a.area == 'events':
            rows = store.con.execute('SELECT * FROM events ORDER BY id DESC LIMIT ?', (max(1,min(a.limit,100)),)).fetchall()
            return [dict(row) for row in rows]
    finally:
        store.close()
    raise MAEFError('不支持的操作')


def _progress_recovery_summary(result):
    """Preserve decision-critical recovery facts while omitting verbose details."""
    def select(value, fields):
        if not isinstance(value, dict):
            return value
        return {key: value[key] for key in fields if key in value}

    remote = result.get('remote_sync', {})
    refs = remote.get('ref_query', {})
    pr_query = remote.get('pull_request_query', {})
    mainline = result.get('mainline_integration', {})
    handover = result.get('handover', {})
    historical = result.get('historical_evidence', {})
    latest_handover = handover.get('latest')
    if isinstance(latest_handover, dict):
        latest_handover = select(latest_handover, ('path', 'commit', 'modified_at', 'selection',
                                                    'section', 'section_date'))
    elif isinstance(latest_handover, list):
        latest_handover = [select(item, ('path', 'commit', 'modified_at', 'selection', 'section',
                                        'section_date')) for item in latest_handover]
    else:
        latest_handover = None
    def summarize_pr(item):
        summary = select(item, ('number', 'title', 'state', 'url', 'headRefName', 'headRefOid',
                                'headRepository', 'baseRefName', 'mergeCommit', 'mergedAt', 'updatedAt'))
        checks = item.get('statusCheckRollup')
        if isinstance(checks, list):
            summary['checks'] = [select(check, ('name', 'context', 'state', 'status', 'conclusion',
                                                 'workflowName', 'startedAt', 'completedAt', 'detailsUrl',
                                                 'targetUrl')) for check in checks]
        elif checks is not None:
            summary['checks'] = checks
        ci = item.get('ci_evidence')
        if isinstance(ci, dict):
            summary['ci_evidence'] = select(ci, ('head_commit', 'status'))
            summary['ci_evidence']['check_count'] = len(ci.get('checks', []))
        return summary
    return {
        'detail_level': 'summary',
        'status': result.get('status'),
        'exit_code': result.get('exit_code'),
        'revision': result.get('revision'),
        'schema_version': result.get('schema_version'),
        'task_revisions': result.get('task_revisions', {}),
        'current_head': result.get('current_head'),
        'current_branch': result.get('current_branch'),
        'repository_root': result.get('repository_root'),
        'checkpoint': result.get('checkpoint'),
        'checkpoint_consistency': result.get('checkpoint_consistency', []),
        'checkpoint_mainline': result.get('checkpoint_mainline', {'status': 'UNKNOWN', 'reason': 'NOT_REPORTED'}),
        'task_stages': result.get('task_stages', {}),
        'task_verification': result.get('task_verification', {}),
        'task_recovery': result.get('task_recovery', {}),
        'execution_candidates': result.get('execution_candidates', []),
        'task_pr_reconciliation': result.get('task_pr_reconciliation', {}),
        'task_pr_candidates': result.get('task_pr_candidates', {}),
        'test_integration': result.get('test_integration', {}),
        'mainline_advancements': result.get('mainline_advancements', []),
        'unknown_tasks': result.get('unknown_tasks', []),
        'test_results': result.get('test_results', {}),
        'test_evidence': [select(item, ('test_id', 'task_ids', 'result', 'commit', 'artifact',
                                          'matches_implementation', 'task_comparisons', 'required_by',
                                          'applicability_status', 'applicability_reason', 'test_contract_version',
                                          'test_definition_sha256', 'execution_environment_state',
                                          'execution_environment_fingerprint', 'evidence_snapshot_sha256',
                                          'evidence_status', 'test_integration',
                                          'superseded_by'))
                          for item in result.get('test_evidence', [])],
        'stale_tests': result.get('stale_tests', []),
        'unknown_tests': result.get('unknown_tests', []),
        'failed_tests': result.get('failed_tests', []),
        'unresolved_tests': result.get('unresolved_tests', []),
        'stale_tasks': result.get('stale_tasks', []),
        'dirty_paths': result.get('dirty_paths', []),
        'issues': result.get('issues', []),
        'progress_ledger': result.get('progress_ledger'),
        'actual_development': select(result.get('actual_development', {}),
                                     ('current_branch', 'head', 'dirty_paths', 'worktrees',
                                      'candidate_branches', 'local_branch_count', 'worktree_paths')),
        'remote_sync': {
            'query_status': remote.get('query_status'),
            'live_remote_refs_checked': remote.get('live_remote_refs_checked'),
            'other_device_results': remote.get('other_device_results'),
            'ref_query': select(refs, ('status', 'remotes')),
            'pull_request_query': select(pr_query, ('requested', 'status', 'repository', 'truncated', 'error')),
            'task_pr_candidate_metrics': remote.get('task_pr_candidate_metrics', {}),
            'pull_requests': [summarize_pr(item) for item in remote.get('pull_requests', [])],
            'branch_sync': [select(item, ('name', 'upstream', 'sync_state', 'ahead_of_cached_upstream',
                                           'behind_cached_upstream', 'commits_not_in_mainline_ref'))
                            for item in remote.get('branch_sync', [])],
        },
        'mainline_integration': {
            'references': mainline.get('references', {}),
            'commits_since_current_head': mainline.get('commits_since_current_head', []),
            'reference_freshness': mainline.get('reference_freshness'),
        },
        'handover': {
            'latest': latest_handover,
            'consistency': select(handover.get('consistency', {}),
                                  ('status', 'conflicts', 'historical_conflicts', 'stale_current_summaries',
                                   'unknown_current_pr_states')),
            'authorization_refs': [select(item, ('change_id', 'status', 'authenticated'))
                                   for item in handover.get('authorization_refs', [])],
            'formal_acceptance_references': handover.get('formal_acceptance_references', []),
        },
        'historical_evidence': select(historical, ('status', 'snapshot_sha', 'current_run',
                                                    'formal_acceptance', 'issues')),
        'actual_development_progress': [select(item, ('name', 'commit', 'upstream', 'sync_state',
                                                       'commits_not_in_mainline_ref', 'integration_state',
                                                       'pull_requests'))
                                       for item in result.get('actual_development_progress', [])],
        'formal_acceptance': result.get('formal_acceptance'),
        'warnings': result.get('warnings', []),
        'revalidation_required': result.get('revalidation_required'),
        'ready_to_resume': result.get('ready_to_resume'),
        'next_action': result.get('next_action'),
        'notice': result.get('notice'),
        'omitted_detail_sections': ['historical_evidence.entries', 'remote_sync.pr_commit_history',
                                    'remote_sync.tracking_refs', 'remote_sync.live_refs',
                                    'remote_sync.full pull request records and check annotations',
                                    'remote_sync.full branch comparisons',
                                    'mainline_integration.branches', 'handover.source document contents',
                                    'handover.project_status_sources', 'test command and raw artifact contents'],
    }


def main():
    try:
        args = make_parser().parse_args()
        result = execute(args)
        if isinstance(result,str): print(result)
        else: print(json.dumps(result,ensure_ascii=False,indent=2))
    except (MAEFError, FileNotFoundError, ValueError) as e:
        print(f'MAEF 错误: {e}', file=sys.stderr)
        return 2
    except OSError as e:
        if 'args' in locals() and (args.area == 'progress' or (args.area == 'project' and args.cmd in (
                'deploy', 'upgrade', 'deployment-audit', 'recover', 'deployment-clean', 'handover', 'reference-review', 'reference-review-recover'))):
            print(f'MAEF 错误: {e}', file=sys.stderr)
            return 2
        raise
    if args.area in ('contract', 'progress', 'requirement'): return result['exit_code']
    if args.area == 'project' and args.cmd == 'scope-audit': return result['exit_code']
    return 0

if __name__ == '__main__':
    raise SystemExit(main())
