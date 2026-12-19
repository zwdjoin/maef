"""Independent arithmetic and hash checks for redacted Codex evidence."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT / 'docs' / 'verification' / 'evidence' / 'g7_v05_codex'
FIXTURES = ROOT / 'tests' / 'fixtures' / 'usage' / 'codex_exec_0_179'
FIELDS = ('input_tokens', 'cached_input_tokens', 'cache_write_input_tokens',
          'output_tokens', 'reasoning_output_tokens', 'total_tokens')


def sha256(path):
    digest = hashlib.sha256()
    with path.open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(chunk)
    return digest.hexdigest()


def read_jsonl(path):
    with path.open(encoding='utf-8') as stream:
        for line_number, line in enumerate(stream, 1):
            if not line.endswith('\n'):
                raise ValueError(f'incomplete fixture line: {path.name}:{line_number}')
            yield json.loads(line)


def recalculate_rollout(path):
    session = None
    records = {}
    sums = {field: 0 for field in FIELDS}
    final_snapshot = None
    token_count_records = 0
    for row in read_jsonl(path):
        if row.get('type') == 'session_meta':
            if session is not None:
                raise ValueError('multiple session metadata rows')
            session = row.get('payload', {}).get('id')
        elif row.get('type') == 'token_usage_record':
            payload = row.get('payload', {})
            response_id = payload.get('response_id')
            if not response_id or payload.get('thread_id') != session:
                raise ValueError('missing or mismatched response identity')
            usage = payload.get('usage')
            signature = (payload.get('model'), tuple((field, usage.get(field)) for field in FIELDS))
            previous = records.get(response_id)
            if previous is not None:
                if previous != signature:
                    raise ValueError('conflicting duplicate response ID')
                continue
            if not isinstance(usage, dict) or any(type(usage.get(field)) is not int or usage[field] < 0
                                                  for field in FIELDS):
                raise ValueError('response usage is incomplete')
            records[response_id] = signature
            for field in FIELDS:
                sums[field] += usage[field]
            snapshot = payload.get('thread_token_usage')
            if snapshot is not None:
                final_snapshot = snapshot
        elif row.get('type') == 'event_msg' and row.get('payload', {}).get('type') == 'token_count':
            token_count_records += 1
            final_snapshot = row.get('payload', {}).get('info', {}).get('total_token_usage')
    if not records or final_snapshot is None:
        raise ValueError('response records or final cumulative snapshot are missing')
    if any(sums[field] != final_snapshot.get(field) for field in FIELDS):
        raise ValueError('response sum differs from final thread snapshot')
    return {'session_alias': session, 'response_records': len(records),
            'unique_response_ids': len(records), 'token_count_snapshots': token_count_records,
            'model_ids': sorted({model for model, _ in records.values()}), 'totals': sums}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--check', action='store_true', help='verify evidence hashes and invariants')
    parser.parse_args()
    manifest = json.loads((EVIDENCE / 'manifest.json').read_text(encoding='utf-8'))
    expected_fixture_hashes = {Path(item['path']).name: item['sha256']
                               for item in manifest['redacted_fixtures']}
    output = {'evidence_manifest_schema': manifest['schema'], 'rollouts': {}, 'all_threads': {},
              'exec_stdout_observations': 0, 'exec_stdout_fixtures': {}}
    totals = {field: 0 for field in FIELDS}
    for alias, thread in (('rollout-A.jsonl', 'thread-A'),
                          ('rollout-B.jsonl', 'thread-B'), ('rollout-C.jsonl', 'thread-C')):
        path = FIXTURES / alias
        if sha256(path) != expected_fixture_hashes[alias]:
            raise ValueError(f'redacted fixture SHA-256 mismatch: {alias}')
        result = recalculate_rollout(path)
        if result['session_alias'] != thread:
            raise ValueError(f'thread alias mismatch: {alias}')
        output['rollouts'][thread] = result
        for field in FIELDS:
            totals[field] += result['totals'][field]
    expected_counts = {'thread-A': (16, 16), 'thread-B': (7, 7), 'thread-C': (2, 2)}
    for thread, (responses, snapshots) in expected_counts.items():
        item = output['rollouts'][thread]
        if (item['response_records'], item['token_count_snapshots']) != (responses, snapshots):
            raise ValueError(f'rollout record count mismatch: {thread}')
    output['all_threads'] = totals
    stdout_observations = list(read_jsonl(EVIDENCE / manifest['exec_stdout_projection']))
    output['exec_stdout_observations'] = len(stdout_observations)
    expected_deltas = [63617, 96808, 113418, 165993, 31239, 353621]
    for item, expected in zip(stdout_observations, expected_deltas, strict=True):
        observed = item['usage']['input_tokens'] + item['usage']['output_tokens']
        if item.get('derived_input_plus_output') != observed or observed != expected:
            raise ValueError('Exec stdout observation mismatch')
        for source in manifest['source_files']:
            if source['alias'] == item['source_alias'] and source['sha256'] != item['source_sha256']:
                raise ValueError('Exec stdout source hash does not match manifest')
    if stdout_observations[-1]['derived_input_plus_output'] != output['rollouts']['thread-A']['totals']['total_tokens']:
        raise ValueError('final Exec stdout observation does not reconcile to Thread A')
    output['exec_stdout_thread_a_cumulative'] = [item['derived_input_plus_output']
                                                  for item in stdout_observations
                                                  if item['thread_alias'] == 'thread-A']
    histories = {}
    for item in manifest['redacted_exec_stdout_fixtures']:
        path = ROOT / item['path']
        if sha256(path) != item['sha256'] or path.stat().st_size != item['bytes']:
            raise ValueError(f"redacted Exec fixture hash/size mismatch: {item['alias']}")
        rows = list(read_jsonl(path))
        starts = [row for row in rows if row.get('type') == 'thread.started']
        completed = [row for row in rows if row.get('type') == 'turn.completed']
        if len(starts) != 1 or len(completed) != 1 or starts[0].get('thread_id') != item['thread_alias']:
            raise ValueError(f"redacted Exec fixture identity mismatch: {item['alias']}")
        usage = completed[0].get('usage')
        if not isinstance(usage, dict) or any(type(usage.get(field)) is not int or usage[field] < 0
                                              for field in FIELDS[:-1]):
            raise ValueError(f"redacted Exec fixture usage mismatch: {item['alias']}")
        total = usage['input_tokens'] + usage['output_tokens']
        histories.setdefault(item['thread_alias'], []).append({**usage, 'total_tokens': total})
    interval_totals = {thread: {field: 0 for field in FIELDS} for thread in histories}
    for thread, snapshots in histories.items():
        for previous, current in zip(snapshots, snapshots[1:]):
            for field in FIELDS:
                if current[field] < previous[field]:
                    raise ValueError(f'Exec cumulative value decreased: {thread}:{field}')
                interval_totals[thread][field] += current[field] - previous[field]
    if interval_totals.get('thread-A', {}).get('total_tokens') != 290004:
        raise ValueError('Exec Thread A observed interval total mismatch')
    output['exec_stdout_fixtures'] = {'snapshots_by_thread': {thread: len(rows) for thread, rows in histories.items()},
                                     'observed_intervals_by_thread': interval_totals,
                                     'first_snapshot_is_session_start': False}
    print(json.dumps(output, sort_keys=True, indent=2))


if __name__ == '__main__':
    main()
