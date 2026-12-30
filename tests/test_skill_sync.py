"""Semantic synchronization and delivery tests, using isolated minimal projects."""
import importlib.util
import json
import re
import subprocess
import sys
import tempfile
import unittest
import urllib.parse
import warnings
import zipfile
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / 'scripts/verify_skill_sync.py'
spec = importlib.util.spec_from_file_location('skill_sync', SCRIPT)
guard = importlib.util.module_from_spec(spec)
spec.loader.exec_module(guard)


class NativeRoutingTests(unittest.TestCase):
    def test_repository_markdown_local_links_resolve(self):
        root = SCRIPT.parents[1]
        checked = 0
        for doc in root.rglob('*.md'):
            if '.git' in doc.parts:
                continue
            text = doc.read_text(encoding='utf-8')
            for raw in re.findall(r'\]\(([^)]+)\)', text):
                value = raw.strip()
                if not value:
                    continue
                link = value.split()[0].strip('<>')
                parsed = urllib.parse.urlsplit(link)
                if parsed.scheme or link.startswith('//'):
                    continue
                target_path = urllib.parse.unquote(parsed.path)
                anchor = urllib.parse.unquote(parsed.fragment)
                target = (doc.parent / target_path).resolve() if target_path else doc
                try:
                    target.relative_to(root.resolve())
                except ValueError:
                    self.fail(f'{doc}: local link escapes repository: {raw}')
                self.assertTrue(target.exists(), (doc, raw))
                checked += 1
                if anchor and target.is_file():
                    body = target.read_text(encoding='utf-8')
                    headings = re.findall(r'^#{1,6}\s+(.+?)\s*#*$', body, re.M)
                    normalize = lambda item: re.sub(
                        r'[^\w -]', '', item.lower(), flags=re.UNICODE
                    ).strip().replace(' ', '-')
                    anchors = {normalize(heading) for heading in headings}
                    anchors.update(re.findall(r'(?:id|name)=["\']([^"\']+)', body))
                    self.assertIn(anchor, anchors, (doc, raw))
        self.assertGreater(checked, 0)

    def test_v04_acceptance_explicit_anchors_are_unique(self):
        root = SCRIPT.parents[1]
        doc = root / 'docs/verification/MAEF_V04_ACCEPTANCE.md'
        body = doc.read_text(encoding='utf-8')
        anchors = re.findall(r'<a id="([^"]+)"', body)
        self.assertEqual(anchors.count('v13'), 1)
        self.assertEqual(len(anchors), len(set(anchors)), 'duplicate explicit HTML anchors')

    def test_repository_root_and_recovery_boundaries(self):
        root = SCRIPT.parents[1]
        tracked = subprocess.check_output(
            ['git', 'ls-files', '-z'], cwd=root, text=True
        ).split('\0')
        allowed = set(
            '.agents .github .gitignore .maef AGENTS.md CHANGELOG.md CONTEXT.md '
            'HANDOVER.md LICENSE PROJECT_STATUS.md README.md docs examples historical '
            'management pyproject.toml pytest.ini quality scripts skills src tests'.split()
        )
        self.assertEqual({path.split('/')[0] for path in tracked if path} - allowed, set())
        for name in ('HANDOVER.md', 'PROJECT_STATUS.md'):
            current = (root / name).read_text(encoding='utf-8')
            self.assertEqual(current.count('<!-- maef:current -->'), 1)
            self.assertNotIn('<!-- maef:historical -->', current)
            archive = root / 'historical/recovery' / name
            self.assertTrue(archive.is_file())
            archived = archive.read_text(encoding='utf-8')
            self.assertNotIn('<!-- maef:current -->', archived)
            self.assertIn('<!-- maef:historical -->', archived)
        handover = (root / 'HANDOVER.md').read_text(encoding='utf-8')
        status = (root / 'PROJECT_STATUS.md').read_text(encoding='utf-8')
        self.assertIn('historical/recovery/HANDOVER.md', handover)
        self.assertIn('historical/recovery/PROJECT_STATUS.md', handover)
        self.assertIn('historical/recovery/PROJECT_STATUS.md', status)
        self.assertIn('RULE_SYSTEM_AUDIT_2026-12.md', status)

    def test_numbered_rules_and_skill_navigation(self):
        root = SCRIPT.parents[1]
        folders = [root / '.agents' / name for name in ('roles', 'policies', 'workflows')]
        folders.extend((root / 'skills').glob('*/references'))
        for folder in folders:
            rules = sorted(folder.glob('*.md'))
            self.assertTrue(rules, folder)
            for index, rule in enumerate(rules):
                self.assertRegex(rule.name, rf'^{index:02}-[a-z0-9]+(?:-[a-z0-9]+)+\.md$')
                if folder.name == 'references':
                    entry = (folder.parent / 'SKILL.md').read_text(encoding='utf-8')
                    self.assertIn(f'(references/{rule.name}', entry)

    def test_reference_routes_and_prompt_targets(self):
        skill = SCRIPT.parents[1] / 'skills/maef-native-development'
        refs = skill / 'references'
        prompts = (refs / '16-task-prompts.md').read_text(encoding='utf-8')
        rows = [line.split('|') for line in prompts.splitlines() if line.startswith('| ')][2:]
        self.assertEqual(len(rows), 10)
        self.assertEqual(len({row[1].strip() for row in rows}), 10)
        for row in rows:
            self.assertLessEqual(len(row[2].strip()), 80)
            self.assertIn('](', row[3])
        for doc in skill.parent.glob('*/**/*.md'):
            for link in re.findall(r'\]\(([^)]+)\)', doc.read_text(encoding='utf-8')):
                path, _, anchor = link.partition('#')
                if '://' in path:
                    continue
                target = doc.parent / path if path else doc
                self.assertTrue(target.is_file(), (doc, link))
                if anchor:
                    headings = re.findall(r'^#+ (.+)$', target.read_text(encoding='utf-8'), re.M)
                    slugs = {re.sub(r'[^\w -]', '', h.lower()).replace(' ', '-') for h in headings}
                    self.assertIn(anchor, slugs, (doc, link))

    def test_rule_priority_document_routing_and_compression_recovery(self):
        root = SCRIPT.parents[1]
        native = root / 'skills/maef-native-development'
        skill = (native / 'SKILL.md').read_text(encoding='utf-8')
        index = (native / 'references/00-rule-sources.md').read_text(encoding='utf-8')
        governance = (native / 'references/17-document-governance.md').read_text(encoding='utf-8')
        recovery = (native / 'references/05-progress-recovery.md').read_text(encoding='utf-8')
        contract = (native / 'references/08-agent-contract.md').read_text(encoding='utf-8')
        cloud = (root / 'skills/develop-cloud-environment/SKILL.md').read_text(encoding='utf-8')
        order = ['平台安全', '用户明确授权', '项目规则', '通用 MUST', '本次专项规则', 'SHOULD 建议']
        offsets = [skill.index(token) for token in order]
        self.assertEqual(offsets, sorted(offsets))
        self.assertIn('17-document-governance.md', skill)
        self.assertIn('17-document-governance.md', index)
        self.assertIn('上下文', governance)
        for token in ('上下文压缩', '授权', '下一项可执行工作'):
            self.assertIn(token, recovery)
        self.assertIn('唯一写入者', contract)
        self.assertIn('不随 Cloud Skill ZIP 一同分发', cloud)
        self.assertNotIn('../maef-native-development/SKILL.md', cloud)

    def test_live_sync_manifests_match_all_rule_files(self):
        root = SCRIPT.parents[1]
        result = guard.verify(root)
        self.assertEqual(result['status'], 'PASS', result['issues'])
        native = json.loads((root / guard.MANIFEST).read_text(encoding='utf-8'))
        self.assertIn('skills/maef-native-development/references/17-document-governance.md', native['skill_files'])
        cloud = json.loads((root / guard.CLOUD_MANIFEST).read_text(encoding='utf-8'))
        self.assertEqual(cloud['framework_version'], native['framework_version'])
        self.assertEqual(set(native['cloud_skill_files']), {
            f'skills/develop-cloud-environment/{path}' for path in cloud['skill_files']
        })
        worktree = json.loads((root / guard.WORKTREE_MANIFEST).read_text(encoding='utf-8'))
        self.assertEqual(worktree['framework_version'], native['framework_version'])
        self.assertEqual(set(native['worktree_skill_files']), {
            f'skills/maef-worktree/{path}' for path in worktree['skill_files']
        })

    def test_worktree_skill_routes_scope_and_host_boundaries(self):
        root = SCRIPT.parents[1]
        skill = (root / 'skills/maef-worktree/SKILL.md').read_text(encoding='utf-8')
        workflow = (root / 'skills/maef-worktree/references/00-selection-workflow.md').read_text(encoding='utf-8')
        cloud = (root / 'skills/maef-worktree/references/01-cloud-platform.md').read_text(encoding='utf-8')
        desktop = (root / 'skills/maef-worktree/references/02-desktop-permissions.md').read_text(encoding='utf-8')
        integration = (root / 'skills/maef-worktree/references/03-integration-recovery.md').read_text(encoding='utf-8')
        self.assertIn('MAEF 不建设全局 Registry', skill)
        for token in ('不另建 Worktree', 'git worktree list', '每位写入者一个独立 Worktree'):
            self.assertIn(token, workflow)
        self.assertIn('不同 Cloud Task 的文件系统默认隔离', cloud)
        self.assertIn('不得扩大到用户主目录', desktop)
        for token in ('默认 Cherry-pick', 'Session 接续', '默认保留 Worktree'):
            self.assertIn(token, integration)
        entry = (root / 'skills/maef-native-development/SKILL.md').read_text(encoding='utf-8')
        self.assertIn('Worktree 选择、创建、接续或集成', entry)
        self.assertEqual((root / '.agents/skills/maef-worktree').resolve(), root / 'skills/maef-worktree')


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
            'scripts/package_skill_plugin.py': '# package fixture\n',
            'skills/develop-cloud-environment/SKILL.md': 'Cloud Skill text\n',
            'skills/develop-cloud-environment/references/entry.md': 'Cloud reference\n',
            'skills/maef-native-development/SKILL.md': 'Skill text\n',
            'skills/maef-native-development/references/entry.md': 'Reference\n',
            'skills/maef-worktree/SKILL.md': 'Worktree Skill text\n',
            'skills/maef-worktree/references/entry.md': 'Worktree reference\n',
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

    def wheel(self, missing=False, altered=False, extra=False, duplicate=False,
              missing_skill=None, altered_skill=None, duplicate_skill=None, unrelated=False):
        target = self.root / 'test.whl'
        with zipfile.ZipFile(target, 'w') as archive:
            for skill_dir in (guard.SKILL, guard.CLOUD_SKILL, guard.WORKTREE_SKILL):
                for p in sorted((self.root / skill_dir).rglob('*')):
                    if not p.is_file(): continue
                    name = p.relative_to(self.root / skill_dir).as_posix()
                    if ((missing and skill_dir == guard.SKILL and name == 'SKILL.md')
                            or (missing_skill == skill_dir.name and name == 'SKILL.md')):
                        continue
                    prefix = f'maef_core-0.1.0.data/data/share/maef/skills/{skill_dir.name}/'
                    changed = altered or altered_skill == skill_dir.name
                    archive.writestr(prefix + name, b'changed' if changed else p.read_bytes())
                    if duplicate or duplicate_skill == skill_dir.name:
                        with warnings.catch_warnings():
                            warnings.simplefilter('ignore', UserWarning)
                            archive.writestr(prefix + name, p.read_bytes())
            if extra:
                archive.writestr('maef_core-0.1.0.data/data/share/maef/skills/maef-native-development/unknown.txt', b'extra')
            if unrelated:
                archive.writestr('maef_core-0.1.0.data/data/share/maef/skills/maef-native-development-extra/SKILL.md', b'unrelated')
        return target

    def test_cloud_skill_has_independent_manifest_and_detects_drift(self):
        cloud = self.root / guard.CLOUD_SKILL
        identity = guard._skill_identity(cloud / 'SKILL.md')
        self.assertEqual(identity['manifest_status'], 'ENTRYPOINT_MATCH')
        self.assertEqual(identity['skill_files_status'], 'MATCH')
        original = (cloud / 'references/entry.md').read_text()
        (cloud / 'references/entry.md').write_text('changed Cloud reference')
        self.assertEqual(guard.verify(self.root)['status'], 'FAIL')
        (cloud / 'references/entry.md').write_text(original)
        self.assertEqual(guard.verify(self.root)['status'], 'PASS')

    def test_worktree_skill_has_independent_manifest_and_detects_drift(self):
        skill = self.root / guard.WORKTREE_SKILL
        identity = guard._skill_identity(skill / 'SKILL.md')
        self.assertEqual(identity['manifest_status'], 'ENTRYPOINT_MATCH')
        self.assertEqual(identity['skill_files_status'], 'MATCH')
        (skill / 'references/entry.md').write_text('changed Worktree reference')
        self.assertEqual(guard.verify(self.root)['status'], 'FAIL')
        guard.refresh(self.root, 'restored Worktree fixture')
        self.assertEqual(guard.verify(self.root)['status'], 'PASS')

    def test_cloud_skill_archive_audit_checks_its_own_manifest_and_provenance(self):
        commit = self.commit_fixture()
        cloud = self.root / guard.CLOUD_SKILL
        identity = guard._skill_identity(cloud / 'SKILL.md')
        sync_sha = guard._digest(cloud / 'sync.json')
        package = self.root / 'cloud-skill.zip'
        version = {
            'maef_version': '0.1.0', 'git_commit': commit,
            'sync_json_sha256': sync_sha, 'skill_path': guard.CLOUD_SKILL.as_posix(),
        }
        with zipfile.ZipFile(package, 'w') as archive:
            archive.writestr('develop-cloud-environment/MAEF_VERSION.json', json.dumps(version))
            archive.writestr('develop-cloud-environment/sync.json', (cloud / 'sync.json').read_bytes())
            for name in identity['skill_file_sha256']:
                relative = name.removeprefix(guard.CLOUD_SKILL.as_posix() + '/')
                archive.write(cloud / relative, 'develop-cloud-environment/' + relative)
        target = {
            'maef_version': '0.1.0',
            'cloud_sync_manifest_sha256': sync_sha,
            'cloud_skill_files': identity['skill_file_sha256'],
        }
        result = guard._package_audit(self.root, target, package, lambda p: str(p))
        self.assertEqual(result['built'], 'BUILT')
        self.assertEqual(result['provenance_status'], 'SOURCE_COMMIT_VERIFIED')

    def test_synced_and_default_read_only(self):
        before = {str(p): (p.read_bytes(), p.stat().st_mtime_ns) for p in self.root.rglob('*') if p.is_file()}
        self.assertEqual(guard.verify(self.root)['status'], 'PASS')
        after = {str(p): (p.read_bytes(), p.stat().st_mtime_ns) for p in self.root.rglob('*') if p.is_file()}
        self.assertEqual(before, after)

    def test_issue_status_lifecycle_defines_verifying_recovery_and_blockers(self):
        rules = (SCRIPT.parents[1] / 'skills/maef-native-development/references/04-git-and-quality.md').read_text()
        self.assertIn('status:verifying', rules)
        self.assertIn('status:blocked', rules)
        self.assertIn('status:proposed', rules)
        self.assertIn('开放 Issue 同时只保留其中一个状态标签', rules)
        self.assertIn('恢复时优先检查 `status:verifying` 项', rules)
        self.assertIn('记录阻塞原因、影响和解除条件', rules)
        self.assertIn('仍有待做验证/验收则回到 `status:verifying`', rules)
        self.assertIn('需新批准的剩余范围则为 `status:proposed`', rules)
        self.assertNotIn('阻塞解除后按仍需工作或已可执行的事实改为 `in-progress` 或 `ready`', rules)

    def test_short_skill_router_points_to_authoritative_bugfix_path(self):
        root = SCRIPT.parents[1] / 'skills/maef-native-development'
        skill = (root / 'SKILL.md').read_text()
        index = (root / 'references/00-rule-sources.md').read_text()
        path = (root / 'references/06-task-routing.md').read_text()
        self.assertIn('references/00-rule-sources.md', skill)
        self.assertIn('references/06-task-routing.md', skill)
        self.assertIn('git status --short --branch', path)
        self.assertIn('git rev-parse HEAD', path)
        self.assertIn('受影响测试', path)
        self.assertIn('references/04-git-and-quality.md', skill)
        self.assertIn('pyproject.toml', index)
        self.assertIn('.agents/policies/00-approval-boundaries.md', index)
        self.assertIn('00-simple-standard-strict.md', index)
        self.assertIn('无法观察的状态标为 UNKNOWN', index)
        self.assertLess(len(skill.encode('utf-8')), 6000)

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

    def test_exact_authorized_release_030_to_040_requires_pinned_base_sha(self):
        self.commit_fixture()
        self._set_version('0.3.30')
        base = self._commit('release baseline')
        self._set_version('0.4.0')
        approved = self._commit('authorized MAEF 0.4.0 release candidate')

        original_base = guard.MAEF_040_RELEASE_BASE_COMMIT
        try:
            guard.MAEF_040_RELEASE_BASE_COMMIT = base
            result = guard.version_transition(self.root, base, approved)
            self.assertEqual(result['status'], 'PASS')
            self.assertIn('pinned 0.3.30 main baseline', result['rule'])

            guard.MAEF_040_RELEASE_BASE_COMMIT = '0' * 40
            unpinned = guard.version_transition(self.root, base, approved)
            self.assertEqual(unpinned['status'], 'FAIL')
        finally:
            guard.MAEF_040_RELEASE_BASE_COMMIT = original_base

        self._set_version('0.3.30')
        another_base = self._commit('different 0.3.30 baseline')
        self._set_version('0.4.0')
        unauthorized = self._commit('unapproved release from different baseline')
        self.assertEqual(guard.version_transition(self.root, another_base, unauthorized)['status'], 'FAIL')

    def test_exact_authorized_release_042_to_050_requires_pinned_base_sha(self):
        self.commit_fixture()
        self._set_version('0.4.2')
        base = self._commit('v0.4.2 release baseline')
        self._set_version('0.5.0')
        approved = self._commit('authorized MAEF v0.5.0 release')

        original_base = guard.MAEF_050_RELEASE_BASE_COMMIT
        try:
            guard.MAEF_050_RELEASE_BASE_COMMIT = base
            result = guard.version_transition(self.root, base, approved)
            self.assertEqual(result['status'], 'PASS')
            self.assertIn('pinned 0.4.2 main baseline', result['rule'])
            guard.MAEF_050_RELEASE_BASE_COMMIT = '0' * 40
            self.assertEqual(guard.version_transition(self.root, base, approved)['status'], 'FAIL')
        finally:
            guard.MAEF_050_RELEASE_BASE_COMMIT = original_base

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

    def test_manifest_detects_unlisted_resource_and_reports_expected_file_set(self):
        extra = self.root / guard.SKILL / 'references' / 'unlisted.md'
        extra.write_text('not in sync manifest')
        recorded = json.loads((self.root / guard.MANIFEST).read_text())['skill_files']
        result = guard._verify_skill_files(self.root / guard.SKILL,
                                          recorded)
        self.assertEqual(result['skill_files_status'], 'MISMATCH')
        self.assertIn('unlisted:references/unlisted.md', result['skill_file_issues'])

    @unittest.skipUnless(hasattr(Path, 'symlink_to'), 'symlinks unavailable')
    def test_manifest_scan_rejects_symlink_without_following_it(self):
        target = self.root / 'outside.txt'
        target.write_text('outside')
        link = self.root / guard.SKILL / 'references' / 'linked.md'
        try:
            link.symlink_to(target)
        except OSError:
            self.skipTest('symlink creation denied by platform')
        recorded = json.loads((self.root / guard.MANIFEST).read_text())['skill_files']
        result = guard._verify_skill_files(self.root / guard.SKILL,
                                          recorded)
        self.assertEqual(result['skill_files_status'], 'MISMATCH')
        self.assertIn('linked:references/linked.md', result['skill_file_issues'])

    def test_distribution_audit_detects_duplicate_old_version_and_reference_conflict_read_only(self):
        scan = self.root / 'scan'; user = scan / 'users/maef-native-development'
        plugin = scan / 'plugins/cache/maef/0.2.3/skills/maef-native-development'
        for dest in (user, plugin):
            for source in (self.root / guard.SKILL).rglob('*'):
                if source.is_file():
                    target = dest / source.relative_to(self.root / guard.SKILL)
                    target.parent.mkdir(parents=True, exist_ok=True); target.write_bytes(source.read_bytes())
            (dest / 'MAEF_VERSION.json').write_text(json.dumps({'maef_version':'0.3.0' if dest == user else '0.2.3',
                'git_commit':'a'*40 if dest == user else 'b'*40}))
        (plugin / 'MAEF_VERSION.json').write_text(json.dumps({'maef_version':'0.2.3','git_commit':'b'*40}))
        (plugin / 'references/entry.md').write_text('old behavior')
        before = {p: (p.read_bytes(), p.stat().st_mtime_ns) for p in scan.rglob('*') if p.is_file()}
        result = guard.distribution_audit(self.root, [scan])
        after = {p: (p.read_bytes(), p.stat().st_mtime_ns) for p in scan.rglob('*') if p.is_file()}
        self.assertEqual(before, after)
        self.assertEqual(len(result['copies']), 2)
        self.assertEqual({c['version'] for c in result['copies']}, {'0.3.0','0.2.3'})
        self.assertIn('DUPLICATE', result['diagnostics'])
        self.assertIn('CONFLICT', result['diagnostics'])
        old = next(c for c in result['copies'] if c['version'] == '0.2.3')
        self.assertEqual(old['version_consistency'], 'STALE')
        self.assertEqual(old['registration'], 'UNKNOWN')
        self.assertEqual(old['enabled'], 'UNKNOWN')
        self.assertEqual(old['loaded'], 'UNKNOWN')
        self.assertNotEqual(old['files']['references/entry.md'], result['target']['skill_files']['references/entry.md'])

    def test_distribution_audit_missing_root_and_actual_load_require_explicit_evidence(self):
        scan = self.root / 'scan'; copy = scan / 'x/maef-native-development'
        for source in (self.root / guard.SKILL).rglob('*'):
            if source.is_file():
                target = copy / source.relative_to(self.root / guard.SKILL)
                target.parent.mkdir(parents=True, exist_ok=True); target.write_bytes(source.read_bytes())
        missing = self.root / 'does-not-exist'
        result = guard.distribution_audit(self.root, [scan, missing])
        self.assertEqual(result['status'], 'INCOMPLETE')
        self.assertEqual(result['scans'][1]['status'], 'MISSING')
        self.assertEqual(result['copies'][0]['loaded'], 'UNKNOWN')
        loaded = guard.distribution_audit(self.root, [scan], loaded_path=copy,
                                         loaded_evidence='new-session observation')
        self.assertEqual(loaded['copies'][0]['loaded'], 'LOADED')

    def test_distribution_audit_keeps_scanning_when_version_metadata_is_not_an_object(self):
        scan = self.root / 'scan'
        copy = scan / 'broken/maef-native-development'
        for source in (self.root / guard.SKILL).rglob('*'):
            if source.is_file():
                target = copy / source.relative_to(self.root / guard.SKILL)
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(source.read_bytes())
        (copy / 'MAEF_VERSION.json').write_text('[]')
        report = guard.distribution_audit(self.root, [scan])
        self.assertEqual(report['status'], 'INCOMPLETE')
        self.assertEqual(report['copies'][0]['version'], None)
        self.assertEqual(report['copies'][0]['version_consistency'], 'UNKNOWN')
        self.assertTrue(any('version metadata invalid' in item['reason'] for item in report['unknowns']))

    def test_distribution_json_and_text_share_observed_state_and_redact_home(self):
        report = guard.distribution_audit(self.root, [self.root])
        machine = json.loads(guard._format_audit(report, 'json'))
        human = guard._format_audit(report, 'text')
        self.assertEqual(machine['copies'][0]['registration'], 'UNKNOWN')
        self.assertIn('registered=UNKNOWN', human)
        self.assertIn('loaded=UNKNOWN', human)
        self.assertNotIn(str(Path.home()), human)

    def test_distribution_audit_package_checks_version_and_plugin_manifest(self):
        commit = self.commit_fixture()
        sync_sha = guard._digest(self.root / guard.MANIFEST)
        version = {'maef_version':'0.1.0','git_commit':commit,'sync_json_sha256':sync_sha,
                   'plugin_version':'0.1.0+test'}
        package = self.root / 'plugin.zip'
        prefix = 'skills/maef-native-development/'
        with zipfile.ZipFile(package, 'w') as archive:
            archive.writestr('plugin.json', json.dumps({'name':'maef','version':'0.1.0+test'}))
            archive.writestr(prefix + 'MAEF_VERSION.json', json.dumps(version))
            archive.writestr(prefix + 'sync.json', (self.root / guard.MANIFEST).read_bytes())
            for name in json.loads((self.root / guard.MANIFEST).read_text())['skill_files']:
                relative = name.removeprefix(guard.SKILL.as_posix() + '/')
                archive.write(self.root / name, prefix + relative)
        target = guard._skill_identity(self.root / guard.SKILL / 'SKILL.md')
        target_report = {'maef_version':'0.1.0','sync_manifest_sha256':sync_sha,
                         'skill_files':target['skill_file_sha256']}
        result = guard._package_audit(self.root, target_report, package, lambda p: str(p))
        self.assertEqual(result['built'], 'BUILT')
        self.assertEqual(result['provenance_status'], 'SOURCE_COMMIT_VERIFIED')
        tampered = self.root / 'tampered.zip'
        with zipfile.ZipFile(package) as source, zipfile.ZipFile(tampered, 'w') as archive:
            for entry in source.infolist():
                content = (json.dumps({'name':'maef','version':'tampered'}).encode()
                           if entry.filename == 'plugin.json' else source.read(entry))
                archive.writestr(entry, content)
        package = tampered
        result = guard._package_audit(self.root, target_report, package, lambda p: str(p))
        self.assertEqual(result['built'], 'STALE')
        self.assertIn('plugin.json', result['issues'])

        malformed = self.root / 'malformed.zip'
        with zipfile.ZipFile(package) as source, zipfile.ZipFile(malformed, 'w') as archive:
            for entry in source.infolist():
                content = b'[]' if entry.filename == 'plugin.json' else source.read(entry)
                archive.writestr(entry, content)
        result = guard._package_audit(self.root, target_report, malformed, lambda p: str(p))
        self.assertEqual(result['built'], 'STALE')
        self.assertIn('plugin.json', result['issues'])

        missing_manifest = self.root / 'missing-manifest.zip'
        with zipfile.ZipFile(package) as source, zipfile.ZipFile(missing_manifest, 'w') as archive:
            for entry in source.infolist():
                if entry.filename != 'plugin.json':
                    archive.writestr(entry, source.read(entry))
        result = guard._package_audit(self.root, target_report, missing_manifest, lambda p: str(p))
        self.assertEqual(result['built'], 'STALE')
        self.assertTrue(any('required manifest missing' in issue for issue in result['issues']))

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

    def test_wheel_checks_each_skill_directory_without_cross_matching(self):
        self.assertEqual(guard.verify(self.root, self.wheel())['status'], 'PASS')
        skill_dirs = (guard.SKILL, guard.CLOUD_SKILL, guard.WORKTREE_SKILL)
        for skill_dir in skill_dirs:
            others = set(skill_dirs) - {skill_dir}
            with self.subTest(skill=skill_dir.name, mutation='missing'):
                result = guard.verify(self.root, self.wheel(missing_skill=skill_dir.name))
                self.assertEqual(result['status'], 'FAIL')
                self.assertIn(f'wheel_skill_files:{skill_dir.name}', result['issues'])
                for other in others:
                    self.assertNotIn(f'wheel_skill_files:{other.name}', result['issues'])
            with self.subTest(skill=skill_dir.name, mutation='altered'):
                result = guard.verify(self.root, self.wheel(altered_skill=skill_dir.name))
                self.assertEqual(result['status'], 'FAIL')
                self.assertIn(f'wheel_skill_files:{skill_dir.name}', result['issues'])
                for other in others:
                    self.assertNotIn(f'wheel_skill_files:{other.name}', result['issues'])
            with self.subTest(skill=skill_dir.name, mutation='duplicate'):
                result = guard.verify(self.root, self.wheel(duplicate_skill=skill_dir.name))
                self.assertEqual(result['status'], 'FAIL')
                self.assertTrue(any(issue.startswith(f'wheel_duplicate:{skill_dir.name}/')
                                    for issue in result['issues']))

    def test_wheel_ignores_near_matching_skill_directory_names(self):
        result = guard.verify(self.root, self.wheel(unrelated=True))
        self.assertEqual(result['status'], 'PASS')
        self.assertEqual(result['issues'], [])

    def test_wheel_accepts_empty_files_and_special_filenames_for_both_skills(self):
        for skill_dir in (guard.SKILL, guard.CLOUD_SKILL, guard.WORKTREE_SKILL):
            (self.root / skill_dir / 'empty file.md').write_bytes(b'')
            (self.root / skill_dir / 'guide [β] + special.md').write_bytes(b'special-name payload')
        guard.refresh(self.root, 'reviewed empty and special wheel filenames')
        result = guard.verify(self.root, self.wheel())
        self.assertEqual(result['status'], 'PASS', result)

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
