"""Semantic synchronization and delivery tests, using isolated minimal projects."""
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import warnings
import zipfile

SCRIPT = Path(__file__).resolve().parents[1] / 'scripts/verify_skill_sync.py'
spec = importlib.util.spec_from_file_location('skill_sync', SCRIPT)
guard = importlib.util.module_from_spec(spec)
spec.loader.exec_module(guard)


class SkillSyncTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        for name, text in {
            'pyproject.toml': '[project]\nversion="0.1.0"\n',
            'src/maef/__init__.py': '__version__="0.1.0"\n',
            'docs/contracts/EXISTING.md': 'Original contract\n',
            'scripts/verify_skill_sync.py': '# verifier fixture\n',
            'skills/maef-native-development/SKILL.md': 'Skill text\n',
            'skills/maef-native-development/references/entry.md': 'Reference\n',
        }.items():
            p = self.root / name; p.parent.mkdir(parents=True, exist_ok=True); p.write_text(text)
        guard.refresh(self.root, 'reviewed minimal fixture')

    def wheel(self, missing=False, altered=False, extra=False, duplicate=False):
        target = self.root / 'test.whl'
        with zipfile.ZipFile(target, 'w') as archive:
            for p in sorted((self.root / guard.SKILL).rglob('*')):
                if not p.is_file(): continue
                name = p.relative_to(self.root / guard.SKILL).as_posix()
                if missing and name == 'SKILL.md': continue
                name = 'maef_core-0.1.0.data/data/share/maef/skills/maef-native-development/' + name
                archive.writestr(name, b'changed' if altered else p.read_bytes())
                if duplicate:
                    with warnings.catch_warnings():
                        warnings.simplefilter('ignore', UserWarning)
                        archive.writestr(name, p.read_bytes())
            if extra:
                archive.writestr('maef_core-0.1.0.data/data/share/maef/skills/maef-native-development/unknown.txt', b'extra')
        return target

    def test_synced_and_default_read_only(self):
        before = {str(p): (p.read_bytes(), p.stat().st_mtime_ns) for p in self.root.rglob('*') if p.is_file()}
        self.assertEqual(guard.verify(self.root)['status'], 'PASS')
        after = {str(p): (p.read_bytes(), p.stat().st_mtime_ns) for p in self.root.rglob('*') if p.is_file()}
        self.assertEqual(before, after)

    def test_runtime_skill_contract_and_version_changes_fail(self):
        for path, text in [('src/maef/__init__.py', '# changed'),
                           ('docs/contracts/EXISTING.md', 'new behavior'),
                           ('skills/maef-native-development/SKILL.md', 'new skill'),
                           ('pyproject.toml', '[project]\nversion="0.2.0"')]:
            with self.subTest(path=path):
                p = self.root / path; old = p.read_text(); p.write_text(text)
                self.assertEqual(guard.verify(self.root)['status'], 'FAIL')
                p.write_text(old)

    def test_added_and_deleted_resources_fail(self):
        p = self.root / 'src/maef/new.py'; p.write_text('new')
        self.assertEqual(guard.verify(self.root)['status'], 'FAIL'); p.unlink()
        p = self.root / 'docs/contracts/EXISTING.md'; p.unlink()
        self.assertEqual(guard.verify(self.root)['status'], 'FAIL')

    def test_explicit_refresh_reconciles_changes(self):
        (self.root / 'src/maef/new.py').write_text('new')
        self.assertEqual(guard.verify(self.root)['exit_code'], 1)
        guard.refresh(self.root, 'new behavior reviewed and skill checked')
        self.assertEqual(guard.verify(self.root)['exit_code'], 0)
        self.assertIn('not authenticate', guard.verify(self.root)['notice'])

    def test_missing_manifest_and_empty_note_are_errors(self):
        before = (self.root / guard.MANIFEST).read_bytes()
        for note in ['', '  ', None]:
            with self.assertRaises(ValueError): guard.refresh(self.root, note)
        self.assertEqual((self.root / guard.MANIFEST).read_bytes(), before)
        (self.root / guard.MANIFEST).unlink()
        with self.assertRaises(ValueError): guard.verify(self.root)

    def test_wheel_exact_set_and_bytes_required(self):
        self.assertEqual(guard.verify(self.root, self.wheel())['status'], 'PASS')
        for option in ['missing', 'altered', 'extra', 'duplicate']:
            with self.subTest(option=option):
                self.assertEqual(guard.verify(self.root, self.wheel(**{option: True}))['status'], 'FAIL')

    def test_symlink_is_rejected(self):
        p = self.root / 'src/maef/linked.py'; p.symlink_to(self.root / 'pyproject.toml')
        with self.assertRaises(ValueError): guard.verify(self.root)

    def test_cli_return_codes_and_no_implicit_refresh(self):
        def run(*args):
            p = subprocess.run([sys.executable, str(SCRIPT), '--root', str(self.root), *args], text=True, capture_output=True)
            return p.returncode, json.loads(p.stdout)
        self.assertEqual(run()[0], 0)
        (self.root / 'src/maef/new.py').write_text('new')
        self.assertEqual(run()[0], 1)
        self.assertEqual(run('--refresh')[0], 2)
        self.assertEqual(run('--refresh', '--review-note', 'reviewed')[0], 0)
        (self.root / guard.MANIFEST).unlink()
        self.assertEqual(run()[0], 2)


if __name__ == '__main__': unittest.main()
