"""Task execution state machine with optimistic revision, leases and fencing tokens."""
from __future__ import annotations
import hashlib
import json
import time
from datetime import datetime, timedelta
from pathlib import Path
from .common import MAEFError, now, under
from . import progress
from .storage import Store

ALLOWED = {
    'CREATED': {'READY', 'BLOCKED', 'CANCELLED'},
    'READY': {'BLOCKED', 'CANCELLED'},
    'LEASED': {'READY', 'BLOCKED'},
    'RUNNING': {'VERIFYING', 'FAILED', 'BLOCKED'},
    'VERIFYING': {'DONE', 'FAILED'},
    'FAILED': {'READY', 'CANCELLED'},
    'BLOCKED': {'READY', 'CANCELLED'},
    'DONE': set(), 'CANCELLED': set(),
}


def create(store: Store, ident: str, title: str, requirement: str = '') -> dict:
    if not ident or not title.strip():
        raise MAEFError('Task ID 与标题不能为空')
    with store.transaction() as con:
        try:
            con.execute('INSERT INTO tasks VALUES(?,?,?,?,?,?)',
                        (ident, title.strip(), requirement, 'CREATED', 0, now()))
        except Exception as e:
            raise MAEFError(f'创建失败（可能是重复 ID）: {ident}') from e
        Store.event(con, 'task.created', ident, {'title': title, 'requirement': requirement})
    return get(store, ident)


def get(store: Store, ident: str) -> dict:
    row = store.con.execute('SELECT * FROM tasks WHERE id=?', (ident,)).fetchone()
    if not row:
        raise MAEFError(f'任务不存在: {ident}')
    return dict(row)


def _check_revision(old: dict, expected_revision: int) -> None:
    if type(expected_revision) is not int or old['revision'] != expected_revision:
        raise MAEFError('revision 冲突，先读取最新状态')


def _recovery_evidence(con, root: Path, ident: str, blocked_status: str,
                       evidence: str | None) -> dict:
    if not isinstance(evidence, str) or not evidence.strip():
        raise MAEFError('FAILED/BLOCKED -> READY 必须提供恢复证据路径')
    path = under(root, evidence, prefixes=('quality', 'tests', 'management'))
    if not path.is_file() or path.stat().st_size == 0:
        raise MAEFError('恢复证据必须是项目内真实且非空的文件')
    try:
        raw = path.read_bytes()
        payload = json.loads(raw.decode('utf-8'))
    except (OSError, UnicodeDecodeError, ValueError) as exc:
        raise MAEFError('恢复证据必须是有效 UTF-8 JSON') from exc
    if not isinstance(payload, dict):
        raise MAEFError('恢复证据 JSON 必须为对象')

    blocking_event = None
    for row in con.execute('SELECT id,event_type,payload FROM events WHERE entity_id=? ORDER BY id DESC',
                           (ident,)).fetchall():
        try:
            event_payload = json.loads(row['payload'])
        except ValueError:
            continue
        if row['event_type'] == 'task.recovered' and blocked_status == 'BLOCKED':
            blocking_event = row
            break
        if row['event_type'] == 'task.transition' and event_payload.get('to') == blocked_status:
            blocking_event = row
            break
    if blocking_event is None:
        raise MAEFError('找不到当前 FAILED/BLOCKED 状态对应的阻塞事件')
    required = ('schema_version', 'task_id', 'blocked_event_id', 'result', 'resolution',
                'verified_by', 'verified_at_utc')
    if any(key not in payload for key in required):
        raise MAEFError('恢复证据缺少必需字段')
    if (type(payload.get('schema_version')) is not int or payload.get('schema_version') != 1 or
            payload.get('task_id') != ident or
            payload.get('blocked_event_id') != blocking_event['id'] or payload.get('result') != 'RESOLVED' or
            any(not isinstance(payload.get(key), str) or not payload[key].strip()
                for key in ('resolution', 'verified_by', 'verified_at_utc'))):
        raise MAEFError('恢复证据未绑定当前阻塞事件或未证明 RESOLVED')
    try:
        verified_at = datetime.fromisoformat(payload['verified_at_utc'].replace('Z', '+00:00'))
    except ValueError as exc:
        raise MAEFError('恢复证据 verified_at_utc 必须是有效 UTC 时间') from exc
    if verified_at.tzinfo is None or verified_at.utcoffset() != timedelta(0):
        raise MAEFError('恢复证据 verified_at_utc 必须包含 UTC 时区')
    return {'path': evidence, 'sha256': hashlib.sha256(raw).hexdigest(),
            'blocked_event_id': blocking_event['id'], 'resolution': payload['resolution'],
            'verified_by': payload['verified_by'], 'verified_at_utc': payload['verified_at_utc']}


def transition(store: Store, ident: str, target: str, expected_revision: int, reason: str,
               owner: str | None = None, token: int | None = None,
               recovery_evidence: str | None = None) -> dict:
    target = target.upper()
    if target not in ALLOWED or target in ('LEASED', 'RUNNING', 'VERIFYING', 'DONE'):
        raise MAEFError('该状态必须使用 lease/start/verify/finish 专用操作')
    if not isinstance(reason, str) or not reason.strip():
        raise MAEFError('状态跃迁必须提供非空 reason')
    root = store.db.parents[2]
    with store.transaction() as con:
        old = get(store, ident)
        _check_revision(old, expected_revision)
        if target not in ALLOWED[old['status']]:
            raise MAEFError(f"非法状态转换: {old['status']} -> {target}")
        active_source = old['status'] in ('LEASED', 'RUNNING', 'VERIFYING')
        if active_source:
            require_lease(con, ident, token, owner)
        elif token is not None or owner is not None:
            raise MAEFError('非执行态跃迁不能携带 Lease owner/token')
        recovery = None
        if old['status'] in ('BLOCKED', 'FAILED') and target == 'READY':
            recovery = _recovery_evidence(con, root, ident, old['status'], recovery_evidence)
        elif recovery_evidence is not None:
            raise MAEFError('只有 FAILED/BLOCKED -> READY 可携带恢复证据')
        cur = con.execute('UPDATE tasks SET status=?,revision=revision+1,updated=? '
                          'WHERE id=? AND status=? AND revision=?',
                          (target, now(), ident, old['status'], expected_revision))
        if cur.rowcount != 1:
            raise MAEFError('状态或 revision 已变化，拒绝覆盖')
        Store.event(con, 'task.transition', ident,
                    {'from': old['status'], 'to': target, 'reason': reason,
                     'expected_revision': expected_revision, 'revision_after': expected_revision + 1,
                     'owner': owner, 'fencing_token': token, 'recovery_evidence': recovery})
    return get(store, ident)


def lease(store: Store, ident: str, owner: str, ttl: int, expected_revision: int) -> dict:
    if type(ttl) is not int or ttl <= 0 or not isinstance(owner, str) or not owner.strip():
        raise MAEFError('owner 必须非空且 TTL 必须大于 0')
    with store.transaction() as con:
        old = get(store, ident)
        _check_revision(old, expected_revision)
        if old['status'] != 'READY':
            raise MAEFError('只有 READY 任务可领取')
        row = con.execute('SELECT token FROM leases WHERE task_id=?', (ident,)).fetchone()
        token = (row['token'] if row else 0) + 1
        con.execute('INSERT INTO leases(task_id,token,owner,expires_at) VALUES(?,?,?,?) '
                    'ON CONFLICT(task_id) DO UPDATE SET token=excluded.token,owner=excluded.owner,expires_at=excluded.expires_at',
                    (ident, token, owner, time.time() + ttl))
        cur = con.execute('UPDATE tasks SET status="LEASED",revision=revision+1,updated=? '
                          'WHERE id=? AND status="READY" AND revision=?',
                          (now(), ident, expected_revision))
        if cur.rowcount != 1:
            raise MAEFError('状态或 revision 已变化，拒绝领取')
        Store.event(con, 'task.leased', ident,
                    {'owner': owner, 'fencing_token': token, 'ttl': ttl,
                     'expected_revision': expected_revision, 'revision_after': expected_revision + 1})
    return {**get(store, ident), 'fencing_token': token}


def require_lease(con, ident: str, token: int | None, owner: str | None) -> None:
    row = con.execute('SELECT * FROM leases WHERE task_id=?', (ident,)).fetchone()
    if (not row or type(token) is not int or not isinstance(owner, str) or not owner.strip() or
            row['token'] != token or row['owner'] != owner or row['expires_at'] <= time.time()):
        raise MAEFError('无效或已过期的 fencing token')


def start(store: Store, ident: str, token: int, owner: str, expected_revision: int) -> dict:
    with store.transaction() as con:
        require_lease(con, ident, token, owner)
        old = get(store, ident)
        _check_revision(old, expected_revision)
        if old['status'] != 'LEASED':
            raise MAEFError('只有 LEASED 任务可开始')
        cur = con.execute('UPDATE tasks SET status="RUNNING",revision=revision+1,updated=? '
                          'WHERE id=? AND status="LEASED" AND revision=?', (now(), ident, expected_revision))
        if cur.rowcount != 1:
            raise MAEFError('状态或 revision 已变化，拒绝开始')
        Store.event(con, 'task.started', ident,
                    {'owner': owner, 'fencing_token': token, 'expected_revision': expected_revision,
                     'revision_after': expected_revision + 1})
    return get(store, ident)


def _current_test_record(root: Path, ident: str, test_id: str, artifact: str | None = None) -> dict:
    """Require the existing Progress contract to prove current task evidence.

    The SQLite Task Engine remains the execution-state authority. Progress is
    reused only as the authority for immutable test records and applicability;
    its execution_candidate field is deliberately not treated as authorization.
    """
    if not isinstance(test_id, str) or not test_id.strip():
        raise MAEFError('完成门禁必须指定 Progress Test Record ID')
    try:
        report = progress.recover(str(root))
    except (MAEFError, OSError, ValueError, TypeError) as exc:
        raise MAEFError(f'无法核验当前 Test Record: {exc}') from exc

    evidence = next((item for item in report.get('test_evidence', ())
                     if item.get('test_id') == test_id), None)
    task = report.get('task_recovery', {}).get(ident)
    required = next((item for item in (task or {}).get('required_tests', ())
                     if item.get('test_id') == test_id), None)
    if evidence is None or task is None or required is None:
        raise MAEFError('Test Record 必须存在，并由对应 Progress 任务声明为必需测试')
    scoped_issues = [issue for issue in report.get('issues', ())
                     if issue.startswith(f'{test_id}:') or issue.startswith(f'{ident}:')]
    if scoped_issues:
        raise MAEFError('当前任务或 Test Record 完整性检查失败: ' + '; '.join(scoped_issues))
    if ident not in evidence.get('task_ids', ()):
        raise MAEFError('Test Record 未关联当前任务')
    if evidence.get('result') != 'PASS' or evidence.get('evidence_status') != 'REQUIRED_CURRENT' or \
            required.get('status') != 'REQUIRED_CURRENT':
        raise MAEFError('Test Record 未通过当前实现 SHA、测试契约和依赖快照适用性核验')
    if task.get('local_status') != 'LOCAL_EVIDENCE_CLEAR':
        raise MAEFError('当前任务仍有未解决的必需测试或本地证据阻塞')
    record_artifact = evidence.get('artifact')
    if artifact is not None and (not isinstance(record_artifact, dict) or
                                 record_artifact.get('path') != artifact):
        raise MAEFError('完成证据路径必须与当前 Test Record 的 artifact 一致')
    return evidence


def verify(store: Store, ident: str, token: int, owner: str, expected_revision: int,
           test_id: str) -> dict:
    root = store.db.parents[2]
    evidence = _current_test_record(root, ident, test_id)
    with store.transaction() as con:
        require_lease(con, ident, token, owner)
        old = get(store, ident)
        _check_revision(old, expected_revision)
        if old['status'] != 'RUNNING':
            raise MAEFError('只有 RUNNING 任务能进入 VERIFYING')
        cur = con.execute('UPDATE tasks SET status="VERIFYING",revision=revision+1,updated=? '
                          'WHERE id=? AND status="RUNNING" AND revision=?',
                          (now(), ident, expected_revision))
        if cur.rowcount != 1:
            raise MAEFError('状态或 revision 已变化，拒绝验证')
        Store.event(con, 'task.verifying', ident,
                    {'owner': owner, 'fencing_token': token, 'test_id': test_id,
                     'expected_revision': expected_revision, 'revision_after': expected_revision + 1,
                     'test_commit': evidence.get('commit'),
                     'evidence_snapshot_sha256': evidence.get('evidence_snapshot_sha256')})
    return get(store, ident)


def finish(store: Store, root: Path, ident: str, token: int, owner: str, expected_revision: int,
           evidence: str, test_id: str) -> dict:
    path = under(root, evidence, prefixes=('quality', 'tests', 'management'))
    if not path.is_file() or path.stat().st_size == 0:
        raise MAEFError('完成任务必须提供项目内真实且非空的验收证据文件')
    record = _current_test_record(root, ident, test_id, evidence)
    with store.transaction() as con:
        require_lease(con, ident, token, owner)
        old = get(store, ident)
        _check_revision(old, expected_revision)
        if old['status'] != 'VERIFYING':
            raise MAEFError('只有 VERIFYING 任务能完成')
        cur = con.execute('UPDATE tasks SET status="DONE",revision=revision+1,updated=? '
                          'WHERE id=? AND status="VERIFYING" AND revision=?',
                          (now(), ident, expected_revision))
        if cur.rowcount != 1:
            raise MAEFError('状态或 revision 已变化，拒绝完成')
        Store.event(con, 'task.finished', ident,
                    {'owner': owner, 'fencing_token': token, 'expected_revision': expected_revision,
                     'revision_after': expected_revision + 1, 'evidence': evidence, 'test_id': test_id,
                     'test_commit': record.get('commit'),
                     'evidence_snapshot_sha256': record.get('evidence_snapshot_sha256')})
    return get(store, ident)


def recover(store: Store, ident: str, reason: str, expected_revision: int, recovered_by: str) -> dict:
    if not isinstance(reason, str) or not reason.strip() or not isinstance(recovered_by, str) or not recovered_by.strip():
        raise MAEFError('恢复必须提供非空 reason 和 recovered_by')
    with store.transaction() as con:
        old = get(store, ident)
        _check_revision(old, expected_revision)
        if old['status'] not in ('LEASED', 'RUNNING', 'VERIFYING'):
            raise MAEFError('只有 LEASED / RUNNING / VERIFYING 状态可恢复')
        row = con.execute('SELECT * FROM leases WHERE task_id=?', (ident,)).fetchone()
        if not row or row['expires_at'] > time.time():
            raise MAEFError('租约尚未过期，不允许抢占')
        next_token = row['token'] + 1
        con.execute('UPDATE leases SET token=?,owner=?,expires_at=0 WHERE task_id=? AND token=?',
                    (next_token, recovered_by, ident, row['token']))
        cur = con.execute('UPDATE tasks SET status="BLOCKED",revision=revision+1,updated=? '
                          'WHERE id=? AND status=? AND revision=?',
                          (now(), ident, old['status'], expected_revision))
        if cur.rowcount != 1:
            raise MAEFError('状态或 revision 已变化，拒绝恢复')
        Store.event(con, 'task.recovered', ident,
                    {'from': old['status'], 'to': 'BLOCKED', 'reason': reason,
                     'recovered_by': recovered_by, 'previous_owner': row['owner'],
                     'previous_token': row['token'], 'fencing_token': next_token,
                     'expected_revision': expected_revision, 'revision_after': expected_revision + 1})
    return get(store, ident)
