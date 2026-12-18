import json
from pathlib import Path
import tempfile
import unittest
from maef import usage_codex
from maef.common import MAEFError


class NativeUsageTests(unittest.TestCase):
    def run_rows(self, rows):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d).resolve() / 'native.jsonl'
            p.write_text('\n'.join(json.dumps(r) for r in rows))
            return usage_codex.report([p])

    def rows(self):
        rows = [dict(type='session_meta', payload=dict(id='session-1', cli_version='0.178.0-alpha.5', cwd='PRIVATE'))]
        for n in [100, 100, 135]:
            rows.append(dict(type='event_msg', timestamp=f'2026-12-17T00:00:0{len(rows)}Z', payload=dict(type='token_count', info=dict(total_token_usage=dict(input_tokens=n, cached_input_tokens=0, output_tokens=0, total_tokens=n, reasoning_output_tokens=0, cache_write_input_tokens=0), last_token_usage=dict(total_tokens=99999)))))
        return rows

    def test_initial_baseline_keeps_session_totals_unknown_and_preserves_privacy(self):
        rows = self.rows()
        rows.insert(1, dict(type='response_item', payload={'text':'PRIVATE secret instruction'}))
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

    def test_symlink_and_oversized_input(self):
        from unittest.mock import patch
        from maef import usage
        with tempfile.TemporaryDirectory() as d:
            root=Path(d).resolve();p=root/'native';p.write_text(json.dumps(self.rows()[0]))
            link=root/'link';link.symlink_to(p)
            with self.assertRaises(MAEFError):usage_codex.report([link])
            with patch.object(usage,'MAX_LINE_BYTES',10):
                with self.assertRaises(MAEFError):usage_codex.report([p])

    def test_cli_dispatch(self):
        from maef.cli import make_parser, execute
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as d:
            p=Path(d).resolve()/'native';p.write_text('\n'.join(json.dumps(r) for r in self.rows()))
            args=make_parser().parse_args(['usage','report','--source',str(p),'--source-format','codex-native','--format','json'])
            cli_result = execute(args)
            self.assertIsNone(cli_result['totals']['token_total'])
            self.assertIn('codex_native_initial_baseline',
                          [item['kind'] for item in cli_result['coverage']['conflicts']])

    def test_missing_timestamp_and_wrong_counter_type(self):
        rows=self.rows();rows[-1].pop('timestamp')
        with self.assertRaises(MAEFError):self.run_rows(rows)
        rows=self.rows();rows[-1]['payload']['info']['total_token_usage']=[]
        with self.assertRaises(MAEFError):self.run_rows(rows)
