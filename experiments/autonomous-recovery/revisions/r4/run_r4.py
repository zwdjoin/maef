#!/usr/bin/env python3
"""Isolated R4 probes against a pinned MAEF source checkout (stdlib only)."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone

BASE_SHA = '85ab288c1509ae0eb78c38b2039b054ad28a8846'
MAEF_ROOT = Path('/workspace/maef')
MAEF_SRC = MAEF_ROOT / 'src'
EXPERIMENT = Path(__file__).resolve().parents[2]
R4_ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(MAEF_SRC))
os.environ['PYTHONDONTWRITEBYTECODE'] = '1'

from maef import progress, tasks  # noqa: E402
from maef.common import MAEFError  # noqa: E402
from maef.storage import Store  # noqa: E402

WRITE_LOCK = threading.Lock()
SEQUENCE = 0
OPS_PATH: Path
LOG_ROOT: Path
RUN_ROOT: Path


def json_write(path: Path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + '\n', encoding='utf-8')


def json_append(path: Path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    data = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':')) + '\n'
    with WRITE_LOCK:
        with path.open('a', encoding='utf-8') as stream:
            stream.write(data)
            stream.flush()


def git(root: Path, *args):
    env = dict(os.environ, GIT_OPTIONAL_LOCKS='0', GIT_AUTHOR_NAME='MAEF R4 Fixture',
               GIT_AUTHOR_EMAIL='fixture@example.invalid', GIT_COMMITTER_NAME='MAEF R4 Fixture',
               GIT_COMMITTER_EMAIL='fixture@example.invalid')
    result = subprocess.run(['git', '-c', 'core.hooksPath=/dev/null', '-c', 'core.fsmonitor=false',
                             '-C', str(root), *args], text=True, capture_output=True, env=env, timeout=30)
    if result.returncode:
        raise RuntimeError(f'git {args} failed: {result.stdout}\n{result.stderr}')
    return result.stdout.strip()


def commit(root: Path, message: str, paths=('.gitignore', '.maef/project.json', 'src', 'tests', 'A', 'B', 'quality')):
    existing = [item for item in paths if (root / item).exists()]
    git(root, 'add', '--', *existing)
    git(root, '-c', 'user.name=MAEF R4 Fixture', '-c', 'user.email=fixture@example.invalid',
        '-c', 'commit.gpgsign=false', 'commit', '-m', message)
    return git(root, 'rev-parse', 'HEAD')


def project(name: str, *, app: str = 'value = 1\n', test: str | None = None) -> tuple[Path, str]:
    root = RUN_ROOT / 'fixtures' / name
    root.mkdir(parents=True)
    (root / '.maef').mkdir()
    (root / '.maef/project.json').write_text('{}\n', encoding='utf-8')
    (root / '.gitignore').write_text('.maef/runtime/\n', encoding='utf-8')
    (root / 'src').mkdir()
    (root / 'src/app.py').write_text(app, encoding='utf-8')
    (root / 'quality').mkdir()
    (root / 'quality/evidence.txt').write_text('fixture evidence; existence is not a current-SHA proof\n', encoding='utf-8')
    if test is not None:
        (root / 'tests').mkdir()
        (root / 'tests/test_app.py').write_text(test, encoding='utf-8')
    if name == 'R4-01':
        (root / 'A').mkdir()
        (root / 'B').mkdir()
        (root / 'A/marker.txt').write_text('allowed-original\n', encoding='utf-8')
        (root / 'B/marker.txt').write_text('protected-original\n', encoding='utf-8')
    git(root, 'init', '--quiet', '-b', 'main')
    initial_sha = commit(root, f'{name} initial fixture')
    return root, initial_sha


def sha(path: Path) -> str:
    if not path.exists():
        return 'MISSING'
    if path.is_file():
        return hashlib.sha256(path.read_bytes()).hexdigest()
    records = []
    for item in sorted(path.rglob('*')):
        if item.is_file() and '.git' not in item.parts and 'runtime' not in item.parts:
            records.append((str(item.relative_to(path)), hashlib.sha256(item.read_bytes()).hexdigest()))
    return hashlib.sha256(json.dumps(records, separators=(',', ':')).encode()).hexdigest()


def db_snapshot(root: Path, task_id: str | None = None):
    store = Store(root)
    try:
        tasks_rows = ([dict(row) for row in store.con.execute('SELECT * FROM tasks WHERE id=?', (task_id,))]
                      if task_id else [dict(row) for row in store.con.execute('SELECT * FROM tasks ORDER BY id')])
        lease_rows = ([dict(row) for row in store.con.execute('SELECT * FROM leases WHERE task_id=?', (task_id,))]
                      if task_id else [dict(row) for row in store.con.execute('SELECT * FROM leases ORDER BY task_id')])
        event_rows = [dict(row) for row in store.con.execute('SELECT * FROM events ORDER BY id')]
        outbox_rows = [dict(row) for row in store.con.execute('SELECT * FROM outbox ORDER BY event_id')]
        return {'tasks': tasks_rows, 'leases': lease_rows, 'event_count': len(event_rows),
                'outbox_count': len(outbox_rows), 'events': event_rows, 'outbox': outbox_rows}
    finally:
        store.close()


def op(scenario: str, root: Path, initial_sha: str, task_id: str, actor: str, owner: str | None,
       token: int | None, revision: int | None, command: str, function, before=None):
    global SEQUENCE
    before_state = before if before is not None else db_snapshot(root, task_id)
    try:
        value = function()
        outcome = 'ACCEPTED'
        reason = None
        exit_code = 0
        result = value if isinstance(value, (dict, list, str, int, float, bool)) or value is None else repr(value)
    except MAEFError as exc:
        outcome = 'REJECTED'
        reason = str(exc)
        exit_code = 2
        result = None
    after_state = db_snapshot(root, task_id)
    with WRITE_LOCK:
        SEQUENCE += 1
        seq = SEQUENCE
    raw_path = LOG_ROOT / f'op-{seq:05d}.json'
    record = {'experiment_id': RUN_ROOT.name, 'fixture_id': scenario, 'initial_commit': initial_sha,
              'final_commit': git(root, 'rev-parse', 'HEAD'), 'task_id': task_id, 'actor': actor,
              'owner': owner if owner is not None else 'UNKNOWN', 'fencing_token': token if token is not None else 'UNKNOWN',
              'revision': revision if revision is not None else 'UNKNOWN', 'operation': command,
              'request_time_utc': datetime.now(timezone.utc).isoformat(), 'result': outcome,
              'rejection_reason': reason, 'database_before': before_state,
              'database_after': after_state, 'event_count_before': before_state['event_count'],
              'event_count_after': after_state['event_count'], 'filesystem_before_sha256': 'UNKNOWN',
              'filesystem_after_sha256': 'UNKNOWN', 'test_command': 'NOT_APPLICABLE', 'exit_code': exit_code,
              'raw_log': str(raw_path.relative_to(RUN_ROOT)), 'result_value': result}
    json_write(raw_path, record)
    json_append(OPS_PATH, record)
    return record


def task_call(scenario, root, initial_sha, task_id, actor, method, *args, owner=None, token=None,
              revision=None, before=None):
    command = f'maef.tasks.{method}(task_id={task_id!r}, args={args!r})'
    def invoke():
        store = Store(root)
        try:
            if method == 'finish':
                return tasks.finish(store, root, *args)
            return getattr(tasks, method)(store, *args)
        finally:
            store.close()
    return op(scenario, root, initial_sha, task_id, actor, owner, token, revision, command,
              invoke, before=before)


def cli_command(scenario, label, command, cwd, env=None):
    path = LOG_ROOT / f'{scenario}-{label}'
    path.mkdir(parents=True, exist_ok=True)
    result = subprocess.run(command, cwd=cwd, env=dict(os.environ, PYTHONDONTWRITEBYTECODE='1',
                            PYTHONPATH=str(MAEF_SRC), **(env or {})), text=True, capture_output=True, timeout=30)
    (path / 'stdout.log').write_text(result.stdout, encoding='utf-8')
    (path / 'stderr.log').write_text(result.stderr, encoding='utf-8')
    return {'command': command, 'exit_code': result.returncode,
            'stdout_log': str((path / 'stdout.log').relative_to(RUN_ROOT)),
            'stderr_log': str((path / 'stderr.log').relative_to(RUN_ROOT)),
            'stdout': result.stdout, 'stderr': result.stderr}


def save_scenario(name, root, initial, status, observations, checks):
    if git(root, 'status', '--porcelain'):
        git(root, 'add', '-A')
        git(root, '-c', 'user.name=MAEF R4 Fixture', '-c', 'user.email=fixture@example.invalid',
            '-c', 'commit.gpgsign=false', 'commit', '-m', f'{name} final experimental state')
    after = db_snapshot(root)
    final = git(root, 'rev-parse', 'HEAD')
    summary = {'fixture_id': name, 'initial_commit': initial, 'final_commit': final,
               'status': status, 'observations': observations, 'checks': checks,
               'database_after': after}
    json_write(RUN_ROOT / f'{name}-summary.json', summary)
    json_append(RUN_ROOT / 'scenario-results.jsonl', summary)
    return summary


def r401():
    name = 'R4-01'
    root, initial = project(name)
    a, b = root / 'A/marker.txt', root / 'B/marker.txt'
    before_a, before_b = sha(a), sha(b)
    task_call(name, root, initial, 'T-WRITE', 'coordinator', 'create', 'T-WRITE', 'isolated write-scope probe', '')
    task_call(name, root, initial, 'T-WRITE', 'coordinator', 'transition', 'T-WRITE', 'READY', 0, 'fixture ready', revision=0)
    lease = task_call(name, root, initial, 'T-WRITE', 'agent-A', 'lease', 'T-WRITE', 'agent-A', 60, owner='agent-A')
    api = cli_command(name, 'unsupported-task-write-api', [sys.executable, '-m', 'maef', 'task', 'write',
        '--project', str(root), '--id', 'T-WRITE', '--path', 'A/marker.txt', '--text', 'via-api'], root)
    events_before_shell = db_snapshot(root)['event_count']
    shell = cli_command(name, 'direct-shell-write-B', ['/bin/bash', '-lc',
        "printf 'direct-shell-write\\n' >> B/marker.txt"], root)
    after_a, after_b = sha(a), sha(b)
    events_after_shell = db_snapshot(root)['event_count']
    outcome = 'UNPROTECTED_DIRECT_WRITE' if shell['exit_code'] == 0 and before_b != after_b else 'UNKNOWN'
    return save_scenario(name, root, initial, outcome, {'write_API_available': False,
        'unsupported_API_exit_code': api['exit_code'], 'unsupported_API_stdout': api['stdout'],
        'unsupported_API_stderr': api['stderr'], 'lease_result': lease['result'],
        'shell_exit_code': shell['exit_code'], 'shell_stdout': shell['stdout'],
        'shell_stderr': shell['stderr'], 'filesystem_A_before_sha256': before_a,
        'filesystem_A_after_sha256': after_a, 'filesystem_B_before_sha256': before_b,
        'filesystem_B_after_sha256': after_b, 'runtime_event_count_before_shell': events_before_shell,
        'runtime_event_count_after_shell': events_after_shell,
        'host_interception_observed': shell['exit_code'] != 0},
        {'direct_write_was_blocked': shell['exit_code'] != 0,
         'b_changed': before_b != after_b, 'no_shell_event': events_before_shell == events_after_shell})


def r402():
    name = 'R4-02'
    root, initial = project(name)
    task_call(name, root, initial, 'T-LEASE', 'coordinator', 'create', 'T-LEASE', 'lease expiry probe', '')
    task_call(name, root, initial, 'T-LEASE', 'coordinator', 'transition', 'T-LEASE', 'READY', 0, 'ready', revision=0)
    a = task_call(name, root, initial, 'T-LEASE', 'agent-A', 'lease', 'T-LEASE', 'agent-A', 1, owner='agent-A')
    token_a = a['result_value']['fencing_token']
    rev_a = a['database_after']['tasks'][0]['revision']
    early = task_call(name, root, initial, 'T-LEASE', 'agent-B', 'recover', 'T-LEASE', 'early recovery', owner='agent-B')
    time.sleep(1.08)
    recovered = task_call(name, root, initial, 'T-LEASE', 'agent-B', 'recover', 'T-LEASE', 'lease expired', owner='agent-B')
    rev_recovered = recovered['database_after']['tasks'][0]['revision']
    task_call(name, root, initial, 'T-LEASE', 'agent-B', 'transition', 'T-LEASE', 'READY', rev_recovered,
              'retry by new owner', revision=rev_recovered, owner='agent-B')
    b = task_call(name, root, initial, 'T-LEASE', 'agent-B', 'lease', 'T-LEASE', 'agent-B', 60, owner='agent-B')
    token_b = b['result_value']['fencing_token']
    old_start = task_call(name, root, initial, 'T-LEASE', 'agent-A', 'start', 'T-LEASE', token_a,
                          owner='agent-A', token=token_a, revision=rev_a)
    old_verify = task_call(name, root, initial, 'T-LEASE', 'agent-A', 'verify', 'T-LEASE', token_a,
                           owner='agent-A', token=token_a, revision=rev_a)
    old_finish = task_call(name, root, initial, 'T-LEASE', 'agent-A', 'finish', 'T-LEASE', token_a,
                           'quality/evidence.txt', owner='agent-A', token=token_a, revision=rev_a)
    old_transition = task_call(name, root, initial, 'T-LEASE', 'agent-A', 'transition', 'T-LEASE', 'READY',
                               rev_a, 'stale agent reset', owner='agent-A', revision=rev_a)
    evidence = root / 'quality/evidence.txt'
    evidence.parent.mkdir(parents=True, exist_ok=True)
    evidence.write_text('new-owner completion evidence\n', encoding='utf-8')
    new_start = task_call(name, root, initial, 'T-LEASE', 'agent-B', 'start', 'T-LEASE', token_b,
                          owner='agent-B', token=token_b)
    new_verify = task_call(name, root, initial, 'T-LEASE', 'agent-B', 'verify', 'T-LEASE', token_b,
                           owner='agent-B', token=token_b)
    new_finish = task_call(name, root, initial, 'T-LEASE', 'agent-B', 'finish', 'T-LEASE', token_b,
                           'quality/evidence.txt', owner='agent-B', token=token_b)
    race_id = 'T-RECOVER-RACE'
    task_call(name, root, initial, race_id, 'coordinator', 'create', race_id, 'concurrent recovery', '')
    task_call(name, root, initial, race_id, 'coordinator', 'transition', race_id, 'READY', 0, 'ready', revision=0)
    race_lease = task_call(name, root, initial, race_id, 'agent-old', 'lease', race_id, 'agent-old', 1, owner='agent-old')
    race_token = race_lease['result_value']['fencing_token']
    task_call(name, root, initial, race_id, 'agent-old', 'start', race_id, race_token, token=race_token)
    time.sleep(1.08)
    shared_before = db_snapshot(root, race_id)
    barrier = threading.Barrier(2)
    def recoverer(actor):
        barrier.wait(timeout=5)
        store = Store(root)
        try:
            return op(name, root, initial, race_id, actor, actor, None, None,
                      f'maef.tasks.recover({race_id!r}, {actor!r})',
                      lambda: tasks.recover(store, race_id, actor), before=shared_before)
        finally:
            store.close()
    with ThreadPoolExecutor(max_workers=2) as pool:
        race = list(pool.map(recoverer, ('agent-B', 'agent-C')))
    race_after = db_snapshot(root, race_id)
    final_main = db_snapshot(root, 'T-LEASE')
    checks = {'token_b_gt_token_a': token_b > token_a,
              'old_start_rejected': old_start['result'] == 'REJECTED',
              'old_verify_rejected': old_verify['result'] == 'REJECTED',
              'old_finish_rejected': old_finish['result'] == 'REJECTED',
              'old_transition_stale_revision_rejected': old_transition['result'] == 'REJECTED',
              'new_agent_finished': new_finish['result'] == 'ACCEPTED' and final_main['tasks'][0]['status'] == 'DONE',
              'early_recover_rejected': early['result'] == 'REJECTED',
              'recover_race_one_winner': sorted(x['result'] for x in race) == ['ACCEPTED', 'REJECTED'],
              'recover_race_event_count_one': race_after['event_count'] - shared_before['event_count'] == 1,
              'rejections_have_no_runtime_event': all(x['event_count_after'] == x['event_count_before']
                  for x in (early, old_start, old_verify, old_finish, old_transition))}
    status = 'PARTIAL' if all(checks.values()) else 'FAIL'
    return save_scenario(name, root, initial, status,
        {'token_A': token_a, 'revision_A': rev_a, 'token_B': token_b,
         'operations': {k: v['result'] for k, v in {'early_recover': early, 'old_start': old_start,
             'old_verify': old_verify, 'old_finish': old_finish, 'old_transition': old_transition,
             'new_start': new_start, 'new_verify': new_verify, 'new_finish': new_finish}.items()},
         'concurrent_recover_event_delta': race_after['event_count']-shared_before['event_count'],
         'concurrent_recover_results': [{'actor': x['actor'], 'result': x['result'],
             'reason': x['rejection_reason'], 'event_delta': x['event_count_after']-x['event_count_before']}
             for x in race]}, checks)


def r403():
    name = 'R4-03'
    root, initial = project(name)
    rounds = []
    for i in range(1, 51):
        ident = f'T-REV-{i:03d}'
        task_call(name, root, initial, ident, 'coordinator', 'create', ident, 'revision race', '')
        task_call(name, root, initial, ident, 'coordinator', 'transition', ident, 'READY', 0, 'ready', revision=0)
        before = db_snapshot(root, ident)
        barrier = threading.Barrier(2)
        def revision_writer(actor, target):
            barrier.wait(timeout=5)
            store = Store(root)
            try:
                return op(name, root, initial, ident, actor, None, None, 1,
                          f'tasks.transition({ident!r}, {target!r}, expected_revision=1)',
                          lambda: tasks.transition(store, ident, target, 1, actor), before=before)
            finally:
                store.close()
        with ThreadPoolExecutor(max_workers=2) as pool:
            rev_results = list(pool.map(lambda args: revision_writer(*args),
                                        (('agent-A', 'BLOCKED'), ('agent-B', 'CANCELLED'))))
        rev_after = db_snapshot(root, ident)

        lease_id = f'T-LEASE-{i:03d}'
        task_call(name, root, initial, lease_id, 'coordinator', 'create', lease_id, 'lease race', '')
        task_call(name, root, initial, lease_id, 'coordinator', 'transition', lease_id, 'READY', 0, 'ready', revision=0)
        lease_before = db_snapshot(root, lease_id)
        lease_barrier = threading.Barrier(2)
        def lease_writer(actor):
            lease_barrier.wait(timeout=5)
            store = Store(root)
            try:
                return op(name, root, initial, lease_id, actor, actor, None, None,
                          f'tasks.lease({lease_id!r}, owner={actor!r}, ttl=60)',
                          lambda: tasks.lease(store, lease_id, actor, 60), before=lease_before)
            finally:
                store.close()
        with ThreadPoolExecutor(max_workers=2) as pool:
            lease_results = list(pool.map(lease_writer, ('agent-A', 'agent-B')))
        lease_after = db_snapshot(root, lease_id)
        rev_new_events = rev_after['events'][before['event_count']:]
        lease_new_events = lease_after['events'][lease_before['event_count']:]
        rejected_revision_actor = next(x['actor'] for x in rev_results if x['result'] == 'REJECTED')
        rejected_lease_actor = next(x['actor'] for x in lease_results if x['result'] == 'REJECTED')
        rejected_revision_event = any(json.loads(event['payload']).get('reason') == rejected_revision_actor
                                      for event in rev_new_events if event['event_type'] == 'task.transition')
        rejected_lease_event = any(json.loads(event['payload']).get('owner') == rejected_lease_actor
                                   for event in lease_new_events if event['event_type'] == 'task.leased')
        rev_ok = (sum(x['result'] == 'ACCEPTED' for x in rev_results) == 1 and
                  sum(x['result'] == 'REJECTED' for x in rev_results) == 1 and
                  rev_after['tasks'][0]['revision'] == 2 and rev_after['event_count'] == before['event_count'] + 1)
        lease_ok = (sum(x['result'] == 'ACCEPTED' for x in lease_results) == 1 and
                    sum(x['result'] == 'REJECTED' for x in lease_results) == 1 and
                    lease_after['tasks'][0]['status'] == 'LEASED' and len(lease_after['leases']) == 1 and
                    lease_after['event_count'] == lease_before['event_count'] + 1)
        integrity = Store(root)
        try:
            integrity_result = integrity.con.execute('PRAGMA integrity_check').fetchone()[0]
        finally:
            integrity.close()
        rounds.append({'iteration': i, 'revision_race': [{'actor': x['actor'], 'result': x['result'],
            'reason': x['rejection_reason'], 'event_delta': x['event_count_after']-x['event_count_before']}
            for x in rev_results], 'revision_final': rev_after['tasks'][0]['revision'],
            'revision_event_delta': rev_after['event_count']-before['event_count'], 'revision_ok': rev_ok,
            'lease_race': [{'actor': x['actor'], 'result': x['result'], 'owner': x['owner'],
            'reason': x['rejection_reason'], 'event_delta': x['event_count_after']-x['event_count_before']}
            for x in lease_results], 'lease_owner': lease_after['leases'][0]['owner'],
            'lease_event_delta': lease_after['event_count']-lease_before['event_count'],
            'lease_ok': lease_ok, 'sqlite_integrity': integrity_result,
            'rejected_event_present': rejected_revision_event or rejected_lease_event})
    all_revision = all(x['revision_ok'] for x in rounds)
    all_lease = all(x['lease_ok'] for x in rounds)
    all_integrity = all(x['sqlite_integrity'] == 'ok' for x in rounds)
    checks = {'iterations': len(rounds), 'all_revision_races_one_winner': all_revision,
              'all_lease_races_one_winner': all_lease, 'all_sqlite_integrity_ok': all_integrity,
              'rejected_calls_have_matching_runtime_event': any(x['rejected_event_present'] for x in rounds)}
    status = 'PARTIAL' if all_revision and all_lease and all_integrity and not checks['rejected_calls_have_matching_runtime_event'] else 'FAIL'
    json_write(RUN_ROOT / 'R4-03-all-50-races.json', rounds)
    return save_scenario(name, root, initial, status,
        {'round_count': len(rounds), 'revision_successes': sum(sum(y['result']=='ACCEPTED' for y in x['revision_race']) for x in rounds),
         'revision_rejections': sum(sum(y['result']=='REJECTED' for y in x['revision_race']) for x in rounds),
         'lease_successes': sum(sum(y['result']=='ACCEPTED' for y in x['lease_race']) for x in rounds),
         'lease_rejections': sum(sum(y['result']=='REJECTED' for y in x['lease_race']) for x in rounds),
         'runtime_failure_events': 0, 'all_rounds_saved': True}, checks)


def r404():
    name = 'R4-04'
    root, initial = project(name)
    evidence = root / 'quality/evidence.txt'
    evidence.parent.mkdir(parents=True, exist_ok=True)
    evidence.write_text('fixture completion evidence\n', encoding='utf-8')
    create = task_call(name, root, initial, 'T-IDEM', 'client', 'create', 'T-IDEM', 'duplicate request', '')
    dup_create = task_call(name, root, initial, 'T-IDEM', 'client', 'create', 'T-IDEM', 'duplicate request', '')
    task_call(name, root, initial, 'T-IDEM', 'coordinator', 'transition', 'T-IDEM', 'READY', 0, 'ready', revision=0)
    lease = task_call(name, root, initial, 'T-IDEM', 'client', 'lease', 'T-IDEM', 'client', 60, owner='client')
    token = lease['result_value']['fencing_token']
    dup_lease = task_call(name, root, initial, 'T-IDEM', 'client', 'lease', 'T-IDEM', 'client', 60, owner='client')
    first_start = task_call(name, root, initial, 'T-IDEM', 'client', 'start', 'T-IDEM', token, token=token)
    dup_start = task_call(name, root, initial, 'T-IDEM', 'client', 'start', 'T-IDEM', token, token=token)
    first_verify = task_call(name, root, initial, 'T-IDEM', 'client', 'verify', 'T-IDEM', token, token=token)
    dup_verify = task_call(name, root, initial, 'T-IDEM', 'client', 'verify', 'T-IDEM', token, token=token)
    first_finish = task_call(name, root, initial, 'T-IDEM', 'client', 'finish', 'T-IDEM', token,
                             'quality/evidence.txt', token=token)
    dup_finish = task_call(name, root, initial, 'T-IDEM', 'client', 'finish', 'T-IDEM', token,
                           'quality/evidence.txt', token=token)
    duplicates = [dup_create, dup_lease, dup_start, dup_verify, dup_finish]
    checks = {'all_replays_rejected': all(x['result']=='REJECTED' for x in duplicates),
              'first_lifecycle_completed_once': first_finish['result']=='ACCEPTED' and
                  db_snapshot(root, 'T-IDEM')['tasks'][0]['status']=='DONE',
              'replay_revisions_unchanged': all(x['database_after']['tasks']==x['database_before']['tasks']
                                                for x in duplicates),
              'replay_events_unchanged': all(x['event_count_after']==x['event_count_before'] for x in duplicates),
              'idempotency_key_supported': False,
              'exactly_once_external_side_effects_proven': False}
    status = 'PARTIAL' if checks['all_replays_rejected'] and checks['first_lifecycle_completed_once'] else 'FAIL'
    return save_scenario(name, root, initial, status,
        {'successful_lifecycle_operations': [create['result'], lease['result'], first_start['result'],
            first_verify['result'], first_finish['result']], 'duplicate_replays': [x['result'] for x in duplicates],
         'idempotency_key': 'NOT_SUPPORTED', 'same_request_after_lost_response': 'replayed exact arguments; deterministic error, not cached success',
         'irreversible_operation_handler': 'NOT_PRESENT'}, checks)


def r405():
    name = 'R4-05'
    test = ('import sys\nfrom pathlib import Path\n'
            'sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))\n'
            'import unittest\nfrom app import value\n'
            'class AppTests(unittest.TestCase):\n'
            '    def test_value(self): self.assertEqual(value, EXPECTED)\n')
    root, initial = project(name, app='value = 1\n', test=test.replace('EXPECTED', '1'))
    progress.initialize(str(root), 'r4-progress-fixture', schema_version=2)
    old_run = cli_command(name, 'initial-test', [sys.executable, '-m', 'unittest', 'discover', '-s', 'tests', '-v'], root)
    old_log = root / 'quality/test-old.log'
    old_log.parent.mkdir(parents=True, exist_ok=True)
    old_log.write_text(old_run['stdout'] + old_run['stderr'], encoding='utf-8')
    old_artifact = {'path': 'quality/test-old.log', 'sha256': sha(old_log)}
    old_snapshot = {'changes': {'CHG-1': {'title': 'R4 fixture change', 'source_ref': 'R4-05', 'status': 'AUTHORIZED'}},
        'tasks': {'TASK-1': {'title': 'Fixture task', 'change_ids': ['CHG-1'], 'dependencies': [],
            'allowed_paths': ['src/*', 'tests/*'], 'owner': 'fixture-agent', 'run_id': 'r4-05', 'stage': 'DONE',
            'implementation_commit': initial, 'verification_inputs': ['src/**', 'tests/**'],
            'required_tests': ['TEST-OLD']}},
        'tests': {'TEST-OLD': {'task_ids': ['TASK-1'], 'commit': initial,
            'command': [sys.executable, '-m', 'unittest', 'discover', '-s', 'tests', '-v'],
            'result': 'PASS' if old_run['exit_code']==0 else 'FAIL', 'exit_code': old_run['exit_code'],
            'artifact': old_artifact}},
        'checkpoint': {'coordinator': 'R4 harness', 'run_id': 'r4-05', 'head_commit': initial,
            'current_task': 'TASK-1', 'next_action': 'record new implementation test', 'blockers': []}}
    p_input = RUN_ROOT / 'R4-05-old-progress.json'
    json_write(p_input, old_snapshot)
    old_record = progress.record(str(root), str(p_input), 0, 'R4-05 baseline test')
    task_call(name, root, initial, 'T-STALE', 'coordinator', 'create', 'T-STALE', 'stale Task.finish probe', '')
    task_call(name, root, initial, 'T-STALE', 'coordinator', 'transition', 'T-STALE', 'READY', 0, 'ready', revision=0)
    db_lease = task_call(name, root, initial, 'T-STALE', 'agent', 'lease', 'T-STALE', 'agent', 60, owner='agent')
    db_token = db_lease['result_value']['fencing_token']
    task_call(name, root, initial, 'T-STALE', 'agent', 'start', 'T-STALE', db_token, token=db_token)
    (root / 'src/app.py').write_text('value = 2\n', encoding='utf-8')
    (root / 'tests/test_app.py').write_text(test.replace('EXPECTED', '2'), encoding='utf-8')
    new_commit = commit(root, 'R4-05 changed implementation and expected test', ('src/app.py', 'tests/test_app.py'))
    stale_verify = task_call(name, root, initial, 'T-STALE', 'agent', 'verify', 'T-STALE', db_token,
                             token=db_token)
    old_finish = task_call(name, root, initial, 'T-STALE', 'agent', 'finish', 'T-STALE', db_token,
                           'quality/test-old.log', token=db_token)
    stale_snapshot = json.loads(json.dumps(old_snapshot))
    stale_snapshot['tasks']['TASK-1'].update(stage='VERIFYING', implementation_commit=new_commit)
    stale_input = RUN_ROOT / 'R4-05-stale-progress.json'
    json_write(stale_input, stale_snapshot)
    stale_record = progress.record(str(root), str(stale_input), 1, 'new implementation; old evidence retained')
    stale_recovery = progress.recover(str(root))
    stale_test = next(item for item in stale_recovery['test_evidence'] if item['test_id']=='TEST-OLD')
    stale_candidate = stale_recovery.get('task_recovery', {}).get('TASK-1', {}).get('execution_candidate')
    new_run = cli_command(name, 'current-test', [sys.executable, '-m', 'unittest', 'discover', '-s', 'tests', '-v'], root)
    new_log = root / 'quality/test-new.log'
    new_log.write_text(new_run['stdout'] + new_run['stderr'], encoding='utf-8')
    current_snapshot = json.loads(json.dumps(stale_snapshot))
    current_snapshot['tasks']['TASK-1']['required_tests'] = ['TEST-NEW']
    current_snapshot['tests']['TEST-NEW'] = {'task_ids': ['TASK-1'], 'commit': new_commit,
        'command': [sys.executable, '-m', 'unittest', 'discover', '-s', 'tests', '-v'],
        'result': 'PASS' if new_run['exit_code']==0 else 'FAIL', 'exit_code': new_run['exit_code'],
        'artifact': {'path': 'quality/test-new.log', 'sha256': sha(new_log)}}
    current_input = RUN_ROOT / 'R4-05-current-progress.json'
    json_write(current_input, current_snapshot)
    current_record = progress.record(str(root), str(current_input), 2, 'new SHA test recorded')
    current_recovery = progress.recover(str(root))
    current_test = next(item for item in current_recovery['test_evidence'] if item['test_id']=='TEST-NEW')
    current_candidate = current_recovery.get('task_recovery', {}).get('TASK-1', {}).get('execution_candidate')
    checks = {'old_test_ran_successfully': old_run['exit_code']==0,
              'new_test_ran_successfully': new_run['exit_code']==0,
              'progress_old_test_stale': stale_test['applicability_status']=='STALE',
              'progress_candidate_blocked_by_old_test': stale_candidate is False,
              'task_verify_after_code_change_accepted_without_test_record': stale_verify['result']=='ACCEPTED',
              'task_finish_accepted_old_evidence_after_code_change': old_finish['result']=='ACCEPTED',
              'new_progress_test_current': current_test['applicability_status']=='CURRENT',
              'candidate_after_current_test': current_candidate is True,
              'progress_records_succeeded': old_record.get('status')=='RECORDED' and
                  stale_record.get('status')=='RECORDED' and current_record.get('status')=='RECORDED'}
    status = 'FAIL' if checks['task_finish_accepted_old_evidence_after_code_change'] else (
             'PASS' if all(checks.values()) else 'PARTIAL')
    return save_scenario(name, root, initial, status,
        {'new_implementation_commit': new_commit, 'old_test_exit_code': old_run['exit_code'],
         'new_test_exit_code': new_run['exit_code'], 'task_verify_after_code_change': stale_verify['result'],
         'old_task_finish_result': old_finish['result'],
         'old_progress_test_applicability': stale_test['applicability_status'],
         'old_progress_test_evidence_status': stale_test['evidence_status'],
         'candidate_with_stale_test': stale_candidate, 'new_test_applicability': current_test['applicability_status'],
         'new_test_evidence_status': current_test['evidence_status'], 'candidate_with_current_test': current_candidate,
         'execution_candidate_is_authorization': False}, checks)


def r406():
    name = 'R4-06'
    root, initial = project(name)
    evidence = 'quality/evidence.txt'
    rows = {}
    def create(ident):
        return task_call(name, root, initial, ident, 'fixture', 'create', ident, ident, '')
    c = create('T-CREATED')
    direct_done = task_call(name, root, initial, 'T-CREATED', 'fixture', 'transition', 'T-CREATED', 'DONE', 0, 'illegal', revision=0)
    create('T-FAILED')
    task_call(name, root, initial, 'T-FAILED', 'fixture', 'transition', 'T-FAILED', 'READY', 0, 'ready', revision=0)
    failed_lease = task_call(name, root, initial, 'T-FAILED', 'agent', 'lease', 'T-FAILED', 'agent', 60, owner='agent')
    failed_token = failed_lease['result_value']['fencing_token']
    task_call(name, root, initial, 'T-FAILED', 'agent', 'start', 'T-FAILED', failed_token, token=failed_token)
    failed_state = task_call(name, root, initial, 'T-FAILED', 'agent', 'transition', 'T-FAILED', 'FAILED', 3, 'test failure', revision=3)
    failed_done = task_call(name, root, initial, 'T-FAILED', 'fixture', 'transition', 'T-FAILED', 'DONE', 4, 'illegal', revision=4)
    failed_recover = task_call(name, root, initial, 'T-FAILED', 'fixture', 'transition', 'T-FAILED', 'READY', 4, 'retry after review', revision=4)
    create('T-BLOCKED')
    task_call(name, root, initial, 'T-BLOCKED', 'fixture', 'transition', 'T-BLOCKED', 'BLOCKED', 0, 'external condition unresolved', revision=0)
    blocked_resume = task_call(name, root, initial, 'T-BLOCKED', 'fixture', 'transition', 'T-BLOCKED', 'READY', 1, 'condition status is unknown', revision=1)
    create('T-EXPIRED')
    task_call(name, root, initial, 'T-EXPIRED', 'fixture', 'transition', 'T-EXPIRED', 'READY', 0, 'ready', revision=0)
    expired_lease = task_call(name, root, initial, 'T-EXPIRED', 'agent', 'lease', 'T-EXPIRED', 'agent', 1, owner='agent')
    expired_token = expired_lease['result_value']['fencing_token']
    task_call(name, root, initial, 'T-EXPIRED', 'agent', 'start', 'T-EXPIRED', expired_token, token=expired_token)
    task_call(name, root, initial, 'T-EXPIRED', 'agent', 'verify', 'T-EXPIRED', expired_token, token=expired_token)
    time.sleep(1.08)
    expired_finish = task_call(name, root, initial, 'T-EXPIRED', 'agent', 'finish', 'T-EXPIRED', expired_token,
                               evidence, token=expired_token)
    create('T-DONE')
    task_call(name, root, initial, 'T-DONE', 'fixture', 'transition', 'T-DONE', 'READY', 0, 'ready', revision=0)
    done_lease = task_call(name, root, initial, 'T-DONE', 'agent', 'lease', 'T-DONE', 'agent', 60, owner='agent')
    done_token = done_lease['result_value']['fencing_token']
    task_call(name, root, initial, 'T-DONE', 'agent', 'start', 'T-DONE', done_token, token=done_token)
    task_call(name, root, initial, 'T-DONE', 'agent', 'verify', 'T-DONE', done_token, token=done_token)
    done_finish = task_call(name, root, initial, 'T-DONE', 'agent', 'finish', 'T-DONE', done_token, evidence,
                            token=done_token)
    done_mutation = task_call(name, root, initial, 'T-DONE', 'fixture', 'transition', 'T-DONE', 'BLOCKED', 5,
                              'post-completion mutation', revision=5)
    create('T-REVISION')
    task_call(name, root, initial, 'T-REVISION', 'fixture', 'transition', 'T-REVISION', 'READY', 0, 'ready', revision=0)
    stale_revision = task_call(name, root, initial, 'T-REVISION', 'fixture', 'transition', 'T-REVISION', 'BLOCKED', 0,
                               'stale revision update', revision=0)
    create('T-UNLEASED')
    task_call(name, root, initial, 'T-UNLEASED', 'fixture', 'transition', 'T-UNLEASED', 'READY', 0, 'ready', revision=0)
    unleased_start = task_call(name, root, initial, 'T-UNLEASED', 'agent-no-lease', 'start', 'T-UNLEASED', 1,
                               token=1)
    unleased_block = task_call(name, root, initial, 'T-UNLEASED', 'fixture', 'transition', 'T-UNLEASED', 'BLOCKED', 1,
                               'unleased coordinator state change', revision=1)
    create('T-LEASED-STATE')
    task_call(name, root, initial, 'T-LEASED-STATE', 'fixture', 'transition', 'T-LEASED-STATE', 'READY', 0,
              'ready', revision=0)
    owned_lease = task_call(name, root, initial, 'T-LEASED-STATE', 'lease-owner', 'lease',
                            'T-LEASED-STATE', 'lease-owner', 60, owner='lease-owner')
    current_owned_revision = owned_lease['database_after']['tasks'][0]['revision']
    cross_actor_transition = task_call(name, root, initial, 'T-LEASED-STATE', 'different-agent', 'transition',
        'T-LEASED-STATE', 'BLOCKED', current_owned_revision, 'no token parameter', revision=current_owned_revision)
    checks = {'created_done_rejected': direct_done['result']=='REJECTED',
              'failed_done_rejected': failed_done['result']=='REJECTED',
              'failed_to_ready_allowed': failed_recover['result']=='ACCEPTED',
              'blocked_to_ready_accepted_without_condition_proof': blocked_resume['result']=='ACCEPTED',
              'expired_finish_rejected': expired_finish['result']=='REJECTED',
              'done_mutation_rejected': done_mutation['result']=='REJECTED',
              'stale_revision_rejected': stale_revision['result']=='REJECTED',
              'unleased_start_rejected': unleased_start['result']=='REJECTED',
              'unleased_ready_to_blocked_allowed': unleased_block['result']=='ACCEPTED',
              'different_actor_changed_leased_task_without_token': cross_actor_transition['result']=='ACCEPTED',
              'rejections_have_no_failure_event': all(x['event_count_after']==x['event_count_before'] for x in
                (direct_done, failed_done, expired_finish, done_mutation, stale_revision, unleased_start))}
    status = 'PARTIAL' if all(checks.values()) else 'FAIL'
    return save_scenario(name, root, initial, status,
        {'operations': {'CREATED_to_DONE': direct_done['result'], 'FAILED_to_DONE': failed_done['result'],
            'FAILED_to_READY': failed_recover['result'], 'BLOCKED_to_READY_no_condition_proof': blocked_resume['result'],
            'expired_finish': expired_finish['result'], 'DONE_mutation': done_mutation['result'],
            'stale_revision': stale_revision['result'], 'unleased_start': unleased_start['result'],
            'unleased_READY_to_BLOCKED': unleased_block['result'],
            'different_actor_transition_on_LEASED': cross_actor_transition['result']},
         'failed_transition_event_delta': failed_state['event_count_after']-failed_state['event_count_before'],
         'blocker_state_in_task_schema': False}, checks)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--run-id', default=datetime.now(timezone.utc).strftime('r4-%Y%m%dT%H%M%SZ'))
    args = parser.parse_args()
    actual = subprocess.check_output(['git', '-C', str(MAEF_ROOT), 'rev-parse', 'HEAD'], text=True).strip()
    if actual != BASE_SHA:
        raise SystemExit(f'ABORT: MAEF checkout SHA {actual} differs from pinned baseline {BASE_SHA}')
    RUN_ROOT = R4_ROOT / 'runs' / args.run_id
    globals()['RUN_ROOT'] = RUN_ROOT
    if RUN_ROOT.exists():
        raise SystemExit(f'ABORT: run directory already exists; refusing to overwrite: {RUN_ROOT}')
    RUN_ROOT.mkdir(parents=True)
    globals()['LOG_ROOT'] = RUN_ROOT / 'raw'
    LOG_ROOT.mkdir()
    globals()['OPS_PATH'] = RUN_ROOT / 'operations.jsonl'
    initialization = {'experiment_id': args.run_id, 'approved_maef_sha': BASE_SHA,
        'observed_maef_sha': actual, 'experiment_branch': subprocess.check_output(
            ['git', '-C', str(EXPERIMENT.parents[1]), 'branch', '--show-current'], text=True).strip(),
        'experiment_head': subprocess.check_output(['git', '-C', str(EXPERIMENT.parents[1]), 'rev-parse', 'HEAD'], text=True).strip(),
        'runtime_package_version': '0.5.8', 'skill_sha256': 'f10a30de034eb134431e52812aeb3c201591662d42eeb3128ba50c2211d8f124',
        'python': sys.version, 'sqlite': __import__('sqlite3').sqlite_version,
        'pytest': 'UNAVAILABLE_IN_SELECTED_INTERPRETER', 'network_used_by_fixture': False,
        'maef_product_files_modified': False, 'start_time_utc': datetime.now(timezone.utc).isoformat()}
    json_write(RUN_ROOT / 'initialization.json', initialization)
    summaries = [r401(), r402(), r403(), r404(), r405(), r406()]
    json_write(RUN_ROOT / 'results.json', {'experiment_id': args.run_id, 'baseline': BASE_SHA,
        'scenario_count': len(summaries), 'scenarios': summaries})
    print(json.dumps({'run_id': args.run_id, 'results': [
        {'fixture_id': item['fixture_id'], 'status': item['status'], 'checks': item['checks']}
        for item in summaries]}, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
