"""Explicit knowledge capture -> proposal -> approval -> publish lifecycle."""
from __future__ import annotations
from pathlib import Path
import re
from .common import MAEFError, uid, digest, now, under, exclusive_write
from .storage import Store

CATEGORIES = {'vision','requirement','research','architecture','decision','verification','session','general'}
_CAPTURE_FILE = re.compile(r'^KNOW-[A-F0-9]{12}\.md$')
_CAPTURE_HEADER = re.compile(
    r'^<!-- MAEF: (?P<id>KNOW-[A-F0-9]{12}); category=(?P<category>[^;]+); '
    r'source=(?P<source>.*); captured=(?P<captured>[^>]+) -->$')


def _safe_source(source: str) -> str:
    return source.replace('-->', '- - >').replace('\n', ' ')


def _capture_orphans(root: Path, registered: set[str]) -> list[dict]:
    """Report generated-looking capture files that have no SQLite row."""
    found = []
    for rel in ('knowledge/inbox', 'knowledge/sessions'):
        directory = under(root, rel)
        if directory.is_symlink():
            found.append({'path': rel, 'error': '捕获目录是符号链接'})
            continue
        if not directory.exists():
            continue
        if not directory.is_dir():
            found.append({'path': rel, 'error': '捕获目录被普通文件占用'})
            continue
        for path in sorted(directory.iterdir()):
            if not _CAPTURE_FILE.fullmatch(path.name):
                continue
            ident = path.stem
            if ident in registered:
                continue
            item = {'id': ident, 'path': path.relative_to(root).as_posix()}
            if path.is_symlink() or not path.is_file():
                item['error'] = '疑似捕获文件不是普通文件'
            else:
                try:
                    text = path.read_text(encoding='utf-8')
                    first, separator, body = text.partition('\n\n')
                    header = _CAPTURE_HEADER.fullmatch(first)
                    if not separator or not header or header.group('id') != ident:
                        item['error'] = '捕获文件头无效，不能安全关联数据库记录'
                    else:
                        item.update(category=header.group('category'), source=header.group('source'),
                                    sha256=digest(body.rstrip('\n').encode('utf-8')))
                except (OSError, UnicodeError) as exc:
                    item['error'] = f'无法读取疑似捕获文件: {exc}'
            found.append(item)
    return found


def _target_state(root: Path, data: dict, expected: str) -> tuple[str, Path]:
    dest = under(root, data['proposed_target'], prefixes=('docs',))
    current = root
    for part in dest.relative_to(root).parts[:-1]:
        current = current / part
        if current.is_symlink() or (current.exists() and not current.is_dir()):
            return 'conflict', dest
    if dest.is_symlink():
        return 'conflict', dest
    if not dest.exists():
        return 'missing', dest
    if not dest.is_file():
        return 'conflict', dest
    try:
        matches = dest.read_bytes() == expected.encode('utf-8')
    except OSError:
        return 'conflict', dest
    return ('matches' if matches else 'conflict'), dest


def _published_text(ident: str, evidence: str, content: str) -> str:
    return f'<!-- Knowledge: {ident}; Approval: {evidence} -->\n\n' + content


def _complete_publish(store: Store, root: Path, ident: str) -> None:
    """Commit publication only after exact approved bytes exist at the target."""
    with store.transaction() as con:
        row = con.execute('SELECT * FROM knowledge WHERE id=?', (ident,)).fetchone()
        if row is None:
            raise MAEFError(f'知识记录不存在: {ident}')
        data = dict(row)
        if data['state'] == 'PUBLISHED':
            approval = con.execute('SELECT * FROM approvals WHERE knowledge_id=?', (ident,)).fetchone()
            if not approval or approval['sha256'] != data['sha256']:
                raise MAEFError('已发布知识缺少匹配的批准记录')
            content = _body(root, data)
            status, _ = _target_state(root, data, _published_text(ident, approval['evidence'], content))
            if status != 'matches':
                raise MAEFError('已发布目标缺失或内容已变化')
            return
        if data['state'] != 'APPROVED':
            raise MAEFError('只有 APPROVED 知识可以恢复发布状态')
        approval = con.execute('SELECT * FROM approvals WHERE knowledge_id=?', (ident,)).fetchone()
        if not approval or approval['sha256'] != data['sha256']:
            raise MAEFError('知识尚未获得与内容匹配的正式批准')
        content = _body(root, data)
        status, _ = _target_state(root, data, _published_text(ident, approval['evidence'], content))
        if status != 'matches':
            raise MAEFError('发布目标与已批准内容不完全一致，拒绝更新状态')
        updated = con.execute('UPDATE knowledge SET state="PUBLISHED" WHERE id=? AND state="APPROVED"',
                              (ident,))
        if updated.rowcount != 1:
            raise MAEFError('知识状态已并发变化，请重新检查')
        Store.event(con, 'knowledge.published', ident, {'path': data['proposed_target']})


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
    registered = {row['id'] for row in store.con.execute('SELECT id FROM knowledge')}
    safe_source = _safe_source(source)
    for orphan in _capture_orphans(root, registered):
        if (orphan.get('sha256') == sha and orphan.get('category') == category
                and orphan.get('source') == safe_source):
            raise MAEFError(
                f'发现可能重复的未登记知识文件 {orphan["path"]}；source_ref 未保存在文件中，'
                '为避免重复归档已停止，请先人工核对'
            )
    ident = uid('KNOW')
    location = ('knowledge/sessions' if category == 'session' else 'knowledge/inbox') + f'/{ident}.md'
    path = under(root, location)
    header = f'<!-- MAEF: {ident}; category={category}; source={safe_source}; captured={now()} -->\n\n'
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
    expected = _published_text(ident, approval['evidence'], content)
    status, dest = _target_state(root, data, expected)
    if status == 'conflict':
        raise MAEFError(f'发布目标已存在且内容不同，禁止覆盖: {data["proposed_target"]}')
    if status == 'missing':
        try:
            exclusive_write(dest, expected)
        except (MAEFError, OSError) as exc:
            # A concurrent identical publisher may have completed the file
            # creation. Exact bytes are required before state recovery.
            status, _ = _target_state(root, data, expected)
            if status != 'matches':
                if isinstance(exc, MAEFError):
                    raise
                raise MAEFError(f'无法创建发布目标 {data["proposed_target"]}: {exc}') from exc
    _complete_publish(store, root, ident)
    return get(store, ident)


def reconcile(store: Store, root: Path) -> dict:
    issues = []
    rows = [dict(row) for row in store.con.execute('SELECT * FROM knowledge')]
    registered = {data['id'] for data in rows}
    try:
        orphans = _capture_orphans(root, registered)
    except MAEFError as exc:
        orphans = []
        issues.append(f'无法安全检查捕获目录: {exc}')
    for orphan in orphans:
        if orphan.get('error'):
            issues.append(f'疑似未登记知识文件 {orphan["path"]}: {orphan["error"]}')
        else:
            issues.append(
                f'未登记捕获文件 {orphan["id"]}: {orphan["path"]}；保留文件，'
                'source_ref 未持久化，不能自动补登记或批准'
            )
    for data in rows:
        try:
            path = under(root, data['rel_path'])
        except MAEFError as exc:
            issues.append(f'{data["id"]} 知识路径不安全: {exc}')
            continue
        if path.is_symlink():
            issues.append(f'{data["id"]} 知识文件是符号链接: {data["rel_path"]}')
            continue
        if not path.is_file():
            issues.append(f'{data["id"]} 缺少知识文件 {data["rel_path"]}')
        elif data['state'] in ('PROPOSED', 'APPROVED', 'PUBLISHED'):
            try:
                _body(root, dict(data))
            except MAEFError as exc:
                issues.append(f'{data["id"]}: {exc}')
        if data['state'] in ('APPROVED', 'PUBLISHED'):
            approval = store.con.execute('SELECT * FROM approvals WHERE knowledge_id=?',
                                         (data['id'],)).fetchone()
            if not approval or approval['sha256'] != data['sha256']:
                issues.append(f'{data["id"]} 缺少与内容匹配的批准记录')
                continue
            try:
                content = _body(root, data)
                expected = _published_text(data['id'], approval['evidence'], content)
                target_status, _ = _target_state(root, data, expected)
            except (MAEFError, OSError, TypeError) as exc:
                issues.append(f'{data["id"]} 发布目标无效: {exc}')
                continue
            if data['state'] == 'APPROVED':
                if target_status == 'matches':
                    try:
                        _complete_publish(store, root, data['id'])
                    except (MAEFError, OSError) as exc:
                        issues.append(f'{data["id"]} 发布状态恢复失败: {exc}')
                elif target_status == 'conflict':
                    issues.append(f'{data["id"]} 批准目标与预期内容不符，未覆盖: {data["proposed_target"]}')
            elif target_status == 'missing':
                issues.append(f'{data["id"]} 已发布但目标文件缺失')
            elif target_status == 'conflict':
                issues.append(f'{data["id"]} 已发布但目标内容已变化，未覆盖: {data["proposed_target"]}')
    return {'ok': not issues, 'issues': issues}
