"""Tests for read-only MAEF project version diagnostics."""
import json
from pathlib import Path
import subprocess
import tempfile
import unittest

from maef.projects import framework_status


class FrameworkStatusTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix='maef doctor ')
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        subprocess.run(['git', '-C', str(self.root), 'init', '-b', 'main'],
                       check=True, capture_output=True, text=True)
        self.lock = self.root / '.maef/framework.lock.json'
        self.skill = self.root / '.agents/skills/maef-native-development/MAEF_VERSION.json'
        self.lock.parent.mkdir(parents=True)
        self.skill.parent.mkdir(parents=True)

    def write_metadata(self, lock_version='0.5.4', skill_version='0.5.4'):
        self.lock.write_text(json.dumps({'framework_version': lock_version}), encoding='utf-8')
        self.skill.write_text(json.dumps({
            'maef_version': skill_version,
            'git_commit': 'a' * 40,
            'plugin_version': f'{skill_version}+fixture',
        }), encoding='utf-8')

    def test_matching_cli_lock_and_project_skill(self):
        self.write_metadata()
        result = framework_status(str(self.root), '0.5.4')
        self.assertEqual(result['status'], 'MATCH')
        self.assertEqual(result['comparisons']['cli_vs_lock'], 'MATCH')
        self.assertEqual(result['comparisons']['cli_vs_skill:.agents/skills/maef-native-development'], 'MATCH')
        self.assertEqual(result['host_plugin']['status'], 'UNKNOWN')

    def test_version_drift_is_reported_without_mutation(self):
        self.write_metadata(lock_version='0.5.2', skill_version='0.5.2')
        before = (self.lock.read_bytes(), self.skill.read_bytes())
        result = framework_status(str(self.root), '0.5.4')
        self.assertEqual(result['status'], 'MISMATCH')
        self.assertEqual(result['comparisons']['cli_vs_lock'], 'MISMATCH')
        self.assertEqual(result['comparisons']['cli_vs_skill:.agents/skills/maef-native-development'], 'MISMATCH')
        self.assertEqual((self.lock.read_bytes(), self.skill.read_bytes()), before)

    def test_missing_lock_or_skill_is_unknown_not_match(self):
        self.write_metadata()
        self.skill.unlink()
        result = framework_status(str(self.root), '0.5.4')
        self.assertEqual(result['status'], 'UNKNOWN')
        self.assertEqual(result['project_skills'], [])

    def test_invalid_skill_metadata_is_unknown(self):
        self.write_metadata()
        self.skill.write_text('{invalid', encoding='utf-8')
        result = framework_status(str(self.root), '0.5.4')
        self.assertEqual(result['status'], 'UNKNOWN')
        self.assertEqual(result['project_skills'][0]['status'], 'INVALID')


if __name__ == '__main__':
    unittest.main()
