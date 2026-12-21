"""Regression tests for read-only checkpoint freshness diagnostics."""
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

from maef.progress import _checkpoint_mainline_status
from maef.cli import _progress_recovery_summary


class CheckpointMainlineTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix='maef checkpoint ')
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.git('init', '-b', 'main')
        self.write('src/app.py', 'value = 1\n')
        self.base = self.commit('initial')

    def git(self, *args, input_text=None):
        result = subprocess.run(
            ['git', '-C', str(self.root), *args], text=True, capture_output=True,
            input=input_text,
            env=dict(os.environ, GIT_AUTHOR_NAME='Fixture', GIT_AUTHOR_EMAIL='fixture@example.invalid',
                     GIT_COMMITTER_NAME='Fixture', GIT_COMMITTER_EMAIL='fixture@example.invalid'),
            timeout=15)
        self.assertEqual(result.returncode, 0, (args, result.stdout, result.stderr))
        return result.stdout.strip()

    def write(self, relative, content):
        path = self.root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding='utf-8')

    def commit(self, message, *paths):
        self.git('add', *(paths or ('src/app.py',)))
        self.git('-c', 'commit.gpgsign=false', 'commit', '-m', message)
        return self.git('rev-parse', 'HEAD')

    def test_reports_checkpoint_equal_to_live_mainline(self):
        result = _checkpoint_mainline_status(
            self.root, {'head_commit': self.base}, self.base)
        self.assertEqual(result['status'], 'CURRENT')
        self.assertEqual(result['changed_paths'], [])

    def test_reports_advanced_mainline_and_changed_paths_without_mutating(self):
        self.write('docs/status.md', 'new status\n')
        live = self.commit('advance mainline', 'docs/status.md')
        before = self.git('rev-parse', 'HEAD')
        result = _checkpoint_mainline_status(
            self.root, {'head_commit': self.base}, live)
        self.assertEqual(result['status'], 'BEHIND_MAINLINE')
        self.assertEqual(result['changed_paths'], ['docs/status.md'])
        self.assertEqual(result['task_impact'],
                         'NOT_ASSESSED_HERE; use task_verification and mainline_advancements')
        self.assertEqual(self.git('rev-parse', 'HEAD'), before)

    def test_reports_diverged_or_unavailable_evidence_as_unknown(self):
        tree = self.git('rev-parse', 'HEAD^{tree}')
        disconnected = self.git('commit-tree', tree, input_text='separate history\n')
        result = _checkpoint_mainline_status(
            self.root, {'head_commit': disconnected}, self.base)
        self.assertEqual(result['status'], 'DIVERGED')
        unknown = _checkpoint_mainline_status(
            self.root, {'head_commit': 'f' * 40}, self.base)
        self.assertEqual(unknown['status'], 'UNKNOWN')

    def test_recovery_summary_keeps_checkpoint_mainline_diagnostic(self):
        result = _progress_recovery_summary({
            'checkpoint_mainline': {
                'status': 'BEHIND_MAINLINE',
                'recorded': self.base,
                'observed': self.base,
                'changed_paths': ['docs/status.md'],
            }
        })
        self.assertEqual(result['checkpoint_mainline']['status'], 'BEHIND_MAINLINE')


if __name__ == '__main__':
    unittest.main()
