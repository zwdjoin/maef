"""Explicit local Codex rollout projection; no discovery or model calls."""
from __future__ import annotations

import json
from pathlib import Path
import tempfile

from . import usage
from .common import MAEFError

SUPPORTED_VERSIONS = frozenset({'0.178.0-alpha.5'})


def project(source, destination, budget):
    session = None
    sequence = 0
    for row in usage._json_lines(source, budget):
        kind = row.get('type')
        payload = row.get('payload')
        if kind == 'session_meta':
            if session is not None or not isinstance(payload, dict):
                raise MAEFError('invalid Codex session metadata')
            if payload.get('cli_version') not in SUPPORTED_VERSIONS:
                raise MAEFError('unsupported Codex rollout version')
            session = usage._safe_label(payload.get('id'), 'session id', optional=False)
        elif session is None:
            raise MAEFError('Codex session metadata must be first')
        elif kind == 'event_msg' and isinstance(payload, dict) and payload.get('type') == 'token_count':
            info = payload.get('info')
            if info is None:  # rate-limit-only notification
                continue
            if not isinstance(info, dict) or not isinstance(info.get('total_token_usage'), dict):
                raise MAEFError('invalid Codex token usage envelope')
            sequence += 1
            if sequence > usage.MAX_EVENTS:
                raise MAEFError('too many Codex snapshots')
            # Never sum last_token_usage with total, infer zero, or invent resets.
            event = dict(schema=usage.SCHEMA_EVENT, kind='cumulative_usage',
                         provider='codex-native', session_id=session, thread_id=session,
                         counter_id='native-total', snapshot_id=f'snapshot-{sequence}',
                         sequence=sequence, timestamp=row.get('timestamp'),
                         usage={key: info['total_token_usage'].get(key) for key in usage.TOKEN_FIELDS})
            destination.write(json.dumps(event) + '\n')
    if session is None or sequence == 0:
        raise MAEFError('Codex rollout has no usable token snapshots')
    return session


def report(sources, **kwargs):
    # Multiple native streams have unverified parent/child inclusion semantics.
    if len(sources) != 1:
        raise MAEFError('select exactly one native Codex Session; cross-session inclusion is unknown')
    with tempfile.TemporaryDirectory(prefix='maef-native-') as directory:
        path = Path(directory).resolve() / 'usage.jsonl'
        with path.open('w', encoding='utf-8') as destination:
            project(sources[0], destination, [0])
        result = usage.report([path], source_conflicts=[dict(
            kind='codex_native_initial_baseline',
            detail='The first cumulative snapshot is not proof of the Session start; complete Session totals are unknown.',
        )], **kwargs)
    result['warnings'].append('Codex native cumulative snapshots: first snapshot is a baseline, not proof of the Session start; complete Session totals are UNKNOWN. Reported snapshots do not establish child-session coverage. Context model settings are not response model attribution.')
    return result
