"""Small, dependency-free MAEF CLI. Explicit actions only; no unattended model calls."""
from __future__ import annotations
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys
from . import __version__
from .common import MAEFError, project_root
from .storage import Store
from . import projects, tasks, knowledge, feedback, context


def make_parser():
    p = argparse.ArgumentParser(prog='maef', description='MAEF 项目知识与任务治理 CLI')
    p.add_argument('--version', action='version', version=f'maef {__version__}')
    sub = p.add_subparsers(dest='area', required=True)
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
        if cmd == 'init': v.add_argument('--project-id', required=True)
        if cmd == 'record':
            v.add_argument('--input', required=True)
            v.add_argument('--expected-revision', type=int, required=True)
            v.add_argument('--note', required=True)
        if cmd == 'recover':
            v.add_argument('--remote', action='store_true', help='显式查询远程分支及 GitHub PR/CI；失败时保留本地恢复结果并标记未知')
            v.add_argument('--evidence-path', action='append', default=[], help='重复指定仓库内已有证据文件或目录')
            v.add_argument('--evidence-commit', help='指定归档快照的完整 Git SHA')
            v.add_argument('--pr', type=int, action='append', default=[], help='与 --remote 一起指定需恢复提交列表的 PR')

    contract = sub.add_parser('contract'); cs = contract.add_subparsers(dest='cmd', required=True)
    v = cs.add_parser('validate'); v.add_argument('--path'); v.add_argument('--schema-version')

    requirement = sub.add_parser('requirement', help='在项目自有 Markdown 需求注册表中查重和核验状态')
    rs = requirement.add_subparsers(dest='cmd', required=True)
    v = rs.add_parser('check'); v.add_argument('--registry', required=True)

    k = sub.add_parser('knowledge'); ks = k.add_subparsers(dest='cmd', required=True)
    v = ks.add_parser('capture'); v.add_argument('--project', required=True)
    v.add_argument('--category', required=True, choices=sorted(knowledge.CATEGORIES))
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
        if cmd == 'lease': v.add_argument('--owner', required=True); v.add_argument('--ttl', type=int, default=300)
        if cmd in ('start','verify','finish'): v.add_argument('--token', type=int, required=True)
        if cmd == 'finish': v.add_argument('--evidence', required=True)
        if cmd == 'recover': v.add_argument('--reason', required=True,
                                           help='说明恢复原因；只允许过期的 LEASED / RUNNING / VERIFYING 任务，恢复后进入 BLOCKED')

    v = sub.add_parser('context'); vs = v.add_subparsers(dest='cmd', required=True)
    v = vs.add_parser('build'); v.add_argument('--project', required=True); v.add_argument('--task')
    v.add_argument('--limit', type=int, default=16000)

    v = sub.add_parser('session'); vs = v.add_subparsers(dest='cmd', required=True)
    v = vs.add_parser('archive'); v.add_argument('--project', required=True); v.add_argument('--input', required=True)
    v.add_argument('--source', required=True, choices=['chatgpt','codex','other'])
    v.add_argument('--source-ref', required=True)

    v = sub.add_parser('feedback'); vs = v.add_subparsers(dest='cmd', required=True)
    v = vs.add_parser('capture'); v.add_argument('--project', required=True)
    v.add_argument('--kind', required=True, choices=feedback.KINDS)
    v.add_argument('--summary', required=True); v.add_argument('--evidence', required=True)
    v = vs.add_parser('import'); v.add_argument('--project', required=True)
    v.add_argument('--framework-repo', required=True); v.add_argument('--id', required=True)

    v = sub.add_parser('doctor'); v.add_argument('--project')
    v = sub.add_parser('events'); v.add_argument('--project', required=True); v.add_argument('--limit', type=int, default=20)
    return p


def execute(a):
    if a.area == 'progress':
        from . import progress
        if a.cmd == 'init': return progress.initialize(a.project, a.project_id)
        if a.cmd == 'record': return progress.record(a.project, a.input, a.expected_revision, a.note)
        if a.cmd == 'check': return progress.check(a.project)
        return progress.recover(a.project, remote=a.remote, evidence_paths=a.evidence_path, pr_numbers=a.pr,
                                evidence_commit=a.evidence_commit)
    if a.area == 'requirement':
        from . import requirements
        return requirements.check_registry(a.registry)
    if a.area == 'contract':
        from .contract_validation import validate_project
        return validate_project(a.path, a.schema_version)
    if a.area == 'project':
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
        if a.project: info['project'] = projects.audit(a.project)
        return info

    if a.area == 'context':
        return context.build(a.project,a.task,a.limit)

    if a.area == 'feedback':
        if a.cmd == 'capture': return feedback.capture(a.project,a.kind,a.summary,a.evidence)
        return feedback.import_feedback(a.project,a.framework_repo,a.id)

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
            if a.cmd == 'transition': return tasks.transition(store,a.id,a.to,a.expected_revision,a.reason)
            if a.cmd == 'lease': return tasks.lease(store,a.id,a.owner,a.ttl)
            if a.cmd == 'start': return tasks.start(store,a.id,a.token)
            if a.cmd == 'verify': return tasks.verify(store,a.id,a.token)
            if a.cmd == 'finish': return tasks.finish(store,root,a.id,a.token,a.evidence)
            if a.cmd == 'recover': return tasks.recover(store,a.id,a.reason)
        if a.area == 'events':
            rows = store.con.execute('SELECT * FROM events ORDER BY id DESC LIMIT ?', (max(1,min(a.limit,100)),)).fetchall()
            return [dict(row) for row in rows]
    finally:
        store.close()
    raise MAEFError('不支持的操作')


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
