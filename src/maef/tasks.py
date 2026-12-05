"""Task execution state machine with optimistic revision, leases and fencing tokens."""
from __future__ import annotations
import time
from pathlib import Path
from .common import MAEFError, now, under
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


def transition(store: Store, ident: str, target: str, expected_revision: int, reason: str) -> dict:
    target = target.upper()
    if target not in ALLOWED or target in ('LEASED', 'RUNNING', 'DONE'):
        raise MAEFError('该状态必须使用 lease/start/finish 专用操作')
    with store.transaction() as con:
        old = get(store, ident)
        if old['revision'] != expected_revision:
            raise MAEFError('revision 冲突，先读取最新状态')
        if target not in ALLOWED[old['status']]:
            raise MAEFError(f"非法状态转换: {old['status']} -> {target}")
        con.execute('UPDATE tasks SET status=?,revision=revision+1,updated=? WHERE id=?',
                    (target, now(), ident))
        Store.event(con, 'task.transition', ident,
                    {'from': old['status'], 'to': target, 'reason': reason})
    return get(store, ident)


def lease(store: Store, ident: str, owner: str, ttl: int) -> dict:
    if ttl <= 0 or not owner.strip():
        raise MAEFError('owner 必须非空且 TTL 必须大于 0')
    with store.transaction() as con:
        old = get(store, ident)
        if old['status'] != 'READY':
            raise MAEFError('只有 READY 任务可领取')
        row = con.execute('SELECT token FROM leases WHERE task_id=?', (ident,)).fetchone()
        token = (row['token'] if row else 0) + 1
        con.execute('INSERT INTO leases(task_id,token,owner,expires_at) VALUES(?,?,?,?) '
                    'ON CONFLICT(task_id) DO UPDATE SET token=excluded.token,owner=excluded.owner,expires_at=excluded.expires_at',
                    (ident, token, owner, time.time() + ttl))
        con.execute('UPDATE tasks SET status="LEASED",revision=revision+1,updated=? WHERE id=?', (now(), ident))
        Store.event(con, 'task.leased', ident, {'owner': owner, 'fencing_token': token, 'ttl': ttl})
    return {**get(store, ident), 'fencing_token': token}


def require_lease(con, ident: str, token: int) -> None:
    row = con.execute('SELECT * FROM leases WHERE task_id=?', (ident,)).fetchone()
    if not row or row['token'] != token or row['expires_at'] <= time.time():
        raise MAEFError('无效或已过期的 fencing token')


def start(store: Store, ident: str, token: int) -> dict:
    with store.transaction() as con:
        require_lease(con, ident, token)
        old = get(store, ident)
        if old['status'] != 'LEASED':
            raise MAEFError('只有 LEASED 任务可开始')
        con.execute('UPDATE tasks SET status="RUNNING",revision=revision+1,updated=? WHERE id=?', (now(), ident))
        Store.event(con, 'task.started', ident, {'fencing_token': token})
    return get(store, ident)


def verify(store: Store, ident: str, token: int) -> dict:
    with store.transaction() as con:
        require_lease(con, ident, token)
        old = get(store, ident)
        if old['status'] != 'RUNNING':
            raise MAEFError('只有 RUNNING 任务能进入 VERIFYING')
        con.execute('UPDATE tasks SET status="VERIFYING",revision=revision+1,updated=? WHERE id=?', (now(), ident))
        Store.event(con, 'task.verifying', ident, {'fencing_token': token})
    return get(store, ident)


def finish(store: Store, root: Path, ident: str, token: int, evidence: str) -> dict:
    path = under(root, evidence, prefixes=('quality', 'tests', 'management'))
    if not path.is_file() or path.stat().st_size == 0:
        raise MAEFError('完成任务必须提供项目内真实且非空的验收证据文件')
    with store.transaction() as con:
        require_lease(con, ident, token)
        old = get(store, ident)
        if old['status'] != 'VERIFYING':
            raise MAEFError('只有 VERIFYING 任务能完成')
        con.execute('UPDATE tasks SET status="DONE",revision=revision+1,updated=? WHERE id=?', (now(), ident))
        Store.event(con, 'task.finished', ident, {'fencing_token': token, 'evidence': evidence})
    return get(store, ident)


def recover(store: Store, ident: str, reason: str) -> dict:
    with store.transaction() as con:
        old = get(store, ident)
        if old['status'] not in ('LEASED', 'RUNNING', 'VERIFYING'):
            raise MAEFError('只有 LEASED / RUNNING / VERIFYING 状态可恢复')
        row = con.execute('SELECT * FROM leases WHERE task_id=?', (ident,)).fetchone()
        if not row or row['expires_at'] > time.time():
            raise MAEFError('租约尚未过期，不允许抢占')
        con.execute('UPDATE leases SET token=token+1,expires_at=0 WHERE task_id=?', (ident,))
        con.execute('UPDATE tasks SET status="BLOCKED",revision=revision+1,updated=? WHERE id=?', (now(), ident))
        Store.event(con, 'task.recovered', ident, {'reason': reason, 'previous_token': row['token']})
    return get(store, ident)
