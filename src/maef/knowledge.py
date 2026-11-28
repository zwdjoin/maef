"""Explicit knowledge capture -> proposal -> approval -> publish lifecycle."""
from __future__ import annotations
from pathlib import Path
from .common import MAEFError, uid, digest, now, under, exclusive_write
from .storage import Store

CATEGORIES = {'vision','requirement','research','architecture','decision','verification','session','general'}


def capture(store: Store, root: Path, content: str, *, category: str, source: str, source_ref: str) -> dict:
    if category not in CATEGORIES:
        raise MAEFError(f'未知知识类型: {category}')
    if not content.strip() or not source.strip() or not source_ref.strip():
        raise MAEFError('知识正文、source 和 source_ref 均不能为空')
    # Normalize file-ending newlines before hashing; the on-disk form is canonical.
    content = content.rstrip('\n')
    sha = digest(content.encode('utf-8'))
    exists = store.con.execute('SELECT id FROM knowledge WHERE sha256=? AND source_ref=?', (sha, source_ref)).fetchone()
    if exists:
        raise MAEFError(f'重复知识已归档: {exists["id"]}')
    ident = uid('KNOW')
    location = ('knowledge/sessions' if category == 'session' else 'knowledge/inbox') + f'/{ident}.md'
    path = under(root, location)
    source_safe = source.replace('-->', '- - >').replace('\n', ' ')
    header = f'<!-- MAEF: {ident}; category={category}; source={source_safe}; captured={now()} -->\n\n'
    exclusive_write(path, header + content + '\n')
    try:
        with store.transaction() as con:
            con.execute('INSERT INTO knowledge VALUES(?,?,?,?,?,?,?,?,?)',
                        (ident, category, source, source_ref, sha, location, 'CAPTURED', None, now()))
            Store.event(con, 'knowledge.captured', ident, {'source_ref': source_ref, 'path': location})
    except Exception:
        # Preserve evidence on disk for later reconciliation, never silently delete user data.
        raise
    return {'id': ident, 'path': location, 'state': 'CAPTURED', 'sha256': sha}


def get(store: Store, ident: str) -> dict:
    row = store.con.execute('SELECT * FROM knowledge WHERE id=?', (ident,)).fetchone()
    if not row:
        raise MAEFError(f'知识记录不存在: {ident}')
    return dict(row)


def propose(store: Store, ident: str, target: str) -> dict:
    from .common import safe_rel
    safe_rel(target, prefixes=('docs',))
    if not target.endswith('.md'):
        raise MAEFError('正式文档目标必须是 Markdown 文件')
    with store.transaction() as con:
        data = get(store, ident)
        if data['state'] != 'CAPTURED':
            raise MAEFError('只有 CAPTURED 知识可提交为提案')
        con.execute('UPDATE knowledge SET state="PROPOSED",proposed_target=? WHERE id=?', (target, ident))
        Store.event(con, 'knowledge.proposed', ident, {'target': target})
    return get(store, ident)


def _body(root: Path, data: dict) -> str:
    body = under(root, data['rel_path']).read_text(encoding='utf-8')
    # The hash covers the submitted source body, excluding generated metadata header.
    source = body.split('\n\n', 1)[1] if body.startswith('<!-- MAEF: ') and '\n\n' in body else body
    if digest(source.rstrip('\n').encode('utf-8')) != data['sha256']:
        # Store always writes a trailing newline: expected SHA is over capture input.
        # Normalize the capture input's trailing newline only to avoid a false mismatch.
        raise MAEFError('知识正文已变化，请重新捕获并评审，禁止沿用旧批准')
    return source


def approve(store: Store, root: Path, ident: str, actor: str, evidence: str) -> dict:
    data = get(store, ident)
    if data['state'] != 'PROPOSED':
        raise MAEFError('只有 PROPOSED 知识可批准')
    if not actor.strip() or not evidence.strip():
        raise MAEFError('必须记录审批人和可追溯的审批依据')
    _body(root, data)
    with store.transaction() as con:
        con.execute('INSERT INTO approvals VALUES(?,?,?,?,?)', (ident, actor, evidence, data['sha256'], now()))
        con.execute('UPDATE knowledge SET state="APPROVED" WHERE id=?', (ident,))
        Store.event(con, 'knowledge.approved', ident, {'actor': actor, 'evidence': evidence})
    return get(store, ident)


def publish(store: Store, root: Path, ident: str) -> dict:
    data = get(store, ident)
    approval = store.con.execute('SELECT * FROM approvals WHERE knowledge_id=?', (ident,)).fetchone()
    if data['state'] != 'APPROVED' or not approval or approval['sha256'] != data['sha256']:
        raise MAEFError('知识尚未获得与内容匹配的正式批准')
    content = _body(root, data)
    dest = under(root, data['proposed_target'], prefixes=('docs',))
    exclusive_write(dest, f'<!-- Knowledge: {ident}; Approval: {approval["evidence"]} -->\n\n' + content)
    with store.transaction() as con:
        con.execute('UPDATE knowledge SET state="PUBLISHED" WHERE id=?', (ident,))
        Store.event(con, 'knowledge.published', ident, {'path': data['proposed_target']})
    return get(store, ident)


def reconcile(store: Store, root: Path) -> dict:
    issues = []
    for data in store.con.execute('SELECT * FROM knowledge'):
        path = under(root, data['rel_path'])
        if not path.is_file():
            issues.append(f'{data["id"]} 缺少知识文件 {data["rel_path"]}')
        elif data['state'] in ('PROPOSED', 'APPROVED', 'PUBLISHED'):
            try:
                _body(root, dict(data))
            except MAEFError as exc:
                issues.append(f'{data["id"]}: {exc}')
        if data['state'] == 'PUBLISHED' and not under(root, data['proposed_target']).is_file():
            issues.append(f'{data["id"]} 已发布但目标文件缺失')
    return {'ok': not issues, 'issues': issues}
