Warning: truncated output (original token count: 56144)
Total output lines: 3551

"""Independent acceptance for file progress tracking, using real Git objects."""
import copy
from contextlib import contextmanager
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from maef import progress
from maef.cli import _progress_recovery_summary
from maef.common import MAEFError

SOURCE = Path(__file__).resolve().parents[1] / 'src'


class ProgressTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix='maef progress test ')
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name) / 'project'
        self.root.mkdir()
        self.git('init', '-b', 'main')
        self.write('src/app.py', 'value = 1\n')
        self.commit = self.make_commit('initial implementation')
        self.ledger = self.root / '.maef/progress.json'
        self.input = Path(self.tmp.name) / 'snapshot.json'
        self.write('quality/test.stdout', 'fixture test output\n')
        self.artifact = {'path': 'quality/test.stdout', 'sha256': hashlib.sha256((self.root/'quality/test.stdout').read_bytes()).hexdigest()}

    def git(self, *args):
        p = subprocess.run(['git', '-c', 'core.hooksPath=/dev/null', '-c', 'core.fsmonitor=false',
                            '-C', str(self.root), *args], text=True, capture_output=True,
                           env=dict(os.environ, GIT_OPTIONAL_LOCKS='0'), timeout=15)
        self.assertEqual(p.returncode, 0, (args, p.stdout, p.stderr))
        return p.stdout.strip()

    def write(self, rel, text):
        p = self.root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text)

    def make_commit(self, title, *paths):
        self.git('add', *(paths or ('src/app.py',)))
        self.git('-c', 'user.name=Progress fixture', '-c', 'user.email=fixture@example.invalid',
                 '-c', 'commit.gpgsign=false', 'commit', '-m', title)
        return self.git('rev-parse', 'HEAD')

    def snapshot(self, stage='DONE', result='PASS'):
        test = dict(task_ids=['TASK-1'], commit=self.commit, command=[sys.executable, '-c', 'print("fixture")'],
                    result=result, exit_code=0 if result == 'PASS' else 1, artifact=copy.deepcopy(self.artifact))
        if result == 'NOT_RUN': test.update(commit=None, exit_code=None, artifact=None)
        return dict(changes={'CHG-1': dict(title='Initial scoped change', source_ref='user-request-1', status='AUTHORIZED')},
                    tasks={'TASK-1': dict(title='Implement app', change_ids=['CHG-1'], dependencies=[],
                                         allowed_paths=['src/*'], owner='developer', run_id='native-run-1', stage=stage,
                                         implementation_commit=self.commit, verification_inputs=['src/**'],
                                         required_tests=['TEST-1'])},
                    tests={'TEST-1': test},
                    checkpoint=dict(coordinator='parent', run_id='native-parent-1', head_commit=self.commit,
                                    current_task='TASK-1', next_action='Independent review before integration', blockers=[]))

    def initialize(self):
        # Most compatibility tests deliberately exercise schema v2.
        return progress.initialize(str(self.root), 'fixture-project', schema_version=2)

    def initialize_v3(self):
        return progress.initialize(str(self.root), 'fixture-project', schema_version=3)

    def test_initialize_defaults_to_v3_and_explicit_v2_remains_supported(self):
        initialized = progress.initialize(str(self.root), 'fixture-project')
        self.assertEqual(initialized['schema_version'], 3)
        self.assertEqual(progress.check(str(self.root))['schema_version'], 3)

        other = Path(self.tmp.name) / 'explicit-v2'
        other.mkdir()
        subprocess.run(['git', '-C', str(other), 'init', '-b', 'main'], check=True,
                       capture_output=True, text=True)
        legacy = progress.initialize(str(other), 'legacy-project', schema_version=2)
        self.assertEqual(legacy['schema_version'], 2)
        self.assertEqual(progress.check(str(other))['schema_version'], 2)
        before = (other / '.maef/progress.json').read_bytes()
        with self.assertRaises(MAEFError):
            progress.initialize(str(other), 'legacy-project')
        self.assertEqual((other / '.maef/progress.json').read_bytes(), before)
        self.assertEqual(progress.check(str(other))['schema_version'], 2)

    def test_aecc_v3_historical_evidence_can_be_superseded_without_rewrite(self):
        """Regression fixture follows AECC's three immutable runs over a mutable STATUS.md."""
        self.initialize_v3()
        authorized = self.json_input('aecc-authorized-change', dict(
            changes={'CHG-1': dict(title='AECC task view', source_ref='AECC task authority',
                                   status='AUTHORIZED')}, checkpoint=None))
        progress.project_record(str(self.root), str(authorized), 0, 'record authorized fixture')
        status_path = 'docs/development/STATUS.md'
        self.write(status_path, 'historical status summary\n')
        historical_artifact = dict(path=status_path,
                                   sha256=hashlib.sha256((self.root / status_path).read_bytes()).hexdigest())
        # Create a valid but unreferenced commit object as the old test execution commit.
        tree = self.git('rev-parse', 'HEAD^{tree}')
        orphan = subprocess.run(['git', '-C', str(self.root), 'commit-tree', tree, '-p', self.commit],
                                input='historical AECC test commit\n', text=True, capture_output=True,
                                env=dict(os.environ, GIT_AUTHOR_NAME='Fixture',
                                         GIT_AUTHOR_EMAIL='fixture@example.invalid',
                                         GIT_COMMITTER_NAME='Fixture',
                                         GIT_COMMITTER_EMAIL='fixture@example.invalid'), timeout=15)
        self.assertEqual(orphan.returncode, 0, orphan.stderr)
        old_test_commit = orphan.stdout.strip()
        task_id = 'TASK-PROJECT-TASK-VIEW'
        task = dict(title='Implement project task view', change_ids=['CHG-1'], dependencies=[],
                    allowed_paths=['src/*', 'docs/*'], owner='developer', run_id='aecc-fixture',
                    stage='VERIFYING', implementation_commit=old_test_commit,
                    verification_inputs=['docs/development/STATUS.md'], required_tests=[])
        task_input = self.json_input('aecc-task-initial', task)
        progress.task_record(str(self.root), task_id, str(task_input), 0)
        old_ids = ('BUILD-V0-3', 'CHECK-V0-3', 'E2E-V0-3')
        for test_id in old_ids:
            old = dict(task_ids=[task_id], commit=old_test_commit, command=['pytest', '-q'],
                       result='PASS', exit_code=0, artifact=copy.deepcopy(historical_artifact))
            test_input = self.json_input('aecc-' + test_id, old)
            progress.test_record(str(self.root), test_id, str(test_input))
        task['required_tests'] = list(old_ids)
        task_input = self.json_input('aecc-task-old-required', task)
        progress.task_record(str(self.root), task_id, str(task_input), 1)
        old_records = {test_id: (self.root / f'.maef/progress/test-runs/{test_id}.json').read_bytes()
                       for test_id in old_ids}

        # Reproduce the consumer's ordinary status update and new implementation commit.
        self.write(status_path, 'current status summary\n')
        self.write('src/app.py', 'value = 2\n')
        new_commit = self.make_commit('AECC verification cycle two', status_path, 'src/app.py')
        old_check = progress.check(str(self.root))
        self.assertEqual(old_check['status'], 'INVALID')
        self.assertTrue(any('artifact digest mismatch' in issue for issue in old_check['issues']))

        # A controlled cycle detaches the immutable historic runs and advances the baseline.
        task.update(implementation_commit=new_commit, verification_inputs=['src/**'])
        task_input = self.json_input('aecc-task-cycle-two-still-required', task)
        task_file = self.root / f'.maef/progress/tasks/{task_id}.json'
        task_before = task_file.read_bytes()
        with self.assertRaises(MAEFError):
            progress.task_record(str(self.root), task_id, str(task_input), 2)
        self.assertEqual(task_file.read_bytes(), task_before)
        task['required_tests'] = []
        task_input = self.json_input('aecc-task-cycle-two', task)
        result = progress.task_record(str(self.root), task_id, str(task_input), 2)
        self.assertEqual(result['status'], 'RECORDED')
        self.assertEqual(result['historical_evidence_warnings'], [])  # scoped write validates only current task evidence
        self.git('prune', '--expire=now')
        historical_only = progress.check(str(self.root))
        self.assertEqual(historical_only['status'], 'VALID_WITH_HISTORICAL_WARNINGS')
        self.assertEqual(historical_only['exit_code'], 0)
        self.assertEqual(len(historical_only['historical_evidence_warnings']), 6)
        self.assertEqual({test_id: (self.root / f'.maef/progress/test-runs/{test_id}.json').read_bytes()
                          for test_id in old_ids}, old_records)

        self.write('quality/current-test.stdout', 'new test output\n')
        current_artifact = dict(path='quality/current-test.stdout',
                                sha256=hashlib.sha256((self.root / 'quality/current-test.stdout').read_bytes()).hexdigest())
        new_ids = ('BUILD-V0-4', 'CHECK-V0-4', 'E2E-V0-4')
        for test_id in new_ids:
            current = dict(task_ids=[task_id], commit=new_commit, command=['pytest', '-q'],
                           result='PASS', exit_code=0, artifact=copy.deepcopy(current_artifact))
            test_input = self.json_input('aecc-' + test_id, current)
            progress.test_record(str(self.root), test_id, str(test_input))
        task['required_tests'] = list(new_ids)
        task_input = self.json_input('aecc-task-cycle-two-required', task)
        progress.task_record(str(self.root), task_id, str(task_input), 3)
        final = progress.check(str(self.root))
        self.assertEqual(final['status'], 'VALID_WITH_HISTORICAL_WARNINGS')
        self.assertEqual(final['issues'], [])
        self.assertEqual(final['execution']['status'], 'INCOMPLETE')
        self.assertEqual(final['acceptance']['status'], 'NOT_ASSESSED')
        self.assertEqual({test_id: (self.root / f'.maef/progress/test-runs/{test_id}.json').read_bytes()
                          for test_id in old_ids}, old_records)

    def json_input(self, name, value):
        path = Path(self.tmp.name) / f'{name}.json'
        path.write_text(json.dumps(value))
        return path

    def v3_project_update(self, revision=0):
        return self.json_input('project-update', dict(
            changes={'CHG-1': dict(title='Authorized fixture change', source_ref='request-1', status='AUTHORIZED')},
            checkpoint=None))

    def v3_task(self, *, inputs=('src/**',), stage='IN_PROGRESS', required_tests=()):
        return dict(title='Task-local fixture', change_ids=['CHG-1'], dependencies=[],
                    allowed_paths=['src/*'], owner='developer', run_id='run-1', stage=stage,
                    implementation_commit=self.commit, verification_inputs=list(inputs),
                    required_tests=list(required_tests))

    def v3_test(self, task_ids=('TASK-1',), commit=None):
        return dict(task_ids=list(task_ids), commit=commit or self.commit,
                    command=[sys.executable, '-m', 'pytest', '-q'], result='PASS', exit_code=0,
                    artifact=copy.deepcopy(self.artifact))

    def record(self, snapshot, revision=0, note='Record verified progress'):
        self.input.write_text(json.dumps(snapshot))
        return progress.record(str(self.root), str(self.input), revision, note)

    def reject(self, snapshot, revision=0):
        before = self.ledger.read_bytes()
        with self.assertRaises(MAEFError): self.record(snapshot, revision)
        self.assertEqual(self.ledger.read_bytes(), before)

    def filesystem(self):
        return {str(p.relative_to(self.root)): (p.read_bytes(), p.stat().st_mtime_ns)
                for p in self.root.rglob('*') if p.is_file() and not p.is_symlink()}

    def test_check_separates_validity_from_incomplete_execution(self):
        self.initialize()
        self.assertEqual(self.record(self.snapshot(stage='VERIFYING'))['exit_code'], 0)
        checked = progress.check(str(self.root))
        self.assertEqual(checked['status'], 'VALID')
        self.assertEqual(checked['execution']['status'], 'INCOMPLETE')
        self.assertEqual(checked['acceptance']['status'], 'NOT_ASSESSED')

    def test_complete_chain_and_cross_process_recovery(self):
        self.initialize()
        self.assertEqual(self.record(self.snapshot())['exit_code'], 0)
        checked = progress.check(str(self.root))
        self.assertEqual(checked['exit_code'], 0, checked)
        env = dict(os.environ, PYTHONPATH=str(SOURCE), PYTHONDONTWRITEBYTECODE='1')
        p = subprocess.run([sys.executable, '-m', 'maef', 'progress', 'recover', '--project', str(self.root)],
                           env=env, text=True, capture_output=True, timeout=15)
        self.assertEqual(p.returncode, 0, (p.stdout, p.stderr))
        data = json.loads(p.stdout)
        self.assertEqual(data['revision'], 1)
        self.assertTrue(data['ready_to_resume'])
        self.assertIn('Independent review', p.stdout)
        self.assertFalse(list(self.root.rglob('*.sqlite3')))

    def test_recover_summary_preserves_decision_facts_and_is_read_only(self):
        self.initialize()
        self.assertEqual(self.record(self.snapshot())['exit_code'], 0)
        self.write('HANDOVER.md', '## 当前交接摘要\n<!-- maef:current -->\n\n下一步：继续验证。\n')
        before = self.filesystem()
        env = dict(os.environ, PYTHONPATH=str(SOURCE), PYTHONDONTWRITEBYTECODE='1')
        command = [sys.executable, '-m', 'maef', 'progress', 'recover', '--project', str(self.root)]
        full = subprocess.run(command, env=env, text=True, capture_output=True, timeout=15)
        summary = subprocess.run(command + ['--summary'], env=env, text=True, capture_output=True, timeout=15)
        self.assertEqual(full.returncode, 0, (full.stdout, full.stderr))
        self.assertEqual(summary.returncode, full.returncode, (summary.stdout, summary.stderr))
        full_data, summary_data = json.loads(full.stdout), json.loads(summary.stdout)
        for field in ('status', 'exit_code', 'revision', 'current_head', 'checkpoint', 'task_stages',
                      'checkpoint_consistency',
                      'schema_version', 'task_revisions', 'task_verification', 'task_recovery',
                      'execution_candidates',
                      'unknown_tasks', 'test_results', 'test_evidence', 'issues',
                      'progress_ledger', 'stale_tasks', 'stale_tests', 'unknown_tests', 'failed_tests',
                      'unresolved_tests', 'formal_acceptance', 'revalidation_required',
                      'ready_to_resume', 'next_action'):
            self.assertEqual(summary_data[field], full_data[field], field)
        self.assertEqual(summary_data['detail_level'], 'summary')
        self.assertEqual(summary_data['handover']['latest']['path'], 'HANDOVER.md')
        self.assertEqual(summary_data['handover']['latest']['section'], '当前交接摘要')
        self.assertIn('remote_sync.pr_commit_history', summary_data['omitted_detail_sections'])
        self.assertNotIn('pr_commit_history', summary_data['remote_sync'])
        self.assertLess(len(summary.stdout.encode()), len(full.stdout.encode()))
        self.assertEqual(self.filesystem(), before)

    def _record_pr45_checkpoint(self, *, squash=False, pr_state='MERGED', handover=None):
        base = self.commit
        self.git('switch', '-c', 'feature/issue-94-fixture')
        self.write('src/app.py', 'value = 2\n')
        pr_head = self.make_commit('PR implementation', 'src/app.py')
        self.git('switch', 'main')
        if squash:
            self.git('merge', '--squash', 'feature/issue-94-fixture')
            merge_sha = self.make_commit('squash PR integration', 'src/app.py')
        else:
            self.git('-c', 'user.name=Progress fixture', '-c', 'user.email=fixture@example.invalid',
                     'merge', '--no-ff', '--no-edit', 'feature/issue-94-fixture')
            merge_sha = self.git('rev-parse', 'HEAD')
        if not self.ledger.exists():
            self.initialize()
        snapshot = self.snapshot(stage='IN_PROGRESS', result='NOT_RUN')
        snapshot['checkpoint'].update(head_commit=pr_head, current_task='TASK-1',
                                      next_action='PR #45 已打开并推送，等待复评后才合并')
        self.assertEqual(self.record(snapshot)['exit_code'], 0)
        if handover is not None:
            self.write('HANDOVER.md', handover)
        pr = dict(number=45, title='fixture feature', state=pr_state,
                  url='https://github.com/fixture/project/pull/45',
                  headRefName='feature/issue-94-fixture', headRefOid=pr_head,
                  headRepository=None, baseRefName='main', mergedAt='2026-12-07T00:00:00Z' if pr_state == 'MERGED' else None,
                  updatedAt=None, mergeCommit={'oid': merge_sha} if pr_state == 'MERGED' else None)
        history = {45: dict(status='AVAILABLE', commit_shas=[base, pr_head], pr_head_sha=pr_head,
                            merge_sha=merge_sha if pr_state == 'MERGED' else None,
                            target='main', state=pr_state)}
        return snapshot, pr, history, (base, pr_head, merge_sha)

    def test_chinese_current_handover_and_checkpoint_report_merged_pr_staleness_read_only(self):
        handover = """# Handover

## 当前恢复入口（M4）
<!-- maef:current -->

### Collector 记录文件修复

PR #45 已打开并推送；等待复评后满足门禁才合并。

"""
        snapshot, pr, history, (base, pr_head, merge_sha) = self._record_pr45_checkpoint(handover=handover)
        before = self.filesystem()
        refs_before = self.git('for-each-ref', '--format=%(refname) %(objectname)')
        query = dict(requested=True, status='AVAILABLE', repository='fixture/project', items=[pr],
                     message='fixture', truncated=False)
        with patch.object(progress, '_pull_requests', return_value=query), \
                patch.object(progress, '_pr_history', return_value=history):
            recovered = progress.recover(str(self.root), remote=True)
        consistency = recovered['handover']['consistency']
        stale, = consistency['stale_current_summaries']
        self.assertEqual((consistency['status'], stale['kind'], stale['path'], stale['section'],
                          stale['number'], stale['recorded_state'], stale['observed'], stale['head_sha'],
                          stale['merge_sha'], stale['mainline_integration']),
                         ('STALE_CURRENT_SUMMARY_RECONCILED', 'CURRENT_SUMMARY_PR_ALREADY_MERGED',
                          'HANDOVER.md', '当前恢复入口（M4）', 45, 'WAITING_FOR_MERGE', 'MERGED',
                          pr_head, merge_sha, 'VERIFIED'))
        checkpoint, = recovered['checkpoint_consistency']
        self.assertEqual((checkpoint['kind'], checkpoint['status'], checkpoint['revision'],
                          checkpoint['checkpoint_head_commit'], checkpoint['current_task'],
                          checkpoint['pr_number'], checkpoint['final_pr_head'], checkpoint['merge_commit'],
                          checkpoint['current_mainline_sha'], checkpoint['merge_commit_in_mainline']),
                         ('CHECKPOINT_STALE_AFTER_MERGE', 'STALE', 1, pr_head, 'TASK-1', 45,
                          pr_head, merge_sha, merge_sha, 'VERIFIED'))
        self.assertEqual(checkpoint['checkpoint_commit_in_pr_history'], 'VERIFIED')
        self.assertEqual(checkpoint['checkpoint_commit_is_merge_ancestor'], 'VERIFIED')
        self.assertEqual(recovered['task_stages']['TASK-1'], 'IN_PROGRESS')
        self.assertEqual(recovered['formal_acceptance']['status'], 'UNKNOWN_NOT_INFERRED')
        self.assertEqual(self.filesystem(), before)
        self.assertEqual(self.git('for-each-ref', '--format=%(refname) %(objectname)'), refs_before)

    def test_historical_pending_handover_is_not_reported_as_current_stale(self):
        handover = """# Handover

## 当前恢复入口（M4）
<!-- maef:current -->

### 已完成的当前工作

PR #45 已合并；当前继续 TBOX 验收。

### 旧的交接说明

PR #45 等待复评和合并。

"""
        self._record_pr45_checkpoint(handover=handover)
        query = dict(requested=True, status='AVAILABLE', repository='fixture/project',
                     items=[dict(number=45, state='MERGED', baseRefName='main',
                                 headRefOid=self.git('rev-parse', 'feature/issue-94-fixture'),
                                 mergeCommit={'oid': self.git('rev-parse', 'HEAD')})], truncated=False)
        with patch.object(progress, '_pull_requests', return_value=query), \
                patch.object(progress, '_pr_history', return_value={45: dict(status='AVAILABLE',
                    commit_shas=[self.commit, self.git('rev-parse', 'feature/issue-94-fixture')],
                    pr_head_sha=self.git('rev-parse', 'feature/issue-94-fixture'))}):
            recovered = progress.recover(str(self.root), remote=True)
        self.assertEqual(recovered['handover']['consistency']['stale_current_summaries'], [])
        self.assertEqual(recovered['checkpoint_consistency'][0]['status'], 'STALE')

    def test_open_pr_is_not_reported_as_after_merge_checkpoint_stale(self):
        _, pr, history, (_, pr_head, _) = self._record_pr45_checkpoint(pr_state='OPEN')
        query = dict(requested=True, status='AVAILABLE', repository='fixture/project', items=[pr], truncated=False)
        with patch.object(progress, '_pull_requests', return_value=query), \
                patch.object(progress, '_pr_history', return_value=history):
            recovered = progress.recover(str(self.root), remote=True)
        finding, = recovered['checkpoint_consistency']
        self.assertEqual((finding['kind'], finding['status'], finding['live_pr_state'],
                          finding['checkpoint_equals_final_pr_head']),
                         ('CHECKPOINT_REFERENCES_OPEN_PR', 'CURRENT', 'OPEN', True))
        self.assertNotEqual(finding['kind'], 'CHECKPOINT_STALE_AFTER_MERGE')

    def test_current_handover_open_pr_is_not_reported_stale(self):
        self.write('HANDOVER.md', """# Handover

## 当前恢复入口（M4）
<!-- maef:current -->

PR #45 已打开并推送，等待 CI。
""")
        pr = dict(number=45, state='OPEN', baseRefName='main', headRefOid=self.commit, mergeCommit=None)
        query = dict(requested=True, status='AVAILABLE', repository='fixture/project', items=[pr], truncated=False)
        with patch.object(progress, '_pull_requests', return_value=query):
            recovered = progress.recover(str(self.root), remote=True)
        self.assertEqual(recovered['handover']['consistency']['stale_current_summaries'], [])
        self.assertEqual(recovered['handover']['consistency']['unknown_current_pr_states'], [])

    def test_pr_lifecycle_vocabulary_is_bilingual_and_keeps_ambiguous_words_unknown(self):
        cases = {
            'OPEN': 'OPEN', 'PR is open': 'OPEN', '已打开': 'OPEN',
            'MERGED': 'MERGED', '已合并': 'MERGED',
            'CLOSED': 'CLOSED', '已关闭': 'CLOSED',
            '已集成': 'INTEGRATED', '待集成': 'WAITING_FOR_MERGE',
            '等待合并': 'WAITING_FOR_MERGE',
            'OPEN且未合并': 'OPEN', '已关闭但未合并': 'CLOSED', '未合并': 'UNKNOWN',
            '已提交': 'UNKNOWN', '已完成': 'UNKNOWN',
            '已合并，但仍等待合并': 'CONFLICTING_CLAIMS',
        }
        for text, expected in cases.items():
            with self.subTest(text=text):
                self.assertEqual(progress._recorded_pr_state(text), expected)

    def test_current_summary_open_and_unmerged_is_stale_after_real_merge(self):
        self.initialize()
        self.assertEqual(self.record(self.snapshot(stage='IN_PROGRESS', result='NOT_RUN'))['exit_code'], 0)
        self.write('HANDOVER.md', """# Handover

## M1 阶段当前交接（2026-12-03）

PR #31 已提交评审、OPEN且未合并。
""")
        pr = dict(number=31, state='MERGED', baseRefName='main', headRefOid=self.commit,
                  mergeCommit={'oid': self.commit})
        with patch.object(progress, '_pull_requests', return_value=dict(
                requested=True, status='AVAILABLE', repository='fixture/project', items=[pr], truncated=False)):
            recovered = progress.recover(str(self.root), remote=True, pr_numbers=(31,))
        finding, = recovered['handover']['consistency']['stale_current_summaries']
        self.assertEqual((finding['number'], finding['recorded_state'], finding['observed'],
                          finding['mainline_integration']),
                         (31, 'OPEN', 'MERGED', 'VERIFIED'))

    def test_project_status_current_phase_checkpoint_reports_merged_pr_staleness(self):
        self.initialize()
        self.assertEqual(self.record(self.snapshot(stage='IN_PROGRESS', result='NOT_RUN'))['exit_code'], 0)
        self.write('PROJECT_STATUS.md', """# Project status

## 当前阶段检查点（2026-12-03，main abc1234）

PR #45 OPEN、未合并。

## 历史状态快照（2026-11-30）

PR #45 OPEN、未合并。
""")
        pr = {'number': 45, 'state': 'MERGED', 'baseRefName': 'main', 'headRefOid': self.commit,
              'mergeCommit': {'oid': self.commit}}
        with patch.object(progress, '_pull_requests', return_value={
                'requested': True, 'status': 'AVAILABLE', 'repository': 'fixture/project',
                'items': [pr], 'truncated': False}):
            recovered = progress.recover(str(self.root), remote=True, pr_numbers=(45,))
        consistency = recovered['handover']['consistency']
        finding, = consistency['stale_current_summaries']
        project_status = recovered['handover']['project_status']
        self.assertEqual((project_status['selection'], project_status['section'],
                          finding['kind'], finding['path'], finding['number'], finding['recorded_state'],
                          finding['observed'], finding['mainline_integration']),
                         ('EXPLICIT_CURRENT', '当前阶段检查点（2026-12-03，main abc1234）',
                          'CURRENT_SUMMARY_PR_ALREADY_MERGED', 'PROJECT_STATUS.md', 45, 'OPEN', 'MERGED',
                          'VERIFIED'))
        historical = consistency['historical_conflicts']
        self.assertEqual([(item['path'], item['section'], item['number']) for item in historical],
                         [('PROJECT_STATUS.md', '历史状态快照（2026-11-30）', 45)])
        self.assertEqual(recovered['task_stages']['TASK-1'], 'IN_PROGRESS')
        self.assertEqual(recovered['formal_acceptance']['status'], 'UNKNOWN_NOT_INFERRED')

    def test_project_status_current_phase_checkpoint_conflict_is_not_acceptance(self):
        self.initialize()
        self.assertEqual(self.record(self.snapshot(stage='IN_PROGRESS', result='NOT_RUN'))['exit_code'], 0)
        self.write('PROJECT_STATUS.md', """# Project status

## 当前阶段检查点

PR #45 已合并。
""")
        pr = {'number': 45, 'state': 'OPEN', 'baseRefName': 'main', 'headRefOid': self.commit, 'mergeCommit': None}
        with patch.object(progress, '_pull_requests', return_value={
                'requested': True, 'status': 'AVAILABLE', 'repository': 'fixture/project',
                'items': [pr], 'truncated': False}):
            recovered = progress.recover(str(self.root), remote=True, pr_numbers=(45,))
        finding, = recovered['handover']['consistency']['conflicts']
        self.assertEqual((finding['kind'], finding['path'], finding['recorded_state'], finding['observed']),
                         ('CURRENT_SUMMARY_PR_STATE_DIFFERS', 'PROJECT_STATUS.md', 'MERGED', 'OPEN'))
        self.assertEqual(recovered['task_stages']['TASK-1'], 'IN_PROGRESS')
        self.assertEqual(recovered['formal_acceptance']['status'], 'UNKNOWN_NOT_INFERRED')

    def test_project_status_english_current_phase_checkpoint_is_selected(self):
        self.initialize()
        self.assertEqual(self.record(self.snapshot(stage='IN_PROGRESS', result='NOT_RUN'))['exit_code'], 0)
        self.write('PROJECT_STATUS.md', """# Project status

## Current phase checkpoint

PR #45 is OPEN.
""")
        pr = {'number': 45, 'state': 'MERGED', 'baseRefName': 'main', 'headRefOid': self.commit,
              'mergeCommit': {'oid': self.commit}}
        with patch.object(progress, '_pull_requests', return_value={
                'requested': True, 'status': 'AVAILABLE', 'repository': 'fixture/project',
                'items': [pr], 'truncated': False}):
            recovered = progress.recover(str(self.root), remote=True, pr_numbers=(45,))
        finding, = recovered['handover']['consistency']['stale_current_summaries']
        project_status = recovered['handover']['project_status']
        self.assertEqual((project_status['selection'], finding['path'], finding['recorded_state'],
                          finding['observed']), ('EXPLICIT_CURRENT', 'PROJECT_STATUS.md', 'OPEN', 'MERGED'))

    def test_project_status_current_merged_claim_matches_live_pr_without_staleness(self):
        self.initialize()
        self.assertEqual(self.record(self.snapshot(stage='IN_PROGRESS', result='NOT_RUN'))['exit_code'], 0)
        self.write('PROJECT_STATUS.md', """# Project status

## 当前阶段检查点

PR #45 已合并。
""")
        pr = {'number': 45, 'state': 'MERGED', 'baseRefName': 'main', 'headRefOid': self.commit,
              'mergeCommit': {'oid': self.commit}}
        with patch.object(progress, '_pull_requests', return_value={
                'requested': True, 'status': 'AVAILABLE', 'repository': 'fixture/project',
                'items': [pr], 'truncated': False}):
            recovered = progress.recover(str(self.root), remote=True, pr_numbers=(45,))
        self.assertEqual(recovered['handover']['consistency']['stale_current_summaries'], [])
        self.assertEqual(recovered['handover']['consistency']['conflicts'], [])
        self.assertEqual(recovered['task_stages']['TASK-1'], 'IN_PROGRESS')
        self.assertEqual(recovered['formal_acceptance']['status'], 'UNKNOWN_NOT_INFERRED')

    def test_project_status_current_pr_query_failure_remains_unknown(self):
        self.initialize()
        self.assertEqual(self.record(self.snapshot(stage='IN_PROGRESS', result='NOT_RUN'))['exit_code'], 0)
        self.write('PROJECT_STATUS.md', """# Project status

## 当前阶段检查点

PR #45 OPEN、未合并。
""")
        with patch.object(progress, '_pull_requests', return_value={
                'requested': True, 'status': 'UNKNOWN', 'repository': 'fixture/project',
                'items': [], 'truncated': False}):
            recovered = progress.recover(str(self.root), remote=True, pr_numbers=(45,))
        consistency = recovered['handover']['consistency']
        finding, = consistency['unknown_current_pr_states']
        self.assertEqual((finding['path'], finding['number'], finding['recorded_state'], finding['status']),
                         ('PROJECT_STATUS.md', 45, 'OPEN', 'UNKNOWN'))
        self.assertEqual(consistency['stale_current_summaries'], [])
        self.assertEqual(recovered['formal_acceptance']['status'], 'UNKNOWN_NOT_INFERRED')

    def test_project_status_ambiguous_snapshot_remains_unknown(self):
        self.initialize()
        self.assertEqual(self.record(self.snapshot(stage='IN_PROGRESS', result='NOT_RUN'))['exit_code'], 0)
        self.write('PROJECT_STATUS.md', """# Project status

## 2026-12-03 checkpoint A

PR #45 OPEN、未合并。

## 2026-12-03 checkpoint B

PR #45 OPEN、未合并。
""")
        pr = {'number': 45, 'state': 'MERGED', 'baseRefName': 'main', 'headRefOid': self.commit,
              'mergeCommit': {'oid': self.commit}}
        with patch.object(progress, '_pull_requests', return_value={
                'requested': True, 'status': 'AVAILABLE', 'repository': 'fixture/project',
                'items': [pr], 'truncated': False}):
            recovered = progress.recover(str(self.root), remote=True, pr_numbers=(45,))
        self.assertIsNone(recovered['handover']['project_status'])
        self.assertNotIn('PROJECT_STATUS.md', [item['path'] for item in
                                               recovered['handover']['consistency']['stale_current_summaries']])
        self.assertFalse(recovered['ready_to_resume'])

    def test_project_status_historical_current_wording_is_not_promoted(self):
        self.initialize()
        self.assertEqual(self.record(self.snapshot(stage='IN_PROGRESS', result='NOT_RUN'))['exit_code'], 0)
        pr = {'number': 45, 'state': 'MERGED', 'baseRefName': 'main', 'headRefOid': self.commit,
              'mergeCommit': {'oid': self.commit}}
        query = {'requested': True, 'status': 'AVAILABLE', 'repository': 'fixture/project',
                 'items': [pr], 'truncated': False}
        for heading in ('Historical current phase checkpoint (2026-12-03)',
                        '历史当前阶段检查点（2026-12-03）',
                        '2026-12-03 Historical current phase checkpoint',
                        '当前阶段检查点（历史快照）'):
            with self.subTest(heading=heading):
                self.write('PROJECT_STATUS.md', f"""# Project status

## {heading}

PR #45 is OPEN.
""")
                with patch.object(progress, '_pull_requests', return_value=query):
                    recovered = progress.recover(str(self.root), remote=True, pr_numbers=(45,))
                consistency = recovered['handover']['consistency']
                self.assertNotIn('PROJECT_STATUS.md', [item['path'] for item in
                                                       consistency['stale_current_summaries']])
                history, = consistency['historical_conflicts']
                self.assertEqual((history['path'], history['number'], history['recorded'], history['observed']),
                                 ('PROJECT_STATUS.md', 45, 'OPEN', 'MERGED'))

    def test_current_summary_integrated_matches_verified_pr_without_acceptance_inference(self):
        self.initialize()
        self.assertEqual(self.record(self.snapshot(stage='IN_PROGRESS', result='NOT_RUN'))['exit_code'], 0)
        self.write('HANDOVER.md', """# Handover

## Current work: PR #45

PR #45 已集成。
""")
        pr = dict(number=45, state='MERGED', baseRefName='main', headRefOid=self.commit,
                  mergeCommit={'oid': self.commit})
        with patch.object(progress, '_pull_requests', return_value=dict(
                requested=True, status='AVAILABLE', repository='fixture/project', items=[pr], truncated=False)):
            recovered = progress.recover(str(self.root), remote=True, pr_numbers=(45,))
        consistency = recovered['handover']['consistency']
        self.assertEqual(consistency['stale_current_summaries'], [])
        self.assertEqual(consistency['conflicts'], [])
        self.assertEqual(recovered['formal_acceptance']['status'], 'UNKNOWN_NOT_INFERRED')
        self.assertEqual(recovered['task_stages']['TASK-1'], 'IN_PROGRESS')

    def test_current_summary_integrated_conflicts_with_open_pr(self):
        self.initialize()
        self.assertEqual(self.record(self.snapshot(stage='IN_PROGRESS', result='NOT_RUN'))['exit_code'], 0)
        self.write('HANDOVER.md', """# Handover

## Current work: PR #45

PR #45 已集成。
""")
        pr = dict(number=45, state='OPEN', baseRefName='main', headRefOid=self.commit, mergeCommit=None)
        with patch.object(progress, '_pull_requests', return_value=dict(
                requested=True, status='AVAILABLE', repository='fixture/project', items=[pr], truncated=False)):
            recovered = progress.recover(str(self.root), remote=True, pr_numbers=(45,))
        finding, = recovered['handover']['consistency']['conflicts']
        self.assertEqual((finding['kind'], finding['recorded_state'], finding['observed']),
                         ('CURRENT_SUMMARY_PR_STATE_DIFFERS', 'INTEGRATED', 'OPEN'))
        self.assertEqual(recovered['formal_acceptance']['status'], 'UNKNOWN_NOT_INFERRED')

    def test_closed_pr_claims_are_checked_without_treating_closed_as_merged(self):
        self.initialize()
        self.assertEqual(self.record(self.snapshot(stage='IN_PROGRESS', result='NOT_RUN'))['exit_code'], 0)
        pr = dict(number=45, state='CLOSED', baseRefName='main', headRefOid=self.commit, mergeCommit=None)
        query = dict(requested=True, status='AVAILABLE', repository='fixture/project', items=[pr], truncated=False)
        self.write('HANDOVER.md', '## Current work: PR #45\n\nPR #45 已关闭。\n')
        with patch.object(progress, '_pull_requests', return_value=query):
            closed = progress.recover(str(self.root), remote=True, pr_numbers=(45,))
        self.assertEqual(closed['handover']['consistency']['conflicts'], [])
        self.write('HANDOVER.md', '## Current work: PR #45\n\nPR #45 已合并。\n')
        with patch.object(progress, '_pull_requests', return_value=query):
            merged_claim = progress.recover(str(self.root), remote=True, pr_numbers=(45,))
        finding, = merged_claim['handover']['consistency']['conflicts']
        self.assertEqual((finding['kind'], finding['recorded_state'], finding['observed']),
                         ('CURRENT_SUMMARY_PR_STATE_DIFFERS', 'MERGED', 'CLOSED'))
        self.assertEqual(merged_claim['formal_acceptance']['status'], 'UNKNOWN_NOT_INFERRED')

    def test_current_summary_conflicting_lifecycle_claims_stays_unknown(self):
        self.initialize()
        self.assertEqual(self.record(self.snapshot(stage='IN_PROGRESS', result='NOT_RUN'))['exit_code'], 0)
        self.write('HANDOVER.md', """# Handover

## Current work: PR #45

PR #45 已合并，但仍等待合并。
""")
        pr = dict(number=45, state='MERGED', baseRefName='main', headRefOid=self.commit,
                  mergeCommit={'oid': self.commit})
        with patch.object(progress, '_pull_requests', return_value=dict(
                requested=True, status='AVAILABLE', repository='fixture/project', items=[pr], truncated=False)):
            recovered = progress.recover(str(self.root), remote=True, pr_numbers=(45,))
        finding, = recovered['handover']['consistency']['unknown_current_pr_states']
        self.assertEqual((finding['recorded_state'], finding['status']), ('CONFLICTING_CLAIMS', 'UNKNOWN'))

    def test_completed_or_submitted_summary_is_not_treated_as_pr_merge_or_acceptance(self):
        self.initialize()
        self.assertEqual(self.record(self.snapshot(stage='IN_PROGRESS', result='NOT_RUN'))['exit_code'], 0)
        for phrase in ('已提交', '已完成'):
            with self.subTest(phrase=phrase):
                self.write('HANDOVER.md', f"""# Handover

## Current work: PR #45

PR #45 {phrase}。
""")
                pr = dict(number=45, state='OPEN', baseRefName='main', headRefOid=self.commit,
                          mergeCommit=None)
                with patch.object(progress, '_pull_requests', return_value=dict(
                        requested=True, status='AVAILABLE', repository='fixture/project',
                        items=[pr], truncated=False)):
                    recovered = progress.recover(str(self.root), remote=True, pr_numbers=(45,))
                finding, = recovered['handover']['consistency']['unknown_current_pr_states']
                self.assertEqual((finding['status'], finding['recorded_state']), ('UNKNOWN', 'UNKNOWN'))
                self.assertEqual(recovered['formal_acceptance']['status'], 'UNKNOWN_NOT_INFERRED')

    def test_integrated_summary_without_verified_mainline_relation_stays_unknown(self):
        self.initialize()
        self.assertEqual(self.record(self.snapshot(stage='IN_PROGRESS', result='NOT_RUN'))['exit_code'], 0)
        self.write('HANDOVER.md', """# Handover

## Current work: PR #45

PR #45 已集成。
""")
        pr = dict(number=45, state='MERGED', baseRefName='main', headRefOid=self.commit,
                  mergeCommit={'oid': 'a' * 40})
        with patch.object(progress, '_pull_requests', return_value=dict(
                requested=True, status='AVAILABLE', repository='fixture/project', items=[pr], truncated=False)):
            recovered = progress.recover(str(self.root), remote=True, pr_numbers=(45,))
        finding, = recovered['handover']['consistency']['conflicts']
        self.assertEqual((finding['kind'], finding['mainline_integration'], finding['formal_acceptance']),
                         ('CURRENT_SUMMARY_PR_INTEGRATION_NOT_VERIFIED', 'UNKNOWN', 'UNKNOWN_NOT_INFERRED'))

    def test_current_handover_without_explicit_pr_reference_stays_unknown(self):
        self.write('HANDOVER.md', """# Handover

## 当前恢复入口
<!-- maef:current -->

PR 等待合并。
""")
        query = dict(requested=True, status='AVAILABLE', repository='fixture/project',
                     items=[dict(number=45, state='MERGED', baseRefName='main',
                                 headRefOid=self.commit, mergeCommit={'oid': self.commit})], truncated=False)
        with patch.object(progress, '_pull_requests', return_value=query):
            recovered = progress.recover(str(self.root), remote=True)
        self.assertEqual(recovered['handover']['consistency']['stale_current_summaries'], [])
        finding, = recovered['handover']['consistency']['unknown_current_pr_states']
        self.assertEqual((finding['kind'], finding['status'], finding['number'], finding['recorded_state']),
                         ('CURRENT_SUMMARY_PR_REFERENCE_UNKNOWN', 'UNKNOWN', None, 'WAITING_FOR_MERGE'))

    def test_current_handover_pr_mention_without_lifecycle_claim_stays_unknown(self):
        self.write('HANDOVER.md', """# Handover

## 当前恢复入口
<!-- maef:current -->

PR #45 contains the collector implementation.
""")
        query = dict(requested=True, status='AVAILABLE', repository='fixture/project',
                     items=[dict(number=45, state='MERGED', baseRefName='main',
                                 headRefOid=self.commit, mergeCommit={'oid': self.commit})], truncated=False)
        with patch.object(progress, '_pull_requests', return_value=query):
            recovered = progress.recover(str(self.root), remote=True)
        self.assertEqual(recovered['handover']['consistency']['stale_current_summaries'], [])
        finding, = recovered['handover']['consistency']['unknown_current_pr_states']
        self.assertEqual((finding['kind'], finding['status'], finding['recorded_state']),
                         ('CURRENT_SUMMARY_PR_STATE_UNKNOWN', 'UNKNOWN', 'UNKNOWN'))

    def test_checkpoint_missing_object_or_unrelated_merge_stays_unknown(self):
        snapshot = self.snapshot(stage='IN_PROGRESS', result='NOT_RUN')
        snapshot['checkpoint'].update(head_commit='f' * 40, next_action='PR #45 等待合并')
        query = dict(requested=True, status='AVAILABLE', repository='fixture/project', items=[], truncated=False)
        missing, = progress._checkpoint_pr_consistency(
            snapshot['checkpoint'], 87, snapshot, query,
            {45: dict(status='AVAILABLE', commit_shas=['f' * 40])}, {'main': self.commit}, objects=self.root)
        self.assertEqual((missing['status'], missing['reason']),
                         ('UNKNOWN', 'CHECKPOINT_GIT_OBJECT_UNAVAILABLE'))

        checkpoint_sha = self.commit
        self.git('switch', '-c', 'feature/unmerged-pr')
        self.write('src/app.py', 'value = 2\n')
        feature_head = self.make_commit('unmerged PR implementation', 'src/app.py')
        snapshot['checkpoint'].update(head_commit=checkpoint_sha, next_action='PR #45 等待合并')
        pr = dict(number=45, state='MERGED', baseRefName='main', headRefOid=feature_head,
                  mergeCommit={'oid': feature_head})
        query['items'] = [pr]
        unknown, = progress._checkpoint_pr_consistency(
            snapshot['checkpoint'], 87, snapshot, query,
            {45: dict(status='AVAILABLE', commit_shas=[checkpoint_sha, feature_head],
                      pr_head_sha=feature_head, merge_sha=feature_head)},
            {'main': self.commit}, objects=self.root)
        self.assertEqual((unknown['kind'], unknown['status'], unknown['merge_commit_in_mainline']),
                         ('CHECKPOINT_MERGE_NOT_IN_MAINLINE', 'UNKNOWN', 'UNKNOWN'))

    def test_checkpoint_exact_merge_commit_can_be_reconciled_without_explicit_pr_reference(self):
        self.git('switch', '-c', 'feature/checkpoint-merge')
        self.write('src/app.py', 'value = 2\n')
        feature_head = self.make_commit('PR implementation', 'src/app.py')
        self.git('switch', 'main')
        self.git('-c', 'user.name=Progress fixture', '-c', 'user.email=fixture@example.invalid',
                 'merge', '--no-ff', 'feature/checkpoint-merge', '-m', 'Merge pull request #51')
        merge_sha = self.git('rev-parse', 'HEAD')
        snapshot = self.snapshot(stage='IN_PROGRESS', result='NOT_RUN')
        snapshot['checkpoint'].update(head_commit=merge_sha, current_task=None,
                                      next_action='Resume from verified mainline checkpoint')
        pr = dict(number=51, state='MERGED', baseRefName='main', headRefOid=feature_head,
                  mergeCommit={'oid': merge_sha})
        query = dict(requested=True, status='AVAILABLE', repository='fixture/project',
                     items=[pr], truncated=False)
        history = {51: dict(status='AVAILABLE', commit_shas=[feature_head], pr_head_sha=feature_head,
                            merge_sha=merge_sha, state='MERGED', target='main')}

        reconciled, = progress._checkpoint_pr_consistency(
            snapshot['checkpoint'], 9, snapshot, query, history, {'origin/main': merge_sha},
            objects=self.root, inferred_numbers={51}, inference_status='AVAILABLE',
            live_mainline_sha=merge_sha)
        self.assertEqual((reconciled['kind'], reconciled['status'], reconciled['pr_number']),
                         ('CHECKPOINT_MERGE_RECONCILED', 'RECONCILED', 51))
        self.assertEqual(reconciled['checkpoint_commit_in_pr_history'], 'NOT_APPLICABLE_MERGE_COMMIT')
        self.assertEqual(reconciled['git_relationship'],
                         'EXACT_PR_MERGE_COMMIT_AND_MAINLINE_ANCESTOR_VERIFIED')

        without_lookup, = progress._checkpoint_pr_consistency(
            snapshot['checkpoint'], 9, snapshot, query, history, {'origin/main': merge_sha},
            objects=self.root)
        self.assertEqual((without_lookup['status'], without_lookup['reason']),
                         ('UNKNOWN', 'NO_EXPLICIT_PR_REFERENCE_FOR_CHECKPOINT'))

        lookup_failed, = progress._checkpoint_pr_consistency(
            snapshot['checkpoint'], 9, snapshot, query, {}, {'origin/main': merge_sha},
            objects=self.root, inference_status='UNKNOWN')
        self.assertEqual((lookup_failed['status'], lookup_failed['reason']),
                         ('UNKNOWN', 'CHECKPOINT_COMMIT_LOOKUP_UNAVAILABLE'))
        no_association, = progress._checkpoint_pr_consistency(
            snapshot['checkpoint'], 9, snapshot, query, {}, {'origin/main': merge_sha},
            objects=self.root, inference_status='AVAILABLE')
        self.assertEqual((no_association['status'], no_association['reason']),
                         ('UNKNOWN', 'NO_PULL_REQUEST_FOR_CHECKPOINT_COMMIT'))

        ambiguous_history = dict(history)
        ambiguous_history[52] = dict(history[51])
        ambiguous_pr_query = dict(query, items=[pr, dict(pr, number=52)])
        ambiguous, = progress._checkpoint_pr_consistency(
            snapshot['checkpoint'], 9, snapshot, ambiguous_pr_query, ambiguous_history,
            {'origin/main': merge_sha}, objects=self.root, inferred_numbers={51, 52},
            inference_status='AVAILABLE')
        self.assertEqual((ambiguous['status'], ambiguous['reason']),
                         ('UNKNOWN', 'CHECKPOINT_MATCHES_MULTIPLE_PR_HISTORIES'))

        wrong_target_query = dict(query, items=[dict(pr, baseRefName='release')])
        wrong_target, = progress._checkpoint_pr_consistency(
            snapshot['checkpoint'], 9, snapshot, wrong_target_query, history,
            {'origin/main': merge_sha}, objects=self.root, inferred_numbers={51},
            inference_status='AVAILABLE', live_mainline_sha=merge_sha)
        self.assertEqual((wrong_target['status'], wrong_target['reason']),
                         ('UNKNOWN', 'PR_STATE_OR_TARGET_DOES_NOT_CONFIRM_MAINLINE_MERGE'))

        not_on_main, = progress._checkpoint_pr_consistency(
            snapshot['checkpoint'], 9, snapshot, query, history, {'origin/main': self.commit},
            objects=self.root, inferred_numbers={51}, inference_status='AVAILABLE',
            live_mainline_sha=self.commit)
        self.assertEqual((not_on_main['kind'], not_on_main['status']),
                         ('CHECKPOINT_MERGE_NOT_IN_MAINLINE', 'UNKNOWN'))

        stale_local_main, = progress._checkpoint_pr_consistency(
            snapshot['checkpoint'], 9, snapshot, query, history,
            {'main': merge_sha, 'origin/main': self.commit}, objects=self.root,
            inferred_numbers={51}, inference_status='AVAILABLE', live_mainline_sha=self.commit)
        self.assertEqual((stale_local_main['kind'], stale_local_main['status']),
                         ('CHECKPOINT_MERGE_NOT_IN_MAINLINE', 'UNKNOWN'))

        no_live_main, = progress._checkpoint_pr_consistency(
            snapshot['checkpoint'], 9, snapshot, query, history, {'main': merge_sha},
            objects=self.root, inferred_numbers={51}, inference_status='AVAILABLE')
        self.assertEqual((no_live_main['status'], no_live_main['reason']),
                         ('UNKNOWN', 'CURRENT_REMOTE_MAINLINE_UNAVAILABLE'))

    def test_remote_checkpoint_objects_are_read_from_disposable_store_only(self):
        bare = Path(self.tmp.name) / 'pr-remote.git'
        work = Path(self.tmp.name) / 'pr-work'
        subprocess.run(['git', 'init', '--bare', str(bare)], check=True, capture_output=True, text=True)
        subprocess.run(['git', 'clone', str(self.root), str(work)], check=True, capture_output=True, text=True)
        subprocess.run(['git', '-C', str(work), 'switch', '-c', 'pr-45'], check=True,
                       capture_output=True, text=True)
        (work / 'src/app.py').write_text('value = 2\n')
        subprocess.run(['git', '-C', str(work), 'add', 'src/app.py'], check=True,
                       capture_output=True, text=True)
        subprocess.run(['git', '-C', str(work), '-c', 'user.name=Fixture',
                        '-c', 'user.email=fixture@example.invalid', 'commit', '-m', 'PR commit'],
                       check=True, capture_output=True, text=True)
        checkpoint_sha = subprocess.run(['git', '-C', str(work), 'rev-parse', 'HEAD'], check=True,
                                        capture_output=True, text=True).stdout.strip()
        subprocess.run(['git', '-C', str(work), 'push', str(bare),
                        'HEAD:refs/pull/45/head'], check=True, capture_output=True, text=True)
        self.git('remote', 'add', 'origin', str(bare))
        snapshot = self.snapshot(stage='IN_PROGRESS', result='NOT_RUN')
        snapshot['checkpoint'].update(head_commit=checkpoint_sha, next_action='PR #45 等待合并')
        query = dict(status='AVAILABLE', repository='fixture/project')
        histories = {45: dict(status='AVAILABLE', commit_shas=[checkpoint_sha],
                               pr_head_sha=checkpoint_sha)}
        self.assertNotEqual(progress._git_optional(self.root, 'cat-file', '-e',
                                                   f'{checkpoint_sha}^{{commit}}')[0], 0)
        refs_before = self.git('for-each-ref', '--format=%(refname) %(objectname)')
        with patch.object(progress, '_github_repository', return_value='fixture/project'):
            with patch.object(progress, '_network_git',
                              side_effect=subprocess.TimeoutExpired('git fetch', 30)):
                with progress._checkpoint_pr_objects(self.root, self.root, query, histories,
                                                     snapshot['checkpoint'], snapshot) as unavailable_objects:
                    self.assertNotEqual(progress._git_optional(unavailable_objects, 'cat-file', '-e',
                                                               f'{checkpoint_sha}^{{commit}}')[0], 0)
                    unknown, = progress._checkpoint_pr_consistency(
                        snapshot['checkpoint'], 87, snapshot, query, histories,
                        {'main': self.commit}, objects=unavailable_objects)
                    self.assertEqual(unknown['status'], 'UNKNOWN')
            with progress._checkpoint_pr_objects(self.root, self.root, query, histories,
                                                 snapshot['checkpoint'], snapshot) as objects:
                self.assertEqual(progress._git_optional(objects, 'cat-file', '-e',
                                                        f'{checkpoint_sha}^{{commit}}')[0], 0)
                self.assertNotEqual(objects, self.root)
        self.assertNotEqual(progress._git_optional(self.root, 'cat-file', '-e',
                                                   f'{checkpoint_sha}^{{commit}}')[0], 0)
        self.assertEqual(self.git('for-each-ref', '--format=%(refname) %(objectname)'), refs_before)

    def test_live_mainline_objects_remain_available_during_current_handover_reconciliation(self):
        bare = Path(self.tmp.name) / 'live-main.git'
        work = Path(self.tmp.name) / 'live-main-work'
        subprocess.run(['git', 'init', '--bare', str(bare)], check=True, capture_output=True, text=True)
        subprocess.run(['git', 'clone', str(self.root), str(work)], check=True, capture_output=True, text=True)
        subprocess.run(['git', '-C', str(work), 'switch', '-c', 'pr-45'], check=True,
                       capture_output=True, text=True)
        (work / 'src/app.py').write_text('value = 2\n')
        subprocess.run(['git', '-C', str(work), 'add', 'src/app.py'], check=True,
                       capture_output=True, text=True)
        subprocess.run(['git', '-C', str(work), '-c', 'user.name=Fixture',
                        '-c', 'user.email=fixture@example.invalid', 'commit', '-m', 'PR implementation'],
                       check=True, capture_output=True, text=True)
        pr_head = subprocess.run(['git', '-C', str(work), 'rev-parse', 'HEAD'], check=True,
                                 capture_output=True, text=True).stdout.strip()
        subprocess.run(['git', '-C', str(work), 'switch', 'main'], check=True,
                       capture_output=True, text=True)
        subprocess.run(['git', '-C', str(work), '-c', 'user.name=Fixture',
                        '-c', 'user.email=fixture@example.invalid', 'merge', '--no-ff', '--no-edit', 'pr-45'],
                       check=True, capture_output=True, text=True)
        merge_sha = subprocess.run(['git', '-C', str(work), 'rev-parse', 'HEAD'], check=True,
                                   capture_output=True, text=True).stdout.strip()
        subprocess.run(['git', '-C', str(work), 'push', str(bare),
                        'HEAD:refs/heads/main'], check=True, capture_output=True, text=True)
        subprocess.run(['git', '-C', str(work), 'push', str(bare),
                        'pr-45:refs/pull/45/head'], check=True, capture_output=True, text=True)
        self.git('remote', 'add', 'origin', str(bare))
        self.initialize()
        snapshot = self.snapshot(stage='IN_PROGRESS', result='NOT_RUN')
        snapshot['checkpoint'].update(head_commit=self.commit, current_task='TASK-1',
                                      next_action='PR #45 等待合并')
        self.assertEqual(self.record(snapshot)['exit_code'], 0)
        self.write('HANDOVER.md', '## 当前恢复入口\n<!-- maef:current -->\n\nPR #45 等待合并。\n')
        query = dict(requested=True, status='AVAILABLE', repository='fixture/project',
                     items=[dict(number=45, state='MERGED', baseRefName='main', headRefOid=pr_head,
                                 mergeCommit={'oid': merge_sha})], truncated=False)
        history = {45: dict(status='AVAILABLE', commit_shas=[self.commit, pr_head],
                             pr_head_sha=pr_head, merge_sha=merge_sha, target='main', state='MERGED')}
        with patch.object(progress, '_pull_requests', return_value=query), \
                patch.object(progress, '_pr_history', return_value=history):
            recovered = progress.recover(str(self.root), remote=True)
        stale, = recovered['handover']['consistency']['stale_current_summaries']
        self.assertEqual((stale['number'], stale['observed'], stale['mainline_integration']),
                         (45, 'MERGED', 'VERIFIED'))
        self.assertEqual(recovered['handover']['consistency']['status'],
                         'STALE_CURRENT_SUMMARY_RECONCILED')

    def test_squash_merge_does_not_claim_checkpoint_is_merge_ancestor(self):
        _, pr, history, (_, pr_head, merge_sha) = self._record_pr45_checkpoint(squash=True)
        query = dict(requested=True, status='AVAILABLE', repository='fixture/project', items=[pr], truncated=False)
        with patch.object(progress, '_pull_requests', return_value=query), \
                patch.object(progress, '_pr_history', return_value=history):
            recovered = progress.recover(str(self.root), remote=True)
        finding, = recovered['checkpoint_consistency']
        self.assertEqual((finding['kind'], finding['status'], finding['merge_commit_in_mainline'],
                          finding['checkpoint_commit_in_pr_history'], finding['checkpoint_commit_is_merge_ancestor']),
                         ('CHECKPOINT_STALE_AFTER_MERGE', 'STALE', 'VERIFIED', 'VERIFIED', 'NOT_ANCESTOR'))
        self.assertNotEqual(pr_head, merge_sha)

    def test_recover_discovers_checkpoint_merge_pr_from_exact_commit(self):
        snapshot, pr, history, (_, _, merge_sha) = self._record_pr45_checkpoint()
        snapshot['checkpoint'].update(head_commit=merge_sha, current_task=None,
                                      next_action='Resume from verified mainline checkpoint')
        snapshot['tasks']['TASK-1']['pull_requests'] = []
        self.assertEqual(self.record(snapshot, revision=1)['exit_code'], 0)
        query = dict(requested=True, status='AVAILABLE', repository='fixture/project',
                     items=[pr], truncated=False)
        ledger_before = self.ledger.read_bytes()
        head_before = self.git('rev-parse', 'HEAD')
        refs_before = self.git('for-each-ref', '--format=%(refname) %(objectname)')
        @contextmanager
        def remote_snapshot(root, requested):
            self.assertTrue(requested)
            yield root, [{'name': 'origin/main', 'commit': merge_sha, 'live': True,
                          'is_symbolic_head': False}], {
                              'status': 'AVAILABLE',
                              'remotes': [{'remote': 'origin', 'status': 'AVAILABLE',
       …26144 tokens truncated…RENT'},
             'PARENT': {'status': 'CURRENT'}},
            [{'test_id': 'T-U', 'evidence_status': 'REQUIRED_UNKNOWN'},
             {'test_id': 'T-C', 'evidence_status': 'REQUIRED_CURRENT'}])
        self.assertFalse(recovery['UNKNOWN']['execution_candidate'])
        self.assertIn('VERIFICATION_INPUTS_UNKNOWN', recovery['UNKNOWN']['blockers'])
        self.assertFalse(recovery['CHILD']['execution_candidate'])
        self.assertIn('DEPENDENCY_NOT_DONE:PARENT', recovery['CHILD']['blockers'])
        self.assertTrue(recovery['PARENT']['execution_candidate'])

    def test_task_candidates_block_dependency_marked_done_with_unresolved_required_test(self):
        snapshot = dict(changes={'C': {'status': 'AUTHORIZED'}}, tasks={
            'PARENT': dict(stage='DONE', change_ids=['C'], dependencies=[], required_tests=['T-P']),
            'CHILD': dict(stage='READY', change_ids=['C'], dependencies=['PARENT'], required_tests=['T-C']),
            'INDEPENDENT': dict(stage='READY', change_ids=['C'], dependencies=[], required_tests=['T-I']),
        }, tests={})
        evidence = [
            {'test_id': 'T-P', 'evidence_status': 'REQUIRED_STALE'},
            {'test_id': 'T-C', 'evidence_status': 'REQUIRED_CURRENT'},
            {'test_id': 'T-I', 'evidence_status': 'REQUIRED_CURRENT'},
        ]
        recovery = progress._local_task_recovery(
            snapshot, {task_id: {'status': 'CURRENT'} for task_id in snapshot['tasks']}, evidence)
        self.assertFalse(recovery['PARENT']['execution_candidate'])
        self.assertFalse(recovery['CHILD']['execution_candidate'])
        self.assertIn('DEPENDENCY_EVIDENCE_UNRESOLVED:PARENT', recovery['CHILD']['blockers'])
        self.assertTrue(recovery['INDEPENDENT']['execution_candidate'])

    def test_task_candidates_block_child_when_done_dependency_authorization_is_invalid(self):
        snapshot = dict(changes={'VALID': {'status': 'AUTHORIZED'}, 'REVOKED': {'status': 'PROPOSED'}}, tasks={
            'PARENT': dict(stage='DONE', change_ids=['REVOKED'], dependencies=[], required_tests=[]),
            'CHILD': dict(stage='READY', change_ids=['VALID'], dependencies=['PARENT'], required_tests=[]),
            'INDEPENDENT': dict(stage='READY', change_ids=['VALID'], dependencies=[], required_tests=[]),
        }, tests={})
        recovery = progress._local_task_recovery(
            snapshot, {task_id: {'status': 'CURRENT'} for task_id in snapshot['tasks']}, [])
        self.assertEqual(recovery['PARENT']['local_status'], 'LOCAL_EVIDENCE_CLEAR')
        self.assertFalse(recovery['PARENT']['execution_candidate'])
        self.assertFalse(recovery['CHILD']['execution_candidate'])
        self.assertIn('DEPENDENCY_EVIDENCE_UNRESOLVED:PARENT', recovery['CHILD']['blockers'])
        self.assertTrue(recovery['INDEPENDENT']['execution_candidate'])

    def test_v3_migration_preserves_legacy_view_and_exact_rollback(self):
        self.initialize()
        self.record(self.snapshot())
        original = self.ledger.read_bytes()
        before_check = progress.check(str(self.root))
        before_recover = progress.recover(str(self.root))
        migrated = progress.migrate(str(self.root), 3, expected_revision=1)
        self.assertEqual(migrated['status'], 'MIGRATED')
        self.assertEqual(migrated['generated_files'], 4)
        self.assertEqual((self.root / progress.V3_BACKUP).read_bytes(), original)
        self.assertEqual(progress._snapshot(self.root, progress._ledger(self.root)), progress._ledger_snapshot(progress._decode_ledger(original)))
        after_check = progress.check(str(self.root))
        after_recover = progress.recover(str(self.root))
        self.assertEqual(after_check['counts'], before_check['counts'])
        for key in ('task_stages', 'test_results', 'test_evidence', 'stale_tests', 'unknown_tests',
                    'failed_tests', 'unresolved_tests', 'ready_to_resume'):
            self.assertEqual(after_recover[key], before_recover[key], key)
        rollback = progress.rollback(str(self.root))
        self.assertEqual(rollback['status'], 'ROLLED_BACK')
        self.assertEqual(self.ledger.read_bytes(), original)
        self.assertFalse((self.root / progress.V3_TASKS).exists())
        self.assertFalse((self.root / progress.V3_TESTS).exists())

    def test_v1_migrates_directly_to_v3_without_losing_current_projection(self):
        self.initialize()
        self.record(self.snapshot())
        current = json.loads(self.ledger.read_text())
        legacy = dict(schema_version=1, project_id=current['project_id'], revision=1,
                      history=[dict(revision=1, note='v1 source', snapshot=current['snapshot'])])
        self.ledger.write_text(json.dumps(legacy))
        original = self.ledger.read_bytes()
        result = progress.migrate(str(self.root), 3, expected_revision=1)
        self.assertEqual(result['from_version'], 1)
        self.assertEqual(result['source_state_status'], 'VALID')
        self.assertEqual(progress._snapshot(self.root, progress._ledger(self.root)),
                         progress._ledger_snapshot(progress._decode_ledger(original)))
        self.assertEqual(progress.rollback(str(self.root))['to_version'], 1)
        self.assertEqual(self.ledger.read_bytes(), original)

    def test_v3_migration_crash_keeps_old_authority_and_retry_is_idempotent(self):
        self.initialize()
        self.record(self.snapshot())
        original = self.ledger.read_bytes()
        atomic_write = progress._atomic_write
        calls = 0

        def fail_during_copy(*args, **kwargs):
            nonlocal calls
            calls += 1
            if calls == 3:
                raise OSError('injected task-local migration interruption')
            return atomic_write(*args, **kwargs)

        with patch.object(progress, '_atomic_write', side_effect=fail_during_copy):
            with self.assertRaises(MAEFError):
                progress.migrate(str(self.root), 3, expected_revision=1)
        self.assertEqual(self.ledger.read_bytes(), original)
        self.assertEqual(progress.check(str(self.root))['status'], 'VALID')
        self.assertEqual(progress.migrate(str(self.root), 3, expected_revision=1)['status'], 'MIGRATED')
        self.assertEqual(progress.check(str(self.root))['status'], 'VALID')

    def test_v3_rollback_refuses_task_changes_and_preserves_current_state(self):
        self.initialize()
        self.record(self.snapshot())
        progress.migrate(str(self.root), 3, expected_revision=1)
        task_path = self.root / progress.V3_TASKS / 'TASK-1.json'
        task = json.loads(task_path.read_text())
        task['revision'] += 1
        task['task']['title'] = 'Updated after migration'
        task_path.write_text(json.dumps(task))
        changed = task_path.read_bytes()
        with self.assertRaises(MAEFError):
            progress.rollback(str(self.root))
        self.assertEqual(progress._ledger(self.root)['schema_version'], 3)
        self.assertEqual(task_path.read_bytes(), changed)

    def test_v3_independent_task_updates_can_race_without_lost_updates(self):
        self.initialize_v3()
        project_update = self.v3_project_update()
        progress.project_record(str(self.root), str(project_update), 0, 'Add authorized change')
        task_files = []
        for task_id in ('TASK-A', 'TASK-B'):
            path = self.json_input(task_id, self.v3_task())
            task_files.append(path)
        env = dict(os.environ, PYTHONPATH=str(SOURCE), PYTHONDONTWRITEBYTECODE='1')
        commands = [[sys.executable, '-m', 'maef', 'progress', 'task-record', '--project', str(self.root),
                     '--task-id', task_id, '--input', str(path), '--expected-revision', '0']
                    for task_id, path in zip(('TASK-A', 'TASK-B'), task_files)]
        processes = [subprocess.Popen(command, env=env, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
                    for command in commands]
        outputs = [proc.communicate(timeout=15) + (proc.returncode,) for proc in processes]
        self.assertEqual([item[2] for item in outputs], [0, 0], outputs)
        checked = progress.check(str(self.root))
        self.assertEqual(checked['task_revisions'], {'TASK-A': 1, 'TASK-B': 1})

    def test_v3_same_task_race_accepts_one_revision_and_rejects_stale_writer(self):
        self.initialize_v3()
        project_update = self.v3_project_update()
        progress.project_record(str(self.root), str(project_update), 0, 'Add authorized change')
        initial = self.json_input('initial-task', self.v3_task())
        progress.task_record(str(self.root), 'TASK-1', str(initial), 0)
        updates = []
        for title in ('Writer A', 'Writer B'):
            value = self.v3_task()
            value['title'] = title
            updates.append(self.json_input(title.replace(' ', '-'), value))
        env = dict(os.environ, PYTHONPATH=str(SOURCE), PYTHONDONTWRITEBYTECODE='1')
        commands = [[sys.executable, '-m', 'maef', 'progress', 'task-record', '--project', str(self.root),
                     '--task-id', 'TASK-1', '--input', str(path), '--expected-revision', '1']
                    for path in updates]
        processes = [subprocess.Popen(command, env=env, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
                    for command in commands]
        outputs = [proc.communicate(timeout=15) + (proc.returncode,) for proc in processes]
        self.assertCountEqual([item[2] for item in outputs], [0, 2], outputs)
        self.assertEqual(progress.check(str(self.root))['task_revisions'], {'TASK-1': 2})

    def test_v3_incomplete_create_is_retried_only_with_same_payload_and_deletion_detected(self):
        self.initialize_v3()
        project_update = self.v3_project_update()
        progress.project_record(str(self.root), str(project_update), 0, 'Add authorized change')
        task = self.json_input('pending-task', self.v3_task())
        atomic_write = progress._atomic_write
        calls = 0

        def fail_after_identity(*args, **kwargs):
            nonlocal calls
            calls += 1
            if calls == 2:
                raise OSError('injected interruption after task identity write')
            return atomic_write(*args, **kwargs)

        with patch.object(progress, '_atomic_write', side_effect=fail_after_identity):
            with self.assertRaises(MAEFError):
                progress.task_record(str(self.root), 'TASK-1', str(task), 0)
        self.assertEqual(progress.check(str(self.root))['exit_code'], 2)
        self.assertEqual(progress.task_record(str(self.root), 'TASK-1', str(task), 0)['task_revision'], 1)
        test = self.json_input('indexed-run', self.v3_test())
        progress.test_record(str(self.root), 'TEST-1', str(test))
        test_path = self.root / progress.V3_TESTS / 'TEST-1.json'
        test_path.unlink()
        self.assertEqual(progress.check(str(self.root))['exit_code'], 2)
        task_path = self.root / progress.V3_TASKS / 'TASK-1.json'
        task_path.unlink()
        self.assertEqual(progress.check(str(self.root))['exit_code'], 2)
        self.assertIn('missing', progress.check(str(self.root))['error'].lower())

    def test_v3_local_recovery_propagates_only_unresolved_dependency_evidence(self):
        snapshot = dict(
            changes={},
            tasks={
                'TASK-A': dict(stage='DONE', required_tests=['TEST-A'], dependencies=[]),
                'TASK-B': dict(stage='DONE', required_tests=['TEST-B'], dependencies=['TASK-A']),
                'TASK-C': dict(stage='DONE', required_tests=['TEST-C'], dependencies=[]),
            }, tests={})
        verifications = {task: {'status': 'CURRENT'} for task in snapshot['tasks']}
        tests = [
            dict(test_id='TEST-A', evidence_status='REQUIRED_STALE'),
            dict(test_id='TEST-B', evidence_status='REQUIRED_CURRENT'),
            dict(test_id='TEST-C', evidence_status='REQUIRED_CURRENT'),
        ]
        result = progress._local_task_recovery(snapshot, verifications, tests)
        self.assertEqual(result['TASK-A']['local_status'], 'LOCAL_EVIDENCE_UNRESOLVED')
        self.assertIn('DEPENDENCY_EVIDENCE_UNRESOLVED:TASK-A', result['TASK-B']['blockers'])
        self.assertEqual(result['TASK-B']['local_status'], 'LOCAL_EVIDENCE_UNRESOLVED')
        self.assertEqual(result['TASK-C']['local_status'], 'LOCAL_EVIDENCE_CLEAR')

    def _task_pr_result(self, *, stage='IN_PROGRESS', repository='owner/repo', number=17,
                        state='OPEN', implementation=None, history_status='AVAILABLE',
                        commit_shas=None, merge_sha=None, target=None, base='main',
                        query_status='AVAILABLE', query_repository='owner/repo', truncated=False):
        task = {'stage': stage, 'implementation_commit': implementation or self.commit,
                'pull_requests': [{'repository': repository, 'number': number, 'base_branch': base}]}
        pr = {'number': number, 'state': state, 'baseRefName': 'main',
              'headRefOid': (commit_shas or [self.commit])[-1],
              'mergeCommit': {'oid': merge_sha} if merge_sha else None}
        query = {'status': query_status, 'repository': query_repository, 'items': [pr], 'truncated': truncated}
        histories = {number: {'status': history_status, 'commit_shas': commit_shas or [self.commit]}}
        live_refs = [{'name': 'origin/main', 'commit': target or self.commit}]
        return progress._task_pr_reconciliation({'tasks': {'TASK-1': task}}, query, histories,
                                                  self.root, live_refs)['TASK-1'][0]

    def test_task_pr_open_and_merged_stages_are_diagnostic_only(self):
        opened = self._task_pr_result()
        self.assertEqual(opened['status'], 'PR_OPEN')
        self.assertIn('PR_OPEN', opened['diagnostics'])
        merged = self._task_pr_result(state='MERGED', merge_sha=self.commit)
        self.assertEqual(merged['status'], 'PR_MERGED_TASK_NOT_DONE')
        self.assertIn('PR_MERGED_TASK_NOT_DONE', merged['diagnostics'])
        verifying = self._task_pr_result(stage='VERIFYING', state='MERGED', merge_sha=self.commit)
        self.assertIn('PR_MERGED_TASK_NOT_DONE', verifying['diagnostics'])
        done = self._task_pr_result(stage='DONE', state='MERGED', merge_sha=self.commit)
        self.assertEqual(done['status'], 'PR_STATE_CONFIRMED')
        self.assertEqual(done['mainline_integration'], 'VERIFIED')

    def test_task_pr_merged_missing_from_mainline_and_head_mismatch(self):
        tree = self.git('rev-parse', 'HEAD^{tree}')
        disconnected = subprocess.run(
            ['git', '-C', str(self.root), 'commit-tree', tree, '-m', 'disconnected fixture'],
            text=True, capture_output=True,
            env=dict(os.environ, GIT_AUTHOR_NAME='Progress fixture', GIT_AUTHOR_EMAIL='fixture@example.invalid',
                     GIT_COMMITTER_NAME='Progress fixture', GIT_COMMITTER_EMAIL='fixture@example.invalid'),
            timeout=15)
        self.assertEqual(disconnected.returncode, 0, disconnected.stderr)
        result = self._task_pr_result(stage='DONE', state='MERGED', merge_sha=self.commit,
                                      target=disconnected.stdout.strip())
        self.assertIn('PR_MERGED_NOT_IN_MAINLINE', result['diagnostics'])
        self.write('src/app.py', 'value = 3\n')
        mismatch_commit = self.make_commit('different PR commit', 'src/app.py')
        mismatch = self._task_pr_result(implementation=self.commit, commit_shas=[mismatch_commit])
        self.assertEqual(mismatch['implementation_relation'], 'MISMATCH')
        self.assertIn('PR_HEAD_MISMATCH', mismatch['diagnostics'])

    def test_task_pr_unknown_invalid_legacy_and_isolated_associations(self):
        unknown = self._task_pr_result(query_status='UNAVAILABLE')
        self.assertEqual(unknown['status'], 'PR_STATE_UNKNOWN')
        mismatch_repo = self._task_pr_result(repository='other/repo')
        self.assertEqual(mismatch_repo['status'], 'PR_REFERENCE_INVALID')
        mismatch_base = self._task_pr_result(base='release')
        self.assertEqual(mismatch_base['status'], 'PR_REFERENCE_INVALID')
        legacy = progress._task_pr_reconciliation({'tasks': {'OLD': {'stage': 'IN_PROGRESS'}}},
                                                  {'status': 'AVAILABLE', 'repository': 'owner/repo', 'items': []},
                                                  {}, self.root, [])
        self.assertEqual(legacy, {})
        self.write('src/app.py', 'value = 4\n')
        second_commit = self.make_commit('second task commit', 'src/app.py')
        snapshot = {'tasks': {
            'A': {'stage': 'IN_PROGRESS', 'implementation_commit': self.commit,
                  'pull_requests': [{'repository': 'owner/repo', 'number': 17, 'base_branch': 'main'}]},
            'B': {'stage': 'DONE', 'implementation_commit': second_commit,
                  'pull_requests': [{'repository': 'owner/repo', 'number': 18, 'base_branch': 'main'}]},
        }}
        query = {'status': 'AVAILABLE', 'repository': 'owner/repo', 'truncated': False, 'items': [
            {'number': 17, 'state': 'OPEN', 'baseRefName': 'main', 'headRefOid': self.commit},
            {'number': 18, 'state': 'MERGED', 'baseRefName': 'main', 'headRefOid': second_commit,
             'mergeCommit': {'oid': second_commit}},
        ]}
        histories = {17: {'status': 'AVAILABLE', 'commit_shas': [self.commit]},
                     18: {'status': 'AVAILABLE', 'commit_shas': [second_commit]}}
        results = progress._task_pr_reconciliation(snapshot, query, histories, self.root,
                                                   [{'name': 'origin/main', 'commit': second_commit}])
        self.assertEqual(results['A'][0]['status'], 'PR_OPEN')
        self.assertEqual(results['B'][0]['status'], 'PR_STATE_CONFIRMED')
        snapshot['tasks']['A']['pull_requests'].append(
            {'repository': 'owner/repo', 'number': 18, 'base_branch': 'main'})
        results = progress._task_pr_reconciliation(snapshot, query, histories, self.root,
                                                   [{'name': 'origin/main', 'commit': second_commit}])
        self.assertEqual(len(results['A']), 2)

    def test_task_pr_from_truncated_listing_uses_one_targeted_live_record(self):
        snapshot = {'tasks': {'TASK-1': {'stage': 'DONE', 'implementation_commit': self.commit,
                    'pull_requests': [{'repository': 'owner/repo', 'number': 17, 'base_branch': 'main'}]}}}
        query = {'status': 'AVAILABLE', 'repository': 'owner/repo', 'items': [], 'truncated': True}
        pr = {'number': 17, 'state': 'MERGED', 'baseRefName': 'main', 'headRefOid': self.commit,
              'mergeCommit': {'oid': self.commit}}
        histories = {17: {'status': 'AVAILABLE', 'commit_shas': [self.commit], 'pr': pr}}
        result = progress._task_pr_reconciliation(snapshot, query, histories, self.root,
                                                  [{'name': 'origin/main', 'commit': self.commit}])
        self.assertEqual(result['TASK-1'][0]['status'], 'PR_STATE_CONFIRMED')
        self.assertEqual(result['TASK-1'][0]['mainline_integration'], 'VERIFIED')

    def test_task_pr_candidates_use_exact_commit_history_without_mutating_explicit_links(self):
        snapshot = {'tasks': {
            'CANDIDATE': {'stage': 'IN_PROGRESS', 'implementation_commit': self.commit},
            'EXPLICIT': {'stage': 'IN_PROGRESS', 'implementation_commit': self.commit,
                         'pull_requests': [{'repository': 'owner/repo', 'number': 18,
                                            'base_branch': 'main'}]},
            'EXPLICIT_EMPTY': {'stage': 'IN_PROGRESS', 'implementation_commit': self.commit,
                               'pull_requests': []},
            'LEGACY': {'stage': 'IN_PROGRESS'},
        }}
        query = {'status': 'AVAILABLE', 'repository': 'owner/repo', 'items': [
            {'number': 17, 'state': 'OPEN', 'baseRefName': 'main', 'headRefOid': self.commit}],
            'truncated': False}
        histories = {17: {'status': 'AVAILABLE', 'commit_shas': [self.commit],
                          'pr_head_sha': self.commit, 'state': 'OPEN'}}
        result = progress._task_pr_candidates(
            snapshot, query, histories,
            {self.commit: {'status': 'AVAILABLE', 'pull_request_numbers': [17]}}, self.root,
            [{'name': 'origin/main', 'commit': self.commit}], requested=True)
        self.assertEqual(result['tasks']['CANDIDATE']['status'], 'CANDIDATE_LINK_VERIFIED')
        self.assertEqual(result['tasks']['CANDIDATE']['candidates'][0]['commit_membership'], 'VERIFIED')
        self.assertEqual(result['tasks']['CANDIDATE']['candidates'][0]['git_integration_relation'], 'NOT_MERGED')
        self.assertNotIn('EXPLICIT', result['tasks'])
        self.assertNotIn('EXPLICIT_EMPTY', result['tasks'])
        self.assertNotIn('LEGACY', result['tasks'])

    def test_task_pr_candidates_classify_merge_ambiguity_and_unknown(self):
        snapshot = {'tasks': {
            'A': {'implementation_commit': self.commit},
            'B': {'implementation_commit': self.commit},
        }}
        query = {'status': 'AVAILABLE', 'repository': 'owner/repo', 'items': [
            {'number': 17, 'state': 'MERGED', 'baseRefName': 'main', 'headRefOid': self.commit,
             'mergeCommit': {'oid': self.commit}}], 'truncated': False}
        histories = {17: {'status': 'AVAILABLE', 'commit_shas': [self.commit], 'pr_head_sha': self.commit}}
        lookup = {self.commit: {'status': 'AVAILABLE', 'pull_request_numbers': [17]}}
        result = progress._task_pr_candidates(snapshot, query, histories, lookup, self.root,
                                              [{'name': 'origin/main', 'commit': self.commit}], requested=True)
        self.assertEqual(result['tasks']['A']['status'], 'AMBIGUOUS')
        self.assertEqual(result['tasks']['A']['candidates'][0]['git_integration_relation'], 'ANCESTOR_VERIFIED')
        self.assertEqual(result['tasks']['A']['candidates'][0]['classification'], 'AMBIGUOUS')

        query['items'][0]['mergeCommit']['oid'] = '0' * 40
        unknown = progress._task_pr_candidates({'tasks': {'A': {'implementation_commit': self.commit}}},
                                               query, histories, lookup, self.root,
                                               [{'name': 'origin/main', 'commit': self.commit}], requested=True)
        self.assertEqual(unknown['tasks']['A']['status'], 'CANDIDATE_LINK_VERIFIED')
        self.assertEqual(unknown['tasks']['A']['candidates'][0]['git_integration_relation'],
                         'UNKNOWN_NEEDS_REVIEW')

        failed = progress._task_pr_candidates({'tasks': {'A': {'implementation_commit': self.commit}}},
                                              query, histories,
                                              {self.commit: {'status': 'UNKNOWN', 'reason': 'RATE_LIMITED'}},
                                              self.root, [], requested=True)
        self.assertEqual(failed['tasks']['A']['status'], 'UNKNOWN_NEEDS_REVIEW')
        self.assertEqual(failed['tasks']['A']['reason'], 'RATE_LIMITED')

    def test_task_pr_candidate_squash_tree_mismatch_and_no_result_are_conservative(self):
        snapshot = {'tasks': {'A': {'implementation_commit': self.commit}}}
        squash = subprocess.run(
            ['git', '-C', str(self.root), 'commit-tree', self.git('rev-parse', f'{self.commit}^{{tree}}'),
             '-m', 'candidate squash fixture'], check=False, text=True, capture_output=True,
            env=dict(os.environ, GIT_AUTHOR_NAME='Progress fixture', GIT_AUTHOR_EMAIL='fixture@example.invalid',
                     GIT_COMMITTER_NAME='Progress fixture', GIT_COMMITTER_EMAIL='fixture@example.invalid'),
            timeout=15)
        self.assertEqual(squash.returncode, 0, squash.stderr)
        merge_sha = squash.stdout.strip()
        query = {'status': 'AVAILABLE', 'repository': 'owner/repo', 'truncated': False, 'items': [
            {'number': 17, 'state': 'MERGED', 'baseRefName': 'main', 'headRefOid': self.commit,
             'mergeCommit': {'oid': merge_sha}}]}
        histories = {17: {'status': 'AVAILABLE', 'commit_shas': [self.commit], 'pr_head_sha': self.commit}}
        live = [{'name': 'origin/main', 'commit': merge_sha}]
        linked = progress._task_pr_candidates(
            snapshot, query, histories, {self.commit: {'status': 'AVAILABLE', 'pull_request_numbers': [17]}},
            self.root, live, requested=True)
        self.assertEqual(linked['tasks']['A']['status'], 'CANDIDATE_LINK_VERIFIED')
        self.assertEqual(linked['tasks']['A']['candidates'][0]['git_integration_relation'],
                         'CONTENT_INTEGRATION_VERIFIED')

        self.write('src/app.py', 'changed after implementation\n')
        changed_tree_commit = self.make_commit('different implementation content', 'src/app.py')
        mismatch_history = {17: {'status': 'AVAILABLE', 'commit_shas': [self.commit],
                                 'pr_head_sha': self.commit}}
        not_related = progress._task_pr_candidates(
            {'tasks': {'A': {'implementation_commit': changed_tree_commit}}}, query, mismatch_history,
            {changed_tree_commit: {'status': 'AVAILABLE', 'pull_request_numbers': [17]}}, self.root,
            live, requested=True)
        self.assertEqual(not_related['tasks']['A']['status'], 'UNKNOWN_NEEDS_REVIEW')
        self.assertEqual(not_related['tasks']['A']['candidates'][0]['commit_membership'], 'NOT_PRESENT')

        partial = progress._task_pr_candidates(
            snapshot, query, {17: {'status': 'PARTIAL', 'commit_shas': [], 'pr_head_sha': self.commit}},
            {self.commit: {'status': 'AVAILABLE', 'pull_request_numbers': [17]}}, self.root,
            live, requested=True)
        self.assertEqual(partial['tasks']['A']['status'], 'UNKNOWN_NEEDS_REVIEW')
        self.assertEqual(partial['tasks']['A']['candidates'][0]['commit_membership'], 'UNKNOWN')

        absent = progress._task_pr_candidates(snapshot, query, histories,
                                              {self.commit: {'status': 'AVAILABLE', 'pull_request_numbers': []}},
                                              self.root, live, requested=True)
        self.assertEqual(absent['tasks']['A']['status'], 'NO_CANDIDATE_FOUND')

        wrong_base_query = copy.deepcopy(query)
        wrong_base_query['items'][0]['baseRefName'] = 'release'
        wrong_base = progress._task_pr_candidates(
            snapshot, wrong_base_query, histories,
            {self.commit: {'status': 'AVAILABLE', 'pull_request_numbers': [17]}}, self.root,
            live, requested=True)
        self.assertEqual(wrong_base['tasks']['A']['status'], 'UNKNOWN_NEEDS_REVIEW')

    def test_task_pr_candidate_multiple_prs_remain_ambiguous(self):
        snapshot = {'tasks': {'A': {'implementation_commit': self.commit}}}
        query = {'status': 'AVAILABLE', 'repository': 'owner/repo', 'truncated': False, 'items': [
            {'number': 17, 'state': 'OPEN', 'baseRefName': 'main', 'headRefOid': self.commit},
            {'number': 18, 'state': 'OPEN', 'baseRefName': 'main', 'headRefOid': self.commit}]}
        histories = {number: {'status': 'AVAILABLE', 'commit_shas': [self.commit], 'pr_head_sha': self.commit}
                     for number in (17, 18)}
        result = progress._task_pr_candidates(
            snapshot, query, histories,
            {self.commit: {'status': 'AVAILABLE', 'pull_request_numbers': [17, 18]}}, self.root,
            [{'name': 'origin/main', 'commit': self.commit}], requested=True)
        self.assertEqual(result['tasks']['A']['status'], 'AMBIGUOUS')
        self.assertEqual([item['number'] for item in result['tasks']['A']['candidates']], [17, 18])
        self.assertEqual(result['metrics']['candidate_pr_count'], 2)

    def test_commit_to_pr_queries_deduplicate_and_preserve_query_failures(self):
        process = type('Process', (), {'returncode': 0,
                                      'stdout': 'HTTP/2.0 200 OK\n\n17\n17\n18\n'})()
        with patch.object(progress.shutil, 'which', return_value='/usr/bin/gh'), \
                patch.object(progress.subprocess, 'run', return_value=process) as run:
            result, requests = progress._commit_pull_requests('owner/repo', [self.commit, self.commit])
        self.assertEqual(requests, 1)
        self.assertEqual(result[self.commit], {'status': 'AVAILABLE', 'pull_request_numbers': [17, 18]})
        run.assert_called_once()
        failed = type('Process', (), {'returncode': 1, 'stdout': 'HTTP/2.0 403 Forbidden\n\n'})()
        with patch.object(progress.shutil, 'which', return_value='/usr/bin/gh'), \
                patch.object(progress.subprocess, 'run', return_value=failed):
            unknown, responses = progress._commit_pull_requests('owner/repo', [self.commit])
        self.assertEqual(responses, 1)
        self.assertEqual(unknown[self.commit]['status'], 'UNKNOWN')
        self.assertEqual(unknown[self.commit]['reason'], 'GITHUB_QUERY_FAILED_OR_RATE_LIMITED')

    def _test_integration_result(self, *, source=None, merge=None, history_status='AVAILABLE',
                                 commits=None, implementation=None, snapshot=True):
        source = source or self.commit
        merge = merge or source
        task = {'implementation_commit': implementation or source,
                'pull_requests': [{'repository': 'owner/repo', 'number': 17, 'base_branch': 'main'}]}
        test = {'commit': source, 'task_ids': ['TASK-1']}
        if snapshot:
            test['evidence_snapshot'] = {'source_commit': source,
                                         'tasks': {'TASK-1': {'implementation_commit': source}}}
        evidence = [{'test_id': 'TEST-1', 'commit': source}]
        reconciliation = {'TASK-1': [dict(number=17, state='MERGED', merge_sha=merge,
                                           mainline_integration='VERIFIED')]}
        histories = {17: {'status': history_status, 'commit_shas': commits or [source]}}
        return progress._test_integration_relationship(
            {'tests': {'TEST-1': test}, 'tasks': {'TASK-1': task}}, evidence,
            histories, reconciliation, self.root)['TEST-1']

    def test_test_commit_integration_relation_merge_squash_unknown_and_mismatch(self):
        # Ordinary merge ancestry, including the test SHA being the PR head.
        ancestor = self._test_integration_result()
        self.assertEqual(ancestor['status'], 'ANCESTOR_VERIFIED')

        # A squash commit has a different commit identity but an exactly matching tree.
        squash = subprocess.run(
            ['git', '-C', str(self.root), 'commit-tree', self.git('rev-parse', f'{self.commit}^{{tree}}'),
             '-m', 'squash fixture'], text=True, capture_output=True,
            env=dict(os.environ, GIT_AUTHOR_NAME='Progress fixture', GIT_AUTHOR_EMAIL='fixture@example.invalid',
                     GIT_COMMITTER_NAME='Progress fixture', GIT_COMMITTER_EMAIL='fixture@example.invalid'),
            timeout=15)
        self.assertEqual(squash.returncode, 0, squash.stderr)
        content = self._test_integration_result(merge=squash.stdout.strip())
        self.assertEqual(content['status'], 'CONTENT_INTEGRATION_VERIFIED')
        code, _, _ = progress._git_optional(self.root, 'merge-base', '--is-ancestor',
                                             self.commit, squash.stdout.strip())
        self.assertEqual(code, 1)

        # PR history membership without identical integrated content is not enough.
        self.write('src/app.py', 'value = 2\n')
        self.make_commit('different tree fixture', 'src/app.py')
        different_tree = subprocess.run(
            ['git', '-C', str(self.root), 'commit-tree', self.git('rev-parse', 'HEAD^{tree}'),
             '-m', 'different squash fixture'], text=True, capture_output=True,
            env=dict(os.environ, GIT_AUTHOR_NAME='Progress fixture', GIT_AUTHOR_EMAIL='fixture@example.invalid',
                     GIT_COMMITTER_NAME='Progress fixture', GIT_COMMITTER_EMAIL='fixture@example.invalid'),
            timeout=15)
        self.assertEqual(different_tree.returncode, 0, different_tree.stderr)
        unknown = self._test_integration_result(merge=different_tree.stdout.strip())
        self.assertEqual(unknown['status'], 'UNKNOWN_NEEDS_REVIEW')
        no_history = self._test_integration_result(history_status='UNKNOWN')
        self.assertEqual(no_history['status'], 'UNKNOWN_NEEDS_REVIEW')
        missing_snapshot = self._test_integration_result(snapshot=False)
        self.assertEqual(missing_snapshot['status'], 'UNKNOWN_NEEDS_REVIEW')
        missing_object = self._test_integration_result(source='0' * 40, implementation='0' * 40)
        self.assertEqual(missing_object['status'], 'UNKNOWN_NEEDS_REVIEW')
        mismatch = self._test_integration_result(implementation='0' * 40)
        self.assertEqual(mismatch['status'], 'MISMATCH')

    def test_task_pr_link_validation_is_optional_and_compatible(self):
        self.initialize()
        legacy = self.snapshot(stage='IN_PROGRESS')
        del legacy['tasks']['TASK-1']['verification_inputs']
        self.assertEqual(self.record(legacy)['exit_code'], 0)
        self.assertEqual(progress.check(str(self.root))['status'], 'VALID')
        invalid = copy.deepcopy(legacy)
        invalid['tasks']['TASK-1']['pull_requests'] = [{'repository': 'owner/repo', 'number': True,
                                                          'base_branch': 'main'}]
        self.reject(invalid)

    def test_recover_pr_diagnostics_are_read_only_and_preserve_pass_records(self):
        self.initialize()
        snapshot = self.snapshot(stage='IN_PROGRESS')
        snapshot['tasks']['TASK-1']['pull_requests'] = [
            {'repository': 'owner/repo', 'number': 17, 'base_branch': 'main'}]
        self.record(snapshot)
        ledger_before = self.ledger.read_bytes()
        head_before = self.git('rev-parse', 'HEAD')
        refs_before = self.git('for-each-ref', '--format=%(refname) %(objectname)')
        query = {'requested': True, 'status': 'AVAILABLE', 'repository': 'owner/repo',
                 'items': [{'number': 17, 'state': 'OPEN', 'baseRefName': 'main',
                            'headRefOid': self.commit}], 'truncated': False}
        with patch.object(progress, '_pull_requests', return_value=query), \
             patch.object(progress, '_pr_history', return_value={17: {'status': 'AVAILABLE',
                                                                       'commit_shas': [self.commit]}}):
            recovered = progress.recover(str(self.root))
        self.assertEqual(recovered['task_pr_reconciliation']['TASK-1'][0]['status'], 'PR_OPEN')
        self.assertEqual(recovered['test_results']['TEST-1'], 'PASS')
        self.assertEqual(recovered['test_integration']['TEST-1']['status'], 'UNKNOWN_NEEDS_REVIEW')
        self.assertEqual(recovered['test_evidence'][0]['result'], 'PASS')
        summary = _progress_recovery_summary(recovered)
        self.assertEqual(summary['test_integration']['TEST-1']['status'], 'UNKNOWN_NEEDS_REVIEW')
        self.assertEqual(summary['test_evidence'][0]['test_integration']['status'], 'UNKNOWN_NEEDS_REVIEW')
        self.assertEqual(self.ledger.read_bytes(), ledger_before)
        self.assertEqual(self.git('rev-parse', 'HEAD'), head_before)
        self.assertEqual(self.git('for-each-ref', '--format=%(refname) %(objectname)'), refs_before)

    def test_recover_reports_candidate_pr_separately_and_remains_read_only(self):
        self.initialize_v3()
        progress.project_record(str(self.root), str(self.v3_project_update()), 0, 'Add authorized change')
        task = self.v3_task(stage='IN_PROGRESS')
        task['implementation_commit'] = self.commit
        progress.task_record(str(self.root), 'TASK-1', str(self.json_input('candidate-v3-task', task)), 0)
        ledger_before = self.ledger.read_bytes()
        head_before = self.git('rev-parse', 'HEAD')
        refs_before = self.git('for-each-ref', '--format=%(refname) %(objectname)')
        query = {'requested': True, 'status': 'AVAILABLE', 'repository': 'owner/repo', 'truncated': False,
                 'items': [{'number': 17, 'state': 'OPEN', 'baseRefName': 'main', 'headRefOid': self.commit}]}

        @contextmanager
        def remote_snapshot(root, requested):
            self.assertTrue(requested)
            yield root, [{'name': 'origin/main', 'commit': self.commit, 'live': True,
                          'is_symbolic_head': False}], {
                              'status': 'AVAILABLE',
                              'remotes': [{'remote': 'origin', 'status': 'AVAILABLE',
                                           'object_status': 'AVAILABLE'}]}

        with patch.object(progress, '_pull_requests', return_value=query), \
                patch.object(progress, '_commit_pull_requests', return_value=(
                    {self.commit: {'status': 'AVAILABLE', 'pull_request_numbers': [17]}}, 1)), \
                patch.object(progress, '_pr_history', return_value={17: {
                    'status': 'AVAILABLE', 'commit_shas': [self.commit], 'pr_head_sha': self.commit}}), \
                patch.object(progress, '_remote_snapshot', remote_snapshot):
            recovered = progress.recover(str(self.root), remote=True)
        self.assertEqual(recovered['task_pr_candidates']['tasks']['TASK-1']['status'],
                         'CANDIDATE_LINK_VERIFIED')
        self.assertEqual(recovered['task_pr_candidates']['tasks']['TASK-1']['candidates'][0]['number'], 17)
        self.assertEqual(recovered['task_stages']['TASK-1'], 'IN_PROGRESS')
        self.assertEqual(recovered['formal_acceptance']['status'], 'UNKNOWN_NOT_INFERRED')
        self.assertEqual(self.ledger.read_bytes(), ledger_before)
        self.assertEqual(self.git('rev-parse', 'HEAD'), head_before)
        self.assertEqual(self.git('for-each-ref', '--format=%(refname) %(objectname)'), refs_before)
        self.assertIn('task_pr_candidates', _progress_recovery_summary(recovered))

    def test_recover_classifies_test_commit_through_merged_pr_to_mainline(self):
        self.initialize_v3()
        progress.project_record(str(self.root), str(self.v3_project_update()), 0, 'Add authorized change')
        task = self.v3_task(stage='VERIFYING')
        task['pull_requests'] = [{'repository': 'owner/repo', 'number': 17, 'base_branch': 'main'}]
        progress.task_record(str(self.root), 'TASK-1', str(self.json_input('linked-v3-task', task)), 0)
        progress.test_record(str(self.root), 'TEST-1', str(self.json_input('linked-v3-test', self.v3_test())))
        query = {'requested': True, 'status': 'AVAILABLE', 'repository': 'owner/repo', 'truncated': False,
                 'items': [{'number': 17, 'state': 'MERGED', 'baseRefName': 'main', 'headRefOid': self.commit,
                            'mergeCommit': {'oid': self.commit}}]}

        @contextmanager
        def remote_snapshot(root, requested):
            self.assertTrue(requested)
            yield root, [{'name': 'origin/main', 'commit': self.commit, 'live': True,
                          'is_symbolic_head': False}], {
                              'status': 'AVAILABLE',
                              'remotes': [{'remote': 'origin', 'status': 'AVAILABLE',
                                           'object_status': 'AVAILABLE'}]}

        with patch.object(progress, '_pull_requests', return_value=query), \
             patch.object(progress, '_pr_history', return_value={17: {'status': 'AVAILABLE',
                                                                       'commit_shas': [self.commit]}}), \
             patch.object(progress, '_remote_snapshot', remote_snapshot):
            recovered = progress.recover(str(self.root), remote=True)
        self.assertEqual(recovered['task_pr_reconciliation']['TASK-1'][0]['mainline_integration'], 'VERIFIED')
        self.assertEqual(recovered['test_integration']['TEST-1']['status'], 'ANCESTOR_VERIFIED')
        self.assertEqual(recovered['test_results']['TEST-1'], 'PASS')

    def test_mainline_change_classification_and_input_semantics(self):
        base = self.commit
        self.write('notes/unrelated.md', 'unrelated change\n')
        unrelated_sha = self.make_commit('unrelated mainline change', 'notes/unrelated.md')
        task = {'tasks': {'TASK-1': {'verification_inputs': ['src/**'], 'dependencies': []}}}
        unrelated = progress._mainline_impact(self.root, base, unrelated_sha, task)
        self.assertEqual(unrelated['status'], 'MAINLINE_ADVANCED_UNRELATED')
        self.write('src/app.py', 'value = 2\n')
        affected_sha = self.make_commit('declared input changed', 'src/app.py')
        affected = progress._mainline_impact(self.root, unrelated_sha, affected_sha, task)
        self.assertEqual(affected['task_impacts']['TASK-1']['status'], 'MAINLINE_ADVANCED_AFFECTED')
        empty = {'tasks': {'TASK-1': {'verification_inputs': [], 'dependencies': []}}}
        self.assertEqual(progress._mainline_impact(self.root, unrelated_sha, affected_sha, empty)['status'],
                         'MAINLINE_ADVANCED_UNRELATED')
        missing = {'tasks': {'TASK-1': {'dependencies': []}}}
        self.assertEqual(progress._mainline_impact(self.root, unrelated_sha, affected_sha, missing)['status'],
                         'MAINLINE_IMPACT_UNKNOWN')
        self.assertEqual(progress._mainline_impact(self.root, base, base, task)['status'], 'MAINLINE_UNCHANGED')

    def test_mainline_dependency_and_task_impacts_do_not_cross_attribute(self):
        base = self.commit
        self.write('docs/requirements.md', 'new requirement\n')
        changed = self.make_commit('requirement change', 'docs/requirements.md')
        tasks = {'tasks': {
            'TASK-A': {'verification_inputs': ['src/**'], 'dependencies': []},
            'TASK-B': {'verification_inputs': ['docs/**'], 'dependencies': []},
            'TASK-C': {'verification_inputs': [], 'dependencies': ['TASK-B']},
        }}
        result = progress._mainline_impact(self.root, base, changed, tasks)
        self.assertEqual(result['task_impacts']['TASK-A']['status'], 'MAINLINE_ADVANCED_UNRELATED')
        self.assertEqual(result['task_impacts']['TASK-B']['status'], 'MAINLINE_ADVANCED_AFFECTED')
        self.assertEqual(result['task_impacts']['TASK-C']['status'], 'MAINLINE_ADVANCED_AFFECTED')

    def test_mainline_task_verification_baseline_changes_are_detected_from_ledger(self):
        self.make_commit('track fixture evidence', 'quality/test.stdout')
        self.initialize()
        data = self.snapshot(stage='VERIFYING')
        self.record(data)
        baseline = self.make_commit('save task baseline', '.maef/progress.json')
        old_tasks = copy.deepcopy(data['tasks'])
        stage_only = copy.deepcopy(data)
        stage_only['tasks']['TASK-1']['stage'] = 'IN_PROGRESS'
        self.record(stage_only, revision=1)
        stage_commit = self.make_commit('advance task stage', '.maef/progress.json')
        stage_result = progress._mainline_impact(self.root, baseline, stage_commit,
                                                 {'tasks': old_tasks})
        self.assertEqual(stage_result['status'], 'MAINLINE_ADVANCED_UNRELATED')
        changed_basis = copy.deepcopy(stage_only)
        changed_basis['tasks']['TASK-1']['verification_inputs'] = ['docs/**']
        self.record(changed_basis, revision=2)
        basis_commit = self.make_commit('change task verification basis', '.maef/progress.json')
        basis_result = progress._mainline_impact(self.root, stage_commit, basis_commit,
                                                 {'tasks': old_tasks})
        self.assertEqual(basis_result['task_impacts']['TASK-1']['status'],
                         'MAINLINE_ADVANCED_AFFECTED')

    def test_v3_mainline_task_baseline_checks_project_and_revision(self):
        self.initialize_v3()
        progress.project_record(str(self.root), str(self.v3_project_update()), 0, 'Authorize fixture')
        task = self.v3_task(stage='IN_PROGRESS')
        progress.task_record(str(self.root), 'TASK-1', str(self.json_input('v3-committed-task', task)), 0)
        commit = self.make_commit('save v3 task baseline', '.maef')
        self.assertIsNotNone(progress._task_at_commit(self.root, commit, 'TASK-1', 'fixture-project'))
        self.assertIsNone(progress._task_at_commit(self.root, commit, 'TASK-1', 'different-project'))
        task_path = self.root / progress.V3_TASKS / 'TASK-1.json'
        wrapper = json.loads(task_path.read_text())
        wrapper['revision'] = 0
        task_path.write_text(json.dumps(wrapper))
        invalid_commit = self.make_commit('invalid v3 revision', f'{progress.V3_TASKS}/TASK-1.json')
        self.assertIsNone(progress._task_at_commit(self.root, invalid_commit, 'TASK-1', 'fixture-project'))

    def test_mainline_divergence_missing_objects_deleted_and_renamed_paths(self):
        base = self.commit
        self.write('docs/config.yml', 'mode: old\n')
        base_with_file = self.make_commit('add config', 'docs/config.yml')
        self.git('mv', 'docs/config.yml', 'docs/renamed.yml')
        renamed = self.make_commit('rename config', 'docs/renamed.yml')
        inputs = {'tasks': {'TASK-1': {'verification_inputs': ['docs/config.yml'], 'dependencies': []}}}
        result = progress._mainline_impact(self.root, base_with_file, renamed, inputs)
        self.assertEqual(result['task_impacts']['TASK-1']['status'], 'MAINLINE_ADVANCED_AFFECTED')
        self.git('rm', 'docs/renamed.yml')
        self.git('-c', 'user.name=Progress fixture', '-c', 'user.email=fixture@example.invalid',
                 '-c', 'commit.gpgsign=false', 'commit', '-m', 'delete renamed config')
        deleted = self.git('rev-parse', 'HEAD')
        deleted_impact = progress._mainline_impact(self.root, renamed, deleted,
                                                   {'tasks': {'TASK-1': {'verification_inputs':
                                                                         ['docs/renamed.yml'],
                                                                         'dependencies': []}}})
        self.assertEqual(deleted_impact['task_impacts']['TASK-1']['status'],
                         'MAINLINE_ADVANCED_AFFECTED')
        self.assertEqual(progress._mainline_impact(self.root, 'f' * 40, renamed, inputs)['status'],
                         'MAINLINE_IMPACT_UNKNOWN')
        tree = self.git('rev-parse', 'HEAD^{tree}')
        disconnected = subprocess.run(
            ['git', '-C', str(self.root), 'commit-tree', tree, '-m', 'separate history'],
            text=True, capture_output=True,
            env=dict(os.environ, GIT_AUTHOR_NAME='Progress fixture', GIT_AUTHOR_EMAIL='fixture@example.invalid',
                     GIT_COMMITTER_NAME='Progress fixture', GIT_COMMITTER_EMAIL='fixture@example.invalid'),
            timeout=15)
        self.assertEqual(disconnected.returncode, 0, disconnected.stderr)
        self.assertEqual(progress._mainline_impact(self.root, base, disconnected.stdout.strip(), inputs)['status'],
                         'MAINLINE_HISTORY_DIVERGED')
        self.write('notes/uncommitted.md', 'dirty\n')
        self.assertEqual(progress._mainline_impact(self.root, base_with_file, renamed, inputs,
                                                   ['notes/uncommitted.md'])['status'],
                         'MAINLINE_IMPACT_UNKNOWN')

    def test_recover_mainline_advancement_uses_checkpoint_inputs(self):
        self.make_commit('track fixture evidence', 'quality/test.stdout')
        self.initialize()
        task_snapshot = self.snapshot(stage='IN_PROGRESS')
        self.record(task_snapshot)
        baseline = self.commit
        self.write('HANDOVER.md', f"# Current handover\n\n<!-- maef:current -->\n\n"
                   f"Recorded origin/main: `{baseline}`\n\nNext action: continue work.\n")
        self.make_commit('record recovery checkpoint', 'HANDOVER.md')
        self.write('notes/unrelated.md', 'independent change\n')
        live_main = self.make_commit('advance main on unrelated file', 'notes/unrelated.md')
        live_refs = [{'name': 'origin/main', 'commit': live_main, 'remote': 'origin',
                      'is_symbolic_head': False, 'live': True}]
        ref_query = {'status': 'AVAILABLE', 'remotes': [
            {'remote': 'origin', 'status': 'AVAILABLE', 'object_status': 'AVAILABLE'}]}

        @contextmanager
        def remote_snapshot(_root, requested):
            self.assertTrue(requested)
            yield self.root, live_refs, ref_query

        query = {'requested': True, 'status': 'AVAILABLE', 'repository': 'owner/repo',
                 'items': [], 'truncated': False}
        with patch.object(progress, '_remote_refs', return_value=[]), \
             patch.object(progress, '_pull_requests', return_value=query), \
             patch.object(progress, '_remote_snapshot', remote_snapshot):
            recovered = progress.recover(str(self.root), remote=True)
            summary = _progress_recovery_summary(recovered)
        self.assertEqual(recovered['mainline_advancements'][0]['status'],
                         'MAINLINE_ADVANCED_UNRELATED')
        self.assertTrue(recovered['ready_to_resume'], recovered)
        self.assertEqual(summary['mainline_advancements'][0]['status'],
                         'MAINLINE_ADVANCED_UNRELATED')
        self.assertEqual(recovered['test_results']['TEST-1'], 'PASS')

    def test_task_query_projects_v1_v2_v3_records_without_inference(self):
        for schema_version in (1, 2, 3):
            with self.subTest(schema_version=schema_version):
                root = self.root if schema_version == 3 else Path(self.tmp.name) / f'v{schema_version}'
                if schema_version != 3:
                    root.mkdir()
                    subprocess.run(['git', '-C', str(root), 'init', '-b', 'main'], check=True,
                                   capture_output=True, text=True)
                    (root / 'src').mkdir()
                    (root / 'src/app.py').write_text('value=1\n')
                    (root / 'quality').mkdir()
                    (root / 'quality/test.stdout').write_text('fixture test output\n')
                    subprocess.run(['git', '-C', str(root), 'add', 'src/app.py', 'quality/test.stdout'], check=True,
                                   capture_output=True, text=True)
                    subprocess.run(['git', '-C', str(root), '-c', 'user.name=Fixture', '-c',
                                    'user.email=fixture@example.invalid', 'commit', '-m', 'initial'],
                                   check=True, capture_output=True, text=True)
                    local_commit = subprocess.run(['git', '-C', str(root), 'rev-parse', 'HEAD'],
                                                  check=True, capture_output=True, text=True).stdout.strip()
                    local_snapshot = self.snapshot(stage='VERIFYING')
                    local_snapshot['tasks']['TASK-1']['implementation_commit'] = local_commit
                    local_snapshot['tests']['TEST-1']['commit'] = local_commit
                    local_snapshot['checkpoint']['head_commit'] = local_commit
                if schema_version == 1:
                    snap = local_snapshot
                    ledger = dict(schema_version=1, project_id=f'fixture-v{schema_version}', revision=1,
                                  history=[dict(revision=1, note='fixture', snapshot=snap)])
                    (root / '.maef').mkdir()
                    (root / '.maef/progress.json').write_text(json.dumps(ledger))
                elif schema_version == 2:
                    progress.initialize(str(root), f'fixture-v{schema_version}', schema_version=2)
                    snap = local_snapshot
                    input_path = self.json_input(f'v2-{schema_version}', snap)
                    progress.record(str(root), str(input_path), 0, 'fixture')
                else:
                    self.initialize_v3()
                    change = self.json_input('query-v3-change', dict(
                        changes={'CHG-1': dict(title='Requirement R-1', source_ref='spec.md#R-1',
                                               status='AUTHORIZED')}, checkpoint=None))
                    progress.project_record(str(root), str(change), 0, 'authorize query fixture')
                    task = self.v3_task(inputs=(), stage='VERIFYING')
                    task_input = self.json_input('query-v3-task', task)
                    progress.task_record(str(root), 'TASK-1', str(task_input), 0)
                    test = self.v3_test()
                    test_input = self.json_input('query-v3-test', test)
                    progress.test_record(str(root), 'TEST-1', str(test_input))
                    task['required_tests'] = ['TEST-1']
                    task_input = self.json_input('query-v3-task-required', task)
                    progress.task_record(str(root), 'TASK-1', str(task_input), 1)
                before = self.filesystem() if root == self.root else {
                    str(path.relative_to(root)): (path.read_bytes(), path.stat().st_mtime_ns)
                    for path in root.rglob('*') if path.is_file() and not path.is_symlink()}
                if root == self.root:
                    before = self.filesystem()
                result = progress.tasks(str(root))
                self.assertIn(result['status'], ('OK', 'OK_WITH_VALIDATION_ISSUES'))
                self.assertEqual(result['ledger_schema_version'], schema_version)
                self.assertEqual(len(result['tasks']), 1)
                item = result['tasks'][0]
                self.assertEqual(item['task_id'], 'TASK-1')
                self.assertEqual(item['stage'], 'VERIFYING')
                self.assertEqual(item['dependencies'], [])
                self.assertEqual(item['change_references'][0]['source_ref'], 'user-request-1' if schema_version < 3 else 'spec.md#R-1')
                self.assertEqual(item['description']['state'], 'NOT_PROVIDED_BY_LEDGER_SCHEMA')
                self.assertEqual(len(item['test_evidence']), 1)
                self.assertEqual(item['test_evidence'][0]['test_id'], 'TEST-1')
                self.assertIn('progress', item['test_evidence'][0]['source_record']['path'])
                self.assertEqual(item['test_evidence'][0]['evidence_status'],
                                 'REQUIRED_UNKNOWN' if schema_version == 1 else 'REQUIRED_CURRENT')
                self.assertNotIn('approval_status', item)
                self.assertNotIn('formal_acceptance', item)
                after = self.filesystem() if root == self.root else {
                    str(path.relative_to(root)): (path.read_bytes(), path.stat().st_mtime_ns)
                    for path in root.rglob('*') if path.is_file() and not path.is_symlink()}
                self.assertEqual(after, before)

    def test_task_query_empty_unsupported_malformed_and_missing_records(self):
        no_ledger = progress.tasks(str(self.root))
        self.assertEqual(no_ledger['status'], 'NO_LEDGER')
        (self.root / '.maef').mkdir()
        ledger_path = self.root / '.maef/progress.json'
        ledger_path.write_text('{"schema_version":99,"project_id":"x","revision":0}')
        self.assertEqual(progress.tasks(str(self.root))['status'], 'UNSUPPORTED_VERSION')
        ledger_path.write_text('{broken')
        self.assertEqual(progress.tasks(str(self.root))['status'], 'MALFORMED')
        ledger_path.unlink()
        self.initialize_v3()
        self.assertEqual(progress.tasks(str(self.root))['status'], 'EMPTY')
        index_dir = self.root / '.maef/progress/task-index'
        marker = progress._v3_index_payload('fixture-project', 'task_id', 'TASK-MISSING', '0' * 64)
        (index_dir / 'TASK-MISSING.json').write_bytes(progress._json_bytes(marker))
        missing = progress.tasks(str(self.root))
        self.assertEqual(missing['status'], 'MISSING_RECORDS')
        self.assertEqual(missing['exit_code'], 2)
        (index_dir / 'TASK-MISSING.json').unlink()
        malformed_task = progress._v3_task_payload('fixture-project', 'TASK-BAD', {'title': 'bad'})
        task_bytes = progress._json_bytes(malformed_task)
        (self.root / '.maef/progress/tasks/TASK-BAD.json').write_bytes(task_bytes)
        bad_marker = progress._v3_index_payload('fixture-project', 'task_id', 'TASK-BAD',
                                                hashlib.sha256(task_bytes).hexdigest())
        (index_dir / 'TASK-BAD.json').write_bytes(progress._json_bytes(bad_marker))
        malformed_record = progress.tasks(str(self.root))
        self.assertEqual(malformed_record['status'], 'MALFORMED')
        self.assertEqual(malformed_record['exit_code'], 2)

    def test_task_query_filters_and_bounds_output_and_cli_is_read_only(self):
        self.initialize_v3()
        authorized = self.json_input('query-authorized', dict(
            changes={'CHG-1': dict(title='Query requirement', source_ref='request-1', status='AUTHORIZED')},
            checkpoint=None))
        progress.project_record(str(self.root), str(authorized), 0, 'authorize')
        task = self.v3_task(stage='VERIFYING')
        task_input = self.json_input('query-task', task)
        progress.task_record(str(self.root), 'TASK-1', str(task_input), 0)
        task_two = self.v3_task(stage='READY')
        task_two['title'] = 'Second query task'
        task_two_input = self.json_input('query-task-two', task_two)
        progress.task_record(str(self.root), 'TASK-2', str(task_two_input), 0)
        page = progress.tasks(str(self.root), limit=1, offset=1)
        self.assertEqual([item['task_id'] for item in page['tasks']], ['TASK-2'])
        self.assertIsNone(page['pagination']['next_offset'])
        filtered = progress.tasks(str(self.root), task_ids=['TASK-1', 'NOT-FOUND'])
        self.assertEqual(filtered['missing_task_ids'], ['NOT-FOUND'])
        no_match = progress.tasks(str(self.root), task_ids=['NOT-FOUND'])
        self.assertEqual(no_match['status'], 'NO_MATCHES')
        limited = progress.tasks(str(self.root), max_bytes=1024)
        self.assertEqual(limited['status'], 'OUTPUT_LIMIT')
        before = self.filesystem()
        refs_before = self.git('show-ref')
        cli = subprocess.run([sys.executable, '-m', 'maef', 'progress', 'tasks', '--project', str(self.root),
                              '--task-id', 'TASK-1', '--format', 'json'],
                             env=dict(os.environ, PYTHONPATH=str(SOURCE)), text=True,
                             capture_output=True, timeout=30)
        self.assertEqual(cli.returncode, 0, cli.stderr)
        self.assertEqual(json.loads(cli.stdout)['tasks'][0]['task_id'], 'TASK-1')
        self.assertEqual(self.filesystem(), before)
        self.assertEqual(self.git('show-ref'), refs_before)

    def test_task_query_read_error_response_respects_byte_limit(self):
        (self.root / '.maef').mkdir()
        (self.root / '.maef/progress.json').write_text('{}')
        before = self.filesystem()
        long_error = '路径 "quoted" \\ unavailable ' * 500
        with patch.object(progress, '_path', side_effect=OSError(long_error)):
            result = progress.tasks(str(self.root), max_bytes=1024)
        encoded = (json.dumps(result, ensure_ascii=False, indent=2) + '\n').encode('utf-8')
        self.assertEqual(result['status'], 'MALFORMED')
        self.assertLessEqual(len(encoded), 1024)
        self.assertTrue(result['diagnostics'][0]['truncated'])
        self.assertLessEqual(len(result['diagnostics'][0]['message'].encode('utf-8')), 131)
        self.assertEqual(self.filesystem(), before)


if __name__ == '__main__': unittest.main()
