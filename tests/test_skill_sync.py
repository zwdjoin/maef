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

    def test_inspection_distinguishes_identical_bytes_from_host_loading(self):
        upstream = self.root / guard.SKILL / 'SKILL.md'
        installed = self.root / 'installed' / 'SKILL.md'
        installed.parent.mkdir()
        installed.write_bytes(upstream.read_bytes())
        explicit = self.root / 'read-SKILL.md'
        explicit.write_text('different Skill')
        sources = guard.inspect_sources(self.root, installed_skill=installed, explicit_skill=explicit)['sources']
        self.assertTrue(sources['installed']['entrypoint_matches_upstream'])
        self.assertFalse(sources['explicitly_read']['entrypoint_matches_upstream'])
        self.assertEqual(sources['upstream']['manifest_status'], 'ENTRYPOINT_MATCH')
        self.assertEqual(sources['project']['status'], 'UNKNOWN')
        self.assertEqual(sources['host_loaded']['status'], 'UNKNOWN')
        self.assertIsNone(sources['host_loaded']['sha256'])

    def commit_fixture(self):
        def git(*args):
            return subprocess.check_output(['git', '-C', str(self.root), *args], text=True).strip()

        git('init')
        git('add', '.')
        git('-c', 'user.name=Fixture', '-c', 'user.email=fixture@example.invalid',
            '-c', 'commit.gpgsign=false', 'commit', '-m', 'skill source')
        return git('rev-parse', 'HEAD')

    def test_inspection_only_attributes_git_commit_to_matching_blob(self):
        commit = self.commit_fixture()
        source = guard.inspect_sources(self.root)['sources']['upstream']
        self.assertEqual(source['git_commit'], commit)
        (self.root / guard.SKILL / 'SKILL.md').write_text('uncommitted content')
        source = guard.inspect_sources(self.root)['sources']['upstream']
        self.assertIsNone(source['git_commit'])
        self.assertEqual(source['manifest_status'], 'ENTRYPOINT_MISMATCH')

    def test_packaged_provenance_is_verified_against_source_objects(self):
        commit = self.commit_fixture()
        upstream = self.root / guard.SKILL
        installed = self.root / 'installed'
        installed.mkdir()
        for name in ('SKILL.md', 'sync.json', 'references/entry.md'):
            target = installed / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes((upstream / name).read_bytes())
        version = installed / 'MAEF_VERSION.json'
        version.write_text(json.dumps(dict(git_commit=commit, maef_version='0.1.0',
                                          sync_json_sha256=guard._digest(installed / 'sync.json'))))
        paths = dict(installed_skill=installed / 'SKILL.md')
        source = guard.inspect_sources(self.root, **paths)['sources']['installed']
        self.assertEqual(source['provenance_status'], 'SOURCE_COMMIT_VERIFIED')
        self.assertEqual(source['source_commit'], commit)
        (installed / 'references/entry.md').write_text('tampered installed reference')
        source = guard.inspect_sources(self.root, **paths)['sources']['installed']
        self.assertTrue(source['entrypoint_matches_upstream'])
        self.assertFalse(source['manifest_files_match_upstream'])
        self.assertEqual(source['provenance_status'], 'UNVERIFIED')
        self.assertNotIn('source_commit', source)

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

    def test_issue_status_lifecycle_defines_verifying_recovery_and_blockers(self):
        skill = (SCRIPT.parents[1] / 'skills/maef-native-development/SKILL.md').read_text()
        self.assertIn('status:verifying', skill)
        self.assertIn('status:blocked', skill)
        self.assertIn('status:proposed', skill)
        self.assertIn('开放 Issue 同时只保留其中一个状态标签', skill)
        self.assertIn('恢复时优先检查 `status:verifying` 项', skill)
        self.assertIn('记录阻塞原因、影响和解除条件', skill)
        self.assertIn('仍有待做验证/验收则回到 `status:verifying`', skill)
        self.assertIn('需新批准的剩余范围则为 `status:proposed`', skill)
        self.assertNotIn('阻塞解除后按仍需工作或已可执行的事实改为 `in-progress` 或 `ready`', skill)

    def test_runtime_skill_contract_and_version_changes_fail(self):
        for path, text in [('src/maef/__init__.py', '# changed'),
                           ('docs/contracts/EXISTING.md', 'new behavior'),
                           ('skills/maef-native-development/SKILL.md', 'new skill')]:
            with self.subTest(path=path):
                p = self.root / path; old = p.read_text(); p.write_text(text)
                try:
                    if path == 'src/maef/__init__.py':
                        with self.assertRaisesRegex(ValueError, 'must match'):
                            guard.verify(self.root)
                    else:
                        self.assertEqual(guard.verify(self.root)['status'], 'FAIL')
                finally:
                    p.write_text(old)
        pyproject = self.root / 'pyproject.toml'
        old = pyproject.read_text()
        pyproject.write_text(old.replace('0.1.0', '0.2.0'))
        with self.assertRaisesRegex(ValueError, 'must match'):
            guard.verify(self.root)
        pyproject.write_text(old)

    def _commit(self, message):
        subprocess.run(['git', '-C', str(self.root), 'add', '-A'], check=True)
        subprocess.run(['git', '-C', str(self.root), '-c', 'user.name=Fixture',
                        '-c', 'user.email=fixture@example.invalid', '-c', 'commit.gpgsign=false',
                        'commit', '-m', message], check=True, capture_output=True)
        return subprocess.check_output(['git', '-C', str(self.root), 'rev-parse', 'HEAD'], text=True).strip()

    def _set_version(self, version):
        p = self.root / 'pyproject.toml'
        import re
        p.write_text(re.sub(r'version="[^"]+"', f'version="{version}"', p.read_text(), count=1))
        marker = self.root / 'docs/contracts/EXISTING.md'
        marker.write_text(marker.read_text() + f'\n{version}\n')

    def test_authorized_initial_upgrade_then_two_patch_pr_batches(self):
        base = self.commit_fixture()
        self._set_version('0.2.0')
        first_pr = self._commit('initial authorized baseline upgrade')
        self.assertEqual(guard.version_transition(self.root, base, first_pr)['status'], 'PASS')

        second_base = first_pr
        self._set_version('0.2.1')
        second_pr = self._commit('patch batch one')
        self.assertEqual(guard.version_transition(self.root, second_base, second_pr)['status'], 'PASS')

        third_base = second_pr
        self._set_version('0.2.2')
        third_pr = self._commit('patch batch two')
        self.assertEqual(guard.version_transition(self.root, third_base, third_pr)['status'], 'PASS')

    def test_exact_issue73_minor_upgrade_is_authorized_but_other_minor_changes_fail(self):
        self.commit_fixture()
        self._set_version('0.2.7')
        base = self._commit('set approved v0.2.7 baseline')
        self._set_version('0.3.0')
        approved = self._commit('authorized Issue 73 v0.3.0 upgrade')
        result = guard.version_transition(self.root, base, approved)
        self.assertEqual(result['status'], 'PASS')
        self.assertIn('Issue #73 comment 7451420533', result['rule'])

        next_base = approved
        self._set_version('0.4.0')
        unauthorized = self._commit('unauthorized next minor upgrade')
        self.assertEqual(guard.version_transition(self.root, next_base, unauthorized)['status'], 'FAIL')

    def test_changed_pr_requires_exactly_one_patch_bump_regardless_of_commit_count(self):
        self.commit_fixture()
        self._set_version('0.2.0')
        base = self._commit('authorized baseline upgrade')
        marker = self.root / 'docs/contracts/EXISTING.md'
        marker.write_text(marker.read_text() + '\nfirst commit\n')
        intermediate = self._commit('first commit in same PR')
        self._set_version('0.2.1')
        head = self._commit('version update in same PR')
        self.assertEqual(guard.version_transition(self.root, base, head)['status'], 'PASS')
        self.assertNotEqual(intermediate, head)

    def test_changed_pr_without_exact_patch_bump_fails_and_empty_change_passes(self):
        base = self.commit_fixture()
        marker = self.root / 'docs/contracts/EXISTING.md'
        marker.write_text(marker.read_text() + '\nchange\n')
        no_bump = self._commit('change without version bump')
        self.assertEqual(guard.version_transition(self.root, base, no_bump)['status'], 'FAIL')
        self.assertEqual(guard.version_transition(self.root, no_bump, no_bump)['status'], 'PASS')

    def test_version_transition_cli_reports_resolved_commits_and_exit_code(self):
        base = self.commit_fixture()
        self._set_version('0.2.0')
        head = self._commit('authorized initial baseline upgrade')
        result = subprocess.run(
            [sys.executable, str(SCRIPT), '--root', str(self.root),
             '--check-version-transition', '--base-ref', base, '--head-ref', head],
            text=True, capture_output=True,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        payload = json.loads(result.stdout)
        self.assertEqual(payload['status'], 'PASS')
        self.assertEqual(payload['base_commit'], base)
        self.assertEqual(payload['head_commit'], head)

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
