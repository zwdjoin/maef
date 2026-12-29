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
from datetime import datetime, timezone
import shutil

from .common import MAEFError

LIMIT = 16 * 1024 * 1024
MAX_REVISIONS = 1024
TEST_CONTRACT_VERSION = 2
SUPPORTED_TEST_CONTRACT_VERSIONS = frozenset({1, 2})
V1_BACKUP = '.maef/progress.v1.backup.json'
V3_BACKUP = '.maef/progress.pre-v3.backup.json'
V3_MIGRATION = '.maef/progress.migration.json'
V3_TASKS = '.maef/progress/tasks'
V3_TESTS = '.maef/progress/test-runs'
V3_TASK_INDEX = '.maef/progress/task-index'
V3_TEST_INDEX = '.maef/progress/test-index'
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


def _fields(obj, names, label, optional=()):
    keys = set(obj) if isinstance(obj, dict) else set()
    _require(isinstance(obj, dict) and set(names).issubset(keys) and
             keys.issubset(set(names) | set(optional)), f'{label}: invalid fields')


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


def _path_exists(root, rel):
    try:
        _path(root, rel)
        return True
    except (OSError, _Malformed):
        return False


def _git(root, *args):
    env = {k: v for k, v in os.environ.items() if not k.startswith('GIT_')}
    env.update(GIT_CONFIG_NOSYSTEM='1', GIT_CONFIG_GLOBAL=os.devnull,
               GIT_OPTIONAL_LOCKS='0', GIT_NO_REPLACE_OBJECTS='1', GIT_NO_LAZY_FETCH='1')
    p = subprocess.run(['git', '-c', 'core.fsmonitor=false', '-c', 'protocol.allow=never', '-c', f'core.hooksPath={os.devnull}',
                        '-C', str(root), *args], env=env, text=True, capture_output=True, timeout=15)
    _require(p.returncode == 0, 'Git read failed: ' + ' '.join(args[:2]))
    return p.stdout


def _git_optional(root, *args):
    """Read-only Git query where a nonzero result can mean an absent ref."""
    env = {k: v for k, v in os.environ.items() if not k.startswith('GIT_')}
    env.update(GIT_CONFIG_NOSYSTEM='1', GIT_CONFIG_GLOBAL=os.devnull,
               GIT_OPTIONAL_LOCKS='0', GIT_NO_REPLACE_OBJECTS='1', GIT_NO_LAZY_FETCH='1')
    p = subprocess.run(['git', '-c', 'core.fsmonitor=false', '-c', 'protocol.allow=never', '-c', f'core.hooksPath={os.devnull}',
                        '-C', str(root), *args], env=env, text=True, capture_output=True, timeout=15)
    return p.returncode, p.stdout, p.stderr


def _commit_ancestry(root, ancestor, descendant):
    """Return True/False for a known ancestry relation, or None if Git cannot decide."""
    code, _, _ = _git_optional(root, 'merge-base', '--is-ancestor', ancestor, descendant)
    if code == 0:
        return True
    if code == 1:
        return False
    return None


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


def _snapshot_shape(snapshot):
    _fields(snapshot, ('changes', 'tasks', 'tests', 'checkpoint'), 'snapshot')
    for group in ('changes', 'tasks', 'tests'):
        _require(isinstance(snapshot[group], dict), f'{group}: expected object')


def _decode_ledger(raw):
    _require(len(raw) <= LIMIT, 'Progress input exceeds 16 MiB')
    value = json.loads(raw.decode('utf-8'), object_pairs_hook=_object,
                       parse_constant=lambda item: (_ for _ in ()).throw(_Malformed('Nonfinite JSON number')))
    _require(isinstance(value, dict), 'ledger: expected object')
    _require(type(value.get('schema_version')) is int, 'Unsupported schema version')
    _require(_text(value['project_id']), 'Missing project ID')
    _require(type(value.get('revision')) is int and value['revision'] >= 0, 'Invalid revision')
    if value['schema_version'] == 1:
        _fields(value, ('schema_version', 'project_id', 'revision', 'history'), 'ledger')
        _require(value['revision'] <= MAX_REVISIONS, 'Invalid revision')
        _require(isinstance(value['history'], list) and len(value['history']) == value['revision'], 'History/revision mismatch')
        previous = None
        for index, entry in enumerate(value['history'], 1):
            _fields(entry, ('revision', 'note', 'snapshot'), 'history entry')
            _require(type(entry['revision']) is int and entry['revision'] == index and _text(entry['note']), 'Invalid history sequence/note')
            snapshot = entry['snapshot']
            _snapshot_shape(snapshot)
            if previous is not None:
                _retained(previous, snapshot)
            previous = snapshot
    elif value['schema_version'] == 2:
        _fields(value, ('schema_version', 'project_id', 'revision', 'snapshot', 'last_note',
                        'migration_backup_sha256'), 'ledger')
        _require(_text(value['last_note']), 'Missing last note')
        _require(value['migration_backup_sha256'] is None or
                 (isinstance(value['migration_backup_sha256'], str) and
                  DIGEST.fullmatch(value['migration_backup_sha256'])), 'Invalid migration backup digest')
        _snapshot_shape(value['snapshot'])
    elif value['schema_version'] == 3:
        _fields(value, ('schema_version', 'project_id', 'revision', 'changes', 'checkpoint',
                        'migration_backup_sha256', 'migration_manifest_sha256'), 'ledger')
        _require(isinstance(value['changes'], dict), 'changes: expected object')
        _require(value['migration_backup_sha256'] is None or
                 (isinstance(value['migration_backup_sha256'], str) and
                  DIGEST.fullmatch(value['migration_backup_sha256'])), 'Invalid migration backup digest')
        _require(value['migration_manifest_sha256'] is None or
                 (isinstance(value['migration_manifest_sha256'], str) and
                  DIGEST.fullmatch(value['migration_manifest_sha256'])), 'Invalid migration manifest digest')
    else:
        raise _Malformed('Unsupported schema version')
    return value


def _ledger(root):
    return _decode_ledger(_path(root, '.maef/progress.json').read_bytes())


def _ledger_snapshot(ledger):
    if ledger['schema_version'] == 2:
        return ledger['snapshot']
    return ledger['history'][-1]['snapshot'] if ledger['history'] else dict(
        changes={}, tasks={}, tests={}, checkpoint=None)


def _json_bytes(value):
    return (json.dumps(value, ensure_ascii=False, indent=2) + '\n').encode('utf-8')


def _canonical_digest(value):
    raw = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode('utf-8')
    return hashlib.sha256(raw).hexdigest()


def _verification_inputs_state(task):
    if not isinstance(task, dict):
        return 'UNKNOWN'
    if 'verification_inputs' not in task:
        return 'NOT_DECLARED'
    inputs = task['verification_inputs']
    if not isinstance(inputs, list):
        return 'UNKNOWN'
    if not inputs:
        return 'DECLARED_EMPTY'
    if not all(isinstance(path, str) for path in inputs):
        return 'UNKNOWN'
    try:
        for path in inputs:
            _relative(path)
    except _Malformed:
        return 'UNKNOWN'
    return 'DECLARED'


def _verification_inputs_value(task):
    if _verification_inputs_state(task) == 'NOT_DECLARED':
        return None
    return copy.deepcopy(task.get('verification_inputs'))


def _verification_basis(task):
    state = _verification_inputs_state(task)
    return dict(title=task.get('title'),
                change_ids=task.get('change_ids'),
                dependencies=task.get('dependencies'),
                implementation_commit=task.get('implementation_commit'),
                verification_inputs_state=state,
                verification_inputs=_verification_inputs_value(task))


def _set_verification_revision(previous, candidate):
    old_revision = previous.get('verification_revision', 0) if previous else 0
    _require(type(old_revision) is int and old_revision >= 0, 'Invalid stored verification revision')
    if previous is None:
        candidate['verification_revision'] = 0
    else:
        changed = _canonical_digest(_verification_basis(previous)) != _canonical_digest(_verification_basis(candidate))
        candidate['verification_revision'] = old_revision + int(changed)


def _verification_snapshot(task):
    state = _verification_inputs_state(task)
    value = _verification_inputs_value(task)
    basis = _verification_basis(task)
    return dict(verification_revision=task.get('verification_revision', 0),
                implementation_commit=task.get('implementation_commit'),
                verification_inputs_state=state,
                verification_inputs=value,
                verification_inputs_sha256=_canonical_digest(dict(state=state, value=value)),
                verification_basis=basis,
                verification_basis_sha256=_canonical_digest(basis))


def _dependency_closure(tasks, task_id):
    """Return the deterministic transitive dependency set for a task."""
    found = set()
    pending = list(tasks[task_id].get('dependencies', ()))
    while pending:
        dependency_id = pending.pop()
        if dependency_id in found:
            continue
        dependency = tasks.get(dependency_id)
        _require(isinstance(dependency, dict), f'{task_id}: dependency {dependency_id} is unavailable')
        found.add(dependency_id)
        pending.extend(dependency.get('dependencies', ()))
    return found


def _task_revision_reference(task_id, task, ledger, task_revisions):
    digest = _canonical_digest(task)
    if ledger['schema_version'] == 3:
        revision = task_revisions.get(task_id)
        _require(type(revision) is int and revision > 0, f'{task_id}: task revision unavailable')
        return dict(kind='task', revision=revision, task_sha256=digest)
    return dict(kind='legacy_ledger', revision=ledger['revision'], task_sha256=digest)


def _build_evidence_snapshot(root, test_id, test, snapshot, ledger, task_revisions):
    _require(test.get('result') in ('PASS', 'FAIL'), 'Only executed tests can have an evidence snapshot')
    source_commit = test.get('commit')
    contract = test.get('test_contract_version', 1)
    _require(isinstance(source_commit, str) and SHA.fullmatch(source_commit),
             'Executed test requires a source commit')
    task_entries = {}
    for task_id in test.get('task_ids', ()):
        task = snapshot['tasks'].get(task_id)
        _require(isinstance(task, dict), f'{task_id}: task record unavailable for test snapshot')
        implementation_commit = task.get('implementation_commit')
        _require(isinstance(implementation_commit, str) and SHA.fullmatch(implementation_commit),
                 f'{task_id}: executed tests require a task implementation commit')
        if contract == 1:
            _require(implementation_commit == source_commit,
                     f'{task_id}: test commit must match task implementation commit')
        else:
            _require(_commit_ancestry(root, implementation_commit, source_commit) is True,
                     f'{task_id}: test commit must descend from task implementation commit')
        state = _verification_inputs_state(task)
        _require(state != 'UNKNOWN', f'{task_id}: verification inputs cannot be read for test snapshot')
        dependencies = {}
        for dependency_id in _dependency_closure(snapshot['tasks'], task_id):
            dependency = snapshot['tasks'].get(dependency_id)
            _require(isinstance(dependency, dict), f'{task_id}: dependency {dependency_id} is unavailable')
            dep_snapshot = _verification_snapshot(dependency)
            dependencies[dependency_id] = dict(
                task_revision=_task_revision_reference(dependency_id, dependency, ledger, task_revisions),
                verification_revision=dep_snapshot['verification_revision'],
                implementation_commit=dep_snapshot['implementation_commit'],
                task_sha256=_canonical_digest(dependency),
                verification_basis_sha256=dep_snapshot['verification_basis_sha256'],
                dependencies=list(dependency.get('dependencies', ())))
        entry = _verification_snapshot(task)
        entry.update(task_revision=_task_revision_reference(task_id, task, ledger, task_revisions),
                     dependencies=dependencies)
        task_entries[task_id] = entry
    _require(set(task_entries) == set(test.get('task_ids', ())), 'Test snapshot task set mismatch')
    schema_version = 2 if contract >= 2 else 1
    evidence = dict(schema_version=schema_version, source_commit=source_commit, tasks=task_entries)
    if schema_version == 2:
        test_definition = dict(task_ids=list(test.get('task_ids', ())), command=list(test.get('command', ())))
        environment_state = 'DECLARED' if 'environment_fingerprint' in test else 'NOT_DECLARED'
        environment_fingerprint = test.get('environment_fingerprint')
        evidence.update(test_id=test_id, test_definition=test_definition,
                        test_definition_sha256=_canonical_digest(test_definition),
                        environment_state=environment_state, environment_fingerprint=environment_fingerprint,
                        environment_sha256=_canonical_digest(dict(state=environment_state,
                                                                   value=environment_fingerprint)))
    return evidence


def _prepare_task_verification_revisions(previous_tasks, candidate_tasks):
    _require(isinstance(candidate_tasks, dict), 'tasks: expected object')
    for task_id, candidate in candidate_tasks.items():
        _require(isinstance(candidate, dict), f'{task_id}: expected task object')
        previous = previous_tasks.get(task_id)
        _set_verification_revision(previous, candidate)


def _validate_task_revision_reference(value, label):
    _require(isinstance(value, dict), f'{label}: invalid task revision reference')
    kind = value.get('kind')
    if kind == 'task':
        _fields(value, ('kind', 'revision', 'task_sha256'), label)
        _require(type(value['revision']) is int and value['revision'] > 0, f'{label}: invalid task revision')
    elif kind == 'legacy_ledger':
        _fields(value, ('kind', 'revision', 'task_sha256'), label)
        _require(type(value['revision']) is int and value['revision'] >= 0, f'{label}: invalid ledger revision')
    else:
        raise _Malformed(f'{label}: unsupported revision reference')
    _require(isinstance(value['task_sha256'], str) and DIGEST.fullmatch(value['task_sha256']),
             f'{label}: invalid task digest')


def _validate_evidence_snapshot(test, tasks, label):
    present = ('test_contract_version' in test, 'evidence_snapshot' in test)
    _require(present[0] == present[1], f'{label}: incomplete test evidence snapshot')
    if not present[0]:
        return
    version = test['test_contract_version']
    _require(type(version) is int and version > 0, f'{label}: invalid test contract version')
    evidence = test['evidence_snapshot']
    base_fields = ('schema_version', 'source_commit', 'tasks')
    if version == 2:
        _fields(evidence, (*base_fields, 'test_id', 'test_definition', 'test_definition_sha256',
                           'environment_state', 'environment_fingerprint', 'environment_sha256'),
                label + '.evidence_snapshot')
    else:
        _fields(evidence, base_fields, label + '.evidence_snapshot')
    expected_schema = 1 if version == 1 else 2 if version == 2 else None
    _require(expected_schema is not None and evidence['schema_version'] == expected_schema,
             f'{label}: unsupported evidence snapshot schema')
    _require(isinstance(evidence['source_commit'], str) and SHA.fullmatch(evidence['source_commit']) and
             evidence['source_commit'] == test.get('commit'), f'{label}: evidence source commit mismatch')
    if version == 2:
        definition = dict(task_ids=list(test.get('task_ids', ())), command=list(test.get('command', ())))
        _require(isinstance(evidence['test_id'], str) and ID.fullmatch(evidence['test_id']) and
                 evidence['test_id'] == label and
                 evidence['test_definition'] == definition and
                 evidence['test_definition_sha256'] == _canonical_digest(definition),
                 f'{label}: test definition snapshot mismatch')
        environment_state = 'DECLARED' if 'environment_fingerprint' in test else 'NOT_DECLARED'
        environment_fingerprint = test.get('environment_fingerprint')
        _require(evidence['environment_state'] == environment_state and
                 evidence['environment_fingerprint'] == environment_fingerprint and
                 (environment_fingerprint is None or
                  (isinstance(environment_fingerprint, str) and DIGEST.fullmatch(environment_fingerprint))) and
                 evidence['environment_sha256'] == _canonical_digest(dict(state=environment_state,
                                                                            value=environment_fingerprint)),
                 f'{label}: test environment snapshot mismatch')
    entries = evidence['tasks']
    _require(isinstance(entries, dict) and set(entries) == set(test.get('task_ids', ())),
             f'{label}: evidence snapshot task set mismatch')
    for task_id, entry in entries.items():
        entry_label = f'{label}.evidence_snapshot.tasks.{task_id}'
        _fields(entry, ('task_revision', 'verification_revision', 'implementation_commit',
                        'verification_inputs_state', 'verification_inputs', 'verification_inputs_sha256',
                        'verification_basis', 'verification_basis_sha256', 'dependencies'), entry_label)
        _validate_task_revision_reference(entry['task_revision'], entry_label + '.task_revision')
        _require(type(entry['verification_revision']) is int and entry['verification_revision'] >= 0,
                 f'{entry_label}: invalid verification revision')
        _require(isinstance(entry['implementation_commit'], str) and
                 SHA.fullmatch(entry['implementation_commit']),
                 f'{entry_label}: invalid implementation commit')
        if version == 1:
            _require(entry['implementation_commit'] == evidence['source_commit'],
                     f'{entry_label}: implementation commit differs from test source')
        state, inputs = entry['verification_inputs_state'], entry['verification_inputs']
        _require(state in ('NOT_DECLARED', 'DECLARED_EMPTY', 'DECLARED'), f'{entry_label}: invalid input state')
        _require((state == 'NOT_DECLARED' and inputs is None) or
                 (state == 'DECLARED_EMPTY' and inputs == []) or
                 (state == 'DECLARED' and isinstance(inputs, list) and bool(inputs)),
                 f'{entry_label}: input state/value mismatch')
        if state == 'DECLARED':
            for path in inputs:
                _relative(path)
        input_digest = _canonical_digest(dict(state=state, value=inputs))
        _require(entry['verification_inputs_sha256'] == input_digest,
                 f'{entry_label}: verification input digest mismatch')
        basis = entry['verification_basis']
        _fields(basis, ('title', 'change_ids', 'dependencies', 'implementation_commit',
                        'verification_inputs_state', 'verification_inputs'), entry_label + '.verification_basis')
        _require(basis['verification_inputs_state'] == state and basis['verification_inputs'] == inputs and
                 basis['implementation_commit'] == entry['implementation_commit'] and
                 entry['verification_basis_sha256'] == _canonical_digest(basis),
                 f'{entry_label}: verification basis digest mismatch')
        _require(isinstance(entry['dependencies'], dict), f'{entry_label}: invalid dependencies')
        for dependency_id, dependency in entry['dependencies'].items():
            dependency_label = f'{entry_label}.dependencies.{dependency_id}'
            _fields(dependency, ('task_revision', 'verification_revision', 'implementation_commit',
                                 'task_sha256', 'verification_basis_sha256', 'dependencies'), dependency_label)
            _validate_task_revision_reference(dependency['task_revision'], dependency_label + '.task_revision')
            _require(type(dependency['verification_revision']) is int and dependency['verification_revision'] >= 0,
                     f'{dependency_label}: invalid verification revision')
            _require(dependency['implementation_commit'] is None or
                     (isinstance(dependency['implementation_commit'], str) and SHA.fullmatch(dependency['implementation_commit'])),
                     f'{dependency_label}: invalid implementation commit')
            for digest_key in ('task_sha256', 'verification_basis_sha256'):
                _require(isinstance(dependency[digest_key], str) and DIGEST.fullmatch(dependency[digest_key]),
                         f'{dependency_label}: invalid {digest_key}')
            _require(isinstance(dependency['dependencies'], list) and
                     all(isinstance(item, str) for item in dependency['dependencies']) and
                     len(set(dependency['dependencies'])) == len(dependency['dependencies']),
                     f'{dependency_label}: invalid captured dependency list')
        current_task = tasks.get(task_id)
        _require(isinstance(current_task, dict), f'{entry_label}: current task unavailable')
        _require(isinstance(basis['dependencies'], list) and
                 all(isinstance(dependency_id, str) for dependency_id in basis['dependencies']),
                 f'{entry_label}: invalid captured dependency set')
        captured_closure, visiting = set(), set()
        def visit_captured_dependency(dependency_id):
            _require(dependency_id not in visiting,
                     f'{entry_label}: captured dependency graph contains a cycle')
            if dependency_id in captured_closure:
                return
            dependency_snapshot = entry['dependencies'].get(dependency_id)
            _require(isinstance(dependency_snapshot, dict),
                     f'{entry_label}: captured dependency is missing: {dependency_id}')
            visiting.add(dependency_id)
            for upstream_id in dependency_snapshot['dependencies']:
                visit_captured_dependency(upstream_id)
            visiting.remove(dependency_id)
            captured_closure.add(dependency_id)
        for dependency_id in basis['dependencies']:
            visit_captured_dependency(dependency_id)
        _require(captured_closure == set(entry['dependencies']),
                 f'{entry_label}: captured dependency closure is inconsistent')


def _v3_dir(root, relative, create=False):
    base = root / '.maef'
    _require(not base.is_symlink(), 'Linked .maef rejected')
    path = root
    for part in relative.split('/'):
        path = path / part
        _require(not path.is_symlink(), f'Linked path rejected: {relative}')
    if create:
        path.mkdir(parents=True, exist_ok=True)
    _require(path.is_dir(), f'Missing progress directory: {relative}')
    return path


def _ensure_v3_test_directories(root):
    """Recreate only untracked empty v3 test directories omitted by Git worktrees."""
    directories = (root / V3_TESTS, root / V3_TEST_INDEX)
    present = tuple(path.is_dir() and not path.is_symlink() for path in directories)
    if all(present):
        return
    # A partial layout, or tracked records whose directory disappeared, is
    # corruption and must remain fail-closed. Git does not preserve empty dirs,
    # so the first test write in a fresh worktree needs this narrow exception.
    _require(not any(present), 'Incomplete task/test directory layout; preserve and review')
    code, tracked, _ = _git_optional(root, 'ls-files', '-z', '--', V3_TESTS, V3_TEST_INDEX)
    _require(code == 0, 'Unable to verify tracked test records; preserve and review')
    _require(not tracked, 'Tracked test records are missing; preserve and review')
    for relative in (V3_TESTS, V3_TEST_INDEX):
        _v3_dir(root, relative, create=True)


def _v3_index(root, relative, project_id, key):
    directory = _v3_dir(root, relative)
    result = {}
    for path in directory.iterdir():
        _require(not path.is_symlink() and path.is_file() and path.name.endswith('.json') and
                 ID.fullmatch(path.stem), f'Unexpected progress index entry: {path.name}')
        _require(path.stat().st_size <= LIMIT, f'{path.name}: progress index exceeds 16 MiB')
        value = json.loads(path.read_text(encoding='utf-8'), object_pairs_hook=_object)
        _fields(value, ('schema_version', 'project_id', key, 'initial_sha256'), path.name)
        _require(value['schema_version'] == 1 and value['project_id'] == project_id and
                 value[key] == path.stem and isinstance(value['initial_sha256'], str) and
                 DIGEST.fullmatch(value['initial_sha256']), f'{path.name}: invalid progress index record')
        result[path.stem] = value['initial_sha256']
    return result


def _v3_records(root, relative, index_relative, project_id, key, payload_key, allow_pending=()):
    index = _v3_index(root, index_relative, project_id, key)
    directory = _v3_dir(root, relative)
    records = {}
    for path in directory.iterdir():
        _require(not path.is_symlink() and path.is_file(), f'Unexpected progress entry: {path.name}')
        _require(path.name.endswith('.json') and ID.fullmatch(path.name[:-5]),
                 f'Unexpected progress filename: {path.name}')
        _require(path.stat().st_size <= LIMIT, f'{path.name}: progress input exceeds 16 MiB')
        raw = path.read_bytes()
        value = json.loads(raw.decode('utf-8'), object_pairs_hook=_object,
                           parse_constant=lambda item: (_ for _ in ()).throw(_Malformed('Nonfinite JSON number')))
        optional = ('revision',) if key == 'task_id' else ()
        _fields(value, ('schema_version', 'project_id', key, payload_key), path.name, optional=optional)
        _require(value['schema_version'] == 1 and value['project_id'] == project_id and
                 value[key] == path.stem, f'{path.name}: invalid identity/version')
        if key == 'task_id':
            _require(type(value.get('revision')) is int and value['revision'] > 0,
                     f'{path.name}: invalid task revision')
        if key == 'test_id' or value.get('revision') == 1:
            _require(hashlib.sha256(raw).hexdigest() == index.get(path.stem),
                     f'{path.name}: immutable initial record digest differs from index')
        _require(path.stem not in records, f'{path.name}: duplicate ID')
        records[path.stem] = value[payload_key]
    missing = set(index) - set(records)
    extra = set(records) - set(index)
    _require(missing.issubset(set(allow_pending)),
             f'Managed {key} file missing: {sorted(missing - set(allow_pending))}')
    _require(not extra, f'Unindexed {key} file: {sorted(extra)}')
    return records


def _v3_snapshot(root, ledger, *, allow_pending_tasks=(), allow_pending_tests=()):
    return dict(changes=ledger['changes'],
                tasks=_v3_records(root, V3_TASKS, V3_TASK_INDEX, ledger['project_id'],
                                  'task_id', 'task', allow_pending_tasks),
                tests=_v3_records(root, V3_TESTS, V3_TEST_INDEX, ledger['project_id'],
                                  'test_id', 'test', allow_pending_tests),
                checkpoint=ledger['checkpoint'])


def _snapshot(root, ledger):
    return _v3_snapshot(root, ledger) if ledger['schema_version'] == 3 else _ledger_snapshot(ledger)


def _retained(previous, current):
    for group in ('changes', 'tasks', 'tests'):
        _require(set(previous[group]).issubset(current[group]), f'{group}: historical IDs may not be deleted')
    for ident, test in previous['tests'].items():
        _require(test == current['tests'][ident], f'tests: immutable run changed: {ident}')


def _restore_generated_test_fields(previous, candidate):
    for test_id, existing in previous['tests'].items():
        incoming = candidate['tests'].get(test_id)
        if not isinstance(incoming, dict):
            continue
        generated = {'test_contract_version', 'evidence_snapshot'}
        if not (generated & set(incoming)) and generated & set(existing):
            original = {key: value for key, value in existing.items() if key not in generated}
            _require(incoming == original, f'tests: immutable run changed: {test_id}')
            candidate['tests'][test_id] = copy.deepcopy(existing)


def _validate(root, snapshot, *, nonblocking_historical_evidence=False, historical_warnings=None):
    _fields(snapshot, ('changes', 'tasks', 'tests', 'checkpoint'), 'snapshot')
    changes, tasks, tests = (snapshot[g] for g in ('changes', 'tasks', 'tests'))
    for label, entries in [('changes', changes), ('tasks', tasks), ('tests', tests)]:
        _require(isinstance(entries, dict) and all(isinstance(k, str) and ID.fullmatch(k) for k in entries), f'{label}: invalid object/ID')
    issues = []
    if historical_warnings is None:
        historical_warnings = []
    commits = {}

    def commit(value, label, nullable=False, historical=False):
        if value is None and nullable:
            return
        _require(isinstance(value, str) and SHA.fullmatch(value), f'{label}: expected full commit SHA')
        if value not in commits:
            try:
                commits[value] = _git(root, 'cat-file', '-t', value).strip() == 'commit'
            except _Malformed:
                commits[value] = False
        if not commits[value]:
            message = f'{label}: commit object unavailable'
            if nonblocking_historical_evidence and historical:
                historical_warnings.append(dict(record=label, kind='COMMIT_OBJECT_UNAVAILABLE',
                                                message=message))
            else:
                issues.append(message)

    for ident, item in changes.items():
        _fields(item, ('title', 'source_ref', 'status'), ident)
        _require(_text(item['title']) and _text(item['source_ref']) and item['status'] in ('PROPOSED', 'AUTHORIZED'), f'{ident}: invalid change')
    graph = {}
    stages = {'PLANNED', 'READY', 'IN_PROGRESS', 'VERIFYING', 'DONE', 'BLOCKED', 'CANCELLED'}
    for ident, item in tasks.items():
        _fields(item, ('title', 'change_ids', 'dependencies', 'allowed_paths', 'owner', 'run_id', 'stage', 'implementation_commit', 'required_tests'), ident,
                optional=('verification_inputs', 'verification_revision', 'pull_requests'))
        if 'verification_revision' in item:
            _require(type(item['verification_revision']) is int and item['verification_revision'] >= 0,
                     f'{ident}: invalid verification revision')
        _require(all(_text(item[k]) for k in ('title', 'owner', 'run_id')) and item['stage'] in stages, f'{ident}: invalid task')
        for key in ('change_ids', 'dependencies', 'required_tests'):
            _ids(item[key], f'{ident}.{key}', nonempty=key == 'change_ids')
        _require(isinstance(item['allowed_paths'], list) and bool(item['allowed_paths']), f'{ident}: missing allowed paths')
        for path in item['allowed_paths']:
            _relative(path)
        if 'verification_inputs' in item:
            _require(isinstance(item['verification_inputs'], list),
                     f'{ident}: verification inputs must be a path list')
            for path in item['verification_inputs']:
                _relative(path)
        if 'pull_requests' in item:
            _require(isinstance(item['pull_requests'], list), f'{ident}: pull_requests must be a list')
            seen_prs = set()
            for reference in item['pull_requests']:
                _fields(reference, ('repository', 'number', 'base_branch'), ident + '.pull_requests[]')
                _require(isinstance(reference['repository'], str) and
                         re.fullmatch(r'[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+', reference['repository']) and
                         type(reference['number']) is int and reference['number'] > 0 and
                         isinstance(reference['base_branch'], str) and
                         re.fullmatch(r'[A-Za-z0-9._/-]+', reference['base_branch']) and
                         not reference['base_branch'].startswith(('/', '-')) and
                         not reference['base_branch'].endswith(('/', '.')) and '..' not in reference['base_branch'] and
                         '@{' not in reference['base_branch'] and
                         not any(not part or part.startswith('.') or part.endswith('.lock')
                                 for part in reference['base_branch'].split('/')),
                         f'{ident}: invalid pull request reference')
                ref_key = (reference['repository'].casefold(), reference['number'])
                _require(ref_key not in seen_prs, f'{ident}: duplicate pull request reference')
                seen_prs.add(ref_key)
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
    required_test_ids = {test_id for task in tasks.values() for test_id in task['required_tests']}
    for ident, item in tests.items():
        _fields(item, ('task_ids', 'commit', 'command', 'result', 'exit_code', 'artifact'), ident,
                optional=('test_contract_version', 'evidence_snapshot', 'environment_fingerprint'))
        _ids(item['task_ids'], ident, nonempty=True)
        _require(isinstance(item['command'], list) and bool(item['command']) and all(_text(a) for a in item['command']), f'{ident}: missing command vector')
        if 'environment_fingerprint' in item:
            _require(isinstance(item['environment_fingerprint'], str) and
                     DIGEST.fullmatch(item['environment_fingerprint']), f'{ident}: invalid environment fingerprint')
        if any(task not in tasks for task in item['task_ids']):
            issues.append(f'{ident}: dangling task')
        _require(item['result'] in ('PASS', 'FAIL', 'NOT_RUN'), f'{ident}: invalid test result')
        if item['result'] == 'NOT_RUN':
            _require(all(item[k] is None for k in ('commit', 'exit_code', 'artifact')), f'{ident}: NOT_RUN has execution evidence')
            _require('evidence_snapshot' not in item and 'test_contract_version' not in item,
                     f'{ident}: NOT_RUN cannot have an execution snapshot')
            continue
        _require(type(item['exit_code']) is int and ((item['result'] == 'PASS') == (item['exit_code'] == 0)), f'{ident}: result/exit mismatch')
        is_historical = ident not in required_test_ids
        commit(item['commit'], ident, historical=is_historical)
        _fields(item['artifact'], ('path', 'sha256'), ident + '.artifact')
        _require(isinstance(item['artifact']['sha256'], str) and DIGEST.fullmatch(item['artifact']['sha256']), f'{ident}: invalid evidence digest')
        try:
            path = _path(root, item['artifact']['path'])
            _require(path.stat().st_size <= LIMIT, f'{ident}: artifact exceeds 16 MiB')
            actual = hashlib.sha256(path.read_bytes()).hexdigest()
            if actual != item['artifact']['sha256']:
                message = f'{ident}: artifact digest mismatch'
                if nonblocking_historical_evidence and is_historical:
                    historical_warnings.append(dict(record=ident, kind='ARTIFACT_DIGEST_MISMATCH',
                                                    path=item['artifact']['path'],
                                                    expected_sha256=item['artifact']['sha256'],
                                                    actual_sha256=actual, message=message))
                else:
                    issues.append(message)
        except _Malformed as exc:
            if (nonblocking_historical_evidence and is_historical and
                    str(exc).startswith('Missing or nonregular file:')):
                historical_warnings.append(dict(record=ident, kind='ARTIFACT_UNAVAILABLE',
                                                path=item['artifact']['path'], message=str(exc)))
            else:
                issues.append(f'{ident}: artifact missing, linked or unsafe')
        except OSError:
            if nonblocking_historical_evidence and is_historical:
                historical_warnings.append(dict(record=ident, kind='ARTIFACT_UNAVAILABLE',
                                                path=item['artifact']['path'],
                                                message=f'{ident}: artifact unavailable'))
            else:
                issues.append(f'{ident}: artifact missing, linked or unsafe')
        _validate_evidence_snapshot(item, tasks, ident)
    for ident, item in tasks.items():
        if item['stage'] == 'DONE':
            if not item['implementation_commit'] or not item['required_tests']:
                issues.append(f'{ident}: DONE requires implementation and tests')
            for test in item['required_tests']:
                t = tests.get(test, {})
                if ident not in t.get('task_ids', []):
                    issues.append(f'{ident}: required test is not associated with task')
    point = snapshot['checkpoint']
    if point is not None:
        _fields(point, ('coordinator', 'run_id', 'head_commit', 'current_task', 'next_action', 'blockers'), 'checkpoint')
        _require(all(_text(point[k]) for k in ('coordinator', 'run_id', 'next_action')), 'Invalid checkpoint text')
        _require(isinstance(point['blockers'], list) and all(_text(b) for b in point['blockers']), 'Invalid blockers')
        commit(point['head_commit'], 'checkpoint')
        if point['current_task'] is not None and point['current_task'] not in tasks:
            issues.append('checkpoint: unknown current task')
    return issues


def _scoped_snapshot(snapshot, seed_tasks, extra_tests=()):
    """Return the connected task/test slice needed to validate one local write."""
    task_ids = set(seed_tasks)
    test_ids = set(extra_tests)
    while True:
        previous = (len(task_ids), len(test_ids))
        for task_id in tuple(task_ids):
            task = snapshot['tasks'].get(task_id)
            if isinstance(task, dict):
                task_ids.update(task.get('dependencies', ()))
                test_ids.update(task.get('required_tests', ()))
        for test_id in tuple(test_ids):
            test = snapshot['tests'].get(test_id)
            if isinstance(test, dict):
                task_ids.update(test.get('task_ids', ()))
        # A task update must also validate every downstream task whose dependency
        # state could become invalid as a result. Without this reverse closure,
        # downgrading a completed parent could be accepted while leaving a DONE
        # child that immediately makes the full ledger invalid.
        for dependent_id, dependent in snapshot['tasks'].items():
            if isinstance(dependent, dict) and task_ids.intersection(dependent.get('dependencies', ())):
                task_ids.add(dependent_id)
        if previous == (len(task_ids), len(test_ids)):
            break
    tasks = {key: value for key, value in snapshot['tasks'].items() if key in task_ids}
    tests = {key: value for key, value in snapshot['tests'].items() if key in test_ids}
    change_ids = {change for task in tasks.values() if isinstance(task, dict)
                  for change in task.get('change_ids', ())}
    changes = {key: value for key, value in snapshot['changes'].items() if key in change_ids}
    return dict(changes=changes, tasks=tasks, tests=tests, checkpoint=None)


def _v3_task_payload(project_id, task_id, task, revision=1):
    return dict(schema_version=1, project_id=project_id, task_id=task_id,
                revision=revision, task=task)


def _v3_test_payload(project_id, test_id, test):
    return dict(schema_version=1, project_id=project_id, test_id=test_id, test=test)


def _v3_index_payload(project_id, ident_key, ident, initial_sha256):
    return dict(schema_version=1, project_id=project_id, **{ident_key: ident},
                initial_sha256=initial_sha256)


def _v3_inventory(root, relative):
    directory = _v3_dir(root, relative, create=True)
    return {path.name: path for path in directory.iterdir()}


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
    _atomic_write(target, raw, create_only=initial)


def _atomic_write(target, raw, create_only=False):
    _require(len(raw) <= LIMIT, 'Journal exceeds 16 MiB; preserve/archive before continuing')
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(dir=target.parent, prefix='.progress-', delete=False) as handle:
            temporary = Path(handle.name)
            handle.write(raw); handle.flush(); os.fsync(handle.fileno())
        if create_only:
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


def initialize(project, project_id, schema_version=3):
    try:
        _require(_text(project_id), 'Project ID required')
        _require(schema_version in (2, 3), 'Only progress schema versions 2 and 3 can be initialized')
        root = _root(project)
        with _lock(root, create=True):
            current_path = root / '.maef' / 'progress.json'
            _require(not current_path.exists() and not current_path.is_symlink(),
                     'Progress journal already exists')
            if schema_version == 2:
                ledger = dict(schema_version=2, project_id=project_id, revision=0,
                              snapshot=dict(changes={}, tasks={}, tests={}, checkpoint=None),
                              last_note='Initialized', migration_backup_sha256=None)
            else:
                task_dir = _v3_dir(root, V3_TASKS, create=True)
                test_dir = _v3_dir(root, V3_TESTS, create=True)
                task_index_dir = _v3_dir(root, V3_TASK_INDEX, create=True)
                test_index_dir = _v3_dir(root, V3_TEST_INDEX, create=True)
                _require(not any(task_dir.iterdir()) and not any(test_dir.iterdir()) and
                         not any(task_index_dir.iterdir()) and not any(test_index_dir.iterdir()),
                         'Existing task/test files prevent initialization')
                ledger = dict(schema_version=3, project_id=project_id, revision=0,
                              changes={}, checkpoint=None, migration_backup_sha256=None,
                              migration_manifest_sha256=None)
            _write(root, ledger, initial=True)
        return dict(status='INITIALIZED', exit_code=0, schema_version=schema_version, revision=0, notice=NOTICE)
    except (OSError, ValueError, TypeError, RecursionError, subprocess.SubprocessError) as exc:
        raise MAEFError(str(exc)) from exc


def migrate(project, to_version, expected_revision):
    """Explicitly migrate a legacy ledger; v3 splits task/test files under a manifest-last protocol."""
    try:
        _require(to_version in (2, 3), 'Only explicit migration to schema version 2 or 3 is supported')
        _require(type(expected_revision) is int and expected_revision >= 0,
                 'Expected revision is required')
        root = _root(project)
        with _lock(root):
            ledger_path = _path(root, '.maef/progress.json')
            original = ledger_path.read_bytes()
            ledger = _decode_ledger(original)
            _require(ledger['schema_version'] in (1, 2) and to_version == 3 or
                     ledger['schema_version'] == 1 and to_version == 2,
                     'Migration requires v1 to v2 or v1/v2 to v3')
            _require(ledger['revision'] == expected_revision, 'Revision conflict; reread journal')
            snapshot = _ledger_snapshot(ledger)
            issues = _validate(root, snapshot)
            if to_version == 3:
                backup_rel = V3_BACKUP
                backup_path = _path(root, backup_rel, exists=False)
                if backup_path.exists() or backup_path.is_symlink():
                    backup_path = _path(root, backup_rel)
                    _require(backup_path.read_bytes() == original,
                             'Existing v3 backup differs; preserve it and resolve manually')
                else:
                    _atomic_write(backup_path, original, create_only=True)

                expected_files = {}
                directories = [V3_TASKS, V3_TESTS, V3_TASK_INDEX, V3_TEST_INDEX]
                directory_paths = {relative: _v3_dir(root, relative, create=True) for relative in directories}
                for ident, task in snapshot['tasks'].items():
                    data_rel = f'{V3_TASKS}/{ident}.json'
                    data = _json_bytes(_v3_task_payload(ledger['project_id'], ident, task))
                    index_rel = f'{V3_TASK_INDEX}/{ident}.json'
                    expected_files[index_rel] = _json_bytes(_v3_index_payload(
                        ledger['project_id'], 'task_id', ident, hashlib.sha256(data).hexdigest()))
                    expected_files[data_rel] = data
                for ident, test in snapshot['tests'].items():
                    data_rel = f'{V3_TESTS}/{ident}.json'
                    data = _json_bytes(_v3_test_payload(ledger['project_id'], ident, test))
                    index_rel = f'{V3_TEST_INDEX}/{ident}.json'
                    expected_files[index_rel] = _json_bytes(_v3_index_payload(
                        ledger['project_id'], 'test_id', ident, hashlib.sha256(data).hexdigest()))
                    expected_files[data_rel] = data
                for prefix, directory in directory_paths.items():
                    allowed = {Path(name).name for name in expected_files if name.startswith(prefix + '/')}
                    for existing in directory.iterdir():
                        _require(not existing.is_symlink() and existing.is_file() and existing.name in allowed,
                                 f'Unexpected existing task/test file: {existing.name}')
                        rel = f'{prefix}/{existing.name}'
                        _require(existing.read_bytes() == expected_files[rel],
                                 f'Existing task/test file differs: {rel}')
                inventory = {}
                for rel, raw in expected_files.items():
                    target = _path(root, rel, exists=False)
                    if target.exists():
                        _require(target.read_bytes() == raw, f'Existing task/test file differs: {rel}')
                    else:
                        _atomic_write(target, raw, create_only=True)
                    inventory[rel] = hashlib.sha256(raw).hexdigest()
                migration = dict(schema_version=1, project_id=ledger['project_id'],
                                 source_schema_version=ledger['schema_version'],
                                 source_revision=ledger['revision'], backup_path=backup_rel,
                                 backup_sha256=hashlib.sha256(original).hexdigest(), generated_files=inventory)
                migration_raw = _json_bytes(migration)
                migration_path = _path(root, V3_MIGRATION, exists=False)
                if migration_path.exists():
                    _require(migration_path.read_bytes() == migration_raw,
                             'Existing migration manifest differs; preserve it and resolve manually')
                else:
                    _atomic_write(migration_path, migration_raw, create_only=True)
                migrated = dict(schema_version=3, project_id=ledger['project_id'],
                                revision=ledger['revision'], changes=copy.deepcopy(snapshot['changes']),
                                checkpoint=copy.deepcopy(snapshot['checkpoint']),
                                migration_backup_sha256=hashlib.sha256(original).hexdigest(),
                                migration_manifest_sha256=hashlib.sha256(migration_raw).hexdigest())
                _write(root, migrated)
                return dict(status='MIGRATED', exit_code=0, from_version=ledger['schema_version'],
                            to_version=3, revision=expected_revision, backup=backup_rel,
                            backup_sha256=hashlib.sha256(original).hexdigest(),
                            source_state_status='VALID' if not issues else 'INVALID_PRESERVED',
                            preserved_issues=issues, generated_files=len(inventory), notice=NOTICE)
            raw_backup_path = root / V1_BACKUP
            if raw_backup_path.exists() or raw_backup_path.is_symlink():
                backup_path = _path(root, V1_BACKUP)
                _require(backup_path.read_bytes() == original,
                         'Existing v1 backup differs; preserve it and resolve manually')
            else:
                backup_path = _path(root, V1_BACKUP, exists=False)
                _atomic_write(backup_path, original, create_only=True)
            note = ledger['history'][-1]['note'] if ledger['history'] else 'Initialized'
            migrated = dict(schema_version=2, project_id=ledger['project_id'],
                            revision=ledger['revision'], snapshot=copy.deepcopy(snapshot),
                            last_note=note, migration_backup_sha256=hashlib.sha256(original).hexdigest())
            _write(root, migrated)
        return dict(status='MIGRATED', exit_code=0, from_version=1, to_version=2,
                    revision=expected_revision, backup=V1_BACKUP,
                    backup_sha256=hashlib.sha256(original).hexdigest(),
                    source_state_status='VALID' if not issues else 'INVALID_PRESERVED',
                    preserved_issues=issues, notice=NOTICE)
    except (OSError, ValueError, TypeError, KeyError, RecursionError, subprocess.SubprocessError) as exc:
        raise MAEFError(str(exc)) from exc


def rollback(project):
    """Restore an exact legacy source only while migrated state remains unchanged."""
    try:
        root = _root(project)
        with _lock(root):
            current = _ledger(root)
            if current['schema_version'] == 3:
                _require(current['migration_backup_sha256'] is not None and
                         current['migration_manifest_sha256'] is not None,
                         'This v3 ledger has no legacy migration to roll back')
                manifest_path = _path(root, V3_MIGRATION)
                _require(manifest_path.stat().st_size <= LIMIT, 'Migration manifest exceeds 16 MiB')
                manifest_raw = manifest_path.read_bytes()
                _require(hashlib.sha256(manifest_raw).hexdigest() == current['migration_manifest_sha256'],
                         'Migration manifest digest mismatch; preserve current data')
                migration = json.loads(manifest_raw.decode('utf-8'), object_pairs_hook=_object)
                _fields(migration, ('schema_version', 'project_id', 'source_schema_version', 'source_revision',
                                   'backup_path', 'backup_sha256', 'generated_files'), 'migration manifest')
                backup_path = _path(root, migration['backup_path'])
                _require(backup_path.stat().st_size <= LIMIT, 'Migration backup exceeds 16 MiB')
                original = backup_path.read_bytes()
                _require(hashlib.sha256(original).hexdigest() == current['migration_backup_sha256'] ==
                         migration['backup_sha256'], 'Migration backup digest mismatch; preserve current data')
                _require(current['project_id'] == migration['project_id'] and
                         current['revision'] == migration['source_revision'],
                         'Project-level progress changed after migration; rollback refused')
                generated = migration['generated_files']
                _require(isinstance(generated, dict), 'Invalid migration inventory')
                expected_by_dir = {
                    relative: {Path(path).name for path in generated if path.startswith(relative + '/')}
                    for relative in (V3_TASKS, V3_TESTS, V3_TASK_INDEX, V3_TEST_INDEX)
                }
                for directory_rel, expected_names in expected_by_dir.items():
                    directory = _v3_dir(root, directory_rel)
                    _require({item.name for item in directory.iterdir()} == expected_names,
                             'Task/test inventory changed after migration; rollback refused')
                for relative, digest in generated.items():
                    path = _path(root, relative)
                    _require(path.stat().st_size <= LIMIT, f'Migrated file exceeds 16 MiB: {relative}')
                    _require(hashlib.sha256(path.read_bytes()).hexdigest() == digest,
                             f'Migrated file changed; rollback refused: {relative}')
                _decode_ledger(original)
                _atomic_write(_path(root, '.maef/progress.json'), original)
                for relative in generated:
                    path = _path(root, relative)
                    _require(path.stat().st_size <= LIMIT, f'Migrated file exceeds 16 MiB: {relative}')
                    _require(hashlib.sha256(path.read_bytes()).hexdigest() == generated[relative],
                             f'Migrated file changed during rollback; left in place: {relative}')
                    path.unlink()
                for relative in (V3_TASKS, V3_TESTS, V3_TASK_INDEX, V3_TEST_INDEX):
                    directory = root / relative
                    if directory.exists():
                        _require(not any(directory.iterdir()),
                                 f'Unexpected progress files remain; cleanup refused: {relative}')
                        directory.rmdir()
                manifest_path.unlink()
                return dict(status='ROLLED_BACK', exit_code=0,
                            to_version=migration['source_schema_version'],
                            revision=migration['source_revision'], backup=migration['backup_path'],
                            restored_sha256=hashlib.sha256(original).hexdigest(), notice=NOTICE)
            migration_path = root / V3_MIGRATION
            if current['schema_version'] in (1, 2) and migration_path.exists() and not migration_path.is_symlink():
                manifest_file = _path(root, V3_MIGRATION)
                _require(manifest_file.stat().st_size <= LIMIT, 'Migration manifest exceeds 16 MiB')
                manifest_raw = manifest_file.read_bytes()
                migration = json.loads(manifest_raw.decode('utf-8'), object_pairs_hook=_object)
                _fields(migration, ('schema_version', 'project_id', 'source_schema_version', 'source_revision',
                                   'backup_path', 'backup_sha256', 'generated_files'), 'migration manifest')
                backup_path = _path(root, migration['backup_path'])
                _require(backup_path.stat().st_size <= LIMIT, 'Migration backup exceeds 16 MiB')
                original = backup_path.read_bytes()
                _require(original == _path(root, '.maef/progress.json').read_bytes() and
                         hashlib.sha256(original).hexdigest() == migration['backup_sha256'],
                         'Restored legacy ledger differs from migration source; cleanup refused')
                generated = migration['generated_files']
                _require(isinstance(generated, dict), 'Invalid migration inventory')
                for relative, digest in generated.items():
                    path = _path(root, relative, exists=False)
                    if path.exists():
                        _require(path.stat().st_size <= LIMIT, f'Migrated file exceeds 16 MiB: {relative}')
                        _require(hashlib.sha256(path.read_bytes()).hexdigest() == digest,
                                 f'Migrated file changed; cleanup refused: {relative}')
                        path.unlink()
                for relative in (V3_TASKS, V3_TESTS, V3_TASK_INDEX, V3_TEST_INDEX):
                    directory = root / relative
                    if directory.exists():
                        _require(not any(directory.iterdir()),
                                 f'Unexpected progress files remain; cleanup refused: {relative}')
                        directory.rmdir()
                _path(root, V3_MIGRATION).unlink()
                return dict(status='ROLLBACK_CLEANED', exit_code=0,
                            to_version=current['schema_version'], revision=current['revision'],
                            backup=migration['backup_path'], notice=NOTICE)
            _require(current['schema_version'] == 2, 'Rollback requires a schema v2 ledger')
            backup_path = _path(root, V1_BACKUP)
            original = backup_path.read_bytes()
            backup = _decode_ledger(original)
            _require(backup['schema_version'] == 1, 'Backup is not a schema v1 ledger')
            _require(current['migration_backup_sha256'] == hashlib.sha256(original).hexdigest(),
                     'Migration backup digest mismatch; preserve current data and resolve manually')
            expected_note = backup['history'][-1]['note'] if backup['history'] else 'Initialized'
            _require(current['project_id'] == backup['project_id'] and
                     current['revision'] == backup['revision'] and
                     current['last_note'] == expected_note and
                     current['snapshot'] == _ledger_snapshot(backup),
                     'Progress changed after migration; rollback would discard current state')
            _atomic_write(_path(root, '.maef/progress.json'), original)
        return dict(status='ROLLED_BACK', exit_code=0, to_version=1,
                    revision=backup['revision'], backup=V1_BACKUP,
                    restored_sha256=hashlib.sha256(original).hexdigest(), notice=NOTICE)
    except (OSError, ValueError, TypeError, KeyError, RecursionError, subprocess.SubprocessError) as exc:
        raise MAEFError(str(exc)) from exc


def record(project, input_path, expected_revision, note):
    try:
        _require(type(expected_revision) is int and expected_revision >= 0 and _text(note), 'Expected revision and nonempty note required')
        root = _root(project)
        snapshot = copy.deepcopy(_read(Path(input_path)))
        with _lock(root):
            ledger = _ledger(root)
            _require(ledger['schema_version'] in (1, 2),
                     'Legacy full-snapshot record is unavailable in schema v3; use task-record, test-record, or project-record')
            _require(ledger['revision'] == expected_revision, 'Revision conflict; reread journal')
            current = _ledger_snapshot(ledger)
            if ledger['schema_version'] == 1:
                _require(ledger['revision'] < MAX_REVISIONS, 'Journal revision limit reached')
            if ledger['revision']:
                _restore_generated_test_fields(current, snapshot)
                _retained(current, snapshot)
            _prepare_task_verification_revisions(current['tasks'], snapshot['tasks'])
            revision = ledger['revision'] + 1
            task_revisions = {}
            for test_id in set(snapshot['tests']) - set(current['tests']):
                test = snapshot['tests'][test_id]
                _require('evidence_snapshot' not in test and 'test_contract_version' not in test,
                         f'{test_id}: evidence snapshot is generated by MAEF')
                if test.get('result') in ('PASS', 'FAIL'):
                    legacy_ledger = dict(ledger, revision=revision)
                    test['test_contract_version'] = TEST_CONTRACT_VERSION
                    test['evidence_snapshot'] = _build_evidence_snapshot(
                        root, test_id, test, snapshot, legacy_ledger, task_revisions)
            historical_warnings = []
            issues = _validate(root, snapshot, nonblocking_historical_evidence=True,
                               historical_warnings=historical_warnings)
            _require(not issues, '; '.join(issues))
            if ledger['schema_version'] == 1:
                ledger['history'].append(dict(revision=revision, note=note, snapshot=copy.deepcopy(snapshot)))
                ledger['revision'] = revision
                updated = ledger
            else:
                updated = dict(schema_version=2, project_id=ledger['project_id'], revision=revision,
                               snapshot=copy.deepcopy(snapshot), last_note=note,
                               migration_backup_sha256=ledger['migration_backup_sha256'])
            _write(root, updated)
        return dict(status='RECORDED', exit_code=0, revision=revision,
                    historical_evidence_warnings=historical_warnings, notice=NOTICE)
    except (OSError, ValueError, TypeError, KeyError, RecursionError, subprocess.SubprocessError) as exc:
        raise MAEFError(str(exc)) from exc


def _load_v3(root, *, allow_pending_tasks=(), allow_pending_tests=()):
    ledger = _ledger(root)
    _require(ledger['schema_version'] == 3, 'Task-local writes require progress schema v3')
    return ledger, _v3_snapshot(root, ledger, allow_pending_tasks=allow_pending_tasks,
                                allow_pending_tests=allow_pending_tests)


def _read_input_object(path, label):
    value = _read(Path(path))
    _require(isinstance(value, dict), f'{label}: expected JSON object')
    return value


def task_record(project, task_id, input_path, expected_revision):
    try:
        _require(isinstance(task_id, str) and ID.fullmatch(task_id), 'Invalid task ID')
        _require(type(expected_revision) is int and expected_revision >= 0, 'Expected task revision is required')
        task = _read_input_object(input_path, 'task')
        root = _root(project)
        with _lock(root):
            ledger = _ledger(root)
            _require(ledger['schema_version'] == 3, 'Task-local writes require progress schema v3')
            relative = f'{V3_TASKS}/{task_id}.json'
            path = _path(root, relative, exists=False)
            index_relative = f'{V3_TASK_INDEX}/{task_id}.json'
            index_path = _path(root, index_relative, exists=False)
            ledger, snapshot = _load_v3(
                root, allow_pending_tasks=(task_id,) if index_path.exists() and not path.exists() else ())
            if path.exists():
                _require(path.stat().st_size <= LIMIT, f'{relative}: task record exceeds 16 MiB')
                current_raw = path.read_bytes()
                wrapper = json.loads(current_raw.decode('utf-8'), object_pairs_hook=_object)
                _fields(wrapper, ('schema_version', 'project_id', 'task_id', 'revision', 'task'), relative)
                _require(wrapper['schema_version'] == 1 and wrapper['project_id'] == ledger['project_id'] and
                         wrapper['task_id'] == task_id, f'{relative}: invalid identity')
                current_revision = wrapper['revision']
            else:
                current_revision = 0
            _require(type(current_revision) is int and current_revision == expected_revision,
                     'Task revision conflict; reread task file before retrying')
            _set_verification_revision(snapshot['tasks'].get(task_id), task)
            snapshot['tasks'][task_id] = task
            scoped = _scoped_snapshot(snapshot, [task_id])
            historical_warnings = []
            issues = _validate(root, scoped, nonblocking_historical_evidence=True,
                               historical_warnings=historical_warnings)
            _require(not issues, '; '.join(issues))
            payload = _v3_task_payload(ledger['project_id'], task_id, task, expected_revision + 1)
            payload_raw = _json_bytes(payload)
            if index_path.exists():
                _require(index_path.stat().st_size <= LIMIT, f'{index_relative}: task index exceeds 16 MiB')
                marker = json.loads(index_path.read_text(encoding='utf-8'), object_pairs_hook=_object)
                _fields(marker, ('schema_version', 'project_id', 'task_id', 'initial_sha256'), index_relative)
                _require(marker['schema_version'] == 1 and marker['project_id'] == ledger['project_id'] and
                         marker['task_id'] == task_id, f'{index_relative}: invalid identity')
                if not path.exists():
                    _require(expected_revision == 0 and
                             marker['initial_sha256'] == hashlib.sha256(payload_raw).hexdigest(),
                             'Interrupted task creation input differs; preserve and review')
            else:
                _require(not path.exists(), f'{relative} has no task identity marker')
                marker_raw = _json_bytes(_v3_index_payload(
                    ledger['project_id'], 'task_id', task_id, hashlib.sha256(payload_raw).hexdigest()))
                _atomic_write(index_path, marker_raw, create_only=True)
            _atomic_write(path, payload_raw, create_only=not path.exists())
        return dict(status='RECORDED', exit_code=0, task_id=task_id,
                    task_revision=expected_revision + 1,
                    historical_evidence_warnings=historical_warnings, notice=NOTICE)
    except (OSError, ValueError, TypeError, KeyError, RecursionError, subprocess.SubprocessError) as exc:
        raise MAEFError(str(exc)) from exc


def test_record(project, test_id, input_path):
    try:
        _require(isinstance(test_id, str) and ID.fullmatch(test_id), 'Invalid test ID')
        test = _read_input_object(input_path, 'test')
        _require('evidence_snapshot' not in test and 'test_contract_version' not in test,
                 'Test evidence snapshot is generated by MAEF and cannot be supplied by callers')
        root = _root(project)
        with _lock(root):
            ledger = _ledger(root)
            _require(ledger['schema_version'] == 3, 'Task-local writes require progress schema v3')
            _ensure_v3_test_directories(root)
            relative = f'{V3_TESTS}/{test_id}.json'
            path = _path(root, relative, exists=False)
            index_relative = f'{V3_TEST_INDEX}/{test_id}.json'
            index_path = _path(root, index_relative, exists=False)
            ledger, snapshot = _load_v3(
                root, allow_pending_tests=(test_id,) if index_path.exists() and not path.exists() else ())
            _require(not path.exists(), 'Test run ID already exists; immutable test evidence cannot be replaced')
            if test.get('result') in ('PASS', 'FAIL'):
                test['test_contract_version'] = TEST_CONTRACT_VERSION
                test['evidence_snapshot'] = _build_evidence_snapshot(
                    root, test_id, test, snapshot, ledger, _task_revisions(root, ledger))
            snapshot['tests'][test_id] = test
            scoped = _scoped_snapshot(snapshot, test.get('task_ids', ()), [test_id])
            historical_warnings = []
            issues = _validate(root, scoped, nonblocking_historical_evidence=True,
                               historical_warnings=historical_warnings)
            _require(not issues, '; '.join(issues))
            payload_raw = _json_bytes(_v3_test_payload(ledger['project_id'], test_id, test))
            if index_path.exists():
                _require(index_path.stat().st_size <= LIMIT, f'{index_relative}: test index exceeds 16 MiB')
                marker = json.loads(index_path.read_text(encoding='utf-8'), object_pairs_hook=_object)
                _fields(marker, ('schema_version', 'project_id', 'test_id', 'initial_sha256'), index_relative)
                _require(marker['schema_version'] == 1 and marker['project_id'] == ledger['project_id'] and
                         marker['test_id'] == test_id and
                         marker['initial_sha256'] == hashlib.sha256(payload_raw).hexdigest(),
                         'Interrupted test recording input differs or ID already exists; preserve and review')
            else:
                marker_raw = _json_bytes(_v3_index_payload(
                    ledger['project_id'], 'test_id', test_id, hashlib.sha256(payload_raw).hexdigest()))
                _atomic_write(index_path, marker_raw, create_only=True)
            _atomic_write(path, payload_raw, create_only=True)
        return dict(status='RECORDED_IMMUTABLE', exit_code=0, test_id=test_id,
                    historical_evidence_warnings=historical_warnings, notice=NOTICE)
    except (OSError, ValueError, TypeError, KeyError, RecursionError, subprocess.SubprocessError) as exc:
        raise MAEFError(str(exc)) from exc


def project_record(project, input_path, expected_revision, note):
    try:
        _require(type(expected_revision) is int and expected_revision >= 0 and _text(note),
                 'Expected project revision and nonempty note required')
        update = _read_input_object(input_path, 'project progress')
        _fields(update, ('changes', 'checkpoint'), 'project progress')
        root = _root(project)
        with _lock(root):
            ledger, snapshot = _load_v3(root)
            _require(ledger['revision'] == expected_revision, 'Project revision conflict; reread project state')
            _require(isinstance(update['changes'], dict), 'changes: expected object')
            _require(set(snapshot['changes']).issubset(update['changes']), 'Historical change IDs may not be deleted')
            candidate = dict(changes=update['changes'], tasks=snapshot['tasks'],
                             tests=snapshot['tests'], checkpoint=update['checkpoint'])
            affected = [task_id for task_id, task in candidate['tasks'].items()
                        if set(task.get('change_ids', ())) & set(update['changes'])]
            scoped = _scoped_snapshot(candidate, affected)
            scoped['changes'] = update['changes']
            point = copy.deepcopy(update['checkpoint'])
            if point is not None:
                _require(isinstance(point, dict), 'Invalid checkpoint')
                current_task = point.get('current_task')
                _require(current_task is None or current_task in snapshot['tasks'],
                         'Checkpoint references unknown task')
                point['current_task'] = None
                scoped['checkpoint'] = point
            issues = _validate(root, scoped)
            _require(not issues, '; '.join(issues))
            updated = dict(schema_version=3, project_id=ledger['project_id'], revision=expected_revision + 1,
                           changes=update['changes'], checkpoint=update['checkpoint'],
                           migration_backup_sha256=ledger['migration_backup_sha256'],
                           migration_manifest_sha256=ledger['migration_manifest_sha256'])
            _atomic_write(_path(root, '.maef/progress.json'), _json_bytes(updated))
        return dict(status='RECORDED', exit_code=0, project_revision=expected_revision + 1, note=note, notice=NOTICE)
    except (OSError, ValueError, TypeError, KeyError, RecursionError, subprocess.SubprocessError) as exc:
        raise MAEFError(str(exc)) from exc


def _checked(project):
    root = _root(project)
    ledger = _ledger(root)
    snapshot = _snapshot(root, ledger)
    issues = _validate(root, snapshot)
    return root, ledger, snapshot, issues


def _task_revisions(root, ledger):
    if ledger['schema_version'] != 3:
        return {}
    directory = _v3_dir(root, V3_TASKS)
    revisions = {}
    for path in directory.iterdir():
        if path.name.endswith('.json') and ID.fullmatch(path.stem) and not path.is_symlink():
            _require(path.stat().st_size <= LIMIT, f'{path.name}: task record exceeds 16 MiB')
            value = json.loads(path.read_text(encoding='utf-8'), object_pairs_hook=_object)
            revisions[path.stem] = value.get('revision')
    return revisions


def check(project):
    try:
        root = _root(project)
        ledger = _ledger(root)
        snapshot = _snapshot(root, ledger)
        historical_warnings = []
        issues = _validate(root, snapshot, nonblocking_historical_evidence=True,
                           historical_warnings=historical_warnings)
        incomplete = [ident for ident, task in snapshot['tasks'].items()
                      if task.get('stage') != 'DONE']
        status = ('INVALID' if issues else
                  'VALID_WITH_HISTORICAL_WARNINGS' if historical_warnings else 'VALID')
        return dict(status=status, exit_code=1 if issues else 0,
                    schema_version=ledger['schema_version'], revision=ledger['revision'], issues=issues,
                    historical_evidence_warnings=historical_warnings,
                    counts={k: len(snapshot[k]) for k in ('changes', 'tasks', 'tests')},
                    task_revisions=_task_revisions(root, ledger),
                    execution=dict(status='INCOMPLETE' if incomplete else 'COMPLETE',
                                   incomplete_tasks=incomplete),
                    acceptance=dict(status='NOT_ASSESSED', reason='进度检查只验证记录一致性，不代表产品验收'),
                    notice=NOTICE)
    except (OSError, ValueError, TypeError, KeyError, RecursionError, subprocess.SubprocessError) as exc:
        return _error(exc)


def tasks(project, task_ids=(), limit=50, offset=0, evidence_limit=50, max_bytes=1024 * 1024):
    """Return task records and task-local execution candidates, without project-wide gating."""
    def diagnostic(kind, message):
        text = ''.join(char if char.isprintable() else '?' for char in str(message))
        raw = text.encode('utf-8', errors='replace')
        truncated = len(raw) > 128
        bounded = raw[:128].decode('utf-8', errors='ignore')
        return dict(kind=kind, message=bounded + ('…' if truncated else ''), truncated=truncated)
    try:
        _require(isinstance(task_ids, (list, tuple)) and len(task_ids) <= 100 and
                 all(isinstance(value, str) and ID.fullmatch(value) for value in task_ids),
                 'Select at most 100 valid task IDs')
        _require(type(limit) is int and 1 <= limit <= 100, 'limit must be between 1 and 100')
        _require(type(offset) is int and 0 <= offset <= 1_000_000, 'offset must be between 0 and 1000000')
        _require(type(evidence_limit) is int and 0 <= evidence_limit <= 100,
                 'evidence-limit must be between 0 and 100')
        _require(type(max_bytes) is int and 1024 <= max_bytes <= 4 * 1024 * 1024,
                 'max-bytes must be between 1024 and 4194304')
        root = _root(project)
        ledger_rel = '.maef/progress.json'
        ledger_path = root / ledger_rel
        if not ledger_path.exists() and not ledger_path.is_symlink():
            return dict(query_schema_version=1, status='NO_LEDGER', exit_code=0,
                        ledger_schema_version=None, ledger_revision=None, tasks=[],
                        pagination=dict(offset=offset, limit=limit, total=0, returned=0),
                        notice=NOTICE)
        try:
            raw = _path(root, ledger_rel).read_bytes()
            ledger = _decode_ledger(raw)
        except _Malformed as exc:
            try:
                candidate = json.loads(raw.decode('utf-8'))
            except (UnboundLocalError, UnicodeError, ValueError, TypeError):
                candidate = None
            if isinstance(candidate, dict) and type(candidate.get('schema_version')) is int and candidate['schema_version'] not in (1, 2, 3):
                status = 'UNSUPPORTED_VERSION'
            else:
                status = ('MISSING_RECORDS' if 'Managed ' in str(exc) and ' file missing:' in str(exc)
                          else 'MALFORMED')
            return dict(query_schema_version=1, status=status, exit_code=2,
                        ledger_schema_version=(candidate.get('schema_version') if isinstance(candidate, dict) else None),
                        ledger_revision=(candidate.get('revision') if isinstance(candidate, dict) else None),
                        tasks=[], diagnostics=[diagnostic(status, exc)], notice=NOTICE)
        except (OSError, ValueError) as exc:
            return dict(query_schema_version=1, status='MALFORMED', exit_code=2,
                        ledger_schema_version=None, ledger_revision=None, tasks=[],
                        diagnostics=[diagnostic('LEDGER_READ_FAILED', exc)], notice=NOTICE)

        try:
            snapshot = _snapshot(root, ledger)
        except _Malformed as exc:
            message = str(exc)
            status = 'MISSING_RECORDS' if 'Managed ' in message and ' file missing:' in message else 'MALFORMED'
            return dict(query_schema_version=1, status=status, exit_code=2,
                        ledger_schema_version=ledger['schema_version'], ledger_revision=ledger['revision'],
                        tasks=[], diagnostics=[diagnostic(status, message)], notice=NOTICE)

        checked = check(root)
        if checked.get('exit_code') == 2:
            return dict(query_schema_version=1, status='MALFORMED', exit_code=2,
                        ledger_schema_version=ledger['schema_version'], ledger_revision=ledger['revision'],
                        tasks=[], diagnostics=[dict(kind='MALFORMED_RECORD',
                                                    message=diagnostic('MALFORMED_RECORD', checked.get(
                                                        'error', 'Progress validation failed'))['message'])],
                        notice=NOTICE)
        issues = checked.get('issues', [])
        historical_warnings = checked.get('historical_evidence_warnings', [])
        recovery_status = 'UNKNOWN_NEEDS_REVIEW'
        task_verification = {}
        evidence_by_id = {}
        task_recovery = {}
        try:
            head = _git(root, 'rev-parse', 'HEAD').strip()
            dirty_paths = _status_paths(root)
            task_verification = _task_verification(root, snapshot, head, dirty_paths)
            test_evidence, _, _, _, _ = _test_evidence(root, snapshot, task_verification, head, dirty_paths)
            evidence_by_id = {item['test_id']: item for item in test_evidence}
            task_recovery = _local_task_recovery(snapshot, task_verification, test_evidence)
            recovery_status = 'LOCAL_EVIDENCE_ASSESSED'
        except (OSError, ValueError, TypeError, KeyError, RecursionError, subprocess.SubprocessError):
            pass

        all_ids = sorted(snapshot['tasks'])
        if task_ids:
            wanted = set(task_ids)
            selected_ids = [ident for ident in all_ids if ident in wanted]
            missing_ids = sorted(wanted - set(all_ids))
        else:
            selected_ids = all_ids
            missing_ids = []
        page_ids = selected_ids[offset:offset + limit]
        revisions = _task_revisions(root, ledger)
        projected = []
        for ident in page_ids:
            task = snapshot['tasks'][ident]
            source = (f'{V3_TASKS}/{ident}.json#/task' if ledger['schema_version'] == 3 else
                      f'{ledger_rel}#/snapshot/tasks/{ident}' if ledger['schema_version'] == 2 else
                      f'{ledger_rel}#/history/{ledger["revision"] - 1}/snapshot/tasks/{ident}')
            change_refs = []
            for change_id in task.get('change_ids', ()):
                change = snapshot['changes'].get(change_id)
                change_refs.append(dict(change_id=change_id, status='PRESENT' if change else 'RECORD_MISSING',
                                        title=change.get('title') if change else None,
                                        source_ref=change.get('source_ref') if change else None,
                                        proposal_status=change.get('status') if change else None))
            associated = [(test_id, item) for test_id, item in snapshot['tests'].items()
                          if ident in item.get('task_ids', ())]
            associated.sort(key=lambda pair: pair[0])
            task_tests = []
            for test_id, test in associated[:evidence_limit]:
                evidence = evidence_by_id.get(test_id, {})
                test_source = (f'{V3_TESTS}/{test_id}.json#/test' if ledger['schema_version'] == 3 else
                               f'{ledger_rel}#/snapshot/tests/{test_id}' if ledger['schema_version'] == 2 else
                               f'{ledger_rel}#/history/{ledger["revision"] - 1}/snapshot/tests/{test_id}')
                task_tests.append(dict(test_id=test_id, required=test_id in task.get('required_tests', ()),
                                       source_record=dict(path=test_source,
                                                          ledger_schema_version=ledger['schema_version'],
                                                          ledger_revision=ledger['revision']),
                                       result=test.get('result'), commit=test.get('commit'),
                                       artifact=test.get('artifact'),
                                       applicability_status=evidence.get('applicability_status', 'UNKNOWN_NEEDS_REVIEW'),
                                       evidence_status=evidence.get('evidence_status', 'UNKNOWN_NEEDS_REVIEW'),
                                       test_contract_version=test.get('test_contract_version'),
                                       evidence_snapshot_sha256=evidence.get('evidence_snapshot_sha256'),
                                       test_integration_status='NOT_QUERIED'))
            def optional_field(name):
                present = name in task
                return dict(value=copy.deepcopy(task.get(name)) if present else None,
                            state='PRESENT' if present else 'NOT_PROVIDED')
            projected.append(dict(
                task_id=ident,
                source_record=dict(path=source, ledger_schema_version=ledger['schema_version'],
                                   ledger_revision=ledger['revision'],
                                   task_revision=revisions.get(ident),
                                   task_sha256=_canonical_digest(task)),
                title=task.get('title'),
                description=dict(value=task.get('description'),
                                 state='PRESENT' if 'description' in task else 'NOT_PROVIDED_BY_LEDGER_SCHEMA'),
                stage=task.get('stage'), stage_source='DECLARED_TASK_RECORD',
                dependencies=[dict(task_id=dependency,
                                   state='PRESENT' if dependency in snapshot['tasks'] else 'RECORD_MISSING',
                                   stage=snapshot['tasks'].get(dependency, {}).get('stage'))
                              for dependency in task.get('dependencies', ())],
                change_references=change_refs,
                implementation_commit=optional_field('implementation_commit'),
                pull_requests=optional_field('pull_requests'),
                verification_inputs=optional_field('verification_inputs'),
                required_test_ids=list(task.get('required_tests', ())),
                test_evidence=task_tests,
                test_evidence_truncated=max(0, len(associated) - len(task_tests)),
                verification=task_verification.get(ident, dict(status='UNKNOWN_NEEDS_REVIEW', reason='LOCAL_GIT_ASSESSMENT_UNAVAILABLE')),
                recovery=task_recovery.get(ident, dict(local_status='UNKNOWN_NEEDS_REVIEW', blockers=[])),
                execution_candidate=task_recovery.get(ident, {}).get('execution_candidate', False),
                authority_note='Read-only record projection; stage is declared project data, not authenticated authorization or formal acceptance.'
            ))

        status = ('EMPTY' if not all_ids else 'NO_MATCHES' if task_ids and not selected_ids else
                  'EMPTY_PAGE' if not page_ids else
                  'OK_WITH_VALIDATION_ISSUES' if checked.get('exit_code', 2) else 'OK')
        result = dict(query_schema_version=1, status=status, exit_code=checked.get('exit_code', 2),
                      ledger_schema_version=ledger['schema_version'], ledger_revision=ledger['revision'],
                      ledger_validation=dict(status=checked.get('status', 'UNKNOWN'),
                                             issues=issues, historical_evidence_warnings=historical_warnings),
                      recovery_assessment=recovery_status, diagnostics=[], tasks=projected,
                      missing_task_ids=missing_ids,
                      pagination=dict(offset=offset, limit=limit, total=len(selected_ids),
                                      returned=len(projected), next_offset=(offset + len(page_ids)
                                                                           if offset + len(page_ids) < len(selected_ids)
                                                                           else None)),
                      notice=NOTICE)
        encoded_size = len(json.dumps(result, ensure_ascii=False, indent=2).encode('utf-8')) + 1
        if encoded_size > max_bytes:
            return dict(query_schema_version=1, status='OUTPUT_LIMIT', exit_code=1,
                        ledger_schema_version=ledger['schema_version'], ledger_revision=ledger['revision'],
                        tasks=[], pagination=dict(offset=offset, limit=limit, total=len(selected_ids), returned=0),
                        required_bytes=encoded_size, max_bytes=max_bytes,
                        hint='Reduce --limit, use --task-id, or lower --evidence-limit.', notice=NOTICE)
        return result
    except (OSError, ValueError, TypeError, KeyError, RecursionError, subprocess.SubprocessError) as exc:
        return dict(query_schema_version=1, status='MALFORMED', exit_code=2,
                    ledger_schema_version=None, ledger_revision=None, tasks=[],
                    diagnostics=[diagnostic('QUERY_FAILED', type(exc).__name__)], notice=NOTICE)


def _status_paths(root):
    raw = _git(root, 'status', '--porcelain=v1', '-z', '--untracked-files=all')
    tokens = raw.split('\x00')
    paths = []
    index = 0
    while index < len(tokens):
        token = tokens[index]
        index += 1
        if not token:
            continue
        _require(len(token) >= 4, 'Malformed Git status')
        paths.append(token[3:])
        if 'R' in token[:2] or 'C' in token[:2]:
            _require(index < len(tokens) and bool(tokens[index]), 'Malformed Git rename status')
            paths.append(tokens[index])
            index += 1
    return sorted(set(paths))


def _worktrees(root):
    raw = _git(root, 'worktree', 'list', '--porcelain', '-z')
    expected_common = Path(_git(root, 'rev-parse', '--path-format=absolute', '--git-common-dir').strip()).resolve()
    result = []
    entry = {}
    for item in raw.split('\x00'):
        if not item:
            if entry:
                result.append(entry)
                entry = {}
            continue
        key, _, value = item.partition(' ')
        if key == 'worktree':
            entry['path'] = value
        elif key in ('HEAD', 'branch', 'detached', 'bare', 'locked', 'prunable'):
            entry[key] = value or True
    if entry:
        result.append(entry)
    for item in result:
        branch_ref = item.get('branch')
        item['branch'] = branch_ref.removeprefix('refs/heads/') if isinstance(branch_ref, str) else None
        path = Path(item.get('path', ''))
        try:
            if path.is_symlink() or not path.is_dir():
                item.update(status='UNAVAILABLE', dirty_paths=[], error='Worktree path is missing or linked')
                continue
            resolved = path.resolve(strict=True)
            common = Path(_git(resolved, 'rev-parse', '--path-format=absolute', '--git-common-dir').strip()).resolve()
            if common != expected_common:
                item.update(status='UNAVAILABLE', dirty_paths=[], error='Worktree does not belong to this repository')
                continue
            item['path'] = str(resolved)
            item['dirty_paths'] = _status_paths(resolved)
            item['status'] = 'DIRTY' if item['dirty_paths'] else 'CLEAN'
        except (OSError, _Malformed, subprocess.SubprocessError) as exc:
            item.update(status='UNAVAILABLE', dirty_paths=[], error=str(exc))
    return result


def _fetch_info(root):
    try:
        path_text = _git(root, 'rev-parse', '--git-path', 'FETCH_HEAD').strip()
        path = Path(path_text)
        if not path.is_absolute():
            path = root / path
        if path.is_symlink() or not path.is_file():
            return dict(last_fetch_at=None, age_seconds=None, basis='FETCH_HEAD unavailable')
        stamp = path.stat().st_mtime
        age = max(0, int(datetime.now(timezone.utc).timestamp() - stamp))
        return dict(last_fetch_at=datetime.fromtimestamp(stamp, timezone.utc).isoformat(timespec='seconds'),
                    age_seconds=age, basis='repository-wide FETCH_HEAD mtime; remote identity is unknown and this does not prove current remote state')
    except (OSError, _Malformed, subprocess.SubprocessError):
        return dict(last_fetch_at=None, age_seconds=None, basis='local fetch time unavailable')


def _remote_refs(root):
    output = _git(root, 'for-each-ref', '--format=%(refname:short)%09%(objectname)%09%(committerdate:iso8601-strict)', 'refs/remotes')
    refs = []
    for line in output.splitlines():
        parts = line.split('\t', 2)
        if len(parts) == 3:
            refs.append(dict(name=parts[0], commit=parts[1], commit_date=parts[2] or None,
                             is_symbolic_head=parts[0].endswith('/HEAD')))
    return refs


def _network_git(root, *args):
    """Opt-in network reads. Disallow executable remote helpers and prompts."""
    env = {key: value for key, value in os.environ.items() if not key.startswith('GIT_')}
    env.update(GIT_CONFIG_NOSYSTEM='1', GIT_CONFIG_GLOBAL=os.devnull, GIT_TERMINAL_PROMPT='0',
               GIT_OPTIONAL_LOCKS='0', GIT_NO_REPLACE_OBJECTS='1', GIT_NO_LAZY_FETCH='1')
    return subprocess.run(
        ['git', '-c', 'protocol.allow=never', '-c', 'protocol.https.allow=always',
         '-c', 'protocol.ssh.allow=always', '-c', 'protocol.file.allow=always',
         '-c', 'core.sshCommand=ssh -o BatchMode=yes',
         '-c', f'core.hooksPath={os.devnull}', '-C', str(root), *args],
        env=env, text=True, capture_output=True, timeout=30,
    )


@contextmanager
def _remote_snapshot(root, requested):
    """Read advertised branch tips and obtain missing objects outside the project."""
    queries = []
    refs = []
    if not requested:
        yield root, refs, dict(status='NOT_REQUESTED', remotes=queries)
        return
    names = _git(root, 'remote').splitlines()
    with tempfile.TemporaryDirectory(prefix='maef-recover-') as directory:
        scratch = Path(directory)
        shallow = _git(root, 'rev-parse', '--is-shallow-repository').strip() == 'true'
        comparison_root = root
        for name in names:
            query = dict(remote=name, status='UNKNOWN', object_status='UNKNOWN')
            queries.append(query)
            try:
                url = _git(root, 'remote', 'get-url', name).strip()
                fetch_url = str(root / url) if not Path(url).is_absolute() and '://' not in url and ':' not in url else url
                advertised = _network_git(scratch, 'ls-remote', '--heads', '--', fetch_url)
                if advertised.returncode:
                    continue
                current = []
                for line in advertised.stdout.splitlines():
                    commit, separator, ref = line.partition('\t')
                    if not separator or not SHA.fullmatch(commit) or not ref.startswith('refs/heads/'):
                        raise _Malformed('Unreadable advertised branch')
                    current.append(dict(name=f"{name}/{ref.removeprefix('refs/heads/')}", commit=commit,
                                        remote=name, is_symbolic_head=False, live=True))
                refs.extend(current)
                query.update(status='AVAILABLE', branch_count=len(current))
                missing = shallow or any(
                    _git_optional(comparison_root, 'cat-file', '-e', f"{ref['commit']}^{{commit}}")[0]
                    for ref in current
                )
                if missing and current:
                    if comparison_root == root:
                        _git(scratch, 'init', '--bare')
                        if not shallow:
                            objects = _git(root, 'rev-parse', '--path-format=absolute', '--git-path', 'objects').strip()
                            (scratch / 'objects/info/alternates').write_text(objects + '\n', encoding='utf-8')
                        comparison_root = scratch
                    result = _network_git(scratch, 'fetch', '--no-tags', '--no-write-fetch-head',
                                          '--no-auto-maintenance', '--', fetch_url,
                                          '+refs/heads/*:refs/maef/' + str(len(queries)) + '/*')
                    if result.returncode:
                        continue
                if all(not _git_optional(comparison_root, 'cat-file', '-e', f"{ref['commit']}^{{commit}}")[0]
                       for ref in current):
                    query['object_status'] = 'AVAILABLE'
            except (OSError, ValueError, subprocess.SubprocessError):
                continue
        available = sum(query['status'] == 'AVAILABLE' for query in queries)
        status = 'AVAILABLE' if names and available == len(names) else ('PARTIAL' if available else 'UNKNOWN')
        yield comparison_root, refs, dict(status=status, remotes=queries)


def _github_repository(root):
    code, stdout, _ = _git_optional(root, 'remote', 'get-url', 'origin')
    if code:
        return None
    value = stdout.strip()
    match = re.fullmatch(r'(?:https://github\.com/|git@github\.com:)([A-Za-z0-9_.-]+)/([A-Za-z0-9_.-]+?)(?:\.git)?', value)
    return f'{match.group(1)}/{match.group(2)}' if match else None


def _pull_requests(root, requested):
    if not requested:
        return dict(requested=False, status='NOT_REQUESTED', repository=None, items=[], message='Remote PR lookup was not requested')
    cli = shutil.which('gh')
    repository = _github_repository(root)
    if not cli:
        return dict(requested=True, status='UNAVAILABLE', repository=repository, items=[], message='GitHub CLI is not installed')
    if not repository:
        return dict(requested=True, status='UNAVAILABLE', repository=None, items=[], message='origin is not a plain github.com URL')
    fields = ('number', 'title', 'state', 'url', 'headRefName', 'headRefOid', 'headRepository',
              'baseRefName', 'mergedAt', 'updatedAt', 'mergeCommit', 'statusCheckRollup')
    query_count = 0

    def query(state, limit):
        nonlocal query_count
        query_count += 1
        proc = subprocess.run(
            [cli, 'pr', 'list', '--repo', repository, '--state', state, '--limit', str(limit),
             '--json', ','.join(fields)], capture_output=True, text=True, timeout=20,
        )
        if proc.returncode:
            raise _Malformed('GitHub CLI request failed')
        value = json.loads(proc.stdout)
        _require(isinstance(value, list) and all(isinstance(pr, dict) and isinstance(pr.get('number'), int)
                                                 for pr in value), 'Invalid PR response')
        return value

    try:
        history = query('all', 100)
    except (OSError, ValueError, subprocess.SubprocessError):
        return dict(requested=True, status='UNAVAILABLE', repository=repository, items=[],
                    query_command_count=query_count,
                    message='Remote PR lookup failed, timed out, or returned unreadable data')
    by_number = {pr['number']: pr for pr in history}
    open_complete = len(history) < 100
    if not open_complete:
        try:
            open_items = query('open', 100)
            by_number.update({pr['number']: pr for pr in open_items})
            open_complete = len(open_items) < 100
        except (OSError, ValueError, subprocess.SubprocessError):
            pass
    items = []
    for pr in by_number.values():
        item = {key: pr.get(key) for key in fields}
        checks = item['statusCheckRollup']
        reported = bool(item['headRefOid'] and isinstance(checks, list) and checks)
        item['ci_evidence'] = dict(head_commit=item['headRefOid'], status='REPORTED' if reported else 'UNKNOWN',
                                   checks=checks if reported else [])
        items.append(item)
    return dict(requested=True, status='AVAILABLE', repository=repository, items=items,
                truncated=len(history) >= 100, open_complete=open_complete, query_command_count=query_count,
                message='Live PR data returned by GitHub CLI')


def _pr_history(query, numbers):
    """Read bounded, explicitly selected PR history without changing Git refs."""
    histories = {}
    for number in sorted(set(numbers)):
        result = {'status': 'UNKNOWN', 'commit_shas': [], 'query_command_count': 0}
        histories[number] = result
        if query['status'] != 'AVAILABLE' or not query.get('repository'):
            continue
        pr = next((item for item in query['items'] if item.get('number') == number), None)
        if pr is None:
            if query.get('truncated'):
                try:
                    proc = subprocess.run(['gh', 'pr', 'view', str(number), '--repo', query['repository'],
                                           '--json', 'number,title,state,url,headRefName,headRefOid,headRepository,'
                                           'baseRefName,mergedAt,updatedAt,mergeCommit,statusCheckRollup'],
                                          capture_output=True, text=True, timeout=15)
                    if proc.returncode == 0:
                        pr = json.loads(proc.stdout)
                        if isinstance(pr, dict):
                            result['pr'] = pr
                except (OSError, ValueError, subprocess.SubprocessError):
                    pass
        if isinstance(pr, dict):
            result.update(pr_head_sha=pr.get('headRefOid'), merge_sha=(pr.get('mergeCommit') or {}).get('oid'),
                          target=pr.get('baseRefName'), state=pr.get('state'))
        else:
            continue
        for _ in range(2):
            try:
                result['query_command_count'] += 1
                proc = subprocess.run(
                    ['gh', 'api', '--paginate', '--jq', '.[].sha',
                     f"repos/{query['repository']}/pulls/{number}/commits?per_page=100"],
                    capture_output=True, text=True, timeout=15,
                )
                if proc.returncode:
                    continue
                commits = proc.stdout.splitlines()
                if not commits or not all(isinstance(sha, str) and SHA.fullmatch(sha) for sha in commits):
                    continue
                # GitHub caps this endpoint at 250 commits. A changed head makes
                # the PR-list and commit-list snapshots incomparable.
                if result.get('pr_head_sha') != commits[-1]:
                    break
                result.update(status='PARTIAL' if len(commits) >= 250 else 'AVAILABLE',
                              commit_shas=commits)
                break
            except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError):
                continue
    return histories


def _commit_pull_requests(repository, commits):
    """Find PRs containing exact commits; failures remain unknown, never empty."""
    results = {}
    request_count = 0
    cli = shutil.which('gh')
    for commit in sorted(set(commits)):
        results[commit] = {'status': 'UNKNOWN', 'pull_request_numbers': []}
        if not cli or not repository or not isinstance(commit, str) or not SHA.fullmatch(commit):
            continue
        try:
            proc = subprocess.run(
                [cli, 'api', '--paginate', '--include', '--jq', '.[].number',
                 f'repos/{repository}/commits/{commit}/pulls?per_page=100'],
                check=False, capture_output=True, text=True, timeout=20,
            )
            responses = len(re.findall(r'^HTTP/[^\r\n]+', proc.stdout, re.MULTILINE))
            request_count += responses
            if proc.returncode:
                results[commit]['reason'] = 'GITHUB_QUERY_FAILED_OR_RATE_LIMITED'
                continue
            if responses == 0:
                results[commit]['reason'] = 'GITHUB_RESPONSE_STATUS_UNAVAILABLE'
                continue
            numbers = []
            valid = True
            for line in proc.stdout.splitlines():
                if not line.isdigit():
                    continue
                try:
                    number = int(line)
                except ValueError:
                    valid = False
                    break
                if number < 1:
                    valid = False
                    break
                numbers.append(number)
            if not valid:
                results[commit]['reason'] = 'GITHUB_RESPONSE_INVALID'
                continue
            results[commit] = {'status': 'AVAILABLE', 'pull_request_numbers': sorted(set(numbers))}
        except (OSError, ValueError, subprocess.SubprocessError):
            results[commit]['reason'] = 'GITHUB_QUERY_FAILED_OR_TIMED_OUT'
    return results, request_count


@contextmanager
def _candidate_pr_objects(root, objects, query, histories, candidates):
    """Fetch missing candidate PR history into a disposable object store only."""
    repo = query.get('repository') if isinstance(query, dict) else None
    if query.get('status') != 'AVAILABLE' or not repo or _github_repository(root) != repo:
        yield objects
        return
    relevant = []
    for number, commit in candidates:
        history = histories.get(number, {})
        if history.get('status') not in ('AVAILABLE', 'PARTIAL') or commit not in history.get('commit_shas', ()):
            continue
        head = history.get('pr_head_sha')
        if (_git_optional(objects, 'cat-file', '-e', f'{commit}^{{commit}}')[0] != 0 or
                (isinstance(head, str) and SHA.fullmatch(head) and
                 _git_optional(objects, 'cat-file', '-e', f'{head}^{{commit}}')[0] != 0)):
            relevant.append(number)
    relevant = sorted(set(relevant))
    if not relevant:
        yield objects
        return
    remote_code, remote_url, _ = _git_optional(root, 'remote', 'get-url', 'origin')
    if remote_code:
        yield objects
        return
    with tempfile.TemporaryDirectory(prefix='maef-candidate-pr-objects-') as directory:
        scratch = Path(directory)
        try:
            _git(scratch, 'init', '--bare')
            object_dir = _git(objects, 'rev-parse', '--path-format=absolute', '--git-path', 'objects').strip()
            (scratch / 'objects' / 'info' / 'alternates').write_text(object_dir + '\n', encoding='utf-8')
            for number in relevant:
                _network_git(scratch, 'fetch', '--no-tags', '--no-write-fetch-head', '--no-auto-maintenance',
                             '--', remote_url.strip(),
                             f'+refs/pull/{number}/head:refs/maef/candidate/{number}/head')
        except (OSError, ValueError, subprocess.SubprocessError):
            pass
        yield scratch


def _task_pr_candidates(snapshot, query, histories, lookup, objects, live_refs, *, requested):
    """Report inferred PR candidates separately from authoritative task links."""
    tasks = snapshot.get('tasks', {}) if isinstance(snapshot, dict) else {}
    eligible = {}
    for task_id, task in tasks.items():
        if task.get('pull_requests') is not None:
            continue
        commit = task.get('implementation_commit')
        if isinstance(commit, str) and SHA.fullmatch(commit):
            eligible[task_id] = commit
    metrics = {'task_count': len(tasks), 'eligible_task_count': len(eligible),
               'unique_implementation_sha_count': len(set(eligible.values())),
               'commit_to_pr_http_response_count': 0, 'pr_listing_query_command_count': 0,
               'pr_commit_history_query_command_count': 0,
               'candidate_pr_count': 0, 'unknown_association_count': 0, 'query_failure_count': 0}
    if not requested:
        return {'status': 'NOT_REQUESTED', 'tasks': {}, 'metrics': metrics}
    shared = {}
    for task_id, commit in eligible.items():
        shared.setdefault(commit, []).append(task_id)
    by_task = {}
    refs_by_name = {item.get('name'): item.get('commit') for item in live_refs}
    mainline_names = {name.rsplit('/', 1)[-1] for name in refs_by_name if name.endswith('/main')}
    for task_id, commit in eligible.items():
        if lookup.get(commit, {}).get('status') != 'AVAILABLE':
            reason = lookup.get(commit, {}).get('reason', 'LIVE_COMMIT_PR_QUERY_UNAVAILABLE')
            by_task[task_id] = {'status': 'UNKNOWN_NEEDS_REVIEW', 'implementation_commit': commit,
                                'candidates': [], 'reason': reason}
            metrics['unknown_association_count'] += 1
            metrics['query_failure_count'] += 1
            continue
        numbers = lookup[commit].get('pull_request_numbers', [])
        candidates = []
        for number in numbers:
            history = histories.get(number, {})
            pr = history.get('pr') or next((item for item in query.get('items', [])
                                             if item.get('number') == number), None)
            entry = {'number': number, 'repository': query.get('repository'), 'state': None,
                     'base_branch': None, 'head_sha': None, 'merge_sha': None,
                     'pr_integration_relation': 'UNKNOWN',
                     'commit_membership': 'UNKNOWN', 'git_integration_relation': 'UNKNOWN_NEEDS_REVIEW',
                     'classification': 'UNKNOWN_NEEDS_REVIEW', 'reason': None}
            if not isinstance(pr, dict):
                entry['reason'] = 'LIVE_PR_METADATA_UNAVAILABLE'
            else:
                entry.update(state=pr.get('state'), base_branch=pr.get('baseRefName'),
                             head_sha=pr.get('headRefOid'),
                             merge_sha=((pr.get('mergeCommit') or {}).get('oid')
                                        if isinstance(pr.get('mergeCommit'), dict) else None))
                if history.get('status') not in ('AVAILABLE', 'PARTIAL'):
                    entry['reason'] = 'PR_COMMIT_LIST_UNAVAILABLE_OR_HEAD_CHANGED'
                elif commit not in history.get('commit_shas', ()):
                    if history.get('status') == 'PARTIAL':
                        entry['reason'] = 'IMPLEMENTATION_SHA_NOT_FOUND_IN_TRUNCATED_PR_HISTORY'
                    else:
                        entry.update(commit_membership='NOT_PRESENT',
                                     reason='IMPLEMENTATION_SHA_NOT_IN_PR_HISTORY')
                elif not entry['base_branch'] or entry['base_branch'] not in mainline_names:
                    entry.update(commit_membership='VERIFIED', reason='PR_BASE_NOT_A_VERIFIED_MAINLINE')
                else:
                    entry.update(commit_membership='VERIFIED', classification='CANDIDATE_LINK_VERIFIED')
                    if entry['state'] == 'OPEN':
                        entry.update(pr_integration_relation='NOT_MERGED',
                                     git_integration_relation='NOT_MERGED', reason='PR_IS_OPEN')
                    elif entry['state'] != 'MERGED' or not entry['merge_sha']:
                        entry['reason'] = 'PR_NOT_MERGED_OR_MERGE_SHA_UNAVAILABLE'
                    else:
                        target = refs_by_name.get(f"origin/{entry['base_branch']}")
                        if not target:
                            entry['reason'] = 'LIVE_TARGET_BRANCH_UNAVAILABLE'
                        else:
                            merge_code, _, _ = _git_optional(objects, 'cat-file', '-e',
                                                              f"{entry['merge_sha']}^{{commit}}")
                            source_code, _, _ = _git_optional(objects, 'cat-file', '-e', f'{commit}^{{commit}}')
                            if merge_code or source_code:
                                entry['reason'] = 'GIT_OBJECT_UNAVAILABLE'
                            else:
                                target_code, _, _ = _git_optional(objects, 'merge-base', '--is-ancestor',
                                                                  entry['merge_sha'], target)
                                if target_code != 0:
                                    entry['pr_integration_relation'] = ('NOT_IN_TARGET' if target_code == 1
                                                                        else 'UNKNOWN')
                                    entry['git_integration_relation'] = ('NOT_IN_TARGET' if target_code == 1
                                                                         else 'UNKNOWN_NEEDS_REVIEW')
                                    entry['reason'] = ('MERGE_SHA_NOT_IN_LIVE_TARGET' if target_code == 1
                                                       else 'TARGET_ANCESTRY_UNAVAILABLE')
                                else:
                                    entry['pr_integration_relation'] = 'VERIFIED_IN_MAINLINE'
                                    source_code, _, _ = _git_optional(objects, 'merge-base', '--is-ancestor',
                                                                      commit, entry['merge_sha'])
                                    if source_code == 0:
                                        entry.update(git_integration_relation='ANCESTOR_VERIFIED',
                                                     reason='IMPLEMENTATION_COMMIT_IS_MERGE_ANCESTOR')
                                    elif source_code == 1:
                                        source_tree_code, source_tree, _ = _git_optional(
                                            objects, 'rev-parse', '--verify', f'{commit}^{{tree}}')
                                        merge_tree_code, merge_tree, _ = _git_optional(
                                            objects, 'rev-parse', '--verify', f"{entry['merge_sha']}^{{tree}}")
                                        if (source_tree_code == 0 and merge_tree_code == 0 and
                                                source_tree.strip() == merge_tree.strip()):
                                            entry.update(git_integration_relation='CONTENT_INTEGRATION_VERIFIED',
                                                         reason='EXACT_TREE_MATCH_WITH_MERGE_COMMIT')
                                        else:
                                            entry['reason'] = 'SQUASH_OR_REWRITE_CONTENT_RELATION_UNPROVEN'
                                    else:
                                        entry['reason'] = 'IMPLEMENTATION_ANCESTRY_UNAVAILABLE'
            candidates.append(entry)
        if not candidates:
            by_task[task_id] = {'status': 'NO_CANDIDATE_FOUND', 'implementation_commit': commit,
                                'candidates': [], 'reason': 'LIVE_LOOKUP_RETURNED_NO_PULL_REQUESTS'}
        elif len(candidates) > 1 or len(shared.get(commit, [])) > 1:
            for item in candidates:
                item['classification'] = 'AMBIGUOUS'
                item['reason'] = 'MULTIPLE_CANDIDATE_PULL_REQUESTS_OR_TASKS_SHARE_IMPLEMENTATION_SHA'
            by_task[task_id] = {'status': 'AMBIGUOUS', 'implementation_commit': commit,
                                'candidates': candidates, 'shared_tasks': shared.get(commit, [])}
            metrics['unknown_association_count'] += 1
        elif len(candidates) == 1 and candidates[0]['classification'] == 'CANDIDATE_LINK_VERIFIED':
            by_task[task_id] = {'status': 'CANDIDATE_LINK_VERIFIED', 'implementation_commit': commit,
                                'candidates': candidates}
        else:
            by_task[task_id] = {'status': 'UNKNOWN_NEEDS_REVIEW', 'implementation_commit': commit,
                                'candidates': candidates}
            metrics['unknown_association_count'] += 1
    metrics['candidate_pr_count'] = len({entry['number'] for item in by_task.values()
                                         for entry in item.get('candidates', [])})
    metrics['query_failure_count'] = len({commit for task_id, commit in eligible.items()
                                          if lookup.get(commit, {}).get('status') != 'AVAILABLE'})
    status = 'PARTIAL' if metrics['unknown_association_count'] or metrics['query_failure_count'] else 'AVAILABLE'
    return {'status': status, 'tasks': by_task, 'metrics': metrics}


@contextmanager
def _checkpoint_pr_objects(root, objects, query, histories, checkpoint, snapshot,
                           additional_numbers=()):
    """Expose referenced or inferred PR objects in a disposable store for read-only checks."""
    point = checkpoint if isinstance(checkpoint, dict) else {}
    checkpoint_sha = point.get('head_commit')
    if not isinstance(checkpoint_sha, str) or not SHA.fullmatch(checkpoint_sha):
        yield objects
        return
    task_id = point.get('current_task')
    tasks = snapshot.get('tasks', {}) if isinstance(snapshot, dict) else {}
    task = tasks.get(task_id, {}) if isinstance(tasks, dict) and isinstance(task_id, str) else {}
    repo = query.get('repository') if isinstance(query, dict) else None
    numbers = {int(value) for value in re.findall(
        r'(?i)PR\s*#(\d+)', point.get('next_action', '') if isinstance(point.get('next_action'), str) else '')}
    numbers.update(number for number in additional_numbers
                   if isinstance(number, int) and not isinstance(number, bool) and number > 0)
    references = task.get('pull_requests') if isinstance(task, dict) else None
    for reference in references if isinstance(references, list) else ():
        if (isinstance(reference, dict) and isinstance(reference.get('repository'), str) and
                isinstance(reference.get('number'), int) and repo and
                reference['repository'].casefold() == repo.casefold()):
            numbers.add(reference['number'])
    relevant = []
    for number in sorted(numbers):
        history = histories.get(number)
        if (not isinstance(history, dict) or
                (checkpoint_sha not in history.get('commit_shas', ()) and
                 checkpoint_sha != history.get('merge_sha'))):
            continue
        head_sha = history.get('pr_head_sha')
        missing = _git_optional(objects, 'cat-file', '-e', f'{checkpoint_sha}^{{commit}}')[0] != 0
        if isinstance(head_sha, str) and SHA.fullmatch(head_sha):
            missing = missing or _git_optional(objects, 'cat-file', '-e', f'{head_sha}^{{commit}}')[0] != 0
        if missing:
            relevant.append(number)
    if (not relevant or query.get('status') != 'AVAILABLE' or not repo or
            _github_repository(root) != repo):
        yield objects
        return
    remote_code, remote_url, _ = _git_optional(root, 'remote', 'get-url', 'origin')
    if remote_code:
        yield objects
        return
    fetch_url = remote_url.strip()
    with tempfile.TemporaryDirectory(prefix='maef-pr-objects-') as directory:
        scratch = Path(directory)
        try:
            _git(scratch, 'init', '--bare')
            object_dir = _git(objects, 'rev-parse', '--path-format=absolute', '--git-path', 'objects').strip()
            (scratch / 'objects' / 'info' / 'alternates').write_text(object_dir + '\n', encoding='utf-8')
        except (OSError, ValueError, subprocess.SubprocessError):
            yield objects
            return
        for number in relevant:
            try:
                _network_git(scratch, 'fetch', '--no-tags', '--no-write-fetch-head', '--no-auto-maintenance',
                             '--', fetch_url,
                             f'+refs/pull/{number}/head:refs/maef/pull/{number}/head')
            except (OSError, ValueError, subprocess.SubprocessError):
                continue
        yield scratch


def _mainline_refs(branches, remote_refs):
    refs = ['main'] if any(item['name'] == 'main' for item in branches) else []
    refs.extend(sorted(item['name'] for item in remote_refs if item['name'].endswith('/main') and not item['is_symbolic_head']))
    return refs


def _branch_snapshot(root, remote_refs, prs, prs_truncated=False, *, objects=None):
    objects = objects or root
    output = _git(root, 'for-each-ref', '--format=%(refname:short)%09%(objectname)%09%(upstream:short)%09%(upstream:track)', 'refs/heads')
    raw = []
    for line in output.splitlines():
        parts = line.split('\t', 3)
        if len(parts) == 4:
            raw.append(dict(name=parts[0], commit=parts[1], upstream=parts[2] or None, upstream_track=parts[3] or None))
    local_names = {item['name'] for item in raw}
    raw.extend(dict(name=item['name'], commit=item['commit'], upstream=None, upstream_track=None,
                    remote_tracking=True, live=item.get('live', False), local_branch=item['name'].split('/', 1)[-1] in local_names)
               for item in remote_refs if not item['is_symbolic_head'])
    mainline_refs = _mainline_refs(raw, remote_refs)
    live_origin_main = any(item['name'] == 'origin/main' and item.get('live') for item in remote_refs)
    live_mainlines = {item['name'] for item in remote_refs if item.get('live') and item['name'].endswith('/main')}
    if live_mainlines:
        mainline_refs = ['origin/main'] if live_origin_main else sorted(live_mainlines)
    mainline_bases = {ref.rsplit('/', 1)[-1] for ref in mainline_refs}
    commits = {item['name']: item['commit'] for item in raw}
    live_commits = sorted({item['commit'] for item in remote_refs if item.get('live')})
    mainline_trees = {}
    for ref in mainline_refs:
        code, tree, _ = _git_optional(objects, 'rev-parse', '--verify', f'{commits[ref]}^{{tree}}')
        if code == 0:
            mainline_trees[ref] = tree.strip()
    mainline = mainline_refs[0] if mainline_refs else None
    result = []
    for item in raw:
        branch = dict(item)
        if branch.get('remote_tracking'):
            branch['sync_state'] = 'LIVE_REMOTE_REF' if branch['live'] else 'CACHED_REMOTE_TRACKING_REF'
            branch['ahead_of_cached_upstream'] = None
            branch['behind_cached_upstream'] = None
        elif branch['upstream']:
            code, counts, _ = _git_optional(root, 'rev-list', '--left-right', '--count',
                                              f"{branch['upstream']}...{branch['name']}")
            if code == 0:
                left, right = (int(part) for part in counts.split())
                branch['behind_cached_upstream'] = left
                branch['ahead_of_cached_upstream'] = right
                branch['sync_state'] = 'AHEAD_OF_CACHED_UPSTREAM' if right else ('BEHIND_CACHED_UPSTREAM' if left else 'MATCHES_CACHED_UPSTREAM')
            else:
                branch.update(behind_cached_upstream=None, ahead_of_cached_upstream=None, sync_state='UPSTREAM_UNAVAILABLE')
        else:
            code, count, _ = _git_optional(root, 'rev-list', '--count', branch['name'], '--not', '--remotes')
            branch['commits_not_in_known_remote_refs'] = int(count.strip()) if code == 0 else None
            branch['sync_state'] = 'NO_UPSTREAM_STATUS_UNKNOWN'
        if live_commits and not branch.get('remote_tracking'):
            code, count, _ = _git_optional(objects, 'rev-list', '--count', branch['commit'], '--not', *live_commits)
            branch['commits_not_in_compared_live_refs'] = int(count.strip()) if code == 0 else None
        branch['commits_not_in_mainline_ref'] = None
        branch['integration_state'] = 'MAINLINE' if branch['name'] == 'main' else 'UNKNOWN'
        if mainline_refs:
            diffs = []
            integrated_refs = []
            for ref in mainline_refs:
                count_code, count, _ = _git_optional(objects, 'rev-list', '--count', branch['commit'], '--not', commits[ref])
                if count_code == 0:
                    diffs.append((int(count.strip()), ref))
                ancestor_code, _, _ = _git_optional(objects, 'merge-base', '--is-ancestor', branch['commit'], commits[ref])
                if ancestor_code == 0:
                    integrated_refs.append(ref)
            if diffs:
                branch['commits_not_in_mainline_ref'] = min(diffs)[0]
                branch['mainline_refs_compared'] = [ref for _, ref in diffs]
            if branch['name'] == 'main' and not live_mainlines:
                branch['integration_state'] = 'MAINLINE'
            elif integrated_refs:
                branch['integration_state'] = 'IN_KNOWN_MAINLINE_REF'
                branch['integrated_mainline_refs'] = integrated_refs
            else:
                tree_code, tree, _ = _git_optional(objects, 'rev-parse', '--verify', f"{branch['commit']}^{{tree}}")
                tree_refs = [ref for ref, digest in mainline_trees.items() if tree_code == 0 and digest == tree.strip()]
                equivalent_refs = []
                for ref in mainline_refs:
                    cherry_code, cherry, _ = _git_optional(objects, 'cherry', commits[ref], branch['commit'])
                    marks = [line.split(' ', 1)[0] for line in cherry.splitlines()] if cherry_code == 0 else []
                    if marks and all(mark == '-' for mark in marks):
                        equivalent_refs.append(ref)
                if equivalent_refs:
                    branch['integration_state'] = 'PATCH_EQUIVALENT_TO_KNOWN_MAINLINE'
                    branch['integrated_mainline_refs'] = equivalent_refs
                elif tree_refs:
                    branch['integration_state'] = 'TREE_EQUIVALENT_TO_KNOWN_MAINLINE'
                    branch['integrated_mainline_refs'] = tree_refs
                elif diffs:
                    branch['integration_state'] = 'NOT_FOUND_IN_KNOWN_MAINLINE_REF'
        matches = [pr for pr in prs if pr.get('headRefOid') == branch['commit'] or
                   pr.get('headRefName') == branch['name'].removeprefix('origin/')]
        branch['pull_requests'] = matches
        exact_matches = [pr for pr in matches if pr.get('headRefOid') == branch['commit']]
        exact_mainline_matches = [pr for pr in exact_matches if pr.get('baseRefName') in mainline_bases]
        integrated = branch['integration_state'] in (
            'MAINLINE', 'IN_KNOWN_MAINLINE_REF', 'PATCH_EQUIVALENT_TO_KNOWN_MAINLINE',
            'TREE_EQUIVALENT_TO_KNOWN_MAINLINE',
        )
        merged = [pr for pr in exact_mainline_matches if pr.get('state') == 'MERGED' or pr.get('mergedAt')]
        # A historical merge can be absent from the current target after a history rewrite.
        for pr in merged:
            merge = pr.get('mergeCommit')
            merge_sha = merge.get('oid') if isinstance(merge, dict) else None
            if isinstance(merge_sha, str) and SHA.fullmatch(merge_sha):
                target_refs = [ref for ref in mainline_refs if ref in ('main', 'origin/main')]
                if any(_git_optional(objects, 'merge-base', '--is-ancestor', merge_sha, commits[ref])[0] == 0
                       for ref in target_refs):
                    branch['merge_commit_in_mainline'] = merge_sha
                    code, merged_tree, _ = _git_optional(objects, 'rev-parse', '--verify', f'{merge_sha}^{{tree}}')
                    head_code, head_tree, _ = _git_optional(
                        objects, 'rev-parse', '--verify', f"{branch['commit']}^{{tree}}"
                    )
                    if code == head_code == 0:
                        branch['merge_tree_matches_head'] = merged_tree.strip() == head_tree.strip()
                    if not integrated:
                        branch['integration_state'] = 'MERGED_PULL_REQUEST'
                    break
        else:
            if not integrated:
                if merged:
                    branch['integration_state'] = 'MERGED_PR_INTEGRATION_UNVERIFIED'
                elif any(pr.get('state') == 'OPEN' for pr in exact_mainline_matches):
                    branch['integration_state'] = 'OPEN_PULL_REQUEST'
                elif exact_matches and not exact_mainline_matches:
                    branch['integration_state'] = 'PR_TARGET_NOT_KNOWN_MAINLINE'
                elif matches and not exact_matches:
                    branch['integration_state'] = 'RELATED_PR_HEAD_DIFFERS'
                elif branch['integration_state'] == 'NOT_FOUND_IN_KNOWN_MAINLINE_REF':
                    branch['integration_state'] = (
                        'REMOTE_PR_HISTORY_TRUNCATED_UNKNOWN' if prs_truncated else 'INTEGRATION_NOT_CONFIRMED'
                    )
        result.append(branch)
    return dict(preferred=mainline, compared=mainline_refs, commits={ref: commits[ref] for ref in mainline_refs}), result


def _mainline_history(root, head, refs, limit=12):
    """Show already-integrated commits newer than the checked-out HEAD."""
    histories = []
    for ref, commit in refs.items():
        count_code, count, _ = _git_optional(root, 'rev-list', '--count', f'{head}..{commit}')
        log_code, log, _ = _git_optional(root, 'log', '--format=%H%x09%s', f'--max-count={limit}', f'{head}..{commit}')
        histories.append(dict(reference=ref,
                              commits_ahead_of_current_head=int(count.strip()) if count_code == 0 else None,
                              recent_commits_not_in_current_head=[dict(commit=line.split('\t', 1)[0],
                                                                         title=line.split('\t', 1)[1] if '\t' in line else '')
                                                                  for line in log.splitlines()] if log_code == 0 else None,
                              truncated=bool(count_code == 0 and int(count.strip()) > limit)))
    return histories


_RECORD_PATHS = ('HANDOVER.md', '.maef/HANDOVER.md', 'PROJECT_STATUS.md', '.maef/STATUS.md')
_HISTORICAL_HEADING = re.compile(
    r'(?:^|[\s:：（(])(?:历史(?:快照|章节|状态|交接|记录)?|histor(?:ical|y)\b|archiv(?:e|ed)\b)', re.IGNORECASE)
_CURRENT_HEADING = re.compile(
    r'当前(?:交接摘要|状态摘要|真实状态|状态|工作|任务|批次|恢复入口|阶段检查点)|'
    r'\bcurrent (?:handover|status|work|task|batch)(?: summary)?\b|'
    r'\bcurrent (?:phase|stage) checkpoint\b|'
    r'实施中|进行中|\bin progress\b', re.I)
_DATE = re.compile(r'20\d{2}-\d{2}-\d{2}')


def _historical_heading(title):
    return bool(_HISTORICAL_HEADING.search(title))


def _current_heading(title):
    return bool(_CURRENT_HEADING.search(title) and not _historical_heading(title))


def _record(relative, content, *, commit=None, modified_at=None):
    headings = list(re.finditer(r'(?m)^#{1,3} .+$', content))
    sections = []
    for index, heading in enumerate(headings):
        title = heading.group().lstrip('# ').strip()
        end = headings[index + 1].start() if index + 1 < len(headings) else len(content)
        body = content[heading.end():end].strip()
        date = _DATE.search(title)
        explicit = bool(re.match(r'<!--\s*maef:current\s*-->', body))
        sections.append(dict(section=title, section_date=date.group() if date else None,
                             excerpt=content[heading.start():end].strip()[:2400], line=content.count('\n', 0, heading.start()) + 1,
                             explicit=explicit, historical=_historical_heading(title),
                             top_summary=index <= 1 and _current_heading(title)))
    explicit = [section for section in sections if section['explicit']]
    top = [section for section in sections if section['top_summary']]
    dated = [section for section in sections if section['section_date'] and not section['historical']]
    newest = [section for section in dated if section['section_date'] == max(item['section_date'] for item in dated)]
    # A leading current summary supersedes a leftover marker in an older
    # section. Otherwise, an explicit marker remains the strongest signal.
    leading_top = [section for section in top if explicit and section['line'] < explicit[0]['line']]
    candidates = leading_top or explicit or top or newest or sections[:1]
    selected = candidates[0] if len(candidates) == 1 else None
    selection = ('AMBIGUOUS' if not selected else
                 'EXPLICIT_CURRENT' if explicit or top else 'DATED_REFERENCE' if newest else 'FIRST_HEADING_REFERENCE')
    record = dict(path=relative, commit=commit, modified_at=modified_at, selection=selection,
                  section=None, section_date=None, excerpt='')
    if selected:
        record.update({key: selected[key] for key in ('section', 'section_date', 'line')})
        record['excerpt'] = selected['excerpt']
        if selected['explicit'] or _current_heading(selected['section']):
            selected_index = sections.index(selected)
            selected_depth = len(headings[selected_index].group().split(' ', 1)[0])
            selected_end = len(content)
            for heading in headings[selected_index + 1:]:
                depth = len(heading.group().split(' ', 1)[0])
                if depth <= selected_depth:
                    selected_end = heading.start()
                    break
            child_index = next((index for index in range(selected_index + 1, len(headings))
                                if len(headings[index].group().split(' ', 1)[0]) == selected_depth + 1 and
                                headings[index].start() < selected_end), None)
            if child_index is not None:
                child_depth = selected_depth + 1
                for heading in headings[child_index + 1:]:
                    if len(heading.group().split(' ', 1)[0]) <= child_depth:
                        selected_end = heading.start()
                        break
            record['excerpt'] = content[headings[selected_index].start():selected_end].strip()[:2400]
    return record, sections


def _committed_records(root, commit):
    records = {}
    for relative in _RECORD_PATHS:
        try:
            code, size, _ = _git_optional(root, 'cat-file', '-s', f'{commit}:{relative}')
            if code or int(size) > 1024 * 1024:
                continue
            code, text, _ = _git_optional(root, 'show', f'{commit}:{relative}')
            if code == 0:
                records[relative] = _record(relative, text, commit=commit)
        except (OSError, ValueError, subprocess.SubprocessError):
            continue
    return records


def _project_records(root, committed):
    local = {}
    for relative in _RECORD_PATHS:
        try:
            path = _path(root, relative)
            modified = path.stat()
            _require(modified.st_size <= 1024 * 1024, f'{relative} exceeds 1 MiB')
            modified_at = datetime.fromtimestamp(modified.st_mtime, timezone.utc).isoformat(timespec='seconds')
            local[relative] = _record(relative, path.read_text(encoding='utf-8'), modified_at=modified_at)
        except (OSError, UnicodeError, _Malformed):
            continue
    return list(local.values()) + [
        record for name, record in committed.items()
        if name not in local or record[1] != local[name][1]
    ]


def _choose_record(sources):
    explicit = [item for item in sources if item['selection'] == 'EXPLICIT_CURRENT']
    if explicit:
        # Project-owned current summaries take precedence over sidecars.
        primary = [item for item in explicit if not item['path'].startswith('.maef/')] or explicit
        committed = [item for item in primary if item['commit']] or primary
        return committed[0] if len(committed) == 1 else None
    if any(item['selection'] == 'AMBIGUOUS' for item in sources):
        return None
    dated = [item for item in sources if item['section_date']]
    if dated:
        date = max(item['section_date'] for item in dated)
        newest = [item for item in dated if item['section_date'] == date]
        return newest[0] if len(newest) == 1 else None
    return sources[0] if len(sources) == 1 else None


def _historical_pr_conflicts(records, active_records, prs):
    """Compare explicit PR state claims only; prose is evidence for review."""
    known = {pr.get('number'): pr.get('state') for pr in prs}
    conflicts = []
    seen = set()
    pattern = re.compile(r'(?i)(?<![A-Za-z])PR\s*#(\d+)')
    for record, sections in records:
        for section in sections:
            excerpt = section['excerpt']
            for match in pattern.finditer(excerpt):
                number = int(match[1])
                line_start = excerpt.rfind('\n', 0, match.start()) + 1
                line_end = excerpt.find('\n', match.end())
                line = excerpt[line_start:] if line_end < 0 else excerpt[line_start:line_end]
                state_text = line[match.start() - line_start:]
                next_pr = re.search(r'(?i)PR\s*#\d+', state_text[1:])
                if next_pr:
                    state_text = state_text[:next_pr.start() + 1]
                claim = _recorded_pr_state(state_text)
                if claim not in ('OPEN', 'MERGED', 'INTEGRATED', 'CLOSED', 'WAITING_FOR_MERGE',
                                 'WAITING_FOR_REVIEW', 'WAITING_FOR_CI'):
                    continue
                actual = known.get(number)
                matches = (actual == 'OPEN' if claim in ('OPEN', 'WAITING_FOR_MERGE', 'WAITING_FOR_REVIEW',
                                                         'WAITING_FOR_CI') else
                           actual == 'MERGED' if claim in ('MERGED', 'INTEGRATED') else
                           actual in ('CLOSED', 'MERGED') if claim == 'CLOSED' else False)
                if actual not in ('OPEN', 'CLOSED', 'MERGED') or matches:
                    continue
                current = any(record is selected and section['line'] == selected.get('line')
                              for selected in active_records)
                if current:
                    continue
                key = record['path'], section['section'], number, claim
                if key in seen:
                    continue
                seen.add(key)
                conflicts.append(dict(kind='HANDOVER_PR_STATE_DIFFERS', path=record['path'], commit=record['commit'],
                                      section=section['section'], line=section['line'], historical=not current,
                                      number=number, recorded=claim, observed=actual))
    return conflicts


_ACTIVE_SUMMARY = re.compile(
    r'当前(?:状态|工作|任务|批次|交接|恢复入口|阶段检查点)|'
    r'\bcurrent (?:status|work|task|batch|handover|(?:phase|stage) checkpoint)\b|实施中|进行中|'
    r'待(?:评审|审查|合并|CI)|\b(?:in progress|under review|pending merge)\b', re.I)


def _active_summary_pr_status(active_records, prs, mainline_commits, *, objects,
                              query_status='AVAILABLE', prs_truncated=False):
    """Separate stale activity pointers from unverified PR/mainline integration."""
    by_number = {pr.get('number'): pr for pr in prs if isinstance(pr.get('number'), int)}
    mainline_tips = [sha for name, sha in mainline_commits.items()
                     if name == 'main' or name.endswith('/main')]
    stale = {}
    conflicts = {}
    unknown = {}
    for record in active_records:
        if not record or not record.get('excerpt'):
            continue
        excerpt = record['excerpt']
        active_title = bool(_ACTIVE_SUMMARY.search(record.get('section') or '') and
                            not _historical_heading(record.get('section') or ''))
        if active_title and not re.search(r'(?i)PR\s*#\d+', excerpt):
            for offset, line in enumerate(excerpt.splitlines()):
                recorded_state = _recorded_pr_state(line)
                if recorded_state not in ('WAITING_FOR_MERGE', 'WAITING_FOR_REVIEW', 'WAITING_FOR_CI',
                                          'OPEN', 'MERGED'):
                    continue
                key = (record['path'], record.get('section'), None, offset)
                unknown[key] = dict(kind='CURRENT_SUMMARY_PR_REFERENCE_UNKNOWN', status='UNKNOWN',
                                    path=record['path'], section=record.get('section'),
                                    line=(record.get('line') or 1) + offset, number=None,
                                    recorded_state=recorded_state, observed=None,
                                    reason='CURRENT_SUMMARY_PR_STATE_HAS_NO_EXPLICIT_PR_REFERENCE')
            if any(key[0] == record['path'] and key[1] == record.get('section') for key in unknown):
                continue
        for match in re.finditer(r'(?i)PR\s*#(\d+)', excerpt):
            number = int(match[1])
            pr = by_number.get(number)
            line_start = excerpt.rfind('\n', 0, match.start()) + 1
            line_end = excerpt.find('\n', match.end())
            line = excerpt[line_start:] if line_end < 0 else excerpt[line_start:line_end]
            if not (active_title or _ACTIVE_SUMMARY.search(line)):
                continue
            state_text = line[match.end() - line_start:]
            next_pr = re.search(r'(?i)PR\s*#\d+', state_text)
            if next_pr:
                state_text = state_text[:next_pr.start()]
            recorded_state = _recorded_pr_state(state_text)
            key = (record['path'], record.get('section'), number)
            if recorded_state == 'UNKNOWN':
                unknown[key] = dict(kind='CURRENT_SUMMARY_PR_STATE_UNKNOWN', status='UNKNOWN',
                                    path=record['path'], section=record.get('section'),
                                    line=record.get('line'), number=number,
                                    recorded_state=recorded_state, observed=None,
                                    reason='CURRENT_SUMMARY_DOES_NOT_STATE_THE_PR_LIFECYCLE')
                continue
            if recorded_state == 'CONFLICTING_CLAIMS':
                unknown[key] = dict(kind='CURRENT_SUMMARY_PR_STATE_UNKNOWN', status='UNKNOWN',
                                    path=record['path'], section=record.get('section'),
                                    line=record.get('line'), number=number,
                                    recorded_state=recorded_state, observed=None,
                                    reason='CURRENT_SUMMARY_CONTAINS_CONFLICTING_PR_STATES')
                continue
            if query_status != 'AVAILABLE':
                unknown[key] = dict(kind='CURRENT_SUMMARY_PR_STATE_UNKNOWN', status='UNKNOWN',
                                    path=record['path'], section=record.get('section'),
                                    line=record.get('line'), number=number,
                                    recorded_state=recorded_state, observed=None,
                                    reason='LIVE_PR_QUERY_NOT_AVAILABLE')
                continue
            if not pr:
                unknown[key] = dict(kind='CURRENT_SUMMARY_PR_STATE_UNKNOWN', status='UNKNOWN',
                                    path=record['path'], section=record.get('section'),
                                    line=record.get('line'), number=number,
                                    recorded_state=recorded_state, observed=None,
                                    reason=('PR_NOT_FOUND_IN_LIVE_QUERY_TRUNCATED' if prs_truncated else
                                            'PR_NOT_FOUND_IN_LIVE_QUERY'))
                continue
            observed_state = pr.get('state')
            if observed_state not in ('OPEN', 'CLOSED', 'MERGED'):
                unknown[key] = dict(kind='CURRENT_SUMMARY_PR_STATE_UNKNOWN', status='UNKNOWN',
                                    path=record['path'], section=record.get('section'),
                                    line=record.get('line'), number=number,
                                    recorded_state=recorded_state, observed=observed_state,
                                    reason='LIVE_PR_STATE_IS_NOT_RECOGNIZED')
                continue
            if recorded_state in ('MERGED', 'INTEGRATED', 'CLOSED'):
                matches_lifecycle = (
                    observed_state == 'MERGED' if recorded_state in ('MERGED', 'INTEGRATED') else
                    observed_state in ('CLOSED', 'MERGED')
                )
                if not matches_lifecycle:
                    conflicts[key] = dict(
                        kind='CURRENT_SUMMARY_PR_STATE_DIFFERS', status='CONFLICT',
                        path=record['path'], section=record.get('section'), line=record.get('line'),
                        number=number, recorded_state=recorded_state, observed=observed_state,
                        head_sha=pr.get('headRefOid'),
                        merge_sha=((pr.get('mergeCommit') or {}).get('oid')
                                   if isinstance(pr.get('mergeCommit'), dict) else None),
                        reason='CURRENT_SUMMARY_CLAIMS_A_PR_STATE_NOT_CONFIRMED_BY_LIVE_GITHUB',
                    )
                    continue
                if recorded_state == 'INTEGRATED':
                    merge = pr.get('mergeCommit')
                    merge_sha = merge.get('oid') if isinstance(merge, dict) else None
                    integrated = bool(pr.get('baseRefName') == 'main' and merge_sha and
                                      SHA.fullmatch(merge_sha) and any(
                        _git_optional(objects, 'merge-base', '--is-ancestor', merge_sha, tip)[0] == 0
                        for tip in mainline_tips
                    ))
                    if not integrated:
                        conflicts[key] = dict(
                            kind='CURRENT_SUMMARY_PR_INTEGRATION_NOT_VERIFIED', status='UNKNOWN',
                            path=record['path'], section=record.get('section'), line=record.get('line'),
                            number=number, recorded_state=recorded_state, observed='MERGED',
                            target=pr.get('baseRefName'), head_sha=pr.get('headRefOid'),
                            merge_sha=merge_sha, mainline_integration='UNKNOWN',
                            formal_acceptance='UNKNOWN_NOT_INFERRED',
                            reason='GITHUB_CONFIRMS_MERGE_BUT_TARGET_MAINLINE_INTEGRATION_IS_NOT_VERIFIED',
                        )
                continue
            if observed_state == 'CLOSED':
                conflicts[key] = dict(
                    kind='CURRENT_SUMMARY_PR_STATE_DIFFERS', status='CONFLICT',
                    path=record['path'], section=record.get('section'), line=record.get('line'),
                    number=number, recorded_state=recorded_state, observed=observed_state,
                    reason='CURRENT_SUMMARY_CLAIMS_ACTIVE_PR_WORK_BUT_LIVE_GITHUB_PR_IS_CLOSED_UNMERGED',
                )
                continue
            if observed_state != 'MERGED':
                continue
            merge = pr.get('mergeCommit')
            merge_sha = merge.get('oid') if isinstance(merge, dict) else None
            integrated = bool(pr.get('baseRefName') == 'main' and merge_sha and SHA.fullmatch(merge_sha) and any(
                _git_optional(objects, 'merge-base', '--is-ancestor', merge_sha, tip)[0] == 0
                for tip in mainline_tips
            ))
            entry = dict(path=record['path'], section=record.get('section'), line=record.get('line'), number=number,
                         recorded_state=recorded_state,
                         observed='MERGED', target='main', head_sha=pr.get('headRefOid'), merge_sha=merge_sha,
                         mainline_integration='VERIFIED' if integrated else 'UNKNOWN',
                         formal_acceptance='UNKNOWN_NOT_INFERRED',
                         reason=('The current HANDOVER summary describes pre-merge work, but GitHub confirms this PR '
                                 'is merged into main' if integrated else
                                 'GitHub reports merged, but the merge commit is not verified on current main'))
            if integrated:
                entry['kind'] = 'CURRENT_SUMMARY_PR_ALREADY_MERGED'
                entry['interpretation'] = (
                    'The current summary still points to active work, but live GitHub and mainline history confirm '
                    'integration. Treat this as a stale checkpoint; preserve the evidence and reconcile it with the '
                    'next normal project record update. This does not imply product acceptance.'
                )
                stale[key] = entry
            else:
                entry['kind'] = 'CURRENT_SUMMARY_PR_MERGE_NOT_IN_MAINLINE'
                entry['interpretation'] = (
                    'GitHub reports a merged PR, but its merge commit is not confirmed in the current mainline; '
                    'keep integration unknown and revalidate before acting.'
                )
                conflicts[key] = entry
    return list(stale.values()), list(conflicts.values()), list(unknown.values())


_PR_RECORDED_STATES = (
    ('WAITING_FOR_MERGE', re.compile(r'等待合并|待(?:合并|集成)|尚待合并|才(?:能)?合并|before merge|pending (?:merge|integration)|waiting for (?:merge|integration)', re.I)),
    ('WAITING_FOR_REVIEW', re.compile(r'等待(?:独立)?评审|待(?:独立)?评审|等待复评|待复评|waiting for review|under review', re.I)),
    ('WAITING_FOR_CI', re.compile(r'等待(?:最新)?\s*CI|待(?:最新)?\s*CI|CI\s*(?:待完成|未完成|仍在运行)|waiting for CI', re.I)),
    ('INTEGRATED', re.compile(r'已集成|已整合|(?<![A-Za-z])integrated(?![A-Za-z])', re.I)),
    ('MERGED', re.compile(r'已(?:合并|合入)|(?<![A-Za-z])merged(?![A-Za-z])', re.I)),
    ('CLOSED', re.compile(r'已关闭|(?<![A-Za-z])closed(?![A-Za-z])', re.I)),
    ('OPEN', re.compile(r'已打开并推送|已打开|仍为\s*open|(?<![A-Za-z])open(?![A-Za-z])|still open', re.I)),
    ('WAITING_FOR_MERGE', re.compile(r'待门禁|满足门禁后|门禁通过后|等待门禁', re.I)),
)


def _recorded_pr_state(text):
    if not isinstance(text, str):
        return 'UNKNOWN'
    matched = {state for state, pattern in _PR_RECORDED_STATES if pattern.search(text)}
    active_states = matched.intersection({'WAITING_FOR_MERGE', 'WAITING_FOR_REVIEW', 'WAITING_FOR_CI', 'OPEN'})
    terminal_states = matched.intersection({'MERGED', 'INTEGRATED', 'CLOSED'})
    if active_states and terminal_states:
        return 'CONFLICTING_CLAIMS'
    if 'INTEGRATED' in matched:
        return 'INTEGRATED'
    if 'MERGED' in matched:
        return 'MERGED'
    if 'CLOSED' in matched:
        return 'CLOSED'
    for state in ('WAITING_FOR_MERGE', 'WAITING_FOR_CI', 'WAITING_FOR_REVIEW', 'OPEN'):
        if state in matched:
            return state
    return 'ACTIVE_WORK' if _ACTIVE_SUMMARY.search(text) else 'UNKNOWN'


def _checkpoint_pr_consistency(checkpoint, revision, snapshot, pr_query,
                               histories, mainline_commits, *, objects, inferred_numbers=(),
                               inference_status=None, live_mainline_sha=None):
    """Relate a checkpoint to only explicit PR references and live Git evidence."""
    if checkpoint is None:
        return []
    if not isinstance(checkpoint, dict):
        return [dict(kind='CHECKPOINT_FRESHNESS_UNKNOWN', status='UNKNOWN', revision=revision,
                     checkpoint_head_commit=None, current_task=None, current_mainline_sha=None,
                     candidates=[], git_relationship='UNKNOWN', reason='CHECKPOINT_RECORD_INVALID')]
    checkpoint_sha = checkpoint.get('head_commit')
    task_id = checkpoint.get('current_task')
    tasks = snapshot.get('tasks', {}) if isinstance(snapshot, dict) else {}
    task = tasks.get(task_id, {}) if isinstance(tasks, dict) and isinstance(task_id, str) else {}
    if not isinstance(task, dict):
        task = {}
    numbers = set()
    repo = pr_query.get('repository') if isinstance(pr_query, dict) else None
    references = task.get('pull_requests')
    for reference in references if isinstance(references, list) else ():
        if (isinstance(reference, dict) and isinstance(reference.get('repository'), str) and
                isinstance(reference.get('number'), int) and repo and
                reference['repository'].casefold() == repo.casefold()):
            numbers.add(reference['number'])
    next_action = checkpoint.get('next_action') if isinstance(checkpoint.get('next_action'), str) else ''
    numbers.update(int(value) for value in re.findall(r'(?i)PR\s*#(\d+)', next_action))
    inferred_numbers = {number for number in inferred_numbers
                        if isinstance(number, int) and not isinstance(number, bool) and number > 0}
    numbers.update(inferred_numbers)
    current_mainline = next((sha for name, sha in mainline_commits.items()
                             if name == 'origin/main' or name == 'main'), None)
    common = dict(revision=revision, checkpoint_head_commit=checkpoint_sha,
                  current_task=task_id, current_mainline_sha=current_mainline, candidates=sorted(numbers))

    def unknown(kind, reason, *, pr_number=None, pr=None):
        return dict(kind=kind, status='UNKNOWN', **common, pr_number=pr_number,
                    final_pr_head=(pr or {}).get('headRefOid'), merge_commit=((pr or {}).get('mergeCommit') or {}).get('oid'),
                    live_pr_state=(pr or {}).get('state'), git_relationship='UNKNOWN', reason=reason)

    if not checkpoint_sha or not SHA.fullmatch(checkpoint_sha):
        return [unknown('CHECKPOINT_FRESHNESS_UNKNOWN', 'CHECKPOINT_HEAD_MISSING_OR_INVALID')]
    if pr_query.get('status') != 'AVAILABLE':
        return [unknown('CHECKPOINT_FRESHNESS_UNKNOWN', 'REMOTE_PR_STATE_UNAVAILABLE')]
    if not numbers:
        if inference_status == 'UNKNOWN':
            return [unknown('CHECKPOINT_FRESHNESS_UNKNOWN', 'CHECKPOINT_COMMIT_LOOKUP_UNAVAILABLE')]
        if inference_status == 'AVAILABLE':
            return [unknown('CHECKPOINT_FRESHNESS_UNKNOWN', 'NO_PULL_REQUEST_FOR_CHECKPOINT_COMMIT')]
        return [unknown('CHECKPOINT_FRESHNESS_UNKNOWN', 'NO_EXPLICIT_PR_REFERENCE_FOR_CHECKPOINT')]
    if _git_optional(objects, 'cat-file', '-e', f'{checkpoint_sha}^{{commit}}')[0] != 0:
        return [unknown('CHECKPOINT_FRESHNESS_UNKNOWN', 'CHECKPOINT_GIT_OBJECT_UNAVAILABLE')]

    candidates = []
    incomplete = []
    for number in sorted(numbers):
        history = histories.get(number)
        pr = (history or {}).get('pr') or next(
            (item for item in pr_query.get('items', []) if item.get('number') == number), None)
        if history and checkpoint_sha in history.get('commit_shas', ()):
            candidates.append((number, history, pr))
        elif (history and checkpoint_sha == history.get('merge_sha')):
            candidates.append((number, history, pr))
        elif not history or history.get('status') not in ('AVAILABLE', 'PARTIAL'):
            incomplete.append((number, pr))
    if len(candidates) > 1:
        return [unknown('CHECKPOINT_FRESHNESS_UNKNOWN', 'CHECKPOINT_MATCHES_MULTIPLE_PR_HISTORIES')]
    if not candidates:
        if incomplete:
            number, pr = incomplete[0]
            return [unknown('CHECKPOINT_FRESHNESS_UNKNOWN', 'PR_COMMIT_HISTORY_UNAVAILABLE',
                            pr_number=number, pr=pr)]
        return [unknown('CHECKPOINT_FRESHNESS_UNKNOWN', 'CHECKPOINT_NOT_IN_REFERENCED_PR_HISTORY')]

    number, history, pr = candidates[0]
    if not pr:
        return [unknown('CHECKPOINT_FRESHNESS_UNKNOWN', 'LIVE_PR_METADATA_UNAVAILABLE', pr_number=number)]
    mainline_tips = [sha for name, sha in mainline_commits.items()
                     if name == 'main' or name.endswith('/main')]
    final_head = pr.get('headRefOid') or history.get('pr_head_sha')
    merge = pr.get('mergeCommit') or {}
    merge_sha = merge.get('oid') or history.get('merge_sha')
    checkpoint_is_final = checkpoint_sha == final_head
    checkpoint_is_merge = checkpoint_sha == merge_sha
    if checkpoint_is_merge and number in inferred_numbers:
        if not isinstance(live_mainline_sha, str) or not SHA.fullmatch(live_mainline_sha):
            return [unknown('CHECKPOINT_FRESHNESS_UNKNOWN', 'CURRENT_REMOTE_MAINLINE_UNAVAILABLE',
                            pr_number=number, pr=pr)]
        mainline_tips = [live_mainline_sha]
    if not final_head or not SHA.fullmatch(final_head) or \
            _git_optional(objects, 'cat-file', '-e', f'{final_head}^{{commit}}')[0] != 0:
        common.update(pr_number=number, final_pr_head=final_head, merge_commit=merge_sha,
                      live_pr_state=pr.get('state'))
        return [dict(kind='CHECKPOINT_FRESHNESS_UNKNOWN', status='UNKNOWN', **common,
                     git_relationship='UNKNOWN', reason='FINAL_PR_HEAD_GIT_OBJECT_UNAVAILABLE')]
    on_main = bool(merge_sha and SHA.fullmatch(merge_sha) and any(
        _git_optional(objects, 'merge-base', '--is-ancestor', merge_sha, tip)[0] == 0
        for tip in mainline_tips
    ))
    checkpoint_to_merge_code = (_git_optional(objects, 'merge-base', '--is-ancestor',
                                               checkpoint_sha, merge_sha)[0]
                                if merge_sha and SHA.fullmatch(merge_sha) and
                                _git_optional(objects, 'cat-file', '-e', f'{merge_sha}^{{commit}}')[0] == 0
                                else None)
    recorded_state = _recorded_pr_state(checkpoint.get('next_action', ''))
    common.update(pr_number=number, final_pr_head=final_head, merge_commit=merge_sha,
                  live_pr_state=pr.get('state'), recorded_state=recorded_state,
                  checkpoint_commit_in_pr_history=('NOT_APPLICABLE_MERGE_COMMIT'
                                                   if checkpoint_is_merge else 'VERIFIED'),
                  merge_commit_in_mainline='VERIFIED' if on_main else 'UNKNOWN',
                  checkpoint_commit_is_merge_ancestor=('VERIFIED' if checkpoint_to_merge_code == 0 else
                                                       'NOT_ANCESTOR' if checkpoint_to_merge_code == 1 else 'UNKNOWN'),
                  checkpoint_equals_final_pr_head=checkpoint_is_final)
    if pr.get('state') == 'OPEN':
        return [dict(kind='CHECKPOINT_PR_HEAD_DIFFERENT' if not checkpoint_is_final else
                     'CHECKPOINT_REFERENCES_OPEN_PR', status='HEAD_OUTDATED' if not checkpoint_is_final else 'CURRENT',
                     **common,
                     git_relationship='CHECKPOINT_COMMIT_IN_PR_HISTORY',
                     reason=('PR remains open; checkpoint points at an earlier PR head, not an after-merge state' if
                              not checkpoint_is_final else
                              'PR remains open; this is not an after-merge stale checkpoint'))]
    if pr.get('state') != 'MERGED' or pr.get('baseRefName') != 'main':
        return [dict(kind='CHECKPOINT_FRESHNESS_UNKNOWN', status='UNKNOWN', **common,
                     git_relationship='UNKNOWN', reason='PR_STATE_OR_TARGET_DOES_NOT_CONFIRM_MAINLINE_MERGE')]
    if not on_main:
        return [dict(kind='CHECKPOINT_MERGE_NOT_IN_MAINLINE', status='UNKNOWN', **common,
                     git_relationship='MERGE_COMMIT_NOT_VERIFIED_ON_MAINLINE',
                     reason='GitHub reports merged, but the merge commit is not an ancestor of the current mainline')]
    pending = recorded_state in {'WAITING_FOR_MERGE', 'WAITING_FOR_REVIEW', 'WAITING_FOR_CI', 'OPEN', 'ACTIVE_WORK'}
    stale = pending or (not checkpoint_is_final and not checkpoint_is_merge)
    return [dict(kind='CHECKPOINT_STALE_AFTER_MERGE' if stale else 'CHECKPOINT_MERGE_RECONCILED',
                 status='STALE' if stale else 'RECONCILED', **common,
                 git_relationship=('EXACT_PR_MERGE_COMMIT_AND_MAINLINE_ANCESTOR_VERIFIED'
                                   if checkpoint_is_merge else
                                   'PR_HISTORY_MATCH_AND_MERGE_ANCESTOR_VERIFIED'),
                 reason=('Checkpoint refers to pre-merge PR work or an earlier PR head; live PR merge is in main'
                         if stale else
                         'Checkpoint equals the verified merge commit reachable from the live mainline'
                         if checkpoint_is_merge else
                         'Checkpoint head and recorded state agree with the verified merged PR'))]


def _summary_predates_merged_prs(root, active_records, prs, mainline_commits, dirty_paths, *, objects, head):
    """Find verified mainline merges newer than the selected committed summary."""
    mainline_tips = [sha for name, sha in mainline_commits.items()
                     if name == 'main' or name.endswith('/main')]
    results = {}
    for record in active_records:
        if not record or not record.get('excerpt') or record['path'] in dirty_paths:
            continue
        snapshot_tip = record.get('commit') or head
        code, updated_sha, _ = _git_optional(
            objects, 'log', '-1', '--format=%H', snapshot_tip, '--', record['path'])
        updated_sha = updated_sha.strip() if code == 0 else ''
        if not updated_sha or not SHA.fullmatch(updated_sha):
            continue
        excerpt = record['excerpt']
        for pr in prs:
            if pr.get('state') != 'MERGED' or pr.get('baseRefName') != 'main':
                continue
            merge = pr.get('mergeCommit')
            merge_sha = merge.get('oid') if isinstance(merge, dict) else None
            if not merge_sha or not SHA.fullmatch(merge_sha):
                continue
            if str(pr.get('number')) in re.findall(r'(?i)PR\s*#(\d+)', excerpt) or merge_sha in excerpt:
                continue
            on_main = any(_git_optional(objects, 'merge-base', '--is-ancestor', merge_sha, tip)[0] == 0
                          for tip in mainline_tips)
            if not on_main or merge_sha == updated_sha:
                continue
            followed_by_merge = _git_optional(objects, 'merge-base', '--is-ancestor', updated_sha, merge_sha)[0] == 0
            if not followed_by_merge:
                continue
            results[(record['path'], record.get('section'), pr['number'])] = dict(
                kind='CURRENT_SUMMARY_PREDATES_MERGED_PR', path=record['path'],
                section=record.get('section'), checkpoint_commit=updated_sha,
                number=pr['number'], observed='MERGED', target='main', merge_sha=merge_sha,
                mainline_integration='VERIFIED', formal_acceptance='UNKNOWN_NOT_INFERRED',
                interpretation='This committed summary predates a PR merge verified on current main and does not reference it. Recover the PR/CI evidence live; fold the result into the next normal project record update rather than creating a merge-only PR.',
            )
    return list(results.values())


def _progress_state(root):
    ledger_path = root / '.maef' / 'progress.json'
    if not ledger_path.exists() and not ledger_path.is_symlink():
        return None, dict(available=False, status='NOT_INITIALIZED', path='.maef/progress.json')
    try:
        ledger = _ledger(root)
        snapshot = _snapshot(root, ledger)
        historical_warnings = []
        issues = _validate(root, snapshot, nonblocking_historical_evidence=True,
                           historical_warnings=historical_warnings)
        status = ('INVALID' if issues else
                  'VALID_WITH_HISTORICAL_WARNINGS' if historical_warnings else 'VALID')
        return (ledger, snapshot, issues), dict(available=True, status=status,
                                                path='.maef/progress.json', revision=ledger['revision'],
                                                schema_version=ledger['schema_version'],
                                                historical_evidence_warnings=historical_warnings)
    except (OSError, ValueError, TypeError, KeyError, RecursionError, subprocess.SubprocessError) as exc:
        return None, dict(available=True, status='UNREADABLE', path='.maef/progress.json', error=str(exc))


def _task_verification(root, snapshot, head, dirty_paths):
    details = {}
    for ident, task in snapshot['tasks'].items():
        implementation = task['implementation_commit']
        if implementation is None:
            details[ident] = dict(status='NOT_STARTED', changed_paths=[], matched_inputs=[], reason='NO_IMPLEMENTATION_COMMIT')
            continue
        try:
            committed = _git(root, 'diff', '--no-ext-diff', '--no-textconv', '--no-renames',
                             '--name-only', '-z', implementation, head).split('\x00')
        except _Malformed:
            details[ident] = dict(status='UNKNOWN_NEEDS_REVIEW', changed_paths=[], matched_inputs=[],
                                  reason='GIT_DIFF_UNAVAILABLE')
            continue
        state_paths = ('.maef/progress.json', '.maef/progress/', '.maef/progress.v1.backup.json',
                       '.maef/progress.pre-v3.backup.json', '.maef/progress.migration.json')
        changed = sorted({path for path in committed + list(dirty_paths)
                          if path and not any(path == item or path.startswith(item) for item in state_paths)})
        state = _verification_inputs_state(task)
        if state in ('NOT_DECLARED', 'UNKNOWN'):
            details[ident] = dict(status='UNKNOWN_NEEDS_REVIEW', changed_paths=changed, matched_inputs=[],
                                  reason='VERIFICATION_INPUTS_NOT_DECLARED' if state == 'NOT_DECLARED'
                                  else 'VERIFICATION_INPUTS_UNKNOWN',
                                  verification_inputs_state=state)
            continue
        inputs = task.get('verification_inputs', [])
        matched = sorted({pattern for pattern in inputs
                          if any(fnmatch.fnmatchcase(path, pattern) for path in changed)})
        details[ident] = dict(status='STALE' if matched else 'CURRENT', changed_paths=changed,
                              matched_inputs=matched,
                              reason='DECLARED_VERIFICATION_INPUT_CHANGED' if matched else 'DECLARED_INPUTS_UNCHANGED',
                              verification_inputs_state=state)
    return details


def _test_task_applicability(root, test, task_id, task, snapshot, head, dirty_paths):
    evidence = test.get('evidence_snapshot')
    if not isinstance(evidence, dict):
        return 'UNKNOWN_NEEDS_REVIEW', 'LEGACY_TEST_HAS_NO_EXECUTION_SNAPSHOT'
    contract = test.get('test_contract_version')
    if type(contract) is not int or contract not in SUPPORTED_TEST_CONTRACT_VERSIONS:
        return 'UNKNOWN_NEEDS_REVIEW', 'TEST_CONTRACT_VERSION_UNKNOWN'
    if evidence.get('schema_version') != (1 if contract == 1 else 2):
        return 'UNKNOWN_NEEDS_REVIEW', 'TEST_EVIDENCE_SCHEMA_MISMATCH'
    entries = evidence.get('tasks')
    entry = entries.get(task_id) if isinstance(entries, dict) else None
    if not isinstance(entry, dict):
        return 'UNKNOWN_NEEDS_REVIEW', 'TASK_EXECUTION_SNAPSHOT_MISSING'
    state = _verification_inputs_state(task)
    if state in ('NOT_DECLARED', 'UNKNOWN'):
        return 'UNKNOWN_NEEDS_REVIEW', 'CURRENT_VERIFICATION_INPUTS_UNKNOWN'
    captured_state = entry.get('verification_inputs_state')
    if captured_state in ('NOT_DECLARED', 'UNKNOWN'):
        return 'UNKNOWN_NEEDS_REVIEW', 'SNAPSHOT_VERIFICATION_INPUTS_UNKNOWN'
    if state != captured_state or _verification_inputs_value(task) != entry.get('verification_inputs'):
        return 'STALE', 'VERIFICATION_INPUT_DECLARATION_CHANGED'
    if task.get('implementation_commit') != entry.get('implementation_commit'):
        return 'STALE', 'TASK_IMPLEMENTATION_COMMIT_CHANGED'
    if test.get('commit') != evidence.get('source_commit'):
        return 'STALE', 'TEST_SOURCE_COMMIT_CHANGED'
    if contract == 1:
        if task.get('implementation_commit') != evidence.get('source_commit'):
            return 'STALE', 'TEST_SOURCE_COMMIT_CHANGED'
    else:
        implementation_to_execution = _commit_ancestry(
            root, entry.get('implementation_commit'), evidence.get('source_commit'))
        if implementation_to_execution is None:
            return 'UNKNOWN_NEEDS_REVIEW', 'IMPLEMENTATION_TO_EXECUTION_ANCESTRY_UNKNOWN'
        if not implementation_to_execution:
            return 'STALE', 'TEST_EXECUTION_NOT_DESCENDANT_OF_IMPLEMENTATION'
        execution_to_head = _commit_ancestry(root, evidence.get('source_commit'), head)
        if execution_to_head is None:
            return 'UNKNOWN_NEEDS_REVIEW', 'EXECUTION_TO_HEAD_ANCESTRY_UNKNOWN'
        if not execution_to_head:
            return 'STALE', 'TEST_EXECUTION_NOT_ANCESTOR_OF_CURRENT_HEAD'
    if task.get('verification_revision', 0) != entry.get('verification_revision'):
        return 'STALE', 'VERIFICATION_REVISION_CHANGED'
    if _canonical_digest(_verification_basis(task)) != entry.get('verification_basis_sha256'):
        return 'STALE', 'VERIFICATION_BASIS_CHANGED'
    try:
        current_dependencies = _dependency_closure(snapshot['tasks'], task_id)
    except (KeyError, _Malformed):
        return 'UNKNOWN_NEEDS_REVIEW', 'DEPENDENCY_UNAVAILABLE'
    captured_dependencies = entry.get('dependencies')
    if not isinstance(captured_dependencies, dict) or set(captured_dependencies) != set(current_dependencies):
        return 'STALE', 'TASK_DEPENDENCIES_CHANGED'
    for dependency_id in current_dependencies:
        current_dependency = snapshot['tasks'].get(dependency_id)
        captured_dependency = captured_dependencies.get(dependency_id)
        if not isinstance(current_dependency, dict) or not isinstance(captured_dependency, dict):
            return 'UNKNOWN_NEEDS_REVIEW', f'DEPENDENCY_UNAVAILABLE:{dependency_id}'
        if _verification_inputs_state(current_dependency) in ('NOT_DECLARED', 'UNKNOWN'):
            return 'UNKNOWN_NEEDS_REVIEW', f'DEPENDENCY_INPUTS_UNKNOWN:{dependency_id}'
        current_basis = _verification_basis(current_dependency)
        if (current_dependency.get('verification_revision', 0) != captured_dependency.get('verification_revision') or
                current_dependency.get('implementation_commit') != captured_dependency.get('implementation_commit') or
                _canonical_digest(current_basis) != captured_dependency.get('verification_basis_sha256')):
            return 'STALE', f'DEPENDENCY_REVISION_CHANGED:{dependency_id}'
    try:
        committed = _git(root, 'diff', '--no-ext-diff', '--no-textconv', '--no-renames',
                         '--name-only', '-z', test['commit'], head).split('\x00')
    except _Malformed:
        return 'UNKNOWN_NEEDS_REVIEW', 'GIT_DIFF_UNAVAILABLE'
    state_paths = ('.maef/progress.json', '.maef/progress/', '.maef/progress.v1.backup.json',
                   '.maef/progress.pre-v3.backup.json', '.maef/progress.migration.json')
    changed = {path for path in committed + list(dirty_paths)
               if path and not any(path == item or path.startswith(item) for item in state_paths)}
    inputs = entry.get('verification_inputs')
    matched = any(fnmatch.fnmatchcase(path, pattern) for path in changed for pattern in inputs or ())
    if matched:
        return 'STALE', 'SNAPSHOT_VERIFICATION_INPUT_CHANGED'
    return 'CURRENT', 'SNAPSHOT_INPUTS_UNCHANGED'


def _test_evidence(root, snapshot, task_verification, head, dirty_paths):
    evidence = []
    stale = []
    unknown = []
    failed = sorted(ident for ident, test in snapshot['tests'].items() if test['result'] == 'FAIL')
    unresolved = []
    required_by = {}
    for task_id, task in snapshot['tasks'].items():
        for test_id in task['required_tests']:
            required_by.setdefault(test_id, set()).add(task_id)
    applicability_by_test = {}
    reason_by_test = {}
    comparisons_by_test = {}
    passing_current = {}
    for test_id, test in snapshot['tests'].items():
        task_results = []
        comparisons = []
        for task_id in test['task_ids']:
            task = snapshot['tasks'].get(task_id)
            if not isinstance(task, dict):
                state, reason = 'UNKNOWN_NEEDS_REVIEW', 'TASK_RECORD_UNAVAILABLE'
            elif test.get('result') == 'NOT_RUN':
                state, reason = 'UNKNOWN_NEEDS_REVIEW', 'TEST_NOT_RUN'
            else:
                state, reason = _test_task_applicability(root, test, task_id, task, snapshot, head, dirty_paths)
            task_results.append((state, reason))
            exact_match = bool(task and test.get('commit') and
                               task.get('implementation_commit') == test.get('commit'))
            descendant = (_commit_ancestry(root, task.get('implementation_commit'), test.get('commit'))
                          if task and test.get('commit') and test.get('test_contract_version') == 2 else None)
            relation = ('EXACT_IMPLEMENTATION' if exact_match else
                        'DESCENDANT_OF_IMPLEMENTATION' if descendant is True else
                        'ANCESTRY_UNKNOWN' if descendant is None and test.get('test_contract_version') == 2 else
                        'NOT_EXACT')
            comparisons.append(dict(task_id=task_id,
                                    implementation_commit=task.get('implementation_commit') if task else None,
                                    test_commit=test.get('commit'), matches=exact_match,
                                    execution_relation=relation,
                                    applicability_status=state, reason=reason))
        states = [item[0] for item in task_results]
        applicability_by_test[test_id] = ('STALE' if 'STALE' in states else
                                          'UNKNOWN_NEEDS_REVIEW' if 'UNKNOWN_NEEDS_REVIEW' in states else
                                          'CURRENT')
        reason_by_test[test_id] = ';'.join(sorted({item[1] for item in task_results}))
        comparisons_by_test[test_id] = comparisons
        if test['result'] == 'PASS' and applicability_by_test[test_id] == 'CURRENT':
            for task_id in test['task_ids']:
                passing_current.setdefault(task_id, set()).add(test_id)
    for ident, test in snapshot['tests'].items():
        comparisons = comparisons_by_test[ident]
        commit_matches = bool(comparisons) and all(item['matches'] for item in comparisons)
        applicability = applicability_by_test[ident]
        current = applicability == 'CURRENT'
        required_tasks = sorted(required_by.get(ident, set()))
        superseded_by = {
            task_id: sorted(passing_current.get(task_id, set()))
            for task_id in test['task_ids'] if task_id not in required_tasks and passing_current.get(task_id)
        }
        if required_tasks:
            state = ('REQUIRED_NOT_RUN' if test['result'] == 'NOT_RUN' else
                     'REQUIRED_FAILED' if test['result'] == 'FAIL' and applicability == 'CURRENT' else
                     'REQUIRED_STALE' if applicability == 'STALE' else
                     'REQUIRED_UNKNOWN' if applicability == 'UNKNOWN_NEEDS_REVIEW' else
                     'REQUIRED_CURRENT')
            if state == 'REQUIRED_STALE':
                stale.append(ident)
            elif state == 'REQUIRED_UNKNOWN':
                unknown.append(ident)
            elif state == 'REQUIRED_NOT_RUN':
                unresolved.append(ident)
            elif state == 'REQUIRED_FAILED':
                unresolved.append(ident)
        elif len(superseded_by) == len(test['task_ids']):
            state = 'SUPERSEDED'
        elif test['result'] == 'NOT_RUN':
            state = 'HISTORICAL_NOT_RUN'
        elif current and test['result'] == 'PASS':
            state = 'HISTORICAL_CURRENT'
        elif applicability == 'STALE':
            state = 'HISTORICAL_STALE'
            stale.append(ident)
            unresolved.append(ident)
        elif applicability == 'UNKNOWN_NEEDS_REVIEW':
            state = 'HISTORICAL_UNKNOWN'
            unknown.append(ident)
            unresolved.append(ident)
        elif test['result'] == 'FAIL':
            state = 'HISTORICAL_UNRESOLVED'
            unresolved.append(ident)
        else:
            state = 'HISTORICAL_UNRESOLVED'
            unresolved.append(ident)
        evidence.append(dict(test_id=ident, task_ids=test['task_ids'], result=test['result'], commit=test['commit'],
                             artifact=test['artifact'], matches_implementation=commit_matches, task_comparisons=comparisons,
                             applicability_status=applicability, applicability_reason=reason_by_test[ident],
                             test_contract_version=test.get('test_contract_version'),
                             test_definition_sha256=(test.get('evidence_snapshot', {}).get('test_definition_sha256')
                                                     if isinstance(test.get('evidence_snapshot'), dict) else None),
                             execution_environment_state=(test.get('evidence_snapshot', {}).get('environment_state')
                                                          if isinstance(test.get('evidence_snapshot'), dict) else 'UNKNOWN'),
                             execution_environment_fingerprint=(test.get('evidence_snapshot', {}).get('environment_fingerprint')
                                                                if isinstance(test.get('evidence_snapshot'), dict) else None),
                             evidence_snapshot_sha256=(_canonical_digest(test['evidence_snapshot'])
                                                       if isinstance(test.get('evidence_snapshot'), dict) else None),
                             required_by=required_tasks,
                             evidence_status=state, superseded_by=superseded_by))
    return evidence, sorted(set(stale)), sorted(set(unknown)), sorted(set(failed)), sorted(set(unresolved))


def _local_task_recovery(snapshot, task_verification, test_evidence):
    evidence_by_id = {item['test_id']: item for item in test_evidence}
    result = {}
    for task_id, task in snapshot['tasks'].items():
        input_status = task_verification.get(task_id, {}).get('status', 'UNKNOWN_NEEDS_REVIEW')
        blockers = []
        if input_status == 'UNKNOWN_NEEDS_REVIEW':
            blockers.append('VERIFICATION_INPUTS_UNKNOWN')
        for dependency in task.get('dependencies', ()):
            parent = snapshot['tasks'].get(dependency)
            if not parent or parent.get('stage') != 'DONE':
                blockers.append(f'DEPENDENCY_NOT_DONE:{dependency}')
        required_test_states = []
        for test_id in task.get('required_tests', ()):
            item = evidence_by_id.get(test_id)
            evidence_status = item.get('evidence_status') if item else 'MISSING'
            required_test_states.append(dict(test_id=test_id, status=evidence_status))
            if item is None:
                blockers.append(f'REQUIRED_TEST_MISSING:{test_id}')
            elif item.get('evidence_status') != 'REQUIRED_CURRENT':
                blockers.append(f'REQUIRED_TEST_UNRESOLVED:{test_id}:{item.get("evidence_status")}')
        current_required = bool(required_test_states) and all(
            item['status'] == 'REQUIRED_CURRENT' for item in required_test_states)
        if input_status == 'STALE' and not current_required:
            blockers.append('VERIFICATION_INPUT_CHANGED')
        if task.get('stage') == 'BLOCKED':
            blockers.append('TASK_STAGE_BLOCKED')
        effective_input_status = 'REVALIDATED_BY_CURRENT_REQUIRED_TESTS' if input_status == 'STALE' and current_required else input_status
        result[task_id] = dict(stage=task.get('stage'), input_applicability=effective_input_status,
                               recorded_input_status=input_status,
                               required_tests=required_test_states,
                               local_status='LOCAL_EVIDENCE_UNRESOLVED' if blockers else 'LOCAL_EVIDENCE_CLEAR',
                               blockers=sorted(set(blockers)),
                               execution_candidate=(task.get('stage') in ('READY', 'IN_PROGRESS', 'VERIFYING') and
                                                    not blockers),
                               authority_note='Informational recovery assessment only; does not grant execution or acceptance authority.')
    changed = True
    while changed:
        changed = False
        for task_id, task in snapshot['tasks'].items():
            item = result[task_id]
            for dependency in task.get('dependencies', ()):
                parent = result.get(dependency)
                parent_task = snapshot['tasks'].get(dependency, {})
                parent_authorized = all(
                    snapshot['changes'].get(change_id, {}).get('status') == 'AUTHORIZED'
                    for change_id in parent_task.get('change_ids', ()))
                if parent and (parent['local_status'] != 'LOCAL_EVIDENCE_CLEAR' or not parent_authorized):
                    reason = f'DEPENDENCY_EVIDENCE_UNRESOLVED:{dependency}'
                    if reason not in item['blockers']:
                        item['blockers'].append(reason)
                        changed = True
            if item['blockers']:
                item['blockers'] = sorted(set(item['blockers']))
                item['local_status'] = 'LOCAL_EVIDENCE_UNRESOLVED'
    for task_id, task in snapshot['tasks'].items():
        item = result[task_id]
        # A recovery summary is project-wide diagnostics. Candidate selection
        # uses only this task's local blockers and explicit dependency closure.
        authorization_valid = all(
            snapshot['changes'].get(change_id, {}).get('status') == 'AUTHORIZED'
            for change_id in task.get('change_ids', ()))
        dependency_ready = all(
            dependency in result and snapshot['tasks'].get(dependency, {}).get('stage') == 'DONE'
            and result[dependency]['local_status'] == 'LOCAL_EVIDENCE_CLEAR'
            and all(snapshot['changes'].get(change_id, {}).get('status') == 'AUTHORIZED'
                    for change_id in snapshot['tasks'][dependency].get('change_ids', ()))
            for dependency in task.get('dependencies', ()))
        result[task_id]['execution_candidate'] = (
            task.get('stage') in ('READY', 'IN_PROGRESS', 'VERIFYING') and authorization_valid and
            dependency_ready and item['local_status'] == 'LOCAL_EVIDENCE_CLEAR')
    return result


def _task_pr_reconciliation(snapshot, query, histories, objects, live_refs):
    """Reconcile task-scoped PR references using one live PR listing and bounded commit history."""
    result = {}
    repository = query.get('repository')
    pr_by_number = {item.get('number'): item for item in query.get('items', [])}
    refs_by_name = {item.get('name'): item.get('commit') for item in live_refs}
    for task_id, task in snapshot.get('tasks', {}).items():
        references = task.get('pull_requests')
        if references is None:
            continue
        reconciled = []
        for reference in references:
            number = reference['number']
            entry = dict(repository=reference['repository'], number=number,
                         expected_base=reference['base_branch'], status='PR_STATE_UNKNOWN',
                         diagnostics=[], implementation_relation='UNKNOWN', mainline_integration='UNKNOWN')
            diagnostics = entry['diagnostics']
            if repository is None or reference['repository'].casefold() != repository.casefold():
                entry['status'] = 'PR_REFERENCE_INVALID'
                entry['reason'] = 'TASK_REFERENCE_REPOSITORY_DOES_NOT_MATCH_ORIGIN'
                diagnostics.append('PR_REFERENCE_INVALID')
                reconciled.append(entry)
                continue
            if query.get('status') != 'AVAILABLE':
                entry['reason'] = 'LIVE_PR_QUERY_UNAVAILABLE_OR_NOT_REQUESTED'
                diagnostics.append('PR_STATE_UNKNOWN')
                reconciled.append(entry)
                continue
            history = histories.get(number, {})
            pr = pr_by_number.get(number) or history.get('pr')
            if pr is None:
                if query.get('truncated'):
                    entry['reason'] = 'PR_NOT_FOUND_IN_TRUNCATED_LIVE_LIST'
                    diagnostics.append('PR_STATE_UNKNOWN')
                else:
                    entry['status'] = 'PR_REFERENCE_INVALID'
                    entry['reason'] = 'PR_DOES_NOT_EXIST_IN_COMPLETE_LIVE_LIST'
                    diagnostics.append('PR_REFERENCE_INVALID')
                reconciled.append(entry)
                continue
            entry.update(observed_base=pr.get('baseRefName'), head_sha=pr.get('headRefOid'),
                         state=pr.get('state'), merge_sha=((pr.get('mergeCommit') or {}).get('oid')
                                                           if isinstance(pr.get('mergeCommit'), dict) else None))
            if pr.get('baseRefName') != reference['base_branch']:
                entry['status'] = 'PR_REFERENCE_INVALID'
                entry['reason'] = 'PR_BASE_DOES_NOT_MATCH_TASK_REFERENCE'
                diagnostics.append('PR_REFERENCE_INVALID')
                reconciled.append(entry)
                continue
            implementation = task.get('implementation_commit')
            commits = history.get('commit_shas', [])
            if implementation and history.get('status') in ('AVAILABLE', 'PARTIAL'):
                if implementation in commits:
                    entry['implementation_relation'] = 'MATCHES_PR_COMMIT'
                elif history.get('status') == 'AVAILABLE':
                    entry['implementation_relation'] = 'MISMATCH'
                    diagnostics.append('PR_HEAD_MISMATCH')
                else:
                    entry['implementation_relation'] = 'UNKNOWN'
            elif implementation and pr.get('headRefOid') == implementation:
                entry['implementation_relation'] = 'MATCHES_PR_HEAD'
            state = str(pr.get('state') or '').upper()
            if state == 'OPEN':
                diagnostics.append('PR_OPEN')
            elif state == 'MERGED':
                target = refs_by_name.get(f"origin/{reference['base_branch']}")
                merge_sha = entry.get('merge_sha')
                if not merge_sha or not target:
                    entry['mainline_integration'] = 'UNKNOWN'
                    entry['mainline_reason'] = 'LIVE_TARGET_REF_OR_MERGE_SHA_UNAVAILABLE'
                    diagnostics.append('PR_MERGED_NOT_IN_MAINLINE')
                else:
                    code, _, _ = _git_optional(objects, 'merge-base', '--is-ancestor', merge_sha, target)
                    if code == 0:
                        entry['mainline_integration'] = 'VERIFIED'
                    elif code == 1:
                        entry['mainline_integration'] = 'NOT_IN_TARGET'
                        entry['mainline_reason'] = 'MERGE_SHA_NOT_ANCESTOR_OF_LIVE_TARGET'
                        diagnostics.append('PR_MERGED_NOT_IN_MAINLINE')
                    else:
                        entry['mainline_integration'] = 'UNKNOWN'
                        entry['mainline_reason'] = 'ANCESTRY_CHECK_UNAVAILABLE'
                        diagnostics.append('PR_MERGED_NOT_IN_MAINLINE')
                if task.get('stage') != 'DONE':
                    diagnostics.append('PR_MERGED_TASK_NOT_DONE')
            else:
                diagnostics.append('PR_STATE_UNKNOWN')
            if not diagnostics:
                diagnostics.append('PR_STATE_CONFIRMED')
            priority = ('PR_REFERENCE_INVALID', 'PR_STATE_UNKNOWN', 'PR_HEAD_MISMATCH',
                        'PR_MERGED_NOT_IN_MAINLINE', 'PR_MERGED_TASK_NOT_DONE', 'PR_OPEN')
            entry['status'] = next((item for item in priority if item in diagnostics), 'PR_STATE_CONFIRMED')
            entry['diagnostics'] = list(dict.fromkeys(diagnostics))
            entry['history_status'] = history.get('status', 'UNKNOWN')
            reconciled.append(entry)
        result[task_id] = reconciled
    return result


def _test_integration_relationship(snapshot, test_evidence, histories, task_pr_reconciliation, objects):
    """Classify whether each immutable test commit is represented in a verified PR integration."""
    output = {}
    tests = snapshot.get('tests', {})
    tasks = snapshot.get('tasks', {})
    for evidence in test_evidence:
        test_id = evidence['test_id']
        test = tests.get(test_id, {})
        source = test.get('commit')
        task_ids = test.get('task_ids', [])
        item = dict(status='UNKNOWN_NEEDS_REVIEW', test_commit=source, relations=[])
        output[test_id] = item
        evidence_snapshot = test.get('evidence_snapshot')
        if not source or not isinstance(evidence_snapshot, dict):
            item['reason'] = 'TEST_EXECUTION_SNAPSHOT_OR_COMMIT_UNAVAILABLE'
            continue
        if evidence_snapshot.get('source_commit') != source:
            item.update(status='MISMATCH', reason='SNAPSHOT_SOURCE_COMMIT_DIFFERS_FROM_TEST_COMMIT')
            continue
        code, _, _ = _git_optional(objects, 'cat-file', '-e', f'{source}^{{commit}}')
        if code != 0:
            item['reason'] = 'TEST_COMMIT_OBJECT_UNAVAILABLE'
            continue
        states = []
        for task_id in task_ids:
            task = tasks.get(task_id)
            if not isinstance(task, dict):
                states.append('UNKNOWN_NEEDS_REVIEW')
                item['relations'].append(dict(task_id=task_id, status='UNKNOWN_NEEDS_REVIEW',
                                              reason='TASK_RECORD_UNAVAILABLE'))
                continue
            captured_tasks = evidence_snapshot.get('tasks')
            captured_task = captured_tasks.get(task_id) if isinstance(captured_tasks, dict) else None
            if not isinstance(captured_task, dict):
                states.append('UNKNOWN_NEEDS_REVIEW')
                item['relations'].append(dict(task_id=task_id, status='UNKNOWN_NEEDS_REVIEW',
                                              reason='TASK_EXECUTION_SNAPSHOT_UNAVAILABLE'))
                continue
            implementation = task.get('implementation_commit')
            captured_implementation = captured_task.get('implementation_commit')
            contract = test.get('test_contract_version', 1)
            if contract == 1:
                if implementation != source or captured_implementation != source:
                    states.append('MISMATCH')
                    item['relations'].append(dict(task_id=task_id, status='MISMATCH',
                                                  reason='TEST_COMMIT_DIFFERS_FROM_TASK_IMPLEMENTATION'))
                    continue
            else:
                if implementation != captured_implementation:
                    states.append('MISMATCH')
                    item['relations'].append(dict(task_id=task_id, status='MISMATCH',
                                                  reason='TASK_IMPLEMENTATION_CHANGED_AFTER_TEST'))
                    continue
                ancestry = _commit_ancestry(objects, captured_implementation, source)
                if ancestry is None:
                    states.append('UNKNOWN_NEEDS_REVIEW')
                    item['relations'].append(dict(task_id=task_id, status='UNKNOWN_NEEDS_REVIEW',
                                                  reason='IMPLEMENTATION_TO_TEST_ANCESTRY_UNKNOWN'))
                    continue
                if not ancestry:
                    states.append('MISMATCH')
                    item['relations'].append(dict(task_id=task_id, status='MISMATCH',
                                                  reason='TEST_COMMIT_NOT_DESCENDANT_OF_TASK_IMPLEMENTATION'))
                    continue
            references = task.get('pull_requests')
            if not references:
                states.append('UNKNOWN_NEEDS_REVIEW')
                item['relations'].append(dict(task_id=task_id, status='UNKNOWN_NEEDS_REVIEW',
                                              reason='TASK_HAS_NO_PR_REFERENCE'))
                continue
            candidates = []
            unknown = False
            mismatch = False
            for reference in references:
                number = reference['number']
                history = histories.get(number, {})
                pr_items = task_pr_reconciliation.get(task_id, [])
                pr_relation = next((entry for entry in pr_items if entry.get('number') == number), {})
                if pr_relation.get('status') == 'PR_REFERENCE_INVALID':
                    mismatch = True
                    continue
                if history.get('status') != 'AVAILABLE':
                    unknown = True
                    continue
                commits = history.get('commit_shas', [])
                if source not in commits:
                    mismatch = True
                    continue
                if pr_relation.get('state') != 'MERGED' or pr_relation.get('mainline_integration') != 'VERIFIED':
                    unknown = True
                    continue
                merge_sha = pr_relation.get('merge_sha')
                if not merge_sha:
                    unknown = True
                    continue
                code, _, _ = _git_optional(objects, 'merge-base', '--is-ancestor', source, merge_sha)
                if code == 0:
                    candidates.append('ANCESTOR_VERIFIED')
                elif code == 1:
                    # For squash-style integration, require identical trees. PR membership
                    # alone does not prove that a tested intermediate tree survived later edits.
                    source_tree = _git_optional(objects, 'rev-parse', f'{source}^{{tree}}')
                    merge_tree = _git_optional(objects, 'rev-parse', f'{merge_sha}^{{tree}}')
                    if (source_tree[0] == 0 and merge_tree[0] == 0 and
                            source_tree[1].strip() == merge_tree[1].strip()):
                        candidates.append('CONTENT_INTEGRATION_VERIFIED')
                    else:
                        unknown = True
                else:
                    unknown = True
            if candidates:
                relation = ('ANCESTOR_VERIFIED' if 'ANCESTOR_VERIFIED' in candidates else
                            'CONTENT_INTEGRATION_VERIFIED')
            elif mismatch and not unknown:
                relation = 'MISMATCH'
            else:
                relation = 'UNKNOWN_NEEDS_REVIEW'
            states.append(relation)
            item['relations'].append(dict(task_id=task_id, status=relation))
        if 'MISMATCH' in states:
            item['status'] = 'MISMATCH'
        elif states and all(state == 'ANCESTOR_VERIFIED' for state in states):
            item['status'] = 'ANCESTOR_VERIFIED'
        elif states and all(state in ('ANCESTOR_VERIFIED', 'CONTENT_INTEGRATION_VERIFIED') for state in states):
            item['status'] = 'CONTENT_INTEGRATION_VERIFIED'
        elif states:
            item['status'] = 'UNKNOWN_NEEDS_REVIEW'
        else:
            item['reason'] = 'TEST_HAS_NO_TASK_RELATION'
    return output


def _task_at_commit(objects, commit, task_id, project_id=None):
    """Read a task record from a commit so ledger/baseline changes are not guessed from filenames."""
    task_path = f'{V3_TASKS}/{task_id}.json'
    code, size, _ = _git_optional(objects, 'cat-file', '-s', f'{commit}:{task_path}')
    if code == 0 and int(size) <= LIMIT:
        code, raw, _ = _git_optional(objects, 'show', f'{commit}:{task_path}')
    else:
        raw = ''
    if code == 0:
        try:
            record = json.loads(raw, object_pairs_hook=_object)
            _fields(record, ('schema_version', 'project_id', 'task_id', 'task', 'revision'),
                    f'{task_id} task record')
            if (record['schema_version'] == 1 and record['task_id'] == task_id and
                    _text(record['project_id']) and
                    (project_id is None or record['project_id'] == project_id) and
                    type(record['revision']) is int and record['revision'] > 0 and
                    isinstance(record['task'], dict)):
                return record['task']
        except (ValueError, TypeError, _Malformed):
            return None
        return None
    code, size, _ = _git_optional(objects, 'cat-file', '-s', f'{commit}:.maef/progress.json')
    if code or int(size) > LIMIT:
        return None
    code, raw, _ = _git_optional(objects, 'show', f'{commit}:.maef/progress.json')
    if code:
        return None
    try:
        ledger = _decode_ledger(raw.encode('utf-8'))
        if project_id is not None and ledger['project_id'] != project_id:
            return None
        snapshot = _ledger_snapshot(ledger) if ledger['schema_version'] in (1, 2) else None
        if snapshot is not None:
            task = snapshot['tasks'].get(task_id)
            return task if isinstance(task, dict) else None
    except (ValueError, TypeError, KeyError, _Malformed):
        return None
    return None


def _checkpoint_mainline_status(objects, checkpoint, live_mainline):
    """Report whether the saved project checkpoint still matches the live mainline."""
    if not isinstance(checkpoint, dict):
        return dict(status='UNKNOWN', reason='CHECKPOINT_MISSING_OR_INVALID', changed_paths=[])
    recorded = checkpoint.get('head_commit')
    if not isinstance(recorded, str) or not SHA.fullmatch(recorded):
        return dict(status='UNKNOWN', reason='CHECKPOINT_HEAD_MISSING_OR_INVALID', changed_paths=[])
    if not isinstance(live_mainline, str) or not SHA.fullmatch(live_mainline):
        return dict(status='UNKNOWN', reason='LIVE_MAINLINE_UNAVAILABLE', recorded=recorded,
                    observed=None, changed_paths=[])
    if recorded == live_mainline:
        return dict(status='CURRENT', recorded=recorded, observed=live_mainline, changed_paths=[])
    for sha in (recorded, live_mainline):
        code, _, _ = _git_optional(objects, 'cat-file', '-e', f'{sha}^{{commit}}')
        if code:
            return dict(status='UNKNOWN', reason='COMMIT_OBJECT_UNAVAILABLE', recorded=recorded,
                        observed=live_mainline, changed_paths=[])
    code, _, _ = _git_optional(objects, 'merge-base', '--is-ancestor', recorded, live_mainline)
    if code == 1:
        return dict(status='DIVERGED', reason='CHECKPOINT_NOT_ANCESTOR_OF_LIVE_MAINLINE',
                    recorded=recorded, observed=live_mainline, changed_paths=[])
    if code:
        return dict(status='UNKNOWN', reason='ANCESTRY_CHECK_UNAVAILABLE', recorded=recorded,
                    observed=live_mainline, changed_paths=[])
    code, stdout, _ = _git_optional(objects, 'diff', '--no-ext-diff', '--no-textconv', '--no-renames',
                                    '--name-only', '-z', recorded, live_mainline)
    if code:
        return dict(status='UNKNOWN', reason='PATH_DIFF_UNAVAILABLE', recorded=recorded,
                    observed=live_mainline, changed_paths=[])
    changed = sorted(set(path for path in stdout.split('\x00') if path))
    return dict(status='BEHIND_MAINLINE', reason='LIVE_MAINLINE_ADVANCED_AFTER_CHECKPOINT',
                recorded=recorded, observed=live_mainline, changed_paths=changed,
                task_impact='NOT_ASSESSED_HERE; use task_verification and mainline_advancements')


def _mainline_impact(objects, recorded, current, snapshot, dirty_paths=(), project_id=None):
    """Classify mainline advancement against declared task inputs without mutating evidence."""
    for sha in (recorded, current):
        code, _, _ = _git_optional(objects, 'cat-file', '-e', f'{sha}^{{commit}}')
        if code:
            return dict(status='MAINLINE_IMPACT_UNKNOWN', reason='COMMIT_OBJECT_UNAVAILABLE',
                        recorded=recorded, observed=current, changed_paths=[], task_impacts={})
    if recorded == current:
        return dict(status='MAINLINE_UNCHANGED', recorded=recorded, observed=current,
                    changed_paths=[], task_impacts={})
    code, _, _ = _git_optional(objects, 'merge-base', '--is-ancestor', recorded, current)
    if code == 1:
        return dict(status='MAINLINE_HISTORY_DIVERGED', reason='RECORDED_SHA_NOT_ANCESTOR',
                    recorded=recorded, observed=current, changed_paths=[], task_impacts={})
    if code:
        return dict(status='MAINLINE_IMPACT_UNKNOWN', reason='ANCESTRY_CHECK_UNAVAILABLE',
                    recorded=recorded, observed=current, changed_paths=[], task_impacts={})
    code, stdout, _ = _git_optional(objects, 'diff', '--no-ext-diff', '--no-textconv', '--no-renames',
                                    '--name-only', '-z', recorded, current)
    if code:
        return dict(status='MAINLINE_IMPACT_UNKNOWN', reason='PATH_DIFF_UNAVAILABLE',
                    recorded=recorded, observed=current, changed_paths=[], task_impacts={})
    changed = sorted(set(path for path in stdout.split('\x00') if path))
    tasks = snapshot.get('tasks', {})
    if not tasks:
        return dict(status='MAINLINE_IMPACT_NOT_APPLICABLE',
                    reason='NO_FORMAL_TASKS_TO_ASSESS',
                    recorded=recorded, observed=current, changed_paths=changed,
                    task_impacts={})
    state_paths = ('.maef/progress.json', '.maef/progress/', '.maef/progress.v1.backup.json',
                   '.maef/progress.pre-v3.backup.json', '.maef/progress.migration.json')
    meaningful_dirty = [path for path in dirty_paths
                        if path and not any(path == item or path.startswith(item) for item in state_paths)]
    progress_metadata_changed = any(path == '.maef/progress.json' or path.startswith(V3_TASKS + '/')
                                    for path in changed)
    impacts = {}
    if meaningful_dirty:
        impacts = {task_id: dict(status='MAINLINE_IMPACT_UNKNOWN', reason='WORKTREE_DIRTY')
                   for task_id in tasks}
        status = 'MAINLINE_IMPACT_UNKNOWN'
    elif not tasks:
        status = 'MAINLINE_IMPACT_UNKNOWN'
    else:
        for task_id, task in tasks.items():
            related, pending, seen = [task_id], list(task.get('dependencies', ())), set()
            while pending:
                dependency = pending.pop()
                if dependency in seen:
                    continue
                seen.add(dependency)
                related.append(dependency)
                parent = tasks.get(dependency)
                if not isinstance(parent, dict):
                    continue
                pending.extend(parent.get('dependencies', ()))
            patterns = []
            unknown = False
            for related_id in related:
                related_task = tasks.get(related_id)
                state = _verification_inputs_state(related_task)
                if state in ('NOT_DECLARED', 'UNKNOWN'):
                    unknown = True
                else:
                    patterns.extend(related_task.get('verification_inputs', []))
            matched = sorted({pattern for pattern in patterns
                              if any(fnmatch.fnmatchcase(path, pattern) for path in changed)})
            baseline_changed = False
            baseline_unknown = False
            if progress_metadata_changed:
                for related_id in related:
                    committed_task = _task_at_commit(objects, current, related_id, project_id)
                    local_task = tasks.get(related_id)
                    if committed_task is None or not isinstance(local_task, dict):
                        baseline_unknown = True
                    elif _canonical_digest(_verification_basis(committed_task)) != \
                            _canonical_digest(_verification_basis(local_task)):
                        baseline_changed = True
            if matched or baseline_changed:
                impacts[task_id] = dict(status='MAINLINE_ADVANCED_AFFECTED', matched_inputs=matched)
            elif unknown or baseline_unknown:
                reason = 'TASK_BASELINE_UNAVAILABLE' if baseline_unknown else 'VERIFICATION_INPUTS_NOT_DECLARED'
                impacts[task_id] = dict(status='MAINLINE_IMPACT_UNKNOWN', reason=reason)
            else:
                impacts[task_id] = dict(status='MAINLINE_ADVANCED_UNRELATED', matched_inputs=[])
        states = {item['status'] for item in impacts.values()}
        status = ('MAINLINE_ADVANCED_AFFECTED' if 'MAINLINE_ADVANCED_AFFECTED' in states else
                  'MAINLINE_IMPACT_UNKNOWN' if 'MAINLINE_IMPACT_UNKNOWN' in states else
                  'MAINLINE_ADVANCED_UNRELATED')
    return dict(status=status, recorded=recorded, observed=current, changed_paths=changed,
                task_impacts=impacts)


_SHA_ROLES = (
    ('base_sha', r'base(?:_sha| commit)?|baseline(?:_sha|[_ ]commit)?|基于|基线(?:提交)?|origin/main'),
    ('implementation_sha', r'implementation(?:_sha| commit)?|实现(?:/状态基线)?提交|实现/状态基线提交|被测提交|tested[_ ]commit'),
    ('pr_head_sha', r'pr[ _]head(?:_sha)?|head'),
    ('merge_sha', r'merge(?:_sha| commit)|合并提交'),
)
_SHA_ROLE_LABEL = re.compile(
    r'(?<![A-Za-z_])(?:' + '|'.join(
        f'(?P<{role}>{labels})' for role, labels in _SHA_ROLES
    ) + r')[：:\s`=@（(\/]*$', re.I,
)


def _sha_mentions(text):
    for line in text.splitlines():
        for match in re.finditer(r'\b[0-9a-f]{40}\b', line):
            prefix = line[:match.start()]
            label = _SHA_ROLE_LABEL.search(prefix)
            yield line, match.group(), label.lastgroup if label else 'UNKNOWN'


def _handover_consistency(root, handover, branches, remote_refs, prs, *, objects=None, histories=None):
    if not handover or not handover.get('excerpt'):
        return dict(status='NO_HANDOVER', references=[], conflicts=[], historical_conflicts=[],
                    stale_current_summaries=[])
    objects = objects or root
    text = handover['excerpt']
    cached_names = {item['name'].split('/', 1)[1] for item in remote_refs if '/' in item['name'] and not item['is_symbolic_head']}
    pr_names = {item.get('headRefName') for item in prs if item.get('headRefName')}
    branch_pattern = re.compile(r'(?<![A-Za-z0-9_.-])(?:feature|bugfix|fix|work|integration|audit|review|validation|experiment)/[A-Za-z0-9._/-]+')
    sha_pattern = re.compile(r'\b[0-9a-f]{40}\b')
    references = []
    conflicts = []
    histories = histories or {}
    branch_names = sorted(set(branch_pattern.findall(text)))
    for name in branch_names:
        found = any(item['name'] == name or item['name'].endswith('/' + name) for item in branches)
        found = found or name in cached_names or name in pr_names
        references.append(dict(kind='branch', value=name, found_in_local_or_cached_remote_or_pr=found))
        if not found:
            conflicts.append(dict(kind='BRANCH_NOT_FOUND_IN_CURRENT_SNAPSHOT', value=name,
                                  interpretation='Could be on another device or not fetched; not proof that work is absent.'))

    for line, sha, role in dict.fromkeys(_sha_mentions(text)):
        local = _git_optional(root, 'cat-file', '-e', f'{sha}^{{commit}}')[0] == 0
        available = local or _git_optional(objects, 'cat-file', '-e', f'{sha}^{{commit}}')[0] == 0
        in_pr = [number for number, result in histories.items() if sha in result['commit_shas']]
        pr_roles = [dict(number=pr['number'], role=key) for pr in prs if 'number' in pr
                    for key, value in (('pr_head_sha', pr.get('headRefOid')),
                                       ('merge_sha', (pr.get('mergeCommit') or {}).get('oid'))) if value == sha]
        ref = dict(kind='commit', role=role, value=sha, found_in_local_object_database=local,
                   found_in_recovery_objects=available, pr_commit_lists=in_pr, pr_roles=pr_roles,
                   status='RESOLVED' if available or in_pr or pr_roles else 'UNKNOWN')
        references.append(ref)
        if not available and not in_pr and not pr_roles:
            conflicts.append(dict(kind='COMMIT_NOT_FOUND_LOCALLY', value=sha,
                                  interpretation='Could be an unfetched or other-device commit; do not infer that work was not done.'))
        names = set(branch_pattern.findall(line))
        # Preserve the explicit single branch/commit form in a paragraph.
        if not names and re.match(r'^\s*(?:commit|implementation_sha)\s*[:=]', line, re.I):
            paragraphs = [p for p in re.split(r'\n\s*\n', text) if line in p.splitlines()]
            if len(paragraphs) == 1:
                names = set(branch_pattern.findall(paragraphs[0]))
        plain_commit = role == 'UNKNOWN' and re.search(r'\bcommit\s*[:=]?\s*`?' + sha, line, re.I)
        if len(names) != 1 or not (plain_commit or role in ('implementation_sha', 'pr_head_sha', 'merge_sha')):
            continue
        name = next(iter(names))
        number_refs = {int(value) for value in re.findall(r'(?i)PR\s*#(\d+)', line)}
        matching = [pr for pr in prs if pr.get('headRefName') == name and
                    (not number_refs or pr.get('number') in number_refs)]
        if len(matching) > 1 or (number_refs and len(matching) != 1):
            ref['branch_association'] = 'UNKNOWN'
            continue
        heads = {pr.get('headRefOid') for pr in matching if pr.get('headRefOid')}
        merges = {(pr.get('mergeCommit') or {}).get('oid') for pr in matching if pr.get('mergeCommit')}
        if role in ('pr_head_sha', 'merge_sha'):
            expected = heads if role == 'pr_head_sha' else merges
            if expected and sha not in expected:
                conflicts.append(dict(kind='HANDOVER_SHA_DIFFERS_FROM_KNOWN_PR_HEAD' if role == 'pr_head_sha'
                                      else 'HANDOVER_SHA_DIFFERS_FROM_KNOWN_MERGE',
                                      value=dict(branch=name, commit=sha), expected=sorted(expected)))
            continue
        related_prs = {pr['number'] for pr in matching if 'number' in pr}
        tips = heads if number_refs else heads | {
            item['commit'] for item in branches if item['name'] == name or item['name'].endswith('/' + name)
        }
        ancestry = [_git_optional(objects, 'merge-base', '--is-ancestor', sha, tip)[0]
                    for tip in sorted(tips)] if available and not number_refs else []
        if sha in tips or related_prs.intersection(in_pr) or 0 in ancestry:
            ref['branch_association'] = 'VERIFIED'
        elif (ancestry and all(code == 1 for code in ancestry)) or (
            number_refs and any(histories.get(n, {}).get('status') == 'AVAILABLE' for n in related_prs)
        ):
            conflicts.append(dict(kind='HANDOVER_SHA_NOT_ON_REFERENCED_BRANCH', value=dict(branch=name, commit=sha)))
        else:
            ref['branch_association'] = 'UNKNOWN'

    integrated = {'IN_KNOWN_MAINLINE_REF', 'TREE_EQUIVALENT_TO_KNOWN_MAINLINE',
                  'PATCH_EQUIVALENT_TO_KNOWN_MAINLINE', 'MERGED_PULL_REQUEST'}
    for line in text.splitlines():
        if not re.search(r'尚未(?:在主线|集成|合[并入])|not yet (?:merged|integrated)', line, re.I):
            continue
        for name in branch_pattern.findall(line):
            for branch in branches:
                if branch['name'] not in (name, f'origin/{name}') or branch['integration_state'] not in integrated:
                    continue
                if branch['commit'] not in sha_pattern.findall(line):
                    continue
                conflicts.append(dict(kind='HANDOVER_INTEGRATION_DIFFERS', value=dict(branch=name, commit=branch['commit']),
                                      observed=branch['integration_state']))
    status = 'DISCREPANCIES_NEED_REVIEW' if conflicts else ('REFERENCES_MATCH_OR_RESOLVE' if references else 'NO_EXPLICIT_GIT_REFERENCES')
    return dict(status=status, references=references, conflicts=conflicts)


def _archive_blob(root, commit, path):
    """Read a committed regular blob, including its original byte representation."""
    code, size, _ = _git_optional(root, 'cat-file', '-s', f'{commit}:{path}')
    if code or int(size) > 1024 * 1024:
        return None
    env = dict(os.environ, GIT_NO_LAZY_FETCH='1', GIT_NO_REPLACE_OBJECTS='1', GIT_OPTIONAL_LOCKS='0')
    env = {key: value for key, value in env.items() if not key.startswith('GIT_') or
           key in ('GIT_NO_LAZY_FETCH', 'GIT_NO_REPLACE_OBJECTS', 'GIT_OPTIONAL_LOCKS')}
    proc = subprocess.run(['git', '-c', 'protocol.allow=never', '-C', str(root), 'cat-file', 'blob',
                           f'{commit}:{path}'], env=env, capture_output=True, timeout=15)
    return proc.stdout if proc.returncode == 0 else None


def _archive_format(path):
    name = Path(path).name.lower()
    if name.endswith('.json'):
        return 'JSON'
    if 'ctest' in name or re.search(r'(?:^|[-_])test\.(?:log|stdout|stderr)$', name):
        return 'TEST_LOG'
    if name.endswith('.md'):
        return 'REPORT'
    return None


def _archive_path(name, directory, tracked):
    try:
        _relative(name)
    except _Malformed:
        return None
    candidates = {name, (directory / name).as_posix()}.intersection(tracked)
    return next(iter(candidates)) if len(candidates) == 1 else None


def _archived_v3_tests(root, commit):
    code, listing, _ = _git_optional(root, 'ls-tree', '-r', '-z', commit, '--', V3_TESTS)
    if code:
        raise _Malformed('Archived v3 test-run tree is unavailable')
    records = {}
    record_digests = {}
    for line in listing.split('\0'):
        header, _, path = line.partition('\t')
        if not header.startswith(('100644 blob ', '100755 blob ')) or not path.startswith(V3_TESTS + '/'):
            continue
        ident = Path(path).stem
        if Path(path).parent.as_posix() != V3_TESTS or not ID.fullmatch(ident) or not path.endswith('.json'):
            raise _Malformed('Invalid archived v3 test-run path')
        raw = _archive_blob(root, commit, path)
        if raw is None:
            raise _Malformed(f'Archived v3 test-run blob is unavailable: {path}')
        value = json.loads(raw.decode('utf-8'), object_pairs_hook=_object)
        _fields(value, ('schema_version', 'project_id', 'test_id', 'test'), path)
        _require(value['schema_version'] == 1 and value['test_id'] == ident,
                 f'Invalid archived v3 test-run identity: {path}')
        records[ident] = value['test']
        record_digests[ident] = hashlib.sha256(raw).hexdigest()
    index_code, index_listing, _ = _git_optional(root, 'ls-tree', '-r', '-z', commit, '--', V3_TEST_INDEX)
    if index_code:
        raise _Malformed('Archived v3 test index is unavailable')
    indexed = set()
    for line in index_listing.split('\0'):
        header, _, path = line.partition('\t')
        if not header.startswith(('100644 blob ', '100755 blob ')) or not path.startswith(V3_TEST_INDEX + '/'):
            continue
        ident = Path(path).stem
        if Path(path).parent.as_posix() != V3_TEST_INDEX or not ID.fullmatch(ident) or not path.endswith('.json'):
            raise _Malformed('Invalid archived v3 test index path')
        raw = _archive_blob(root, commit, path)
        if raw is None:
            raise _Malformed(f'Archived v3 test index is unavailable: {path}')
        value = json.loads(raw.decode('utf-8'), object_pairs_hook=_object)
        _fields(value, ('schema_version', 'project_id', 'test_id', 'initial_sha256'), path)
        _require(value['schema_version'] == 1 and value['test_id'] == ident and
                 value['initial_sha256'] == record_digests.get(ident),
                 f'Archived v3 test/index mismatch: {ident}')
        indexed.add(ident)
    _require(indexed == set(records), 'Archived v3 test/index inventory mismatch')
    return records


def _recover_archive(root, commit, scopes, prs, histories):
    result = dict(status='NOT_REQUESTED', snapshot_sha=commit, entries=[], issues=[],
                  current_run='NOT_RUN', formal_acceptance='UNKNOWN_NOT_INFERRED')
    if not scopes:
        return result
    _require(len(scopes) <= 20, 'Select at most 20 evidence paths')
    paths = sorted({str(_relative(path)) for path in scopes})
    code, listing, _ = _git_optional(root, 'ls-tree', '-r', '-z', commit, '--',
                                     *[f':(literal){path}' for path in paths])
    if code:
        result.update(status='UNKNOWN', issues=[dict(kind='EVIDENCE_TREE_UNAVAILABLE')])
        return result
    tracked = set()
    for line in listing.split('\0'):
        header, _, path = line.partition('\t')
        if header.startswith(('100644 blob ', '100755 blob ')):
            tracked.add(path)
    issues = result['issues']
    for path in paths:
        if not any(item == path or item.startswith(path + '/') for item in tracked):
            issues.append(dict(kind='EVIDENCE_PATH_UNAVAILABLE', path=path))
    manifests = {item for item in tracked if Path(item).name == 'SHA256SUMS'}
    # Project manifests can sit above a selected archive directory.
    for path in paths:
        manifests.update((parent / 'SHA256SUMS').as_posix() for parent in Path(path).parents)
    progress_state_paths = ('.maef/progress.json', '.maef/progress/', '.maef/progress.v1.backup.json',
                            '.maef/progress.pre-v3.backup.json', '.maef/progress.migration.json')
    selected = sorted(item for item in tracked if _archive_format(item) and
                      not any(item == path or item.startswith(path) for path in progress_state_paths))
    if len(selected) > 400:
        issues.append(dict(kind='EVIDENCE_LIST_TRUNCATED', total=len(selected), limit=400))
    selected = selected[:400]
    digests = {}
    mentions = {}
    contents = {}
    outcomes = {}

    for manifest in sorted(manifests):
        raw = _archive_blob(root, commit, manifest)
        if raw is None:
            continue
        for line in raw.decode('utf-8', errors='replace').splitlines():
            match = re.fullmatch(r'([0-9a-f]{64})[ \t]+\*?(.+)', line)
            if match:
                target = _archive_path(match[2], Path(manifest).parent, tracked)
                if target:
                    digests.setdefault(target, set()).add((match[1], manifest))

    def bind(path, sha, source, tasks=()):
        if sha is None:
            return
        if not isinstance(sha, str) or not SHA.fullmatch(sha):
            issues.append(dict(kind='INVALID_TESTED_SHA', path=path, source=source))
            return
        mentions.setdefault(path, set()).add((sha, source, tuple(sorted(tasks))))

    for path in selected:
        raw = _archive_blob(root, commit, path)
        if raw is None:
            issues.append(dict(kind='EVIDENCE_BLOB_UNAVAILABLE', path=path))
            continue
        contents[path] = raw
        if _archive_format(path) != 'JSON':
            text = raw.decode('utf-8', errors='replace')
            if _archive_format(path) == 'TEST_LOG':
                outcomes[path] = [
                    dict(failed=int(failed), total=int(total))
                    for failed, total in re.findall(r'(\d+) tests failed out of (\d+)', text)
                ]
            for sha in re.findall(r'(?i)(?:tested[_ ]commit|被测提交)[：:\t `=]*([0-9a-f]{40})\b', text):
                bind(path, sha, path)
            continue
        try:
            data = json.loads(raw, object_pairs_hook=_object)
        except (ValueError, UnicodeError, RecursionError):
            issues.append(dict(kind='INVALID_EVIDENCE_JSON', path=path))
            continue
        records = data if isinstance(data, list) else [data]
        for record in records:
            if not isinstance(record, dict):
                continue
            command = record.get('command')
            runner = Path(command[0]).name if isinstance(command, list) and command and isinstance(command[0], str) else None
            is_test_run = record.get('phase') in ('test', 'ctest') or runner == 'ctest'
            sha = record.get('tested_commit')
            if sha is None and is_test_run:
                sha = record.get('implementation_commit', record.get('commit'))
            tasks = record.get('task_ids')
            tasks = tasks if isinstance(tasks, list) and all(isinstance(item, str) for item in tasks) else ()
            bind(path, sha, path, tasks)
            if type(record.get('exit_code')) is int:
                outcomes.setdefault(path, []).append(dict(exit_code=record['exit_code']))
            for field in ('stdout', 'stderr', 'artifact'):
                artifact = record.get(field)
                value = artifact.get('path') if isinstance(artifact, dict) else artifact
                if not isinstance(value, str):
                    continue
                if field in ('stdout', 'stderr') and not isinstance(artifact, dict):
                    if any(char in value for char in '\r\n') or Path(value).suffix.lower() not in (
                        '.log', '.stdout', '.stderr', '.txt', '.json'
                    ):
                        continue
                target = _archive_path(value, Path(path).parent, tracked)
                if target is None:
                    issues.append(dict(kind='REFERENCED_EVIDENCE_UNAVAILABLE', path=path, reference=value))
                else:
                    bind(target, sha, path, tasks)
                    if isinstance(artifact, dict) and 'sha256' in artifact:
                        expected = artifact['sha256']
                        if isinstance(expected, str) and DIGEST.fullmatch(expected):
                            digests.setdefault(target, set()).add((expected, path))
                        else:
                            issues.append(dict(kind='INVALID_EVIDENCE_DIGEST', path=target, source=path))

    # Use the archived ledger, never the potentially newer working ledger.
    journal = _archive_blob(root, commit, '.maef/progress.json')
    try:
        archived = _decode_ledger(journal) if journal else None
        if archived and archived['schema_version'] == 3:
            tests = _archived_v3_tests(root, commit)
        else:
            tests = _ledger_snapshot(archived)['tests'] if archived else {}
        if not isinstance(tests, dict):
            raise ValueError('Archived tests is not an object')
    except (ValueError, TypeError, KeyError, AttributeError, RecursionError):
        tests = {}
        issues.append(dict(kind='INVALID_ARCHIVED_LEDGER'))
    for test in tests.values():
        if not isinstance(test, dict) or not isinstance(test.get('artifact'), dict):
            continue
        artifact = test['artifact']
        path = artifact.get('path')
        if isinstance(path, str) and path in contents:
            tasks = test.get('task_ids')
            tasks = tasks if isinstance(tasks, list) and all(isinstance(item, str) for item in tasks) else ()
            bind(path, test.get('commit'), '.maef/progress.json', tasks)
            digest = artifact.get('sha256')
            if isinstance(digest, str) and DIGEST.fullmatch(digest):
                digests.setdefault(path, set()).add((digest, '.maef/progress.json'))

    entries = result['entries']
    for path, raw in contents.items():
        digest = hashlib.sha256(raw).hexdigest()
        expected = digests.get(path, set())
        digest_status = 'MATCH' if expected and {value for value, _ in expected} == {digest} else (
            'MISMATCH' if expected else 'UNKNOWN')
        sha_mentions = sorted(mentions.get(path, ()))
        shas = {sha for sha, _, _ in sha_mentions}
        links = []
        for sha in sorted(shas):
            known_prs = [n for n, data in histories.items() if sha in data['commit_shas']]
            related = {pr['number'] for pr in prs if 'number' in pr and
                       sha in (pr.get('headRefOid'), (pr.get('mergeCommit') or {}).get('oid'))}
            local = _git_optional(root, 'cat-file', '-e', f'{sha}^{{commit}}')[0] == 0
            links.append(dict(sha=sha, status='RESOLVED' if local or known_prs or related else 'UNKNOWN',
                              pr_numbers=sorted(set(known_prs) | related), git_object_available=local))
        code, last, _ = _git_optional(root, 'log', '-1', '--format=%H', commit, '--', f':(literal){path}')
        archive_sha = last.strip() if code == 0 and SHA.fullmatch(last.strip()) else None
        archive_prs = {pr['number'] for pr in prs if archive_sha and 'number' in pr and
                       archive_sha == (pr.get('mergeCommit') or {}).get('oid')}
        archive_prs.update(number for number, history in histories.items() if archive_sha in history['commit_shas'])
        entries.append(dict(path=path, format=_archive_format(path), kind='HISTORICAL_ARCHIVE',
                            recorded_observations=outcomes.get(path, []), archive_sha=archive_sha, archive_pr_numbers=sorted(archive_prs), sha256=digest,
                            digest_status=digest_status, digest_sources=sorted(source for _, source in expected),
                            tested_commits=links, tested_commit_sources=sorted({source for _, source, _ in sha_mentions}),
                            task_ids=sorted({task for _, _, tasks in sha_mentions for task in tasks}),
                            status=('CONFLICT' if digest_status == 'MISMATCH' or len(shas) > 1 else
                                    'LINKED' if digest_status == 'MATCH' and len(links) == 1 and
                                    links[0]['status'] == 'RESOLVED' else 'UNKNOWN')))
    result['status'] = 'PARTIAL' if entries and (issues or any(e['status'] != 'LINKED' for e in entries)) else (
        'AVAILABLE' if entries else 'UNKNOWN')
    return result


def recover(project, remote=False, evidence_paths=(), pr_numbers=(), evidence_commit=None):
    try:
        root = _root(project)
        progress_state, progress_info = _progress_state(root)
        if progress_state:
            ledger, snapshot, issues = progress_state
        else:
            ledger = None
            snapshot = dict(changes={}, tasks={}, tests={}, checkpoint=None)
            issues = [progress_info['error']] if progress_info.get('status') == 'UNREADABLE' else []
        head = _git(root, 'rev-parse', 'HEAD').strip()
        branch_code, current_branch, _ = _git_optional(root, 'branch', '--show-current')
        current_branch = current_branch.strip() if branch_code == 0 else None
        dirty_paths = _status_paths(root)
        worktrees = _worktrees(root)
        remote_refs = _remote_refs(root)
        pull_request_data = _pull_requests(root, bool(remote))
        _require(len(pr_numbers) <= 20 and all(type(n) is int and n > 0 for n in pr_numbers),
                 'Select at most 20 positive PR numbers')
        _require(evidence_commit is None or (evidence_paths and isinstance(evidence_commit, str) and
                 SHA.fullmatch(evidence_commit)), '--evidence-commit requires evidence paths and a full SHA')
        _require(not pr_numbers or remote, '--pr requires --remote')
        task_verification = _task_verification(root, snapshot, head, dirty_paths)
        stale = sorted(ident for ident, item in task_verification.items() if item['status'] == 'STALE')
        unknown_tasks = sorted(ident for ident, item in task_verification.items()
                               if item['status'] == 'UNKNOWN_NEEDS_REVIEW')
        test_evidence, stale_tests, unknown_tests, failed_tests, unresolved_tests = _test_evidence(
            root, snapshot, task_verification, head, dirty_paths)
        with _remote_snapshot(root, bool(remote)) as (objects, live_refs, ref_query):
            checked_remotes = {item['remote'] for item in ref_query['remotes'] if item['status'] == 'AVAILABLE'}
            comparison_refs = live_refs + [
                item for item in remote_refs if item['name'].split('/', 1)[0] not in checked_remotes
            ]
            mainline_info, branches = _branch_snapshot(
                root, comparison_refs, pull_request_data['items'], pull_request_data.get('truncated', False),
                objects=objects,
            )
            mainline_history = _mainline_history(objects, head, mainline_info['commits'])
            live_main = next((item['commit'] for item in live_refs if item['name'] == 'origin/main'), None)
            remote_records = _committed_records(objects, live_main) if live_main and live_main != head else {}
            records = _project_records(root, remote_records)
            handover_sources = [record for record, _ in records if record['path'].endswith('HANDOVER.md')]
            status_sources = [record for record, _ in records if record['path'].endswith('STATUS.md')]
            changed_handover = _choose_record(handover_sources)
            project_status = _choose_record(status_sources)
            linked_pr_numbers = [reference['number'] for task in snapshot['tasks'].values()
                                 for reference in task.get('pull_requests') or ()
                                 if pull_request_data.get('repository') and
                                 reference['repository'].casefold() == pull_request_data['repository'].casefold()]
            candidate_tasks = {task_id: task for task_id, task in snapshot['tasks'].items()
                               if task.get('pull_requests') is None and
                               isinstance(task.get('implementation_commit'), str) and
                               SHA.fullmatch(task['implementation_commit'])}
            candidate_commits = sorted({task['implementation_commit'] for task in candidate_tasks.values()})
            if pull_request_data.get('status') == 'AVAILABLE' and candidate_commits:
                candidate_lookup, candidate_request_count = _commit_pull_requests(
                    pull_request_data.get('repository'), candidate_commits)
            elif remote:
                candidate_lookup = {commit: dict(status='UNKNOWN', pull_request_numbers=[],
                                                  reason='LIVE_PR_QUERY_UNAVAILABLE_OR_NOT_REQUESTED')
                                    for commit in candidate_commits}
                candidate_request_count = 0
            else:
                candidate_lookup, candidate_request_count = {}, 0
            checkpoint = snapshot.get('checkpoint')
            checkpoint_pr_numbers = (set(int(value) for value in re.findall(
                r'(?i)PR\s*#(\d+)', checkpoint.get('next_action', ''))) if checkpoint else set())
            checkpoint_task = (snapshot.get('tasks', {}).get(checkpoint.get('current_task'), {})
                               if isinstance(checkpoint, dict) and isinstance(snapshot.get('tasks'), dict)
                               else {})
            checkpoint_refs = checkpoint_task.get('pull_requests') if isinstance(checkpoint_task, dict) else None
            checkpoint_repo = pull_request_data.get('repository')
            checkpoint_pr_numbers.update(
                reference['number'] for reference in checkpoint_refs or () if isinstance(reference, dict) and
                isinstance(reference.get('repository'), str) and
                reference['repository'].casefold() == (checkpoint_repo or '').casefold() and
                isinstance(reference.get('number'), int) and not isinstance(reference.get('number'), bool)
            )
            checkpoint_inferred_numbers = set()
            checkpoint_inference_status = None
            checkpoint_sha = checkpoint.get('head_commit') if isinstance(checkpoint, dict) else None
            if (remote and not checkpoint_pr_numbers and isinstance(checkpoint_sha, str) and
                    SHA.fullmatch(checkpoint_sha) and pull_request_data.get('status') == 'AVAILABLE'):
                checkpoint_lookup, checkpoint_lookup_requests = _commit_pull_requests(
                    checkpoint_repo, [checkpoint_sha])
                candidate_request_count += checkpoint_lookup_requests
                checkpoint_lookup = checkpoint_lookup.get(checkpoint_sha, {'status': 'UNKNOWN'})
                checkpoint_inference_status = checkpoint_lookup.get('status')
                if checkpoint_inference_status == 'AVAILABLE':
                    checkpoint_inferred_numbers = set(checkpoint_lookup.get('pull_request_numbers', ()))
            candidate_numbers = [number for item in candidate_lookup.values()
                                 for number in item.get('pull_request_numbers', [])]
            histories = _pr_history(pull_request_data,
                                    list(pr_numbers) + linked_pr_numbers + sorted(checkpoint_pr_numbers) +
                                    candidate_numbers + sorted(checkpoint_inferred_numbers))
            handover_consistency = _handover_consistency(root, changed_handover, branches, comparison_refs,
                                                         pull_request_data['items'], objects=objects, histories=histories)
            task_pr_reconciliation = _task_pr_reconciliation(
                snapshot, pull_request_data, histories, objects, live_refs)
            with _candidate_pr_objects(root, objects, pull_request_data, histories,
                                       [(number, task['implementation_commit'])
                                        for number in candidate_numbers for task in candidate_tasks.values()
                                        if task['implementation_commit'] in histories.get(number, {}).get('commit_shas', ())]) as candidate_objects:
                task_pr_candidates = _task_pr_candidates(snapshot, pull_request_data, histories,
                                                         candidate_lookup, candidate_objects, live_refs,
                                                         requested=bool(remote))
            task_pr_candidates['metrics']['commit_to_pr_http_response_count'] = candidate_request_count
            task_pr_candidates['metrics']['pr_listing_query_command_count'] = pull_request_data.get(
                'query_command_count', 0)
            task_pr_candidates['metrics']['pr_commit_history_query_command_count'] = sum(
                value.get('query_command_count', 0) for value in histories.values())
            test_integration = _test_integration_relationship(
                snapshot, test_evidence, histories, task_pr_reconciliation, objects)
            with _checkpoint_pr_objects(root, objects, pull_request_data, histories, checkpoint, snapshot,
                                        checkpoint_inferred_numbers) as checkpoint_objects:
                checkpoint_consistency = _checkpoint_pr_consistency(
                    checkpoint, ledger['revision'] if ledger else None, snapshot,
                    pull_request_data, histories,
                    mainline_info['commits'], objects=checkpoint_objects,
                    inferred_numbers=checkpoint_inferred_numbers,
                    inference_status=checkpoint_inference_status, live_mainline_sha=live_main)
            for item in test_evidence:
                item['test_integration'] = test_integration[item['test_id']]
            archive = _recover_archive(objects, evidence_commit or live_main or head, evidence_paths,
                                       pull_request_data['items'], histories)
            task_recovery = _local_task_recovery(snapshot, task_verification, test_evidence)
            revalidated_tasks = {task_id for task_id, item in task_recovery.items()
                                 if item.get('input_applicability') == 'REVALIDATED_BY_CURRENT_REQUIRED_TESTS'
                                 and item.get('local_status') == 'LOCAL_EVIDENCE_CLEAR'}
            stale = [task_id for task_id in stale if task_id not in revalidated_tasks]
            point = snapshot['checkpoint']
            blocked = bool(issues or stale or unknown_tasks or stale_tests or unknown_tests or unresolved_tests or
                           point is None or (point and point['blockers']))
            no_ledger = ledger is None and progress_info['status'] == 'NOT_INITIALIZED'
            worktree_paths = {item.get('path') for item in worktrees}
            integrated = {'MAINLINE', 'IN_KNOWN_MAINLINE_REF', 'MERGED_PULL_REQUEST',
                          'PATCH_EQUIVALENT_TO_KNOWN_MAINLINE', 'TREE_EQUIVALENT_TO_KNOWN_MAINLINE'}
            dirty_branches = {item['branch'] for item in worktrees if item.get('status') == 'DIRTY'}
            development_candidates = [
                item for item in branches
                if item['name'] in dirty_branches or
                (item['name'] not in mainline_info['compared'] and item['integration_state'] not in integrated)
            ]
            claims = _historical_pr_conflicts(records, (changed_handover, project_status), pull_request_data['items'])
            handover_consistency['historical_conflicts'] = [item for item in claims if item['historical']]
            handover_consistency['conflicts'].extend(item for item in claims if not item['historical'])
            stale_current_summaries, active_pr_conflicts, unknown_current_prs = _active_summary_pr_status(
                (changed_handover, project_status), pull_request_data['items'], mainline_info['commits'],
                objects=objects, query_status=pull_request_data['status'],
                prs_truncated=pull_request_data.get('truncated', False),
            )
            stale_current_summaries.extend(_summary_predates_merged_prs(
                root, (changed_handover, project_status), pull_request_data['items'], mainline_info['commits'],
                dirty_paths, objects=objects, head=head,
            ))
            handover_consistency['stale_current_summaries'] = stale_current_summaries
            handover_consistency['unknown_current_pr_states'] = unknown_current_prs
            handover_consistency['conflicts'].extend(active_pr_conflicts)
            checkpoint_mainline = _checkpoint_mainline_status(objects, checkpoint, live_main)
            mainline_advancements = []
            for selected in (changed_handover, project_status):
                if not selected:
                    continue
                recorded_main = re.search(r'(?<![A-Za-z])origin/main(?![A-Za-z/])[^\n0-9a-f]{0,12}([0-9a-f]{40})\b', selected['excerpt'])
                if recorded_main:
                    impact = (_mainline_impact(objects, recorded_main[1], live_main, snapshot, dirty_paths,
                                               ledger.get('project_id') if ledger else None)
                              if live_main else dict(status='MAINLINE_IMPACT_UNKNOWN',
                                                     reason='LIVE_MAIN_REF_UNAVAILABLE',
                                                     recorded=recorded_main[1], observed=None,
                                                     changed_paths=[], task_impacts={}))
                    impact['path'] = selected['path']
                    mainline_advancements.append(impact)
                    if impact['status'] in ('MAINLINE_ADVANCED_AFFECTED', 'MAINLINE_HISTORY_DIVERGED',
                                            'MAINLINE_IMPACT_UNKNOWN'):
                        handover_consistency['conflicts'].append(dict(
                            kind=impact['status'], path=selected['path'], recorded=recorded_main[1],
                            observed=live_main, value=dict(recorded=recorded_main[1], observed=live_main,
                                                          status=impact['status']),
                            task_impacts=impact.get('task_impacts', {}),
                            reason=impact.get('reason'),
                        ))
                    for task_id, task_impact in impact.get('task_impacts', {}).items():
                        if task_impact['status'] == 'MAINLINE_ADVANCED_AFFECTED':
                            blocker = 'MAINLINE_VERIFICATION_INPUT_CHANGED'
                            if blocker not in task_recovery[task_id]['blockers']:
                                task_recovery[task_id]['blockers'].append(blocker)
                                task_recovery[task_id]['local_status'] = 'LOCAL_EVIDENCE_UNRESOLVED'
                        elif task_impact['status'] == 'MAINLINE_IMPACT_UNKNOWN':
                            blocker = 'MAINLINE_IMPACT_UNKNOWN'
                            if blocker not in task_recovery[task_id]['blockers']:
                                task_recovery[task_id]['blockers'].append(blocker)
                                task_recovery[task_id]['local_status'] = 'LOCAL_EVIDENCE_UNRESOLVED'
            if handover_consistency['conflicts']:
                handover_consistency['status'] = 'DISCREPANCIES_NEED_REVIEW'
            elif stale_current_summaries:
                handover_consistency['status'] = 'STALE_CURRENT_SUMMARY_RECONCILED'
            ambiguous = bool((handover_sources and not changed_handover) or (status_sources and not project_status))
            if unknown_current_prs and not handover_consistency['conflicts'] and not stale_current_summaries:
                handover_consistency['status'] = 'CURRENT_RECORD_UNKNOWN'
            if ambiguous and not handover_consistency['conflicts']:
                handover_consistency['status'] = 'CURRENT_RECORD_UNKNOWN'
        refs_unverified = bool(remote) and (
            ref_query['status'] != 'AVAILABLE' or
            any(item['object_status'] != 'AVAILABLE' for item in ref_query['remotes'])
        )
        requested_pr_unknown = any(value['status'] != 'AVAILABLE' for value in histories.values())
        task_pr_blocking = any(diagnostic in {
            'PR_MERGED_TASK_NOT_DONE', 'PR_MERGED_NOT_IN_MAINLINE', 'PR_HEAD_MISMATCH',
            'PR_STATE_UNKNOWN', 'PR_REFERENCE_INVALID'
        } for entries in task_pr_reconciliation.values() for item in entries
          for diagnostic in item['diagnostics'])
        blocked = (blocked or ambiguous or refs_unverified or requested_pr_unknown or task_pr_blocking or
                   bool(handover_consistency['conflicts']) or bool(unknown_current_prs))
        status = 'RECOVERY_INFO_ONLY' if no_ledger else ('NEEDS_REVALIDATION' if blocked else 'RECOVERED')
        authorization_refs = [{'change_id': ident, 'status': value['status'], 'source_ref': value['source_ref'],
                               'authenticated': False} for ident, value in snapshot['changes'].items()]
        local_fetch = _fetch_info(root)
        acceptance_refs = [path for path in ('ACCEPTANCE.md', 'docs/acceptance/README.md', 'PROJECT_STATUS.md', '.maef/STATUS.md')
                           if _path_exists(root, path)]
        warnings = []
        if not pull_request_data['requested']:
            warnings.append('PR state was not queried; local remote-tracking refs are a cached snapshot.')
        elif pull_request_data['status'] != 'AVAILABLE':
            warnings.append('Remote PR state is unknown because the requested query was unavailable.')
        if ref_query['status'] in ('PARTIAL', 'UNKNOWN'):
            warnings.append('Live remote refs are unknown for one or more remotes; cached refs can be stale.')
        if any(item['object_status'] == 'UNKNOWN' and item['status'] == 'AVAILABLE' for item in ref_query['remotes']):
            warnings.append('Some advertised branch history is unavailable locally; integration may be unknown.')
        if pull_request_data.get('truncated'):
            warnings.append('The GitHub PR list reached its limit; branches without an exact matching PR remain integration-unknown.')
        warnings.append('Branches and worktrees on other devices cannot be discovered from this repository.')
        warnings.append('Formal acceptance is project-specific and is not inferred from commits, tests, sync, or ledger status.')
        if checkpoint_mainline.get('status') in ('BEHIND_MAINLINE', 'DIVERGED'):
            warnings.append('The saved Progress checkpoint does not match the live mainline; inspect checkpoint_mainline and reconcile the existing checkpoint during the next normal authorized record update. No task or acceptance state is changed automatically.')
        if stale_current_summaries:
            warnings.append('A current summary still points to an already integrated PR; use the verified PR/mainline facts and reconcile the existing summary during the next normal record update, without creating a merge-only PR.')
        if unknown_current_prs:
            warnings.append('One or more PR states explicitly referenced by the current summary could not be verified live; keep them UNKNOWN until a live query succeeds.')
        exit_code = 0 if no_ledger else (2 if progress_info['status'] == 'UNREADABLE' else (1 if blocked else 0))
        return dict(status=status, exit_code=exit_code,
                    revision=ledger['revision'] if ledger else None, current_head=head, current_branch=current_branch,
                    schema_version=ledger['schema_version'] if ledger else None,
                    task_revisions=_task_revisions(root, ledger) if ledger else {},
                    repository_root=str(root), checkpoint=point,
                    task_stages={k: v['stage'] for k, v in snapshot['tasks'].items()},
                    task_verification=task_verification, unknown_tasks=unknown_tasks,
                    task_recovery=task_recovery,
                    task_pr_reconciliation=task_pr_reconciliation,
                    task_pr_candidates=task_pr_candidates,
                    test_integration=test_integration,
                    checkpoint_consistency=checkpoint_consistency,
                    checkpoint_mainline=checkpoint_mainline,
                    mainline_advancements=mainline_advancements,
                    test_results={k: v['result'] for k, v in snapshot['tests'].items()},
                    test_evidence=test_evidence, historical_evidence=archive, stale_tests=stale_tests,
                    unknown_tests=unknown_tests, failed_tests=failed_tests, unresolved_tests=unresolved_tests,
                    stale_tasks=sorted(stale), dirty_paths=dirty_paths, issues=issues,
                    progress_ledger=progress_info,
                    actual_development=dict(current_branch=current_branch, head=head, dirty_paths=dirty_paths,
                                            worktrees=worktrees, candidate_branches=[item['name'] for item in development_candidates],
                                            local_branch_count=sum(not item.get('remote_tracking') for item in branches),
                                            worktree_paths=sorted(worktree_paths)),
                    remote_sync=dict(query_status=pull_request_data['status'], live_remote_refs_checked=any(item['status'] == 'AVAILABLE' for item in ref_query['remotes']),
                                     ref_query=ref_query, live_refs=live_refs,
                                     other_device_results='UNKNOWN',
                                     pull_requests=pull_request_data['items'],
                                     pull_request_query=pull_request_data, pr_commit_history=histories, tracking_refs=remote_refs,
                                     task_pr_candidate_metrics=task_pr_candidates.get('metrics', {}),
                                     local_fetch=local_fetch,
                                     branch_sync=[{key: item.get(key) for key in ('name', 'upstream', 'sync_state',
                                                                                 'ahead_of_cached_upstream', 'behind_cached_upstream',
                                                                                 'commits_not_in_known_remote_refs',
                                                                                 'commits_not_in_compared_live_refs')}
                                                  for item in branches]),
                    mainline_integration=dict(references=mainline_info, branches=branches,
                                              commits_since_current_head=mainline_history,
                                              reference_freshness='See remote_sync.ref_query and tracking_refs; comparisons use recorded commit IDs.'),
                    handover=dict(latest=changed_handover, sources=handover_sources,
                                  project_status=project_status, project_status_sources=status_sources,
                                  consistency=handover_consistency,
                                  authorization_refs=authorization_refs, formal_acceptance_references=acceptance_refs,
                                  selection_note='Verify conflicting or ambiguous records against Git and project authorities before acting.'),
                    actual_development_progress=development_candidates,
                    formal_acceptance=dict(status='UNKNOWN_NOT_INFERRED', references=acceptance_refs),
                    warnings=warnings,
                    execution_candidates=sorted(task_id for task_id, item in task_recovery.items()
                                                if item.get('execution_candidate')),
                    revalidation_required=blocked or no_ledger, ready_to_resume=not blocked and not no_ledger,
                    next_action=point['next_action'] if point else None, notice=NOTICE)
    except (OSError, ValueError, TypeError, KeyError, RecursionError, subprocess.SubprocessError) as exc:
        return _error(exc)
