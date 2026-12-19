"""Explicit, bounded Codex rollout projection; no ambient log scanning or model calls."""
from __future__ import annotations

import json
import os
import stat
import tempfile
from pathlib import Path

from . import usage
from .common import MAEFError

SUPPORTED_VERSIONS = frozenset({'0.178.0-alpha.5', '0.179.0'})


def discover_sessions(session_ids, *, codex_home=None):
    """Resolve only caller-supplied session IDs under the local sessions directory."""
    if not session_ids or len(session_ids) > usage.MAX_SOURCES:
        raise MAEFError('provide between 1 and 128 explicit Codex Session IDs')
    root = Path(codex_home or os.environ.get('CODEX_HOME', Path.home() / '.codex')) / 'sessions'
    absolute_root = Path(os.path.abspath(root))
    current = Path(absolute_root.anchor)
    for part in absolute_root.parts[1:]:
        current = current / part
        try:
            if stat.S_ISLNK(os.lstat(current).st_mode):
                raise MAEFError('Codex sessions paths may not contain symlink components')
        except FileNotFoundError as exc:
            raise MAEFError('Codex sessions directory does not exist') from exc
    if not absolute_root.is_dir():
        raise MAEFError('Codex sessions path must be a directory')
    root = absolute_root
    result = []
    for session_id in session_ids:
        session_id = usage._safe_label(session_id, 'session id', optional=False)
        matches = []
        for directory, subdirectories, filenames in os.walk(root, followlinks=False):
            base = Path(directory)
            subdirectories[:] = [name for name in subdirectories
                                 if not stat.S_ISLNK(os.lstat(base / name).st_mode)]
            matches.extend(base / name for name in filenames
                           if name in (f'{session_id}.jsonl', f'rollout-{session_id}.jsonl') or
                           name.endswith(f'-{session_id}.jsonl'))
        if len(matches) != 1:
            raise MAEFError('each selected Codex Session ID must resolve to exactly one local rollout')
        # Validate the entire discovered path without reading its content.
        with usage._open_regular(matches[0]):
            pass
        result.append(matches[0])
    if len({str(path) for path in result}) != len(result):
        raise MAEFError('duplicate Codex Session IDs are not allowed')
    return result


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
    return session_id, version, parent


def project(source, destination, budget):
    session = None
    sequence = 0
    response_sum = {field: 0 for field in usage.TOKEN_FIELDS}
    seen_responses = {}
    final_thread_snapshot = None
    snapshot_monotonic = True
    previous_snapshot = None
    has_response_records = False
    for line_number, row in enumerate(usage._json_lines(source, budget), 1):
        kind = row.get('type')
        payload = row.get('payload')
        if kind == 'session_meta':
            if session is not None or not isinstance(payload, dict):
                raise MAEFError('invalid Codex session metadata')
            session, version, parent = _meta(row)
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
            model = usage._safe_label(payload.get('model'), 'model id', optional=False)
            token_provenance = {field: {'status': 'native_observed', 'source_field': f'payload.usage.{field}'}
                                for field in usage.TOKEN_FIELDS}
            record = {'schema': usage.SCHEMA_EVENT, 'kind': 'response_usage', 'provider': 'codex-native',
                          'session_id': native_session, 'thread_id': thread_id, 'agent_id': thread_id,
                          'parent_agent_id': parent, 'turn_id': payload.get('turn_id'),
                          'root_turn_id': payload.get('root_turn_id'), 'response_id': response_id,
                          'event_id': response_id, 'model_id': model, 'timestamp': row.get('timestamp'),
                          'usage': payload.get('usage'),
                          'source_type': 'codex_local_rollout', 'source_id': thread_id,
                          'evidence_reference': {'source_file_id': thread_id, 'line': line_number},
                          'field_provenance': {
                              'session_id': {'status': 'native_observed', 'source_field': 'payload.session_id'},
                              'thread_id': {'status': 'native_observed', 'source_field': 'payload.thread_id'},
                              'turn_id': {'status': 'native_observed', 'source_field': 'payload.turn_id'},
                              'event_id': {'status': 'native_observed', 'source_field': 'payload.response_id'},
                              'agent_id': {'status': 'derived', 'source_field': 'payload.thread_id'},
                              'parent_agent_id': ({'status': 'native_observed', 'source_field': 'session_meta.payload.source.subagent.thread_spawn.parent_thread_id'}
                                                  if parent else {'status': 'unknown', 'reason': 'root_agent_has_no_parent'}),
                              'model_id': {'status': 'native_observed', 'source_field': 'payload.model'},
                              'timestamp': {'status': 'native_observed', 'source_field': 'timestamp'},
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
                         row.get('timestamp'), thread_id, payload.get('turn_id'), model)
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
                if any(current[field] is None for field in usage.TOKEN_FIELDS) or previous_snapshot is not None and any(current[field] < previous_snapshot[field] for field in usage.TOKEN_FIELDS):
                    snapshot_monotonic = False
                previous_snapshot = current
                final_thread_snapshot = current
        elif kind == 'event_msg' and isinstance(payload, dict) and payload.get('type') == 'token_count':
            # In 0.179.0 rollouts, response-level records are authoritative for
            # summation. The legacy token_count snapshots overlap those records.
            if version == '0.179.0':
                continue
            info = payload.get('info')
            if info is None:  # rate-limit-only notification
                continue
            if not isinstance(info, dict) or not isinstance(info.get('total_token_usage'), dict):
                raise MAEFError('invalid Codex token usage envelope')
            sequence += 1
            if sequence > usage.MAX_EVENTS:
                raise MAEFError('too many Codex snapshots')
            # Never sum last_token_usage with total, infer zero, or invent resets.
            event = {'schema': usage.SCHEMA_EVENT, 'kind': 'cumulative_usage',
                         'provider': 'codex-native', 'session_id': session, 'thread_id': session,
                         'counter_id': 'native-total', 'snapshot_id': f'snapshot-{sequence}',
                         'sequence': sequence, 'timestamp': row.get('timestamp'),
                         'usage': {key: info['total_token_usage'].get(key) for key in usage.TOKEN_FIELDS}}
            destination.write(json.dumps(event) + '\n')
    if session is None or sequence == 0:
        raise MAEFError('Codex rollout has no usable token snapshots')
    reconciled = bool(has_response_records and snapshot_monotonic and final_thread_snapshot is not None and
                      all(response_sum[field] == final_thread_snapshot[field] for field in usage.TOKEN_FIELDS))
    return session, version, parent, reconciled


def report(sources, **kwargs):
    if len(sources) > usage.MAX_SOURCES:
        raise MAEFError('too many native Codex Sessions')
    with tempfile.TemporaryDirectory(prefix='maef-native-') as directory:
        normalized, metadata = [], []
        for index, source in enumerate(sources):
            path = Path(directory).resolve() / f'usage-{index}.jsonl'
            with path.open('w', encoding='utf-8') as destination:
                metadata.append(project(source, destination, [0]))
            normalized.append(path)
        if len(normalized) > 1 and any(item[1] == '0.178.0-alpha.5' for item in metadata):
            raise MAEFError('legacy cumulative-only Codex streams cannot be combined across Sessions')
        legacy = any(item[1] == '0.178.0-alpha.5' for item in metadata)
        conflicts = ([{'kind': 'codex_native_initial_baseline', 'detail': 'The first cumulative snapshot is not proof of the Session start; complete Session totals are unknown.'}]
                     if legacy else [])
        conflicts.extend({'kind': 'codex_native_snapshot_mismatch', 'source': index,
                              'detail': 'Selected response records do not reconcile with the final native thread snapshot.'}
                         for index, item in enumerate(metadata) if item[1] == '0.179.0' and not item[3])
        result = usage.report(normalized, source_conflicts=conflicts, **kwargs)
    result['warnings'] = [warning for warning in result['warnings']
                          if warning != 'Input schema is MAEF normalized v1; native host log compatibility is not verified.']
    result['source_completeness'] = {'status': 'unknown',
                                     'reason': 'local rollout file does not prove complete Session lifecycle coverage'}
    thread_ids = {item[0] for item in metadata}
    parents = {item[2] for item in metadata if item[2]}
    if parents - thread_ids:
        result['warnings'].append('One or more child Agent parent Sessions were not selected; cross-Agent completeness is partial.')
    if any(item[1] == '0.178.0-alpha.5' for item in metadata):
        result['warnings'].append('Legacy cumulative-only rollouts remain baseline-only; complete Session totals are UNKNOWN.')
    if any(item[1] == '0.179.0' for item in metadata):
        result['warnings'].append('0.179.0 token_usage_record rows provide observed response usage and native model/thread attribution; use explicit Session IDs. Local rollout coverage and billing are not independently certified.')
        result['warnings'].append('Reported 0.179.0 amounts describe selected observed response records; complete Session totals remain UNKNOWN because rollout file coverage cannot be proven.')
        if len(thread_ids) > 1 and parents:
            result['warnings'].append('Parent/child Session linkage is observed, but Codex usage inclusion semantics are not formally guaranteed; combined parent/child totals remain UNKNOWN.')
        if not all(item[3] for item in metadata if item[1] == '0.179.0'):
            result['warnings'].append('At least one 0.179.0 thread snapshot did not reconcile with the selected response records; treat the affected scope as incomplete.')
    return result
