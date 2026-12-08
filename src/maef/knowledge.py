"""Explicit knowledge capture -> proposal -> approval -> publish lifecycle."""
from __future__ import annotations

import json
import os
import re
from pathlib import Path
from urllib.parse import quote, unquote

from .common import MAEFError, digest, exclusive_write, now, uid, under
from .storage import Store

CATEGORIES = {'vision','requirement','research','architecture','decision','verification','session','general'}
_CAPTURE_FILE = re.compile(r'^KNOW-[A-F0-9]{12}\.md$')
_CAPTURE_HEADER = re.compile(
    r'^<!-- MAEF: (?P<id>KNOW-[A-F0-9]{12}); version=2; category=(?P<category>[^;]+); '
    r'capture_state=(?P<capture_state>[^;]+); state=(?P<state>[^;]+); actor=(?P<actor>[^;]*); '
    r'evidence=(?P<evidence>[^;]*); related_ids=(?P<related_ids>[^;]*); target=(?P<target>[^;]*); '
    r'source=(?P<source>[^;]*); source_ref=(?P<source_ref>[^;]*); '
    r'topic_id=(?P<topic_id>[^;]*); title=(?P<title>[^;]*); relations=(?P<relations>[^;]*); '
    r'sha256=(?P<sha256>[0-9a-f]{64}); captured=(?P<captured>[^>]+) -->$')
_CAPTURE_HEADER_V1 = re.compile(
    r'^<!-- MAEF: (?P<id>KNOW-[A-F0-9]{12}); version=1; category=(?P<category>[^;]+); '
    r'state=(?P<state>[^;]+); source=(?P<source>[^;]*); source_ref=(?P<source_ref>[^;]*); '
    r'topic_id=(?P<topic_id>[^;]*); title=(?P<title>[^;]*); relations=(?P<relations>[^;]*); '
    r'sha256=(?P<sha256>[0-9a-f]{64}); captured=(?P<captured>[^>]+) -->$')
_LEGACY_CAPTURE_HEADER = re.compile(
    r'^<!-- MAEF: (?P<id>KNOW-[A-F0-9]{12}); category=(?P<category>[^;]+); '
    r'source=(?P<source>.*); captured=(?P<captured>[^>]+) -->$')
_TOPIC_ID = re.compile(r'^[a-z0-9]+(?:[.-][a-z0-9]+)*$')


def _header_value(value: str) -> str:
    return quote(value, safe='-._~:/#?=&')


def _validated_relations(relations: list[dict] | None) -> list[dict]:
    if relations is None:
        return []
    if not isinstance(relations, list) or len(relations) > 100:
        raise MAEFError('relations 必须是最多 100 项的列表')
    if any(not isinstance(item, dict)
           or set(item) != {'type', 'reference'}
           or not isinstance(item.get('type'), str)
           or item['type'] not in {'requirement','decision','issue','document','knowledge'}
           or not isinstance(item.get('reference'), str) or not item['reference'].strip()
           for item in relations):
        raise MAEFError('relations 必须只包含有效的 type/reference')
    relation_keys = [(item['type'], item['reference']) for item in relations]
    if len(relation_keys) != len(set(relation_keys)):
        raise MAEFError('relations 中存在重复引用')
    return relations


def _decision_payload(payload: str, kind: str) -> dict:
    """Decode a lifecycle event without letting corrupt local state crash recovery."""
    try:
        decision = json.loads(payload)
    except (json.JSONDecodeError, TypeError) as exc:
        raise MAEFError(f'知识{kind}事件 JSON 无效，无法核对可移植快照') from exc
    if (not isinstance(decision, dict)
            or not isinstance(decision.get('actor'), str)
            or not isinstance(decision.get('evidence'), str)
            or ('related_id' in decision and not isinstance(decision['related_id'], str))):
        raise MAEFError(f'知识{kind}事件结构无效，无法核对可移植快照')
    return decision


def _record_header(data: dict, state: str, captured: str | None = None, *, actor: str = '',
                   evidence: str = '', related_ids: list[str] | None = None) -> str:
    relations = data.get('relations')
    if relations is None and data.get('relations_json'):
        relations = json.loads(data['relations_json'])
    relations_value = json.dumps(relations or [], ensure_ascii=False, sort_keys=True,
                                 separators=(',', ':'))
    capture_state = 'UNKNOWN' if data['source_ref'].strip().upper() == 'UNKNOWN' else 'CAPTURED'
    return (f'<!-- MAEF: {data["id"]}; version=2; category={_header_value(data["category"])}; '
            f'capture_state={capture_state}; state={state}; actor={_header_value(actor)}; '
            f'evidence={_header_value(evidence)}; '
            f'related_ids={_header_value(json.dumps(sorted(related_ids or []), separators=(",", ":")))}; '
            f'target={_header_value(data.get("proposed_target") or "")}; '
            f'source={_header_value(data["source"])}; '
            f'source_ref={_header_value(data["source_ref"])}; topic_id={_header_value(data.get("topic_id") or "")}; '
            f'title={_header_value(data.get("title") or "")}; '
            f'relations={_header_value(relations_value)}; '
            f'sha256={data["sha256"]}; '
            f'captured={captured or data.get("created") or now()} -->')


def _write_lifecycle_snapshot(root: Path, data: dict, state: str, *, actor: str = '', evidence: str = '',
                              related_ids: list[str] | None = None,
                              expected_content: bytes | None = None) -> None:
    """Persist lifecycle evidence in the same Git-trackable capture, preserving its body/hash."""
    path = under(root, data['rel_path'])
    if path.is_symlink() or not path.is_file():
        raise MAEFError('知识捕获文件缺失或不是普通文件，未写入生命周期快照')
    original = path.read_bytes()
    try:
        text = original.decode('utf-8')
    except UnicodeError as exc:
        raise MAEFError('知识捕获文件不是有效 UTF-8，未写入生命周期快照') from exc
    first, separator, body = text.partition('\n\n')
    header = (_CAPTURE_HEADER.fullmatch(first) or _CAPTURE_HEADER_V1.fullmatch(first)
              or _LEGACY_CAPTURE_HEADER.fullmatch(first))
    if not separator or not header or header.group('id') != data['id']:
        raise MAEFError('知识捕获文件头无效或记录 ID 不一致，未覆盖文件')
    if 'sha256' in header.groupdict() and header.group('sha256') != data['sha256']:
        raise MAEFError('捕获文件头摘要与本地记录不一致，未覆盖文件')
    if expected_content is not None and original != expected_content:
        raise MAEFError('捕获文件快照在状态更新前发生变化，拒绝覆盖并要求人工核对')
    if digest(body.rstrip('\n').encode('utf-8')) != data['sha256']:
        raise MAEFError('知识正文已变化，未覆盖捕获文件')
    if 'source_ref' in header.groupdict():
        if unquote(header.group('source_ref')) != data['source_ref']:
            raise MAEFError('捕获文件来源引用与本地记录不一致，未覆盖文件')
        if unquote(header.group('source')) != data['source']:
            raise MAEFError('捕获文件来源与本地记录不一致，未覆盖文件')
        if unquote(header.group('category')) != data['category']:
            raise MAEFError('捕获文件类别与本地记录不一致，未覆盖文件')
        if 'topic_id' in header.groupdict():
            if (unquote(header.group('topic_id')) or None) != data.get('topic_id'):
                raise MAEFError('捕获文件主题与本地记录不一致，未覆盖文件')
            if (unquote(header.group('title')) or None) != data.get('title'):
                raise MAEFError('捕获文件标题与本地记录不一致，未覆盖文件')
            try:
                file_relations = _validated_relations(json.loads(unquote(header.group('relations'))))
            except (json.JSONDecodeError, TypeError) as exc:
                raise MAEFError('捕获文件关系元数据无效') from exc
            db_relations = data.get('relations')
            if db_relations is None:
                try:
                    db_relations = json.loads(data.get('relations_json') or '[]')
                except (json.JSONDecodeError, TypeError) as exc:
                    raise MAEFError('本地知识关系元数据无效') from exc
            if file_relations != db_relations:
                raise MAEFError('捕获文件关系与本地记录不一致，未覆盖文件')
    new_text = _record_header(data, state, data.get('created'), actor=actor,
                              evidence=evidence, related_ids=related_ids) + '\n\n' + body
    if new_text.encode('utf-8') == original:
        return
    temporary = path.with_name(f'.{path.name}.{uid("TMP")}')
    exclusive_write(temporary, new_text)
    try:
        if path.read_bytes() != original:
            raise MAEFError('知识捕获文件在更新期间发生变化，保留现有内容并停止')
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


def _portable_snapshot(store: Store, root: Path, data: dict) -> tuple[str | None, bytes]:
    """Validate the portable record against the current DB state without changing either source."""
    path = under(root, data['rel_path'])
    if path.is_symlink() or not path.is_file():
        raise MAEFError('知识捕获文件缺失或不是普通文件')
    original = path.read_bytes()
    try:
        text = original.decode('utf-8')
    except UnicodeError as exc:
        raise MAEFError('知识捕获文件不是有效 UTF-8') from exc
    first, separator, body = text.partition('\n\n')
    header = (_CAPTURE_HEADER.fullmatch(first) or _CAPTURE_HEADER_V1.fullmatch(first)
              or _LEGACY_CAPTURE_HEADER.fullmatch(first))
    if not separator or not header or header.group('id') != data['id']:
        raise MAEFError('知识捕获文件头无效或记录 ID 不一致')
    if digest(body.rstrip('\n').encode('utf-8')) != data['sha256']:
        raise MAEFError('知识正文 SHA256 与记录不一致')
    if 'sha256' in header.groupdict() and header.group('sha256') != data['sha256']:
        raise MAEFError('捕获文件头 SHA256 与本地记录不一致')
    if 'source_ref' in header.groupdict():
        if unquote(header.group('source_ref')) != data['source_ref']:
            raise MAEFError('捕获文件来源引用与本地记录不一致')
        if unquote(header.group('source')) != data['source']:
            raise MAEFError('捕获文件来源与本地记录不一致')
        if unquote(header.group('category')) != data['category']:
            raise MAEFError('捕获文件类别与本地记录不一致')
        if 'topic_id' in header.groupdict():
            if (unquote(header.group('topic_id')) or None) != data.get('topic_id'):
                raise MAEFError('捕获文件主题与本地记录不一致')
            if (unquote(header.group('title')) or None) != data.get('title'):
                raise MAEFError('捕获文件标题与本地记录不一致')
            try:
                file_relations = _validated_relations(json.loads(unquote(header.group('relations'))))
            except (json.JSONDecodeError, TypeError) as exc:
                raise MAEFError('捕获文件关系元数据无效') from exc
            db_relations = data.get('relations')
            if db_relations is None:
                try:
                    db_relations = json.loads(data.get('relations_json') or '[]')
                except (json.JSONDecodeError, TypeError) as exc:
                    raise MAEFError('本地知识关系元数据无效') from exc
            if file_relations != db_relations:
                raise MAEFError('捕获文件关系与本地记录不一致')
    if 'capture_state' not in header.groupdict():
        # Older headers have no portable current-state fields; preserve compatibility,
        # but still verify the body and any metadata they do carry.
        return None, original
    actor = evidence = ''
    related_ids: list[str] = []
    if data['state'] in ('APPROVED', 'PUBLISHED'):
        approval = store.con.execute('SELECT actor,evidence FROM approvals WHERE knowledge_id=?',
                                     (data['id'],)).fetchone()
        if approval is None:
            raise MAEFError('缺少可用于核对可移植批准快照的审批记录')
        actor, evidence = approval['actor'], approval['evidence']
    elif data['state'] == 'REJECTED':
        event = store.con.execute('SELECT payload FROM events WHERE entity_id=? AND event_type=? '
                                  'ORDER BY id DESC LIMIT 1', (data['id'], 'knowledge.rejected')).fetchone()
        if event is None:
            raise MAEFError('缺少否决事件，无法核对可移植快照')
        decision = _decision_payload(event['payload'], '否决')
        actor, evidence = decision.get('actor', ''), decision.get('evidence', '')
    elif data['state'] == 'CONFLICT':
        event = store.con.execute('SELECT payload FROM events WHERE entity_id=? AND event_type=? '
                                  'ORDER BY id DESC LIMIT 1', (data['id'], 'knowledge.conflict')).fetchone()
        if event is None:
            raise MAEFError('缺少冲突事件，无法核对可移植快照')
        decision = _decision_payload(event['payload'], '冲突')
        actor, evidence = decision.get('actor', ''), decision.get('evidence', '')
        if decision.get('related_id'):
            related_ids = [decision['related_id']]
    expected = _record_header(data, data['state'], data.get('created'), actor=actor,
                              evidence=evidence, related_ids=related_ids)
    if first != expected:
        raise MAEFError('可移植知识快照与本地状态/来源/依据/关联不一致')
    return data['state'], original


def _preflight_lifecycle_snapshot(store: Store, root: Path, data: dict,
                                  expected_state: str) -> bytes:
    """Fail before changing SQLite if the portable record was edited or advanced elsewhere."""
    portable_state, original = _portable_snapshot(store, root, data)
    if portable_state is not None and portable_state != expected_state:
        raise MAEFError('捕获文件生命周期状态已变化，拒绝更改本地状态')
    return original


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
                    header = (_CAPTURE_HEADER.fullmatch(first) or _CAPTURE_HEADER_V1.fullmatch(first)
                              or _LEGACY_CAPTURE_HEADER.fullmatch(first))
                    if not separator or not header or header.group('id') != ident:
                        item['error'] = '捕获文件头无效，不能安全关联数据库记录'
                    else:
                        source_value = (unquote(header.group('source'))
                                        if 'source_ref' in header.groupdict() else header.group('source'))
                        body_sha = digest(body.rstrip('\n').encode('utf-8'))
                        if 'sha256' in header.groupdict() and header.group('sha256') != body_sha:
                            item['error'] = '捕获正文摘要与文件头不一致'
                            found.append(item)
                            continue
                        item.update(category=header.group('category'), source=source_value,
                                    sha256=body_sha)
                        if 'source_ref' in header.groupdict():
                            item.update(source_ref=unquote(header.group('source_ref')),
                                        topic_id=unquote(header.group('topic_id')) or None,
                                        title=unquote(header.group('title')) or None,
                                        state=(header.group('state')),
                                        relations=_validated_relations(json.loads(
                                            unquote(header.group('relations')))))
                            if 'capture_state' in header.groupdict():
                                item['capture_state'] = header.group('capture_state')
                                item['actor'] = unquote(header.group('actor'))
                                item['evidence'] = unquote(header.group('evidence'))
                                item['related_ids'] = json.loads(unquote(header.group('related_ids')))
                except (OSError, UnicodeError, ValueError, MAEFError) as exc:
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


def _published_text(ident: str, evidence: str, content: str, data: dict | None = None,
                    actor: str = '') -> str:
    header = f'<!-- Knowledge: {ident}; Approval: {evidence} -->\n'
    if data and data.get('topic_id'):
        header += _record_header(data, 'PUBLISHED', actor=actor, evidence=evidence) + '\n'
    return header + '\n' + content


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
            status, _ = _target_state(root, data, _published_text(ident, approval['evidence'], content,
                                                                   data, approval['actor']))
            if status != 'matches':
                raise MAEFError('已发布目标缺失或内容已变化')
            return
        if data['state'] != 'APPROVED':
            raise MAEFError('只有 APPROVED 知识可以恢复发布状态')
        previous_snapshot = _preflight_lifecycle_snapshot(store, root, data, 'APPROVED')
        approval = con.execute('SELECT * FROM approvals WHERE knowledge_id=?', (ident,)).fetchone()
        if not approval or approval['sha256'] != data['sha256']:
            raise MAEFError('知识尚未获得与内容匹配的正式批准')
        content = _body(root, data)
        status, _ = _target_state(root, data, _published_text(ident, approval['evidence'], content,
                                                               data, approval['actor']))
        if status != 'matches':
            raise MAEFError('发布目标与已批准内容不完全一致，拒绝更新状态')
        updated = con.execute('UPDATE knowledge SET state="PUBLISHED" WHERE id=? AND state="APPROVED"',
                              (ident,))
        if updated.rowcount != 1:
            raise MAEFError('知识状态已并发变化，请重新检查')
        Store.event(con, 'knowledge.published', ident, {'path': data['proposed_target']})
    _write_lifecycle_snapshot(root, get(store, ident), 'PUBLISHED', actor=approval['actor'],
                              evidence=approval['evidence'], expected_content=previous_snapshot)


def capture(store: Store, root: Path, content: str, *, category: str, source: str, source_ref: str,
            topic_id: str | None = None, title: str | None = None,
            relations: list[dict] | None = None) -> dict:
    if category not in CATEGORIES:
        raise MAEFError(f'未知知识类型: {category}')
    if not content.strip() or not source.strip() or not source_ref.strip():
        raise MAEFError('知识正文、source 和 source_ref 均不能为空')
    if (topic_id is None) != (title is None):
        raise MAEFError('topic_id 与 title 必须同时提供')
    if topic_id is not None and not _TOPIC_ID.fullmatch(topic_id):
        raise MAEFError('topic_id 只能包含小写字母、数字、点和连字符，且不得以分隔符开头或结尾')
    if title is not None and (not title.strip() or len(title) > 200):
        raise MAEFError('title 必须为非空文本且不超过 200 个字符')
    relations = _validated_relations(relations)
    relations_json = json.dumps(relations, ensure_ascii=False, sort_keys=True, separators=(',', ':'))
    # Normalize file-ending newlines before hashing; the on-disk form is canonical.
    content = content.rstrip('\n')
    sha = digest(content.encode('utf-8'))
    source_status = 'UNKNOWN' if source_ref.strip().upper() == 'UNKNOWN' else 'CAPTURED'
    # Serialize duplicate detection and registration through SQLite's existing
    # BEGIN IMMEDIATE transaction so two local writers cannot both capture the
    # same source/content pair. Files left by a failed transaction remain evidence.
    with store.transaction() as con:
        exists = con.execute('SELECT id FROM knowledge WHERE sha256=? AND source_ref=?', (sha, source_ref)).fetchone()
        if exists:
            raise MAEFError(f'重复知识已归档: {exists["id"]}')
        registered = {row['id'] for row in con.execute('SELECT id FROM knowledge')}
        for orphan in _capture_orphans(root, registered):
            if (orphan.get('sha256') == sha and orphan.get('category') == category
                    and orphan.get('source') == source
                    and (orphan.get('source_ref') in (None, source_ref))):
                raise MAEFError(
                    f'发现可能重复的未登记知识文件 {orphan["path"]}；'
                    '为避免重复归档已停止，请先人工核对'
                )
        ident = uid('KNOW')
        location = ('knowledge/sessions' if category == 'session' else 'knowledge/inbox') + f'/{ident}.md'
        path = under(root, location)
        metadata = {'id': ident, 'category': category, 'source': source, 'source_ref': source_ref,
                    'topic_id': topic_id, 'title': title, 'relations': relations,
                    'sha256': sha, 'created': now()}
        header = _record_header(metadata, source_status) + '\n\n'
        exclusive_write(path, header + content + '\n')
        # If registration fails, the transaction rolls back but the capture file
        # remains as evidence for explicit reconciliation; never delete user data.
        con.execute('INSERT INTO knowledge(id,category,source,source_ref,sha256,rel_path,state,proposed_target,created,topic_id,title,relations_json) '
                    'VALUES(?,?,?,?,?,?,?,?,?,?,?,?)',
                    (ident, category, source, source_ref, sha, location, source_status, None,
                     metadata['created'], topic_id, title, relations_json))
        Store.event(con, 'knowledge.captured', ident,
                    {'source_ref': source_ref, 'source_status': source_status, 'topic_id': topic_id,
                     'path': location, 'sha256': sha, 'relations': relations})
    return {'id': ident, 'path': location, 'state': source_status, 'sha256': sha,
            'topic_id': topic_id, 'title': title, 'relations': relations, 'source_status': source_status}


def get(store: Store, ident: str) -> dict:
    row = store.con.execute('SELECT * FROM knowledge WHERE id=?', (ident,)).fetchone()
    if not row:
        raise MAEFError(f'知识记录不存在: {ident}')
    result = dict(row)
    result['relations'] = json.loads(result.get('relations_json') or '[]')
    return result


def list_topic(store: Store, topic_id: str) -> list[dict]:
    if not _TOPIC_ID.fullmatch(topic_id):
        raise MAEFError('topic_id 格式无效')
    records = [dict(row) for row in store.con.execute(
        'SELECT * FROM knowledge WHERE topic_id=? ORDER BY created,id', (topic_id,))]
    for record in records:
        record['relations'] = json.loads(record['relations_json'] or '[]')
    return records


def reject(store: Store, ident: str, actor: str, evidence: str) -> dict:
    """Record an explicit veto without deleting the proposal or its source."""
    if not actor.strip() or not evidence.strip():
        raise MAEFError('否决必须记录提出者和可追溯依据')
    with store.transaction() as con:
        row = con.execute('SELECT * FROM knowledge WHERE id=?', (ident,)).fetchone()
        if row is None:
            raise MAEFError(f'知识记录不存在: {ident}')
        if row['state'] != 'PROPOSED':
            raise MAEFError('只有 PROPOSED 知识可以记录否决')
        if row['source_ref'].strip().upper() == 'UNKNOWN':
            raise MAEFError('来源未知的知识不能进入否决流程')
        previous_snapshot = _preflight_lifecycle_snapshot(store, store.db.parents[2], dict(row), 'PROPOSED')
        con.execute('UPDATE knowledge SET state="REJECTED" WHERE id=? AND state="PROPOSED"', (ident,))
        Store.event(con, 'knowledge.rejected', ident, {'actor': actor, 'evidence': evidence,
                                                       'sha256': row['sha256']})
    result = get(store, ident)
    _write_lifecycle_snapshot(store.db.parents[2], result, 'REJECTED', actor=actor, evidence=evidence,
                              expected_content=previous_snapshot)
    return result


def mark_conflict(store: Store, left_id: str, right_id: str, actor: str, evidence: str) -> dict:
    """Explicitly mark two preserved topic records as conflicting; never infer semantics."""
    if left_id == right_id or not actor.strip() or not evidence.strip():
        raise MAEFError('冲突记录必须包含两个不同条目、记录人和可追溯依据')
    with store.transaction() as con:
        rows = con.execute('SELECT * FROM knowledge WHERE id IN (?,?) ORDER BY id', (left_id, right_id)).fetchall()
        if len(rows) != 2:
            raise MAEFError('冲突涉及的两个知识记录必须都存在')
        left, right = {row['id']: row for row in rows}[left_id], {row['id']: row for row in rows}[right_id]
        if not left['topic_id'] or left['topic_id'] != right['topic_id']:
            raise MAEFError('只有同一已识别主题的记录可以标记为冲突')
        if any(row['state'] not in ('CAPTURED', 'PROPOSED') for row in rows):
            raise MAEFError('只有未批准的 CAPTURED/PROPOSED 记录可以标记为冲突')
        root = store.db.parents[2]
        previous_snapshots = {}
        for row in rows:
            previous_snapshots[row['id']] = _preflight_lifecycle_snapshot(store, root, dict(row), row['state'])
        for ident, related in ((left_id, right_id), (right_id, left_id)):
            con.execute('UPDATE knowledge SET state="CONFLICT" WHERE id=?', (ident,))
            Store.event(con, 'knowledge.conflict', ident,
                        {'related_id': related, 'actor': actor, 'evidence': evidence})
    root = store.db.parents[2]
    _write_lifecycle_snapshot(root, get(store, left_id), 'CONFLICT', actor=actor, evidence=evidence,
                              related_ids=[right_id], expected_content=previous_snapshots[left_id])
    _write_lifecycle_snapshot(root, get(store, right_id), 'CONFLICT', actor=actor, evidence=evidence,
                              related_ids=[left_id], expected_content=previous_snapshots[right_id])
    return {'topic_id': left['topic_id'], 'records': [get(store, left_id), get(store, right_id)],
            'state': 'CONFLICT'}


def propose(store: Store, ident: str, target: str) -> dict:
    from .common import safe_rel
    safe_rel(target, prefixes=('docs',))
    if not target.endswith('.md'):
        raise MAEFError('正式文档目标必须是 Markdown 文件')
    with store.transaction() as con:
        data = get(store, ident)
        if data['state'] != 'CAPTURED':
            raise MAEFError('只有 CAPTURED 知识可提交为提案')
        previous_snapshot = _preflight_lifecycle_snapshot(store, store.db.parents[2], data, 'CAPTURED')
        con.execute('UPDATE knowledge SET state="PROPOSED",proposed_target=? WHERE id=?', (target, ident))
        Store.event(con, 'knowledge.proposed', ident, {'target': target})
    result = get(store, ident)
    _write_lifecycle_snapshot(store.db.parents[2], result, 'PROPOSED', expected_content=previous_snapshot)
    return result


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
    if not actor.strip() or not evidence.strip():
        raise MAEFError('必须记录审批人和可追溯的审批依据')
    with store.transaction() as con:
        row = con.execute('SELECT * FROM knowledge WHERE id=?', (ident,)).fetchone()
        if row is None:
            raise MAEFError(f'知识记录不存在: {ident}')
        data = dict(row)
        if data['state'] != 'PROPOSED':
            raise MAEFError('只有 PROPOSED 知识可批准')
        _body(root, data)
        previous_snapshot = _preflight_lifecycle_snapshot(store, root, data, 'PROPOSED')
        con.execute('INSERT INTO approvals VALUES(?,?,?,?,?)', (ident, actor, evidence, data['sha256'], now()))
        updated = con.execute('UPDATE knowledge SET state="APPROVED" WHERE id=? AND state="PROPOSED"', (ident,))
        if updated.rowcount != 1:
            raise MAEFError('知识状态已并发变化，拒绝沿用旧批准动作')
        Store.event(con, 'knowledge.approved', ident, {'actor': actor, 'evidence': evidence})
    result = get(store, ident)
    _write_lifecycle_snapshot(root, result, 'APPROVED', actor=actor, evidence=evidence,
                              expected_content=previous_snapshot)
    return result


def publish(store: Store, root: Path, ident: str) -> dict:
    data = get(store, ident)
    approval = store.con.execute('SELECT * FROM approvals WHERE knowledge_id=?', (ident,)).fetchone()
    if data['state'] != 'APPROVED' or not approval or approval['sha256'] != data['sha256']:
        raise MAEFError('知识尚未获得与内容匹配的正式批准')
    content = _body(root, data)
    _preflight_lifecycle_snapshot(store, root, data, 'APPROVED')
    expected = _published_text(ident, approval['evidence'], content, data, approval['actor'])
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
            if orphan.get('source_ref'):
                detail = '来源引用已保存在文件头；保留文件，需人工核对后才能处理，不自动登记或批准'
            else:
                detail = '旧格式文件头未保存 source_ref；保留文件，需人工核对，不自动登记或批准'
            issues.append(f'未登记捕获文件 {orphan["id"]}: {orphan["path"]}；{detail}')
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
        else:
            try:
                _portable_snapshot(store, root, data)
            except (MAEFError, OSError, UnicodeError) as exc:
                issues.append(f'{data["id"]} 可移植知识快照无法核对: {exc}；保留现有内容并停止自动恢复')
                continue
        if data['state'] in ('APPROVED', 'PUBLISHED'):
            approval = store.con.execute('SELECT * FROM approvals WHERE knowledge_id=?',
                                         (data['id'],)).fetchone()
            if not approval or approval['sha256'] != data['sha256']:
                issues.append(f'{data["id"]} 缺少与内容匹配的批准记录')
                continue
            try:
                content = _body(root, data)
                expected = _published_text(data['id'], approval['evidence'], content, data,
                                           approval['actor'])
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
