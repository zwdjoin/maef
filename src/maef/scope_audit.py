"""Read-only adapter of H2-A03 policy_gate.py; historical originals stay untouched.

Only committed path scope is evaluated. An 'approved' string is not proof of approval.
"""
from __future__ import annotations

import fnmatch
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess

# Retain the historical policy's protected paths. Directory entries have a trailing /.
GOVERNANCE_PATHS = (
    'AGENTS.md', '.codex/', '.github/', 'docs/POLICY.md',
    'docs/architecture.md', 'policy/', 'scripts/policy_gate.py',
    'tasks/approved/', 'contract_tests/',
)
EXIT_CODES = {'PASS': 0, 'BLOCK': 1, 'ERROR': 2}
NOTICE = ('PASS only means committed paths match the supplied base task scope; '
          'it does not establish baseline trust, human approval, tests or business acceptance.')


class AuditError(Exception):
    def __init__(self, code, message):
        self.code = code
        super().__init__(message)


def _git(root, *args):
    # Do not inherit caller repository redirects, injected Git config or object stores.
    env = {k: v for k, v in os.environ.items() if not k.startswith('GIT_')}
    env.update(GIT_CONFIG_NOSYSTEM='1', GIT_CONFIG_GLOBAL=os.devnull,
               GIT_OPTIONAL_LOCKS='0', GIT_NO_REPLACE_OBJECTS='1',
               GIT_NO_LAZY_FETCH='1', GIT_TERMINAL_PROMPT='0', GIT_GRAFT_FILE=os.devnull)
    try:
        p = subprocess.run(
            ['git', '--no-pager', '--literal-pathspecs', '-c', 'core.hooksPath=' + os.devnull,
             '-c', 'core.fsmonitor=false', '-c', 'core.untrackedCache=false',
             *args], cwd=root, env=env, capture_output=True, timeout=30)
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise AuditError('GIT_UNAVAILABLE', str(exc)) from exc
    if p.returncode:
        raise AuditError('GIT_READ_FAILED', p.stderr.decode('utf-8', errors='replace').strip())
    return p.stdout


def _unique_fields(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise AuditError('TASK_INVALID', f'Duplicate JSON field: {key}')
        result[key] = value
    return result


def _load_task(root, base, task_id):
    path = f'tasks/approved/{task_id}.json'
    try:
        raw = _git(root, 'cat-file', 'blob', f'{base}:{path}')
    except AuditError as exc:
        raise AuditError('TASK_UNAVAILABLE', f'Cannot read baseline task {path}: {exc}') from exc
    try:
        task = json.loads(raw.decode('utf-8'), object_pairs_hook=_unique_fields)
    except (ValueError, UnicodeError) as exc:
        raise AuditError('TASK_INVALID', str(exc)) from exc
    if not isinstance(task, dict) or task.get('id') != task_id:
        raise AuditError('TASK_INVALID', 'Task must be an object with matching id')
    if task.get('category') not in ('implementation', 'governance'):
        raise AuditError('TASK_INVALID', 'Invalid category')
    criteria = task.get('acceptance_criteria')
    if not isinstance(criteria, list) or not criteria or not all(isinstance(x, str) and x.strip() for x in criteria):
        raise AuditError('TASK_INVALID', 'Nonempty string acceptance_criteria required')
    paths = task.get('allowed_paths')
    if (not isinstance(paths, list) or not paths or
            not all(isinstance(x, str) and x and not x.startswith('/') and
                    '..' not in x.split('/') and '\x00' not in x for x in paths)):
        raise AuditError('TASK_INVALID', 'Invalid allowed_paths')
    return task, {'commit_sha': base, 'path': path, 'sha256': hashlib.sha256(raw).hexdigest()}


def audit(project, base, head, task_ids):
    """Return JSON-compatible result with stable exit_code; never open a runtime Store."""
    result = dict(schema_version=1, status='ERROR', exit_code=2,
                  requested=dict(project=project, base=base, head=head, task_ids=task_ids),
                  comparison='merge-base(base,head)..head', rename_detection='disabled: deletion + addition',
                  notice=NOTICE, issues=[])
    try:
        if not project or not base or not head:
            raise AuditError('INPUT_REQUIRED', 'Explicit --path, --base and --head are required')
        if not task_ids or len(task_ids) != 1:
            raise AuditError('TASK_SELECTION', 'Exactly one explicit --task-id is required')
        task_id = task_ids[0]
        if not re.fullmatch(r'TASK-[0-9]{3,}', task_id):
            raise AuditError('TASK_SELECTION', 'Expected TASK-NNN (at least three digits)')
        root = Path(project).resolve()
        top = Path(_git(root, 'rev-parse', '--show-toplevel').decode('utf-8').rstrip('\n')).resolve()
        if root != top:
            raise AuditError('PROJECT_ROOT_REQUIRED', 'Specify the Git worktree root')
        result['project'] = str(root)
        for name, ref in (('base', base), ('head', head)):
            try:
                sha = _git(root, 'rev-parse', '--verify', '--end-of-options', ref + '^{commit}').decode('ascii').strip()
            except AuditError as exc:
                raise AuditError('INVALID_REF', f'{name}: {exc}') from exc
            if not re.fullmatch(r'[0-9a-f]{40}|[0-9a-f]{64}', sha):
                raise AuditError('INVALID_REF', f'{name} did not resolve to one commit')
            result[name + '_sha'] = sha
        try:
            ancestors = _git(root, 'merge-base', '--all', result['base_sha'], result['head_sha']).decode('ascii').splitlines()
        except AuditError as exc:
            raise AuditError('NO_COMMON_ANCESTOR', str(exc)) from exc
        if len(ancestors) != 1:
            raise AuditError('AMBIGUOUS_MERGE_BASE', 'Exactly one merge-base required')
        result['merge_base_sha'] = ancestors[0]
        result['checked_range'] = dict(from_sha=ancestors[0], to_sha=result['head_sha'])
        task, result['task_source'] = _load_task(root, result['base_sha'], task_id)
        result['task_id'] = task_id
        result['category'] = task['category']
        result['allowed_paths'] = task['allowed_paths']
        raw = _git(root, 'diff', '--no-ext-diff', '--no-textconv', '--no-renames',
                   '--ignore-submodules=none', '--name-status', '-z', ancestors[0], result['head_sha'], '--')
        fields = raw.decode('utf-8').split('\x00')[:-1]
        if len(fields) % 2:
            raise AuditError('DIFF_INVALID', 'Unexpected name-status output')
        changes = [dict(change=fields[i], path=fields[i+1]) for i in range(0, len(fields), 2)]
        changes.sort(key=lambda c: (c['path'], c['change']))
        result['changes'] = changes
        result['out_of_scope'] = [c['path'] for c in changes if not any(
            fnmatch.fnmatchcase(c['path'], p) for p in task['allowed_paths'])]
        result['governance_paths'] = [c['path'] for c in changes if any(
            c['path'] == g or (g.endswith('/') and c['path'].startswith(g)) for g in GOVERNANCE_PATHS)]
        if task.get('status') != 'approved':
            result['issues'].append(dict(code='TASK_NOT_APPROVED', message='Baseline task status is not approved'))
        if not changes:
            result['issues'].append(dict(code='NO_CHANGES', message='No committed path changes'))
        if result['out_of_scope']:
            result['issues'].append(dict(code='OUT_OF_SCOPE', message='Changed paths outside allowed_paths'))
        if result['governance_paths'] and task['category'] != 'governance':
            result['issues'].append(dict(code='GOVERNANCE_REQUIRED', message='Governance paths require governance category'))
        result['status'] = 'BLOCK' if result['issues'] else 'PASS'
    except AuditError as exc:
        result['issues'].append(dict(code=exc.code, message=str(exc)))
    except (UnicodeError, ValueError) as exc:
        result['issues'].append(dict(code='UNSUPPORTED_ENCODING_OR_INPUT', message=str(exc)))
    result['exit_code'] = EXIT_CODES[result['status']]
    return result
