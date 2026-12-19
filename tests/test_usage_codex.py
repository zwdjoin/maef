import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from maef import usage_codex
from maef.common import MAEFError


class NativeUsageTests(unittest.TestCase):
    def run_rows(self, rows):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d).resolve() / 'native.jsonl'
            p.write_text('\n'.join(json.dumps(r) for r in rows))
            return usage_codex.report([p])

    def rows(self):
        rows = [{'type': 'session_meta', 'payload': {'id': 'session-1', 'cli_version': '0.178.0-alpha.5', 'cwd': 'PRIVATE'}}]
        for n in [100, 100, 135]:
            rows.append({'type': 'event_msg', 'timestamp': f'2026-12-17T00:00:0{len(rows)}Z', 'payload': {'type': 'token_count', 'info': {'total_token_usage': {'input_tokens': n, 'cached_input_tokens': 0, 'output_tokens': 0, 'total_tokens': n, 'reasoning_output_tokens': 0, 'cache_write_input_tokens': 0}, 'last_token_usage': {'total_tokens': 99999}}}})
        return rows

    def modern_rows(self, thread='thread-1', session='thread-1', parent=None, root='turn-1'):
        source = {'subagent': {'thread_spawn': {'parent_thread_id': parent}}} if parent else 'exec'
        rows = [{'type': 'session_meta', 'payload': {'id': thread, 'cli_version': '0.179.0', 'source': source}}]
        total = 0
        for index, amount in enumerate((11, 7), 1):
            total += amount
            rows.append({'type': 'token_usage_record', 'timestamp': f'2026-12-19T00:00:0{index}Z', 'payload': {
                'thread_id': thread, 'session_id': session, 'turn_id': f'turn-{index}', 'root_turn_id': root,
                'response_id': f'{thread}-response-{index}', 'model': 'gpt-6-luna',
                'usage': {'input_tokens': amount, 'cached_input_tokens': 0, 'cache_write_input_tokens': 0,
                           'output_tokens': 0, 'reasoning_output_tokens': 0, 'total_tokens': amount},
                'turn_token_usage': {'input_tokens': amount, 'cached_input_tokens': 0, 'cache_write_input_tokens': 0,
                                      'output_tokens': 0, 'reasoning_output_tokens': 0, 'total_tokens': amount},
                'thread_token_usage': {'input_tokens': total, 'cached_input_tokens': 0, 'cache_write_input_tokens': 0,
                                        'output_tokens': 0, 'reasoning_output_tokens': 0, 'total_tokens': total}}})
        return rows

    def write_rows(self, path, rows):
        path.write_text('\n'.join(json.dumps(r) for r in rows) + '\n')

    def test_initial_baseline_keeps_session_totals_unknown_and_preserves_privacy(self):
        rows = self.rows()
        rows.insert(1, {'type': 'response_item', 'payload': {'text':'PRIVATE secret instruction'}})
        r = self.run_rows(rows)
        self.assertIsNone(r['totals']['total_tokens']['value'])
        self.assertEqual(r['totals']['total_tokens']['status'], 'unknown')
        self.assertIn('codex_native_initial_baseline', [item['kind'] for item in r['coverage']['conflicts']])
        self.assertTrue(any('complete Session totals are UNKNOWN' in warning for warning in r['warnings']))
        self.assertNotIn('PRIVATE',json.dumps(r))
        self.assertIsNone(r['totals']['estimated_credits']['value'])

    def test_unknown_version_and_missing_metadata(self):
        rows=self.rows();rows[0]['payload']['cli_version']='9.0.0'
        for invalid in [rows, self.rows()[1:]]:
            with self.assertRaises(MAEFError): self.run_rows(invalid)

    def test_decrease_not_reset(self):
        rows=self.rows();rows[-1]['payload']['info']['total_token_usage']['input_tokens']=1
        rows[-1]['payload']['info']['total_token_usage']['total_tokens']=1
        self.assertIsNone(self.run_rows(rows)['totals']['total_tokens']['value'])

    def test_missing_field_unknown(self):
        rows=self.rows()
        for row in rows[1:]: del row['payload']['info']['total_token_usage']['cached_input_tokens']
        self.assertIsNone(self.run_rows(rows)['totals']['cached_input_tokens']['value'])

    def test_bad_envelope_and_negative(self):
        rows=self.rows(); rows[-1]['payload']['info']=[]
        with self.assertRaises(MAEFError): self.run_rows(rows)
        rows=self.rows();rows[-1]['payload']['info']['total_token_usage']['input_tokens']=-1
        with self.assertRaises(MAEFError): self.run_rows(rows)

    def test_invalid_json_and_duplicate_keys(self):
        for raw in ['{', '{"type":"session_meta","type":"event_msg"}']:
            with tempfile.TemporaryDirectory() as d:
                p=Path(d).resolve()/'bad.jsonl';p.write_text(raw)
                with self.assertRaises(MAEFError):usage_codex.report([p])

    def test_multiple_streams_rejected(self):
        with self.assertRaises(MAEFError):usage_codex.report(['one','two'])

    def test_0179_response_records_reconcile_thread_snapshots(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d).resolve() / 'native.jsonl'; self.write_rows(p, self.modern_rows())
            projected = Path(d).resolve() / 'projected.jsonl'
            with projected.open('w') as stream: usage_codex.project(p, stream, [0])
            normalized = json.loads(projected.read_text().splitlines()[0])
            result = usage_codex.report([p])
        self.assertEqual(normalized['completeness'], 'partial')
        self.assertEqual(normalized['cost_source'], 'unknown')
        self.assertEqual(normalized['field_provenance']['model_id']['source_field'], 'payload.model')
        self.assertEqual(normalized['evidence_reference']['line'], 2)
        self.assertEqual(result['totals']['input_tokens']['value'], 18)
        self.assertEqual(result['source_completeness']['status'], 'unknown')
        self.assertEqual(result['totals']['output_tokens']['value'], 0)
        self.assertTrue(any('complete Session totals remain UNKNOWN' in item for item in result['warnings']))

    def test_0179_duplicate_response_id_is_idempotent(self):
        rows = self.modern_rows()
        rows.insert(2, json.loads(json.dumps(rows[1])))
        with tempfile.TemporaryDirectory() as d:
            p = Path(d).resolve() / 'native.jsonl'; self.write_rows(p, rows)
            result = usage_codex.report([p])
        self.assertEqual(result['totals']['input_tokens']['value'], 18)
        self.assertEqual(result['coverage']['duplicates_removed'], 1)

    def test_0179_snapshot_mismatch_suppresses_report_total(self):
        rows = self.modern_rows()
        rows[-1]['payload']['thread_token_usage']['input_tokens'] = 99
        rows[-1]['payload']['thread_token_usage']['total_tokens'] = 99
        with tempfile.TemporaryDirectory() as d:
            p = Path(d).resolve() / 'native.jsonl'; self.write_rows(p, rows)
            result = usage_codex.report([p])
        self.assertIsNone(result['totals']['input_tokens']['value'])
        self.assertTrue(any(item['kind'] == 'codex_native_snapshot_mismatch'
                            for item in result['coverage']['conflicts']))

    def test_0179_legacy_snapshots_overlap_and_are_not_added(self):
        rows = self.modern_rows()
        for row in list(rows[1:]):
            thread = row['payload']['thread_token_usage']
            rows.append({'type': 'event_msg', 'timestamp': row['timestamp'], 'payload': {'type': 'token_count', 'info': {
                'total_token_usage': thread, 'last_token_usage': row['payload']['usage']}}})
        with tempfile.TemporaryDirectory() as d:
            p = Path(d).resolve() / 'native.jsonl'; self.write_rows(p, rows)
            result = usage_codex.report([p])
        self.assertEqual(result['totals']['input_tokens']['value'], 18)
        self.assertEqual(result['totals']['total_tokens']['value'], 18)

    def test_0179_conflicting_response_id_suppresses_total(self):
        rows = self.modern_rows()
        conflict = json.loads(json.dumps(rows[1]))
        conflict['payload']['usage']['input_tokens'] = 12
        conflict['payload']['usage']['total_tokens'] = 12
        rows.insert(2, conflict)
        with tempfile.TemporaryDirectory() as d:
            p = Path(d).resolve() / 'native.jsonl'; self.write_rows(p, rows)
            result = usage_codex.report([p])
        self.assertIsNone(result['totals']['input_tokens']['value'])

    def test_0179_missing_response_record_suppresses_report_total(self):
        rows = self.modern_rows(); del rows[1]
        with tempfile.TemporaryDirectory() as d:
            p = Path(d).resolve() / 'native.jsonl'; self.write_rows(p, rows)
            result = usage_codex.report([p])
        self.assertIsNone(result['totals']['input_tokens']['value'])

    def test_explicit_parent_child_sessions_keep_combined_total_unknown(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d).resolve(); parent = root / 'parent.jsonl'; child = root / 'child.jsonl'
            self.write_rows(parent, self.modern_rows('parent', 'parent', root='root-turn'))
            self.write_rows(child, self.modern_rows('child', 'parent', parent='parent', root='root-turn'))
            result = usage_codex.report([parent, child])
            parent_only = usage_codex.report([parent])
            child_only = usage_codex.report([child])
        self.assertIsNone(result['totals']['input_tokens']['value'])
        self.assertEqual(parent_only['totals']['input_tokens']['value'], 18)
        self.assertEqual(child_only['totals']['input_tokens']['value'], 18)
        self.assertTrue(any(item['kind'] == 'parent_child_scope_ambiguous'
                            for item in result['coverage']['conflicts']))
        self.assertTrue(any('combined parent/child totals remain UNKNOWN' in warning
                            for warning in result['warnings']))

    def test_native_discovery_requires_explicit_ids(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d); sessions = root / 'sessions' / '2026' / '12' / '19'; sessions.mkdir(parents=True)
            selected = sessions / 'rollout-session-1.jsonl'; self.write_rows(selected, self.rows())
            (sessions / 'rollout-unselected.jsonl').write_text('not to be read')
            found = usage_codex.discover_sessions(['session-1'], codex_home=root)
            self.assertEqual(found, [selected])
            with self.assertRaises(MAEFError): usage_codex.discover_sessions([], codex_home=root)

    def test_native_discovery_rejects_symlinked_rollout(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d).resolve(); sessions = root / 'sessions'; sessions.mkdir()
            target = root / 'real.jsonl'; self.write_rows(target, self.rows())
            (sessions / 'rollout-session-1.jsonl').symlink_to(target)
            with self.assertRaises(MAEFError): usage_codex.discover_sessions(['session-1'], codex_home=root)

    def test_native_discovery_does_not_walk_symlink_directories(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d).resolve(); sessions = root / 'sessions'; sessions.mkdir()
            target = root / 'external'; target.mkdir()
            self.write_rows(target / 'rollout-session-1.jsonl', self.rows())
            (sessions / 'linked').symlink_to(target, target_is_directory=True)
            with self.assertRaises(MAEFError): usage_codex.discover_sessions(['session-1'], codex_home=root)

    def test_symlink_and_oversized_input(self):
        from unittest.mock import patch

        from maef import usage
        with tempfile.TemporaryDirectory() as d:
            root=Path(d).resolve();p=root/'native';p.write_text(json.dumps(self.rows()[0]))
            link=root/'link';link.symlink_to(p)
            with self.assertRaises(MAEFError):usage_codex.report([link])
            with patch.object(usage, 'MAX_LINE_BYTES', 10), self.assertRaises(MAEFError):
                usage_codex.report([p])

    def test_cli_dispatch(self):

        from maef.cli import execute, make_parser
        with tempfile.TemporaryDirectory() as d:
            p=Path(d).resolve()/'native';p.write_text('\n'.join(json.dumps(r) for r in self.rows()))
            args=make_parser().parse_args(['usage','report','--source',str(p),'--source-format','codex-native','--format','json'])
            cli_result = execute(args)
            self.assertIsNone(cli_result['totals']['token_total'])
            self.assertIn('codex_native_initial_baseline',
                          [item['kind'] for item in cli_result['coverage']['conflicts']])
            modern = Path(d).resolve() / 'modern.jsonl'; self.write_rows(modern, self.modern_rows())
            args = make_parser().parse_args(['usage','report','--source',str(modern),'--source-format','codex-native','--format','json'])
            modern_result = execute(args)
            self.assertEqual(modern_result['totals']['input_tokens']['value'], 18)

    def test_missing_timestamp_and_wrong_counter_type(self):
        rows=self.rows();rows[-1].pop('timestamp')
        with self.assertRaises(MAEFError):self.run_rows(rows)
        rows=self.rows();rows[-1]['payload']['info']['total_token_usage']=[]
        with self.assertRaises(MAEFError):self.run_rows(rows)

    def test_redacted_real_exec_rollouts_reconcile_without_snapshot_double_count(self):
        fixture_root = Path(__file__).parent / 'fixtures' / 'usage' / 'codex_exec_0_179'
        paths = sorted(fixture_root.glob('rollout-*.jsonl'))
        self.assertEqual(len(paths), 3)
        result = usage_codex.report(paths, group_by=['source_type', 'thread_id', 'model_id'])
        expected = {'input_tokens': 495873, 'cached_input_tokens': 454510,
                    'output_tokens': 2405, 'total_tokens': 498278}
        for field, value in expected.items():
            self.assertEqual(result['totals'][field]['value'], value)
        self.assertEqual(result['rollouts_read'], 3)
        self.assertEqual(result['source_types'], ['codex_exec_rollout'])
        self.assertEqual(len(result['groups']), 3)
        self.assertTrue(all(group['dimensions']['model_id'] == 'gpt-6-luna'
                            for group in result['groups']))
        self.assertEqual(result['source_completeness']['status'], 'unknown')
        self.assertTrue(any('complete Session totals remain UNKNOWN' in item
                            for item in result['warnings']))

    def test_desktop_reported_rollout_version_uses_native_metadata_classification(self):
        rows = self.modern_rows('desktop-thread', 'desktop-thread')
        rows[0]['payload']['cli_version'] = '0.179.0-alpha.5.1'
        rows[0]['payload']['originator'] = 'Codex Desktop'
        rows[0]['payload']['source'] = 'vscode'
        result = self.run_rows(rows)
        self.assertEqual(result['source_types'], ['codex_desktop_rollout'])
        self.assertEqual(result['totals']['total_tokens']['value'], 18)
        self.assertEqual(result['source_completeness']['status'], 'unknown')

    def test_missing_model_turn_and_timestamp_remain_unknown(self):
        rows = self.modern_rows('partial-thread', 'partial-thread')
        for row in rows[1:]:
            payload = row['payload']
            payload.pop('model')
            payload.pop('turn_id')
            payload.pop('root_turn_id')
            row.pop('timestamp')
            payload.pop('timestamp', None)
        with tempfile.TemporaryDirectory() as d:
            source = Path(d).resolve() / 'native.jsonl'; self.write_rows(source, rows)
            projected = Path(d).resolve() / 'normalized.jsonl'
            with projected.open('w') as stream:
                usage_codex.project(source, stream, [0])
            record = json.loads(projected.read_text().splitlines()[0])
        for field in ('model_id', 'turn_id', 'root_turn_id', 'timestamp'):
            self.assertIsNone(record.get(field))
            self.assertEqual(record['field_provenance'][field]['status'], 'unknown')

    def test_independent_exec_evidence_recalculator_checks_fixture_hashes(self):
        script = Path(__file__).parents[1] / 'scripts' / 'recalculate_g7_v05_codex.py'
        completed = subprocess.run([sys.executable, str(script), '--check'],
                                   check=True, capture_output=True, text=True)
        result = json.loads(completed.stdout)
        self.assertEqual(result['rollouts']['thread-A']['response_records'], 16)
        self.assertEqual(result['rollouts']['thread-A']['totals']['total_tokens'], 353621)
        self.assertEqual(result['rollouts']['thread-B']['totals']['total_tokens'], 113418)
        self.assertEqual(result['rollouts']['thread-C']['totals']['total_tokens'], 31239)
        self.assertEqual(result['all_threads']['total_tokens'], 498278)
        self.assertEqual(result['exec_stdout_fixtures']['observed_intervals_by_thread']['thread-A']['total_tokens'], 290004)
        self.assertEqual(result['exec_stdout_fixtures']['snapshots_by_thread'],
                         {'thread-A': 4, 'thread-B': 1, 'thread-C': 1})

    def test_redacted_real_exec_stdout_uses_snapshot_deltas_without_inventing_session_total(self):
        fixture_root = Path(__file__).parent / 'fixtures' / 'usage' / 'codex_exec_0_179'
        paths = [fixture_root / name for name in (
            'exec-turn-01.jsonl', 'exec-turn-02-retry.jsonl',
            'exec-turn-03-retry.jsonl', 'exec-turn-04.jsonl')]
        result = usage_codex.report_exec_json(paths, group_by=['thread_id', 'session_id', 'model_id'])
        subtotal = result['totals']['known_subtotal']
        self.assertEqual(subtotal['input_tokens']['value'], 288788)
        self.assertEqual(subtotal['cached_input_tokens']['value'], 261996)
        self.assertEqual(subtotal['output_tokens']['value'], 1216)
        self.assertEqual(subtotal['total_tokens']['value'], 290004)
        self.assertEqual(result['coverage']['cumulative_snapshots'], 4)
        self.assertEqual(result['coverage']['cumulative_deltas_used'], 3)
        self.assertIsNone(result['totals']['total_tokens']['value'])
        self.assertEqual(result['source_completeness']['status'], 'unknown')
        self.assertEqual(result['groups'][0]['dimensions']['model_id'], 'unknown')
        self.assertEqual(result['groups'][0]['dimensions']['session_id'], 'unknown')
        self.assertTrue(any('timestamps' in warning for warning in result['warnings']))

    def test_exec_stdout_duplicate_snapshot_is_not_counted_twice(self):
        fixture_root = Path(__file__).parent / 'fixtures' / 'usage' / 'codex_exec_0_179'
        paths = [fixture_root / 'exec-turn-01.jsonl', fixture_root / 'exec-turn-01.jsonl']
        result = usage_codex.report_exec_json(paths)
        self.assertEqual(result['coverage']['cumulative_snapshots'], 1)
        self.assertEqual(result['coverage']['duplicates_removed'], 1)
        self.assertIsNone(result['totals']['known_subtotal']['input_tokens']['value'])

    def test_auto_discovery_selects_explicit_old_session_without_time_filter(self):
        with tempfile.TemporaryDirectory() as d:
            home = Path(d).resolve(); sessions = home / 'sessions' / '2020' / '01' / '02'
            sessions.mkdir(parents=True)
            path = sessions / 'rollout-2026-12-19T10-11-12-old-thread.jsonl'
            rows = self.modern_rows('old-thread')
            rows[0]['payload']['cwd'] = str(home)
            self.write_rows(path, rows)
            index = home / 'session_index.jsonl'
            index.write_text(json.dumps({'id': 'old-thread', 'updated_at': '2020-01-02T00:00:00Z'}) + '\n')
            found, summary = usage_codex.discover_recent_sessions(
                codex_home=home, session_ids=['old-thread'], project_path=home)
        self.assertEqual(found, [path])
        self.assertEqual(summary['index'], 'explicit_session_ids')

    def test_auto_discovery_project_filter_uses_metadata_and_no_raw_paths_in_summary(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d).resolve(); home = root / 'codex'; sessions = home / 'sessions' / '2026' / '12' / '19'
            sessions.mkdir(parents=True)
            project = root / 'project'; project.mkdir()
            selected = sessions / 'rollout-project-thread.jsonl'
            rows = self.modern_rows('project-thread', 'project-thread')
            rows[0]['payload']['cwd'] = str(project)
            self.write_rows(selected, rows)
            (home / 'session_index.jsonl').write_text(json.dumps({
                'id': 'project-thread', 'updated_at': '2026-12-19T00:00:00Z',
                'thread_name': 'private conversation title'}) + '\n')
            found, summary = usage_codex.discover_recent_sessions(
                codex_home=home, project_path=project)
            serialized = json.dumps(summary)
        self.assertEqual(found, [selected])
        self.assertNotIn(str(root), serialized)
        self.assertNotIn('private conversation title', serialized)

    def test_auto_discovery_works_without_session_index_using_date_shards(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d).resolve(); now = usage_codex.datetime.now(usage_codex.UTC)
            sessions = root / 'sessions' / f'{now.year:04d}' / f'{now.month:02d}' / f'{now.day:02d}'
            sessions.mkdir(parents=True)
            selected = sessions / 'rollout-fallback-thread.jsonl'
            self.write_rows(selected, self.modern_rows('fallback-thread'))
            found, summary = usage_codex.discover_recent_sessions(codex_home=root, all_projects=True)
        self.assertEqual(found, [selected])
        self.assertEqual(summary['index'], 'date_shards_fallback')
        self.assertEqual(summary['directory_entries_examined'], 1)

    def test_auto_discovery_rejects_symlinked_sessions_root(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d).resolve(); external = root / 'external'; external.mkdir()
            (root / 'sessions').symlink_to(external, target_is_directory=True)
            with self.assertRaises(MAEFError):
                usage_codex.discover_recent_sessions(codex_home=root, all_projects=True)

    def test_empty_explicit_ids_do_not_fall_back_to_ambient_discovery(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d).resolve(); (root / 'sessions').mkdir()
            with self.assertRaises(MAEFError):
                usage_codex.discover_recent_sessions(codex_home=root, all_projects=True, session_ids=[])

    def test_uuid7_session_resolution_uses_date_shard_without_historical_walk(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d).resolve(); sessions = root / 'sessions' / '2026' / '12' / '19'
            sessions.mkdir(parents=True)
            session_id = '01a28d33-1117-7822-a2e6-27de090e0078'
            path = sessions / f'rollout-2026-12-19T07-27-43-{session_id}.jsonl'
            rows = self.modern_rows(session_id)
            rows[0]['payload']['cwd'] = str(root)
            self.write_rows(path, rows)
            (root / 'sessions' / '2000').mkdir()
            found, entries = usage_codex._locate_paths(root / 'sessions', [session_id])
        self.assertEqual(found[session_id], [path])
        self.assertEqual(entries, 1)

    def test_auto_codex_cli_collects_by_project_without_explicit_source_file(self):
        from maef.cli import execute, make_parser

        with tempfile.TemporaryDirectory() as d:
            root = Path(d).resolve(); home = root / 'codex'; sessions = home / 'sessions' / '2026' / '12' / '19'
            sessions.mkdir(parents=True)
            project = root / 'project'; project.mkdir()
            path = sessions / 'rollout-project-thread.jsonl'
            rows = self.modern_rows('project-thread', 'project-thread')
            rows[0]['payload']['cwd'] = str(project)
            self.write_rows(path, rows)
            (home / 'session_index.jsonl').write_text(json.dumps({
                'id': 'project-thread', 'updated_at': '2026-12-19T00:00:00Z'}) + '\n')
            args = make_parser().parse_args(['usage', 'report', '--auto-codex', '--codex-home', str(home),
                '--project', str(project), '--format', 'json'])
            result = execute(args)
        self.assertEqual(result['totals']['input_tokens']['value'], 18)
        self.assertEqual(result['discovery']['rollouts_selected'], 1)
        self.assertEqual(result['source_types'], ['codex_exec_rollout'])
