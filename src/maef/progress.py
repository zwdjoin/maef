"""Project-owned native collaboration journal; no scheduler or approval authority."""
from __future__ import annotations

from contextlib import contextmanager
import copy
import fcntl
import fnmatch
import graphlib
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import tempfile

from .common import MAEFError

LIMIT = 16 * 1024 * 1024
MAX_REVISIONS = 1024
ID = re.compile(r'[A-Za-z0-9_-]{1,128}')
SHA = re.compile(r'[0-9a-f]{40}')
DIGEST = re.compile(r'[0-9a-f]{64}')
NOTICE = 'Coordination records only; no authenticated approval, test execution, task lease or formal acceptance.'


class _Malformed(ValueError):
    pass


def _require(condition, message):
    if not condition:
        raise _Malformed(message)


def _text(value):
    if not isinstance(value, str) or not value.strip() or '\x00' in value:
        return False
    try:
        value.encode('utf-8')
    except UnicodeError:
        return False
    return True


def _fields(obj, names, label):
    _require(isinstance(obj, dict) and set(obj) == set(names), f'{label}: invalid fields')


def _ids(value, label, nonempty=False):
    _require(isinstance(value, list) and (bool(value) or not nonempty), f'{label}: expected ID list')
    _require(all(isinstance(v, str) and ID.fullmatch(v) for v in value), f'{label}: invalid ID')
    _require(len(value) == len(set(value)), f'{label}: duplicate ID')


def _relative(value):
    _require(_text(value) and '\\' not in value, 'Unsafe relative path')
    p = Path(value)
    _require(not p.is_absolute() and all(x not in ('', '.', '..') for x in value.split('/')), 'Unsafe relative path')
    return p


def _path(root, rel, exists=True):
    path = root
    for part in _relative(rel).parts:
        path = path / part
        _require(not path.is_symlink(), f'Linked path rejected: {rel}')
    if exists:
        _require(path.exists() and stat.S_ISREG(path.stat().st_mode), f'Missing or nonregular file: {rel}')
    return path


def _git(root, *args):
    env = {k: v for k, v in os.environ.items() if not k.startswith('GIT_')}
    env.update(GIT_CONFIG_NOSYSTEM='1', GIT_CONFIG_GLOBAL=os.devnull,
               GIT_OPTIONAL_LOCKS='0', GIT_NO_REPLACE_OBJECTS='1', GIT_NO_LAZY_FETCH='1')
    p = subprocess.run(['git', '-c', 'core.fsmonitor=false', '-c', 'protocol.allow=never', '-c', f'core.hooksPath={os.devnull}',
                        '-C', str(root), *args], env=env, text=True, capture_output=True, timeout=15)
    _require(p.returncode == 0, 'Git read failed: ' + ' '.join(args[:2]))
    return p.stdout


def _root(project):
    try:
        root = Path(project).expanduser().resolve(strict=True)
    except (OSError, ValueError, TypeError, RuntimeError) as exc:
        raise _Malformed('Invalid or unavailable project path') from exc
    _require(root.is_dir(), 'Project is not a directory')
    _require(Path(_git(root, 'rev-parse', '--show-toplevel').strip()).resolve() == root, 'Use Git project root')
    return root


def _object(pairs):
    result = {}
    for key, value in pairs:
        _require(key not in result, 'Duplicate JSON key')
        result[key] = value
    return result


def _read(path):
    _require(not path.is_symlink() and path.is_file() and stat.S_ISREG(path.stat().st_mode), 'Expected regular JSON file')
    with path.open('rb') as handle:
        data = handle.read(LIMIT + 1)
    _require(len(data) <= LIMIT, 'Progress input exceeds 16 MiB')
    return json.loads(data.decode('utf-8'), object_pairs_hook=_object,
                      parse_constant=lambda value: (_ for _ in ()).throw(_Malformed('Nonfinite JSON number')))


def _ledger(root):
    value = _read(_path(root, '.maef/progress.json'))
    _fields(value, ('schema_version', 'project_id', 'revision', 'history'), 'ledger')
    _require(type(value['schema_version']) is int and value['schema_version'] == 1, 'Unsupported schema version')
    _require(_text(value['project_id']), 'Missing project ID')
    _require(type(value['revision']) is int and 0 <= value['revision'] <= MAX_REVISIONS, 'Invalid revision')
    _require(isinstance(value['history'], list) and len(value['history']) == value['revision'], 'History/revision mismatch')
    previous = None
    for index, entry in enumerate(value['history'], 1):
        _fields(entry, ('revision', 'note', 'snapshot'), 'history entry')
        _require(type(entry['revision']) is int and entry['revision'] == index and _text(entry['note']), 'Invalid history sequence/note')
        snapshot = entry['snapshot']
        _fields(snapshot, ('changes', 'tasks', 'tests', 'checkpoint'), 'snapshot')
        for group in ('changes', 'tasks', 'tests'):
            _require(isinstance(snapshot[group], dict), f'{group}: expected object')
        if previous is not None:
            _retained(previous, snapshot)
        previous = snapshot
    return value


def _retained(previous, current):
    for group in ('changes', 'tasks', 'tests'):
        _require(set(previous[group]).issubset(current[group]), f'{group}: historical IDs may not be deleted')
    for ident, test in previous['tests'].items():
        _require(test == current['tests'][ident], f'tests: immutable run changed: {ident}')


def _validate(root, snapshot):
    _fields(snapshot, ('changes', 'tasks', 'tests', 'checkpoint'), 'snapshot')
    changes, tasks, tests = (snapshot[g] for g in ('changes', 'tasks', 'tests'))
    for label, entries in [('changes', changes), ('tasks', tasks), ('tests', tests)]:
        _require(isinstance(entries, dict) and all(isinstance(k, str) and ID.fullmatch(k) for k in entries), f'{label}: invalid object/ID')
    issues = []
    commits = {}

    def commit(value, label, nullable=False):
        if value is None and nullable:
            return
        _require(isinstance(value, str) and SHA.fullmatch(value), f'{label}: expected full commit SHA')
        if value not in commits:
            try:
                commits[value] = _git(root, 'cat-file', '-t', value).strip() == 'commit'
            except _Malformed:
                commits[value] = False
        if not commits[value]:
            issues.append(f'{label}: commit object unavailable')

    for ident, item in changes.items():
        _fields(item, ('title', 'source_ref', 'status'), ident)
        _require(_text(item['title']) and _text(item['source_ref']) and item['status'] in ('PROPOSED', 'AUTHORIZED'), f'{ident}: invalid change')
    graph = {}
    stages = {'PLANNED', 'READY', 'IN_PROGRESS', 'VERIFYING', 'DONE', 'BLOCKED', 'CANCELLED'}
    for ident, item in tasks.items():
        _fields(item, ('title', 'change_ids', 'dependencies', 'allowed_paths', 'owner', 'run_id', 'stage', 'implementation_commit', 'required_tests'), ident)
        _require(all(_text(item[k]) for k in ('title', 'owner', 'run_id')) and item['stage'] in stages, f'{ident}: invalid task')
        for key in ('change_ids', 'dependencies', 'required_tests'):
            _ids(item[key], f'{ident}.{key}', nonempty=key == 'change_ids')
        _require(isinstance(item['allowed_paths'], list) and bool(item['allowed_paths']), f'{ident}: missing allowed paths')
        for path in item['allowed_paths']:
            _relative(path)
        commit(item['implementation_commit'], ident, nullable=True)
        graph[ident] = set(item['dependencies']) & tasks.keys()
        for group, refs in [(changes, item['change_ids']), (tasks, item['dependencies']), (tests, item['required_tests'])]:
            if any(ref not in group for ref in refs):
                issues.append(f'{ident}: dangling reference')
        if item['stage'] in ('READY', 'IN_PROGRESS', 'VERIFYING', 'DONE'):
            if any(ref not in changes or changes[ref]['status'] != 'AUTHORIZED' for ref in item['change_ids']):
                issues.append(f'{ident}: change not authorized in record')
            if any(ref not in tasks or not isinstance(tasks[ref], dict) or tasks[ref].get('stage') != 'DONE' for ref in item['dependencies']):
                issues.append(f'{ident}: dependency not done')
    try:
        list(graphlib.TopologicalSorter(graph).static_order())
    except graphlib.CycleError:
        issues.append('tasks: dependency cycle')
    for ident, item in tests.items():
        _fields(item, ('task_ids', 'commit', 'command', 'result', 'exit_code', 'artifact'), ident)
        _ids(item['task_ids'], ident, nonempty=True)
        _require(isinstance(item['command'], list) and bool(item['command']) and all(_text(a) for a in item['command']), f'{ident}: missing command vector')
        if any(task not in tasks for task in item['task_ids']):
            issues.append(f'{ident}: dangling task')
        _require(item['result'] in ('PASS', 'FAIL', 'NOT_RUN'), f'{ident}: invalid test result')
        if item['result'] == 'NOT_RUN':
            _require(all(item[k] is None for k in ('commit', 'exit_code', 'artifact')), f'{ident}: NOT_RUN has execution evidence')
            continue
        _require(type(item['exit_code']) is int and ((item['result'] == 'PASS') == (item['exit_code'] == 0)), f'{ident}: result/exit mismatch')
        commit(item['commit'], ident)
        _fields(item['artifact'], ('path', 'sha256'), ident + '.artifact')
        _require(isinstance(item['artifact']['sha256'], str) and DIGEST.fullmatch(item['artifact']['sha256']), f'{ident}: invalid evidence digest')
        try:
            path = _path(root, item['artifact']['path'])
            _require(path.stat().st_size <= LIMIT, f'{ident}: artifact exceeds 16 MiB')
            actual = hashlib.sha256(path.read_bytes()).hexdigest()
            if actual != item['artifact']['sha256']:
                issues.append(f'{ident}: artifact digest mismatch')
        except (OSError, _Malformed):
            issues.append(f'{ident}: artifact missing, linked or unsafe')
    for ident, item in tasks.items():
        if item['stage'] == 'DONE':
            if not item['implementation_commit'] or not item['required_tests']:
                issues.append(f'{ident}: DONE requires implementation and tests')
            for test in item['required_tests']:
                t = tests.get(test, {})
                if t.get('result') != 'PASS' or t.get('commit') != item['implementation_commit'] or ident not in t.get('task_ids', []):
                    issues.append(f'{ident}: required PASS does not match implementation/task')
    point = snapshot['checkpoint']
    if point is not None:
        _fields(point, ('coordinator', 'run_id', 'head_commit', 'current_task', 'next_action', 'blockers'), 'checkpoint')
        _require(all(_text(point[k]) for k in ('coordinator', 'run_id', 'next_action')), 'Invalid checkpoint text')
        _require(isinstance(point['blockers'], list) and all(_text(b) for b in point['blockers']), 'Invalid blockers')
        commit(point['head_commit'], 'checkpoint')
        if point['current_task'] is not None and point['current_task'] not in tasks:
            issues.append('checkpoint: unknown current task')
    return issues


@contextmanager
def _lock(root, create=False):
    directory = root / '.maef'
    _require(not directory.is_symlink(), 'Linked .maef rejected')
    if create:
        directory.mkdir(exist_ok=True)
    _require(directory.is_dir(), 'Progress journal not initialized')
    fd = os.open(directory, os.O_RDONLY)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX)
        yield
    finally:
        fcntl.flock(fd, fcntl.LOCK_UN)
        os.close(fd)


def _write(root, ledger, initial=False):
    raw = (json.dumps(ledger, ensure_ascii=False, indent=2) + '\n').encode('utf-8')
    _require(len(raw) <= LIMIT, 'Journal exceeds 16 MiB; preserve/archive before continuing')
    target = _path(root, '.maef/progress.json', exists=False)
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(dir=target.parent, prefix='.progress-', delete=False) as handle:
            temporary = Path(handle.name)
            handle.write(raw); handle.flush(); os.fsync(handle.fileno())
        if initial:
            os.link(temporary, target)  # Atomic create-only: never replace existing records.
        else:
            os.replace(temporary, target)
            temporary = None
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def _error(exc):
    return dict(status='ERROR', exit_code=2, error=str(exc), ready_to_resume=False,
                revalidation_required=True, notice=NOTICE)


def initialize(project, project_id):
    try:
        _require(_text(project_id), 'Project ID required')
        root = _root(project)
        with _lock(root, create=True):
            _write(root, dict(schema_version=1, project_id=project_id, revision=0, history=[]), initial=True)
        return dict(status='INITIALIZED', exit_code=0, revision=0, notice=NOTICE)
    except (OSError, ValueError, TypeError, RecursionError, subprocess.SubprocessError) as exc:
        raise MAEFError(str(exc)) from exc


def record(project, input_path, expected_revision, note):
    try:
        _require(type(expected_revision) is int and expected_revision >= 0 and _text(note), 'Expected revision and nonempty note required')
        root = _root(project)
        snapshot = _read(Path(input_path))
        with _lock(root):
            ledger = _ledger(root)
            _require(ledger['revision'] == expected_revision, 'Revision conflict; reread journal')
            _require(ledger['revision'] < MAX_REVISIONS, 'Journal revision limit reached')
            if ledger['history']:
                _retained(ledger['history'][-1]['snapshot'], snapshot)
            issues = _validate(root, snapshot)
            _require(not issues, '; '.join(issues))
            revision = ledger['revision'] + 1
            ledger['history'].append(dict(revision=revision, note=note, snapshot=copy.deepcopy(snapshot)))
            ledger['revision'] = revision
            _write(root, ledger)
        return dict(status='RECORDED', exit_code=0, revision=revision, notice=NOTICE)
    except (OSError, ValueError, TypeError, KeyError, RecursionError, subprocess.SubprocessError) as exc:
        raise MAEFError(str(exc)) from exc


def _checked(project):
    root = _root(project)
    ledger = _ledger(root)
    snapshot = ledger['history'][-1]['snapshot'] if ledger['history'] else dict(changes={}, tasks={}, tests={}, checkpoint=None)
    issues = _validate(root, snapshot)
    return root, ledger, snapshot, issues


def check(project):
    try:
        _, ledger, snapshot, issues = _checked(project)
        return dict(status='INVALID' if issues else 'VALID', exit_code=1 if issues else 0,
                    revision=ledger['revision'], issues=issues,
                    counts={k: len(snapshot[k]) for k in ('changes', 'tasks', 'tests')}, notice=NOTICE)
    except (OSError, ValueError, TypeError, KeyError, RecursionError, subprocess.SubprocessError) as exc:
        return _error(exc)


def recover(project):
    try:
        root, ledger, snapshot, issues = _checked(project)
        head = _git(root, 'rev-parse', 'HEAD').strip()
        dirty = _git(root, 'status', '--porcelain=v1', '-z', '--untracked-files=all')
        tokens = dirty.split('\x00')
        dirty_paths = []
        i = 0
        while i < len(tokens):
            token = tokens[i]
            i += 1
            if not token:
                continue
            _require(len(token) >= 4, 'Malformed Git status')
            dirty_paths.append(token[3:])
            if 'R' in token[:2] or 'C' in token[:2]:
                _require(i < len(tokens) and bool(tokens[i]), 'Malformed Git rename status')
                dirty_paths.append(tokens[i]); i += 1
        stale = []
        for ident, task in snapshot['tasks'].items():
            commit = task['implementation_commit']
            if commit is None:
                continue
            try:
                changed = _git(root, 'diff', '--no-ext-diff', '--no-textconv', '--no-renames', '--name-only', '-z', commit, head).split('\x00')
            except _Malformed:
                stale.append(ident); continue
            if any(p and any(fnmatch.fnmatchcase(p, pattern) for pattern in task['allowed_paths']) for p in changed + dirty_paths if p != '.maef/progress.json'):
                stale.append(ident)
        point = snapshot['checkpoint']
        blocked = bool(issues or stale or point is None or point['blockers'])
        return dict(status='NEEDS_REVALIDATION' if blocked else 'RECOVERED', exit_code=1 if blocked else 0,
                    revision=ledger['revision'], current_head=head, checkpoint=point,
                    task_stages={k: v['stage'] for k, v in snapshot['tasks'].items()},
                    test_results={k: v['result'] for k, v in snapshot['tests'].items()},
                    stale_tasks=sorted(stale), dirty_paths=sorted(set(dirty_paths)), issues=issues,
                    revalidation_required=blocked, ready_to_resume=not blocked,
                    next_action=point['next_action'] if point else None, notice=NOTICE)
    except (OSError, ValueError, TypeError, KeyError, RecursionError, subprocess.SubprocessError) as exc:
        return _error(exc)
