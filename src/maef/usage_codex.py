"""Bounded, deterministic Codex usage ingestion; no model calls or background service."""
from __future__ import annotations

import hashlib
import json
import os
import stat
import tempfile
from datetime import UTC, datetime, timedelta
from pathlib import Path

from . import usage
from .common import MAEFError

SUPPORTED_VERSIONS = frozenset({
    '0.178.0-alpha.5',
    '0.179.0',
    '0.179.0-alpha.5.1',
})
MAX_INDEX_BYTES = 16 * 1024 * 1024
MAX_INDEX_ROWS = 100_000
MAX_DISCOVERY_ENTRIES = 500_000


def _codex_paths(codex_home=None):
    home = Path(codex_home or os.environ.get('CODEX_HOME', Path.home() / '.codex'))
    absolute_home = Path(os.path.abspath(home))
    current = Path(absolute_home.anchor)
    for part in absolute_home.parts[1:]:
        current = current / part
        try:
            if stat.S_ISLNK(os.lstat(current).st_mode):
                raise MAEFError('Codex home path may not contain symlink components')
        except FileNotFoundError as exc:
            raise MAEFError('Codex home does not exist') from exc
    sessions = absolute_home / 'sessions'
    try:
        sessions_stat = os.lstat(sessions)
    except FileNotFoundError as exc:
        raise MAEFError('Codex sessions directory does not exist') from exc
    if stat.S_ISLNK(sessions_stat.st_mode) or not stat.S_ISDIR(sessions_stat.st_mode):
        raise MAEFError('Codex sessions directory does not exist')
    return absolute_home, sessions


def _locate_paths(root, session_ids):
    wanted = set(session_ids)
    found = {session_id: [] for session_id in wanted}
    entries = 0
    date_shards = {}
    for session_id in wanted:
        compact = session_id.replace('-', '')
        if len(compact) != 32 or compact[12] != '7':
            continue
        try:
            created = datetime.fromtimestamp(int(compact[:12], 16) / 1000, UTC).date()
        except (ValueError, OverflowError, OSError):
            continue
        date_shards.setdefault(created, set()).add(session_id)
    for day, shard_ids in date_shards.items():
        year = root / f'{day.year:04d}'
        month = year / f'{day.month:02d}'
        shard = month / f'{day.day:02d}'
        components = (year, month, shard)
        if not all(component.exists() and stat.S_ISDIR(os.lstat(component).st_mode) and
                   not stat.S_ISLNK(os.lstat(component).st_mode) for component in components):
            continue
        for path in shard.glob('rollout-*.jsonl'):
            entries += 1
            stem = path.name[:-6]
            for session_id in shard_ids:
                if stem.endswith('-' + session_id):
                    try:
                        if not stat.S_ISLNK(os.lstat(path).st_mode):
                            found[session_id].append(path)
                    except FileNotFoundError:
                        pass
    unresolved = {session_id for session_id, paths in found.items() if len(paths) != 1}
    if not unresolved:
        return found, entries
    for directory, subdirectories, filenames in os.walk(root, followlinks=False):
        base = Path(directory)
        subdirectories[:] = [name for name in subdirectories
                             if not stat.S_ISLNK(os.lstat(base / name).st_mode)]
        entries += len(subdirectories) + len(filenames)
        if entries > MAX_DISCOVERY_ENTRIES:
            raise MAEFError('Codex session directory listing exceeds the discovery safety limit')
        for name in filenames:
            if not name.endswith('.jsonl'):
                continue
            stem = name[:-6]
            matching_ids = sorted((session_id for session_id in unresolved
                                   if stem == session_id or stem.endswith('-' + session_id)),
                                  key=len, reverse=True)
            if not matching_ids or (len(matching_ids) > 1 and
                                    len(matching_ids[0]) == len(matching_ids[1])):
                continue
            path = base / name
            try:
                if stat.S_ISLNK(os.lstat(path).st_mode):
                    continue
            except FileNotFoundError:
                continue
            if not any(path == existing for existing in found[matching_ids[0]]):
                found[matching_ids[0]].append(path)
    return found, entries


def discover_sessions(session_ids, *, codex_home=None):
    """Resolve caller-specified Session IDs in one bounded directory walk."""
    if not session_ids or len(session_ids) > usage.MAX_SOURCES:
        raise MAEFError('provide between 1 and 128 explicit Codex Session IDs')
    checked = [usage._safe_label(value, 'session id', optional=False) for value in session_ids]
    if len(set(checked)) != len(checked):
        raise MAEFError('duplicate Codex Session IDs are not allowed')
    _, root = _codex_paths(codex_home)
    found, _ = _locate_paths(root, checked)
    result = []
    for session_id in checked:
        matches = found[session_id]
        if len(matches) != 1:
            raise MAEFError('each selected Codex Session ID must resolve to exactly one local rollout')
        with usage._open_regular(matches[0]):
            pass
        result.append(matches[0])
    return result


def _project_identity(cwd):
    if not isinstance(cwd, str) or not cwd or not os.path.isabs(cwd):
        return None
    normalized = os.path.normcase(os.path.realpath(cwd))
    return hashlib.sha256(normalized.encode('utf-8')).hexdigest()[:16]


def _source_type(payload):
    source = payload.get('source')
    originator = payload.get('originator')
    thread_source = payload.get('thread_source')
    if originator == 'codex_exec' or source == 'exec':
        return 'codex_exec_rollout'
    if originator == 'Codex Desktop' or source == 'vscode':
        return 'codex_desktop_rollout'
    if source in ('codex-tui', 'codex_tui') or thread_source in ('codex-tui', 'codex_tui'):
        return 'codex_tui_rollout'
    return 'unknown'


def _meta(row):
    payload = row.get('payload')
    if not isinstance(payload, dict):
        raise MAEFError('invalid Codex session metadata')
    session_id = usage._safe_label(payload.get('id'), 'session id', optional=False)
    version = payload.get('cli_version')
    if version not in SUPPORTED_VERSIONS:
        raise MAEFError('unsupported Codex rollout version')
    source = payload.get('source')
    parent = None
    if isinstance(source, dict):
        subagent = source.get('subagent')
        spawn = subagent.get('thread_spawn') if isinstance(subagent, dict) else None
        if isinstance(spawn, dict):
            parent = usage._safe_label(spawn.get('parent_thread_id'), 'parent thread id', optional=False)
    return session_id, version, parent, _source_type(payload), _project_identity(payload.get('cwd'))


def _read_session_meta(path):
    try:
        with usage._open_regular(path) as stream:
            raw = stream.readline(usage.MAX_LINE_BYTES + 1)
        if not raw or len(raw) > usage.MAX_LINE_BYTES:
            raise MAEFError('Codex rollout metadata line is missing or too large')
        row = json.loads(raw, object_pairs_hook=usage._unique_object, parse_constant=usage._reject_constant)
        if not isinstance(row, dict) or row.get('type') != 'session_meta':
            raise MAEFError('Codex rollout must begin with session metadata')
        return row
    except (OSError, json.JSONDecodeError, UnicodeDecodeError, ValueError, RecursionError) as exc:
        if isinstance(exc, MAEFError):
            raise
        raise MAEFError('cannot safely read Codex rollout metadata') from exc


def _index_sessions(index_path, cutoff, *, selected_ids=None):
    try:
        with usage._open_regular(index_path) as stream:
            stat_before = os.fstat(stream.fileno())
            if stat_before.st_size > MAX_INDEX_BYTES:
                raise MAEFError('Codex session index exceeds the discovery safety limit')
            result = {}
            total = 0
            rows = 0
            while True:
                raw = stream.readline(usage.MAX_LINE_BYTES + 1)
                if not raw:
                    break
                total += len(raw)
                rows += 1
                if len(raw) > usage.MAX_LINE_BYTES or total > MAX_INDEX_BYTES or rows > MAX_INDEX_ROWS:
                    raise MAEFError('Codex session index exceeds the discovery safety limit')
                try:
                    item = json.loads(raw, object_pairs_hook=usage._unique_object,
                                      parse_constant=usage._reject_constant)
                    if not isinstance(item, dict):
                        raise TypeError('index row must be an object')
                    session_id = usage._safe_label(item.get('id'), 'session index id', optional=False)
                    updated = usage._utc(item.get('updated_at'), 'session index updated_at')
                except (json.JSONDecodeError, UnicodeDecodeError, ValueError, AttributeError, TypeError) as exc:
                    raise MAEFError('Codex session index has an unsupported row') from exc
                if updated < cutoff or selected_ids is not None and session_id not in selected_ids:
                    continue
                previous = result.get(session_id)
                if previous is None or updated > previous:
                    result[session_id] = updated
            stat_after = os.fstat(stream.fileno())
            if stat_before.st_size != stat_after.st_size or stat_before.st_mtime_ns != stat_after.st_mtime_ns:
                raise MAEFError('Codex session index changed during discovery; retry the report')
            return result, rows
    except OSError as exc:
        raise MAEFError('cannot safely read Codex session index') from exc


def _date_directory_sessions(root, cutoff, now):
    """Bounded fallback for Codex installations without session_index.jsonl."""
    paths = {}
    entries = 0
    day = cutoff.date()
    last = now.date()
    while day <= last:
        shard = root / f'{day.year:04d}' / f'{day.month:02d}' / f'{day.day:02d}'
        components = (root / f'{day.year:04d}', root / f'{day.year:04d}' / f'{day.month:02d}', shard)
        if all(component.exists() and stat.S_ISDIR(os.lstat(component).st_mode) and
               not stat.S_ISLNK(os.lstat(component).st_mode) for component in components):
            for path in shard.glob('rollout-*.jsonl'):
                entries += 1
                if entries > MAX_DISCOVERY_ENTRIES:
                    raise MAEFError('Codex session date-shard listing exceeds the discovery safety limit')
                row = _read_session_meta(path)
                payload = row.get('payload', {})
                session_id = usage._safe_label(payload.get('id'), 'session id', optional=False)
                paths.setdefault(session_id, []).append(path)
        day += timedelta(days=1)
    return paths


def discover_recent_sessions(*, codex_home=None, project_path=None, all_projects=False,
                             session_ids=None, since=None, lookback_days=30):
    """Find recent rollouts from Codex metadata, inspecting no conversation bodies."""
    if not isinstance(lookback_days, int) or isinstance(lookback_days, bool) or not 1 <= lookback_days <= 3650:
        raise MAEFError('lookback days must be between 1 and 3650')
    if all_projects and project_path is not None:
        raise MAEFError('choose either a project filter or all projects')
    selected_ids = None
    if session_ids is not None:
        if not session_ids:
            raise MAEFError('at least one explicit Session ID is required')
        if len(session_ids) > usage.MAX_SOURCES:
            raise MAEFError('at most 128 Session IDs may be selected')
        checked_ids = [usage._safe_label(value, 'session id', optional=False) for value in session_ids]
        if len(set(checked_ids)) != len(checked_ids):
            raise MAEFError('duplicate Codex Session IDs are not allowed')
        selected_ids = set(checked_ids)
    now = datetime.now(UTC)
    cutoff = usage._utc(since, 'from') if since else now - timedelta(days=lookback_days)
    home, root = _codex_paths(codex_home)
    project_root = None
    if not all_projects:
        project_root = Path(project_path or os.getcwd()).resolve()
        if not project_root.is_dir():
            raise MAEFError('selected project path must be an existing directory')
        project_root = os.path.normcase(os.path.realpath(project_root))
    index_path = home / 'session_index.jsonl'
    if selected_ids is not None:
        indexed = {session_id: now for session_id in selected_ids}
        located, scanned = _locate_paths(root, selected_ids)
        index_rows = 0
        discovery_source = 'explicit_session_ids'
    elif os.path.lexists(index_path):
        if stat.S_ISLNK(os.lstat(index_path).st_mode):
            raise MAEFError('Codex session index may not be a symlink')
        indexed, index_rows = _index_sessions(index_path, cutoff, selected_ids=selected_ids)
        located, scanned = _locate_paths(root, set(indexed)) if indexed else ({}, 0)
        discovery_source = 'session_index.jsonl'
    else:
        indexed = {}
        index_rows = 0
        located = _date_directory_sessions(root, cutoff, now)
        scanned = sum(len(items) for items in located.values())
        discovery_source = 'date_shards_fallback'
    selected = []
    missing = ambiguous = unsupported = unclassified = outside_project = 0
    source_types = {}
    for session_id, updated in sorted(indexed.items(), key=lambda pair: pair[1], reverse=True):
        matches = located.get(session_id, [])
        if not matches:
            missing += 1
            continue
        if len(matches) != 1:
            ambiguous += 1
            continue
        row = _read_session_meta(matches[0])
        meta_payload = row.get('payload', {})
        if meta_payload.get('id') != session_id:
            ambiguous += 1
            continue
        try:
            meta = _meta(row)
        except MAEFError as exc:
            if 'unsupported Codex rollout version' in str(exc):
                unsupported += 1
                continue
            raise
        cwd = meta_payload.get('cwd')
        if project_root is not None:
            if not isinstance(cwd, str) or not os.path.isabs(cwd):
                unclassified += 1
                continue
            normalized_cwd = os.path.normcase(os.path.realpath(cwd))
            try:
                if os.path.commonpath((project_root, normalized_cwd)) != project_root:
                    outside_project += 1
                    continue
            except ValueError:
                outside_project += 1
                continue
        source_types[meta[3]] = source_types.get(meta[3], 0) + 1
        selected.append(matches[0])
        if len(selected) > usage.MAX_SOURCES:
            raise MAEFError('more than 128 Codex Sessions matched; narrow the project or time window')
    if not indexed and located:
        for session_id, matches in located.items():
            if len(matches) != 1:
                ambiguous += 1
                continue
            row = _read_session_meta(matches[0])
            payload = row.get('payload', {})
            try:
                meta = _meta(row)
            except MAEFError:
                unsupported += 1
                continue
            cwd = payload.get('cwd')
            if project_root is not None:
                if not isinstance(cwd, str) or not os.path.isabs(cwd):
                    unclassified += 1
                    continue
                normalized_cwd = os.path.normcase(os.path.realpath(cwd))
                try:
                    if os.path.commonpath((project_root, normalized_cwd)) != project_root:
                        outside_project += 1
                        continue
                except ValueError:
                    outside_project += 1
                    continue
            source_types[meta[3]] = source_types.get(meta[3], 0) + 1
            selected.append(matches[0])
            if len(selected) > usage.MAX_SOURCES:
                raise MAEFError('more than 128 Codex Sessions matched; narrow the project or time window')
    summary = {
        'index': discovery_source,
        'index_rows_read': index_rows,
        'candidate_sessions': len(indexed) if indexed else sum(len(value) for value in located.values()),
        'rollouts_selected': len(selected),
        'rollouts_missing': missing,
        'ambiguous_rollouts': ambiguous,
        'unsupported_versions': unsupported,
        'unclassified_cwd': unclassified,
        'outside_project': outside_project,
        'directory_entries_examined': scanned,
        'source_types': source_types,
        'window_from': None if selected_ids is not None else cutoff.isoformat(),
        'lookback_days': None if selected_ids is not None else (lookback_days if since is None else None),
        'session_ids_explicit': selected_ids is not None,
        'project_filtered': project_root is not None,
        'project_id': (_project_identity(project_root) if project_root is not None else None),
    }
    return selected, summary


def project(source, destination, budget):
    session = None
    sequence = 0
    response_sum = {field: 0 for field in usage.TOKEN_FIELDS}
    seen_responses = {}
    final_thread_snapshot = None
    snapshot_monotonic = True
    previous_snapshot = None
    has_response_records = False
    if len(budget) < 2:
        budget.append(False)
    budget[1] = False
    for line_number, row in enumerate(usage._json_lines(source, budget, allow_partial_tail=True), 1):
        kind = row.get('type')
        payload = row.get('payload')
        if kind == 'session_meta':
            if session is not None or not isinstance(payload, dict):
                raise MAEFError('invalid Codex session metadata')
            session, version, parent, source_type, project_id = _meta(row)
        elif session is None:
            raise MAEFError('Codex session metadata must be first')
        elif kind == 'token_usage_record' and isinstance(payload, dict):
            sequence += 1
            if sequence > usage.MAX_EVENTS:
                raise MAEFError('too many Codex usage records')
            thread_id = usage._safe_label(payload.get('thread_id'), 'thread id', optional=False)
            response_id = usage._safe_label(payload.get('response_id'), 'response id', optional=False)
            native_session = usage._safe_label(payload.get('session_id'), 'session id', optional=False)
            if thread_id != session or native_session != (parent or session):
                raise MAEFError('Codex token record does not match its session metadata')
            model = usage._safe_label(payload.get('model'), 'model id')
            turn_id = usage._safe_label(payload.get('turn_id'), 'turn id')
            root_turn_id = usage._safe_label(payload.get('root_turn_id'), 'root turn id')
            native_timestamp = row.get('timestamp')
            timestamp_field = 'timestamp'
            if native_timestamp is None and payload.get('timestamp') is not None:
                native_timestamp = payload['timestamp']
                timestamp_field = 'payload.timestamp'
            token_provenance = {field: {'status': 'native_observed', 'source_field': f'payload.usage.{field}'}
                                for field in usage.TOKEN_FIELDS}
            record = {'schema': usage.SCHEMA_EVENT, 'kind': 'response_usage', 'provider': 'codex-native',
                      'session_id': native_session, 'thread_id': thread_id, 'agent_id': thread_id,
                      'parent_agent_id': parent, 'project_id': project_id,
                      'turn_id': turn_id, 'root_turn_id': root_turn_id,
                      'response_id': response_id, 'event_id': response_id, 'model_id': model,
                      'timestamp': native_timestamp, 'usage': payload.get('usage'),
                      'source_type': source_type, 'source_id': thread_id,
                      'evidence_reference': {'source_file_id': thread_id, 'line': line_number},
                      'field_provenance': {
                          'session_id': {'status': 'native_observed', 'source_field': 'payload.session_id'},
                          'thread_id': {'status': 'native_observed', 'source_field': 'payload.thread_id'},
                          'turn_id': ({'status': 'native_observed', 'source_field': 'payload.turn_id'} if turn_id else
                                      {'status': 'unknown', 'reason': 'not_present_in_rollout'}),
                          'root_turn_id': ({'status': 'native_observed', 'source_field': 'payload.root_turn_id'} if root_turn_id else
                                           {'status': 'unknown', 'reason': 'not_present_in_rollout'}),
                          'event_id': {'status': 'native_observed', 'source_field': 'payload.response_id'},
                          'agent_id': {'status': 'derived', 'source_field': 'payload.thread_id'},
                          'parent_agent_id': ({'status': 'native_observed', 'source_field': 'session_meta.payload.source.subagent.thread_spawn.parent_thread_id'}
                                              if parent else {'status': 'unknown', 'reason': 'root_agent_has_no_parent'}),
                          'project_id': ({'status': 'derived', 'source_field': 'session_meta.payload.cwd'}
                                         if project_id else {'status': 'unknown', 'reason': 'working_directory_missing'}),
                          'source_type': ({'status': 'derived', 'source_field': 'session_meta.payload.source_originator'}
                                          if source_type != 'unknown' else
                                          {'status': 'unknown', 'reason': 'source_metadata_unrecognized'}),
                          'model_id': ({'status': 'native_observed', 'source_field': 'payload.model'} if model else
                                       {'status': 'unknown', 'reason': 'not_present_in_rollout'}),
                          'timestamp': ({'status': 'native_observed', 'source_field': timestamp_field}
                                        if native_timestamp is not None else
                                        {'status': 'unknown', 'reason': 'not_present_in_rollout'}),
                          **token_provenance,
                          'cost': {'status': 'unknown', 'reason': 'not_present_in_rollout'},
                          'completeness': {'status': 'derived', 'source_field': 'full_session_coverage_not_proven'},
                      },
                      'completeness': 'partial', 'cost': None, 'cost_source': 'unknown'}
            destination.write(json.dumps(record) + '\n')
            parsed_usage = usage._usage_fields({'usage': payload.get('usage')})
            if any(parsed_usage[field] is None for field in usage.TOKEN_FIELDS):
                snapshot_monotonic = False
            signature = (tuple((field, parsed_usage[field]) for field in usage.TOKEN_FIELDS),
                         native_timestamp, thread_id, turn_id, model)
            previous_response = seen_responses.get(response_id)
            if previous_response is None and all(parsed_usage[field] is not None for field in usage.TOKEN_FIELDS):
                seen_responses[response_id] = signature
                response_sum = {field: response_sum[field] + parsed_usage[field] for field in usage.TOKEN_FIELDS}
            elif previous_response != signature:
                snapshot_monotonic = False
            has_response_records = True
            thread_usage = payload.get('thread_token_usage')
            if thread_usage is not None:
                current = usage._usage_fields({'usage': thread_usage})
                if (any(current[field] is None for field in usage.TOKEN_FIELDS) or
                        previous_snapshot is not None and
                        any(current[field] < previous_snapshot[field] for field in usage.TOKEN_FIELDS)):
                    snapshot_monotonic = False
                previous_snapshot = current
                final_thread_snapshot = current
        elif kind == 'event_msg' and isinstance(payload, dict) and payload.get('type') == 'token_count':
            if version != '0.178.0-alpha.5':
                # In newer rollouts, response rows and cumulative snapshots overlap.
                continue
            info = payload.get('info')
            if info is None:
                continue
            if not isinstance(info, dict) or not isinstance(info.get('total_token_usage'), dict):
                raise MAEFError('invalid Codex token usage envelope')
            sequence += 1
            if sequence > usage.MAX_EVENTS:
                raise MAEFError('too many Codex snapshots')
            event = {'schema': usage.SCHEMA_EVENT, 'kind': 'cumulative_usage',
                     'provider': 'codex-native', 'session_id': session, 'thread_id': session,
                     'counter_id': 'native-total', 'snapshot_id': f'snapshot-{sequence}',
                     'sequence': sequence, 'timestamp': row.get('timestamp', payload.get('timestamp')),
                     'source_type': source_type, 'source_id': session, 'project_id': project_id,
                     'usage': {key: info['total_token_usage'].get(key) for key in usage.TOKEN_FIELDS}}
            destination.write(json.dumps(event) + '\n')
    incomplete = bool(budget[1])
    budget[1] = False
    if session is None or sequence == 0:
        raise MAEFError('Codex rollout has no usable token snapshots')
    reconciled = bool(not incomplete and has_response_records and snapshot_monotonic and
                      final_thread_snapshot is not None and
                      all(response_sum[field] == final_thread_snapshot[field] for field in usage.TOKEN_FIELDS))
    return session, version, parent, reconciled, incomplete, source_type, project_id


def report(sources, **kwargs):
    sources = list(sources)
    if not sources:
        raise MAEFError('no Codex rollout sources were selected')
    if len(sources) > usage.MAX_SOURCES:
        raise MAEFError('too many native Codex Sessions')
    with tempfile.TemporaryDirectory(prefix='maef-native-') as directory:
        normalized, metadata = [], []
        byte_budget = [0, False]
        for index, source in enumerate(sources):
            path = Path(directory).resolve() / f'usage-{index}.jsonl'
            with path.open('w', encoding='utf-8') as destination:
                metadata.append(project(source, destination, byte_budget))
            normalized.append(path)
        if len(normalized) > 1 and any(item[1] == '0.178.0-alpha.5' for item in metadata):
            raise MAEFError('legacy cumulative-only Codex streams cannot be combined across Sessions')
        legacy = any(item[1] == '0.178.0-alpha.5' for item in metadata)
        conflicts = ([{'kind': 'codex_native_initial_baseline',
                       'detail': 'The first cumulative snapshot is not proof of the Session start; complete Session totals are unknown.'}]
                     if legacy else [])
        conflicts.extend({'kind': 'codex_native_snapshot_mismatch', 'source': index,
                          'detail': ('The rollout changed or ended with an incomplete JSONL record during reading.' if item[4]
                                     else 'Selected response records do not reconcile with the final native thread snapshot.')}
                         for index, item in enumerate(metadata)
                         if item[1] != '0.178.0-alpha.5' and (not item[3] or item[4]))
        result = usage.report(normalized, source_conflicts=conflicts, **kwargs)
    result['warnings'] = [warning for warning in result['warnings']
                          if warning != 'Input schema is MAEF normalized v1; native host log compatibility is not verified.']
    result['source_completeness'] = {'status': 'unknown',
                                     'reason': 'local rollout files do not prove complete Session lifecycle coverage'}
    result['source_types'] = sorted({item[5] for item in metadata})
    result['rollouts_read'] = len(metadata)
    thread_ids = {item[0] for item in metadata}
    parents = {item[2] for item in metadata if item[2]}
    if parents - thread_ids:
        result['warnings'].append('One or more child Agent parent Sessions were not selected; cross-Agent completeness is partial.')
    if legacy:
        result['warnings'].append('Legacy cumulative-only rollouts remain baseline-only; complete Session totals are UNKNOWN.')
    if any(item[1] != '0.178.0-alpha.5' for item in metadata):
        result['warnings'].append('Response usage describes observed rollout records; complete Session totals remain UNKNOWN, and billing remains UNKNOWN.')
        has_parent_child_conflict = any(item['kind'] == 'parent_child_scope_ambiguous'
                                        for item in result['coverage']['conflicts'])
        if has_parent_child_conflict:
            result['warnings'].append('combined parent/child totals remain UNKNOWN because usage inclusion semantics are not established.')
        elif len(thread_ids) > 1 and parents:
            result['warnings'].append('Parent/child Session linkage is observed, but usage inclusion semantics are not established; combined totals remain UNKNOWN.')
        if not all(item[3] for item in metadata if item[1] != '0.178.0-alpha.5'):
            result['warnings'].append('At least one rollout did not reconcile with its final thread snapshot or changed during reading; affected totals are UNKNOWN.')
    return result


def report_exec_json(sources, **kwargs):
    """Parse explicit `codex exec --json` streams as cumulative observations only."""
    sources = list(sources)
    if not sources or len(sources) > usage.MAX_SOURCES:
        raise MAEFError('provide between 1 and 128 Exec JSONL sources')
    if kwargs.get('start') or kwargs.get('until') or kwargs.get('rates') or kwargs.get('links'):
        raise MAEFError('Exec JSONL has no verified timestamps or task links; time/rate/link filters are unsupported')
    dimensions = kwargs.get('group_by') or ['source_type', 'thread_id', 'model_id']
    allowed_dimensions = {'source_type', 'thread_id', 'session_id', 'model_id', 'turn_id', 'agent_id', 'parent_agent_id'}
    if not isinstance(dimensions, (list, tuple)) or not dimensions or set(dimensions) - allowed_dimensions:
        raise MAEFError('unsupported Exec JSONL group-by dimension')
    fields = usage.TOKEN_FIELDS
    snapshots = {}
    event_refs = []
    duplicates = 0
    conflicts = []
    byte_budget = [0, False]
    raw_records = 0
    for index, source in enumerate(sources):
        thread_id = None
        rows_written = 0
        for line_number, row in enumerate(usage._json_lines(source, byte_budget), 1):
            kind = row.get('type')
            if kind == 'thread.started':
                current = usage._safe_label(row.get('thread_id'), 'thread id', optional=False)
                if thread_id is not None and thread_id != current:
                    raise MAEFError('one Exec JSONL source contains multiple Thread IDs')
                thread_id = current
            elif kind == 'turn.completed':
                if thread_id is None:
                    raise MAEFError('Exec turn.completed appeared before thread.started')
                raw_usage = row.get('usage')
                if not isinstance(raw_usage, dict):
                    raise MAEFError('Exec turn.completed requires a usage object')
                parsed = usage._usage_fields({'usage': raw_usage})
                raw_records += 1
                if parsed['total_tokens'] is None and parsed['input_tokens'] is not None and parsed['output_tokens'] is not None:
                    parsed['total_tokens'] = parsed['input_tokens'] + parsed['output_tokens']
                rows_written += 1
                history = snapshots.setdefault(thread_id, [])
                if history and history[-1][0] == parsed:
                    duplicates += 1
                    continue
                history.append((parsed, index, line_number))
                event_refs.append({'_source': index, '_line': line_number})
        if rows_written == 0:
            raise MAEFError('Exec JSONL source has no turn.completed usage records')

    # Exec exposes cumulative snapshots without timestamps. Use source order for
    # interval arithmetic, retain the first observed value as an unknown start
    # baseline, and never synthesize dates or claim complete Session totals.
    grouped = {}
    subtotal_by_thread = {}
    for thread_id, history in snapshots.items():
        deltas = []
        broken = False
        previous = None
        for current, source_index, line_number in history:
            if previous is None:
                previous = current
                continue
            delta = {}
            if any(current[field] is not None and previous[field] is not None and current[field] < previous[field]
                   for field in fields):
                conflicts.append({'kind': 'exec_snapshot_decrease', 'source': source_index, 'line': line_number})
                broken = True
            for field in fields:
                delta[field] = (None if broken or current[field] is None or previous[field] is None
                                else current[field] - previous[field])
            if (delta['input_tokens'] is not None and delta['cached_input_tokens'] is not None and
                    delta['cached_input_tokens'] > delta['input_tokens']):
                conflicts.append({'kind': 'invalid_cumulative_subset_delta', 'source': source_index,
                                  'line': line_number})
                delta = {field: None for field in fields}
            deltas.append(delta)
            previous = current
        subtotal_by_thread[thread_id] = deltas
        key = tuple(('codex_exec_json' if dim == 'source_type' else thread_id if dim == 'thread_id'
                     else 'unknown') for dim in dimensions)
        grouped.setdefault(key, []).extend(deltas)

    def metric_usage(items):
        return {field: (sum(item[field] for item in items)
                        if items and all(item[field] is not None for item in items) else None)
                for field in fields}

    group_rows = []
    for key, items in sorted(grouped.items(), key=lambda pair: tuple(str(value) for value in pair[0])):
        totals = metric_usage(items)
        refs = {'records': [f"source_{item['_source'] + 1}:line_{item['_line']}" for item in event_refs[:20]],
                'truncated': len(event_refs) > 20}
        group_rows.append({'dimensions': dict(zip(dimensions, key)), 'events': len(items),
                           'tokens': {field: usage._metric(value, 'tokens', 'partial_observed' if value is not None else 'unknown',
                                                          None if value is not None else 'field_missing_or_first_snapshot_baseline',
                                                          evidence_ref=refs) for field, value in totals.items()},
                           'estimated_credits': usage._metric(None, 'Credits', 'unknown', 'no_verified_rate_or_actual_charge'),
                           'api_equivalent': usage._metric(None, 'USD', 'unknown', 'no_verified_rate_or_actual_charge')})
    observed_deltas = [delta for rows in subtotal_by_thread.values() for delta in rows]
    subtotal = metric_usage(observed_deltas)
    complete_deltas = sum(all(value is not None for value in row.values()) for row in observed_deltas)
    totals = {field: usage._metric(None, 'tokens', 'unknown', 'first_snapshot_is_not_session_start')
              for field in fields + ('ordinary_input_tokens',)}
    totals['known_subtotal'] = {field: usage._metric(value, 'tokens', 'partial_observed' if value is not None else 'unknown',
                                                     'observed_snapshot_intervals_only' if value is not None else 'field_missing_or_no_interval')
                                for field, value in {**subtotal, 'ordinary_input_tokens': (
                                    subtotal['input_tokens'] - subtotal['cached_input_tokens']
                                    if subtotal['input_tokens'] is not None and subtotal['cached_input_tokens'] is not None else None)}.items()}
    for name in ('estimated_credits', 'provider_estimated_credits', 'rate_estimated_credits', 'actual_credits', 'api_equivalent'):
        totals[name] = usage._metric(None, 'Credits' if 'credits' in name else 'USD', 'unknown', 'no_verified_actual_charge_or_rate')
    totals['subscription_quota'] = []
    result = {'report_version': 1, 'sources': [f'source_{index + 1}' for index in range(len(sources))],
              'window': {'from': None, 'until': None}, 'rate_snapshot': {'version': None, 'sha256': None,
              'entries': 0, 'sources': [], 'provenance': 'not_applicable'}, 'group_by': list(dimensions),
              'groups': group_rows, 'features': [], 'comparisons': [], 'activities': {}, 'totals': totals,
              'coverage': {'records_read': raw_records,
              'records_in_window': raw_records, 'response_records': 0,
              'cumulative_snapshots': sum(len(items) for items in snapshots.values()),
              'cumulative_deltas_used': len(observed_deltas), 'selected_token_records': len(observed_deltas),
              'complete_selected_token_records': complete_deltas,
              'record_coverage_ratio': complete_deltas / len(observed_deltas) if observed_deltas else None,
              'duplicates_removed': duplicates, 'conflicts': conflicts,
              'overlapping_cumulative_excluded': 0, 'parent_selected_excluded_child_or_duplicate_views': 0,
              'unattributed_token_records': len(observed_deltas), 'unknown_model_records': len(observed_deltas),
              'token_scope': 'partial'},
              'warnings': ['Exec turn.completed.usage is treated as cumulative Thread snapshots, never per-turn increments.',
              'The first observed snapshot is not proven to be the Session start; complete Session totals are UNKNOWN.',
              'Exec JSONL timestamps, Turn IDs, model identity, Agent relations, and billing are UNKNOWN.',
              'total_tokens is derived as input_tokens + output_tokens only when both native fields are present.']}
    result['source_completeness'] = {'status': 'unknown',
                                     'reason': 'Exec stdout provides cumulative observations, not a proven Session start or complete rollout'}
    result['warnings'].append('Do not add this report to a local-rollout report for the same Thread.')
    return usage._anonymize_report(result)


def auto_report(*, codex_home=None, project_path=None, all_projects=False, session_ids=None,
                since=None, lookback_days=30, **kwargs):
    sources, discovery = discover_recent_sessions(
        codex_home=codex_home, project_path=project_path, all_projects=all_projects,
        session_ids=session_ids, since=since, lookback_days=lookback_days)
    if not sources:
        raise MAEFError('no supported Codex rollouts matched; narrow or change the project/time filter')
    result = report(sources, **kwargs)
    result['discovery'] = discovery
    return result
