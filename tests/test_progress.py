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

    def test_checkpoint_exact_merge_commit_can_be_reconciled_from_explicit_pr_reference(self):
        self.git('switch', '-c', 'feature/checkpoint-explicit-merge')
        self.write('src/app.py', 'value = 2\n')
        feature_head = self.make_commit('PR implementation', 'src/app.py')
        self.git('switch', 'main')
        self.git('-c', 'user.name=Progress fixture', '-c', 'user.email=fixture@example.invalid',
                 'merge', '--no-ff', 'feature/checkpoint-explicit-merge', '-m', 'Merge pull request #51')
        merge_sha = self.git('rev-parse', 'HEAD')
        snapshot = self.snapshot(stage='IN_PROGRESS', result='NOT_RUN')
        snapshot['checkpoint'].update(
            head_commit=merge_sha, current_task=None,
            next_action='PR #51 已普通合并；从该检查点继续')
        pr = dict(number=51, state='MERGED', baseRefName='main', headRefOid=feature_head,
                  mergeCommit={'oid': merge_sha})
        query = dict(requested=True, status='AVAILABLE', repository='fixture/project',
                     items=[pr], truncated=False)
        history = {51: dict(status='AVAILABLE', commit_shas=[feature_head], pr_head_sha=feature_head,
                            merge_sha=merge_sha, state='MERGED', target='main')}

        reconciled, = progress._checkpoint_pr_consistency(
            snapshot['checkpoint'], 9, snapshot, query, history, {'origin/main': merge_sha},
            objects=self.root)
        self.assertEqual((reconciled['kind'], reconciled['status'], reconciled['pr_number']),
                         ('CHECKPOINT_MERGE_RECONCILED', 'RECONCILED', 51))
        self.assertEqual(reconciled['checkpoint_commit_in_pr_history'], 'NOT_APPLICABLE_MERGE_COMMIT')
        self.assertEqual(reconciled['merge_commit_in_mainline'], 'VERIFIED')
        self.assertEqual(reconciled['git_relationship'],
                         'EXACT_PR_MERGE_COMMIT_AND_MAINLINE_ANCESTOR_VERIFIED')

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
                                           'object_status': 'AVAILABLE'}]}
        with patch.object(progress, '_pull_requests', return_value=query), \
                patch.object(progress, '_commit_pull_requests', return_value=(
                    {merge_sha: {'status': 'AVAILABLE', 'pull_request_numbers': [45]}}, 1)) as lookup, \
                patch.object(progress, '_pr_history', return_value=history), \
                patch.object(progress, '_remote_snapshot', remote_snapshot):
            recovered = progress.recover(str(self.root), remote=True)
        lookup.assert_called_once_with('fixture/project', [merge_sha])
        finding, = recovered['checkpoint_consistency']
        self.assertEqual((finding['kind'], finding['status'], finding['pr_number']),
                         ('CHECKPOINT_MERGE_RECONCILED', 'RECONCILED', 45))
        self.assertEqual(self.ledger.read_bytes(), ledger_before)
        self.assertEqual(self.git('rev-parse', 'HEAD'), head_before)
        self.assertEqual(self.git('for-each-ref', '--format=%(refname) %(objectname)'), refs_before)

    def test_unavailable_pr_query_keeps_current_handover_and_checkpoint_unknown(self):
        handover = """# Handover

## 当前恢复入口（M4）
<!-- maef:current -->

PR #45 等待合并。
"""
        self._record_pr45_checkpoint(handover=handover)
        query = dict(requested=True, status='UNAVAILABLE', repository='fixture/project', items=[],
                     message='fixture unavailable')
        with patch.object(progress, '_pull_requests', return_value=query), \
                patch.object(progress, '_pr_history', return_value={45: dict(status='UNKNOWN', commit_shas=[])}):
            recovered = progress.recover(str(self.root), remote=True)
        self.assertEqual(recovered['handover']['consistency']['unknown_current_pr_states'][0]['status'], 'UNKNOWN')
        self.assertEqual(recovered['checkpoint_consistency'][0]['status'], 'UNKNOWN')
        self.assertEqual(recovered['checkpoint_consistency'][0]['reason'], 'REMOTE_PR_STATE_UNAVAILABLE')


    def test_recovery_summary_keeps_pr_head_bound_check_statuses(self):
        result = {
            'remote_sync': {
                'pull_requests': [{
                    'number': 7, 'title': 'Feature', 'state': 'OPEN', 'headRefOid': 'a' * 40,
                    'baseRefName': 'main', 'mergeCommit': None, 'mergedAt': None,
                    'statusCheckRollup': [{'__typename': 'CheckRun', 'name': 'base (3.11)',
                                           'status': 'COMPLETED', 'conclusion': 'SUCCESS',
                                           'detailsUrl': 'https://example.invalid/check'}],
                    'ci_evidence': {'head_commit': 'a' * 40, 'status': 'REPORTED',
                                    'checks': [{'name': 'base (3.11)'}]},
                }, {
                    'number': 8, 'title': 'Waiting', 'state': 'OPEN', 'headRefOid': 'b' * 40,
                    'baseRefName': 'main', 'mergeCommit': None, 'mergedAt': None,
                    'statusCheckRollup': [],
                    'ci_evidence': {'head_commit': 'b' * 40, 'status': 'UNKNOWN', 'checks': []},
                }],
            },
            'handover': {'latest': None},
        }
        summary = _progress_recovery_summary(result)
        pr = summary['remote_sync']['pull_requests'][0]
        self.assertEqual(pr['headRefOid'], 'a' * 40)
        self.assertEqual(pr['ci_evidence'], {'head_commit': 'a' * 40, 'status': 'REPORTED', 'check_count': 1})
        self.assertEqual(pr['checks'][0]['conclusion'], 'SUCCESS')
        no_checks = summary['remote_sync']['pull_requests'][1]
        self.assertEqual(no_checks['headRefOid'], 'b' * 40)
        self.assertEqual(no_checks['ci_evidence'], {'head_commit': 'b' * 40, 'status': 'UNKNOWN', 'check_count': 0})
        self.assertEqual(no_checks['checks'], [])

    def test_done_stage_is_separate_from_test_result_and_applicability(self):
        self.initialize()
        initial = self.snapshot()
        self.assertEqual(self.record(initial)['exit_code'], 0)
        self.assertEqual(progress.check(str(self.root))['execution']['status'], 'COMPLETE')
        recovered = progress.recover(str(self.root))
        self.assertEqual(recovered['task_stages']['TASK-1'], 'DONE')
        self.assertEqual(recovered['test_results']['TEST-1'], 'PASS')
        self.assertTrue(recovered['ready_to_resume'])

        self.write('src/app.py', 'value = 2\n')
        self.commit = self.make_commit('new implementation')
        data = copy.deepcopy(initial)
        data['tasks']['TASK-1']['implementation_commit'] = self.commit
        data['tasks']['TASK-1']['required_tests'] = ['TEST-1']
        self.assertEqual(self.record(data, revision=1)['exit_code'], 0)
        self.assertEqual(progress.check(str(self.root))['status'], 'VALID')
        recovered = progress.recover(str(self.root))
        evidence = next(item for item in recovered['test_evidence'] if item['test_id'] == 'TEST-1')
        self.assertEqual(recovered['task_stages']['TASK-1'], 'DONE')
        self.assertFalse(evidence['matches_implementation'])
        self.assertEqual(evidence['applicability_status'], 'STALE')
        self.assertEqual(recovered['stale_tests'], ['TEST-1'])
        self.assertFalse(recovered['ready_to_resume'])

    def test_missing_references_and_dependency_cycle_rejected(self):
        self.initialize()
        data = self.snapshot()
        data['tasks']['TASK-1']['change_ids'] = ['missing']
        self.reject(data)
        data = self.snapshot(stage='PLANNED')
        data['tasks']['TASK-2'] = copy.deepcopy(data['tasks']['TASK-1'])
        data['tasks']['TASK-1']['dependencies'] = ['TASK-2']
        data['tasks']['TASK-2']['dependencies'] = ['TASK-1']
        self.reject(data)

    def test_proposed_change_and_incomplete_dependency_cannot_be_started(self):
        self.initialize()
        data = self.snapshot(stage='IN_PROGRESS')
        data['changes']['CHG-1']['status'] = 'PROPOSED'
        self.reject(data)
        data = self.snapshot(stage='IN_PROGRESS')
        data['tasks']['TASK-2'] = copy.deepcopy(data['tasks']['TASK-1'])
        data['tasks']['TASK-2']['stage'] = 'PLANNED'
        data['tasks']['TASK-1']['dependencies'] = ['TASK-2']
        self.reject(data)

    def test_tampered_or_missing_evidence_is_not_recoverable(self):
        self.initialize(); self.record(self.snapshot())
        self.write('quality/test.stdout', 'tampered\n')
        self.assertNotEqual(progress.check(str(self.root))['exit_code'], 0)
        self.assertFalse(progress.recover(str(self.root))['ready_to_resume'])
        (self.root/'quality/test.stdout').unlink()
        self.assertNotEqual(progress.check(str(self.root))['exit_code'], 0)
        self.assertFalse(progress.recover(str(self.root))['ready_to_resume'])

    def test_revision_conflict_and_init_never_overwrite(self):
        self.initialize(); self.record(self.snapshot())
        self.reject(self.snapshot(), revision=0)
        before = self.ledger.read_bytes()
        with self.assertRaises(MAEFError): self.initialize()
        self.assertEqual(self.ledger.read_bytes(), before)

    def test_failed_test_history_preserved_and_test_ids_immutable(self):
        self.initialize()
        first = self.snapshot(stage='VERIFYING', result='FAIL')
        self.record(first)
        second = copy.deepcopy(first)
        second['tests']['TEST-2'] = copy.deepcopy(second['tests']['TEST-1'])
        second['tests']['TEST-2'].update(result='PASS', exit_code=0)
        second['tasks']['TASK-1'].update(stage='DONE', required_tests=['TEST-2'])
        self.record(second, revision=1)
        data = json.loads(self.ledger.read_text())
        self.assertEqual(data['revision'], 2)
        self.assertEqual(data['snapshot']['tests']['TEST-1']['result'], 'FAIL')
        recovered = progress.recover(str(self.root))
        old_evidence = next(item for item in recovered['test_evidence'] if item['test_id'] == 'TEST-1')
        self.assertEqual(old_evidence['evidence_status'], 'SUPERSEDED')
        self.assertEqual(recovered['failed_tests'], ['TEST-1'])
        self.assertNotIn('TEST-1', recovered['unresolved_tests'])
        self.assertNotIn('TEST-1', recovered['stale_tests'])
        self.assertTrue(recovered['ready_to_resume'], recovered)
        changed = copy.deepcopy(second)
        changed['tests']['TEST-1']['result'] = 'PASS'
        changed['tests']['TEST-1']['exit_code'] = 0
        self.reject(changed, revision=2)
        removed = copy.deepcopy(second); del removed['tests']['TEST-1']
        self.reject(removed, revision=2)
        removed = copy.deepcopy(second); del removed['tasks']['TASK-1']
        self.reject(removed, revision=2)

    def test_required_failure_is_reported_separately_from_stale_evidence(self):
        self.initialize()
        self.record(self.snapshot(stage='DONE', result='FAIL'))
        checked = progress.check(str(self.root))
        self.assertEqual(checked['status'], 'VALID')
        self.assertEqual(checked['execution']['status'], 'COMPLETE')
        self.assertEqual(checked['acceptance']['status'], 'NOT_ASSESSED')
        result = progress.recover(str(self.root))
        item = next(item for item in result['test_evidence'] if item['test_id'] == 'TEST-1')
        self.assertEqual(result['test_results']['TEST-1'], 'FAIL')
        self.assertEqual(item['applicability_status'], 'CURRENT')
        self.assertEqual(item['evidence_status'], 'REQUIRED_FAILED')
        self.assertEqual(result['failed_tests'], ['TEST-1'])
        self.assertEqual(result['unresolved_tests'], ['TEST-1'])
        self.assertEqual(result['stale_tests'], [])
        self.assertFalse(result['ready_to_resume'])

    def test_required_not_run_evidence_blocks_recovery(self):
        self.initialize()
        data = self.snapshot(stage='VERIFYING')
        data['tests']['TEST-1'].update(result='NOT_RUN', commit=None, exit_code=None, artifact=None)
        self.record(data)
        result = progress.recover(str(self.root))
        item = next(item for item in result['test_evidence'] if item['test_id'] == 'TEST-1')
        self.assertEqual(item['result'], 'NOT_RUN')
        self.assertEqual(item['evidence_status'], 'REQUIRED_NOT_RUN')
        self.assertEqual(result['unresolved_tests'], ['TEST-1'])
        self.assertFalse(result['ready_to_resume'])


    def test_old_passing_evidence_is_superseded_by_new_commit_test_for_done_task(self):
        self.initialize()
        old_commit = self.commit
        first = self.snapshot(stage='DONE')
        self.record(first, note='initial implementation tested')
        self.write('src/app.py', 'value = 2\n')
        new_commit = self.make_commit('revalidated implementation')
        second = self.snapshot(stage='DONE')
        second['tasks']['TASK-1']['implementation_commit'] = new_commit
        second['tasks']['TASK-1']['required_tests'] = ['TEST-2']
        second['tests']['TEST-1']['commit'] = old_commit
        second['tests']['TEST-2'] = copy.deepcopy(second['tests']['TEST-1'])
        second['tests']['TEST-2']['commit'] = new_commit
        second['checkpoint']['head_commit'] = new_commit
        self.record(second, revision=1, note='current implementation revalidated')
        recovered = progress.recover(str(self.root))
        by_id = {item['test_id']: item for item in recovered['test_evidence']}
        self.assertEqual(recovered['stale_tasks'], [])
        self.assertEqual(recovered['stale_tests'], [])
        self.assertEqual(by_id['TEST-1']['evidence_status'], 'SUPERSEDED')
        self.assertEqual(by_id['TEST-1']['superseded_by'], {'TASK-1': ['TEST-2']})
        self.assertEqual(by_id['TEST-2']['evidence_status'], 'REQUIRED_CURRENT')
        self.assertTrue(recovered['ready_to_resume'], recovered)


    def test_shared_test_is_not_superseded_while_any_task_still_requires_it(self):
        self.initialize()
        old_commit = self.commit
        first = self.snapshot(stage='DONE')
        first['tasks']['TASK-2'] = copy.deepcopy(first['tasks']['TASK-1'])
        first['tasks']['TASK-2']['title'] = 'Independent documentation task'
        first['tasks']['TASK-2']['allowed_paths'] = ['docs/*']
        first['tests']['TEST-1']['task_ids'] = ['TASK-1', 'TASK-2']
        self.record(first, note='shared test evidence')
        self.write('src/app.py', 'value = 2\n')
        new_commit = self.make_commit('task one implementation update')
        second = self.snapshot(stage='DONE')
        second['tasks']['TASK-1']['implementation_commit'] = new_commit
        second['tasks']['TASK-1']['required_tests'] = ['TEST-2']
        second['tasks']['TASK-2'] = copy.deepcopy(first['tasks']['TASK-2'])
        second['tests']['TEST-1']['task_ids'] = ['TASK-1', 'TASK-2']
        second['tests']['TEST-1']['commit'] = old_commit
        second['tests']['TEST-2'] = copy.deepcopy(second['tests']['TEST-1'])
        second['tests']['TEST-2']['task_ids'] = ['TASK-1']
        second['tests']['TEST-2']['commit'] = new_commit
        second['checkpoint']['head_commit'] = new_commit
        self.record(second, revision=1, note='task one updated, shared task remains')
        recovered = progress.recover(str(self.root))
        old = next(item for item in recovered['test_evidence'] if item['test_id'] == 'TEST-1')
        self.assertEqual(old['evidence_status'], 'REQUIRED_STALE')
        self.assertEqual(old['required_by'], ['TASK-2'])
        self.assertIn('TEST-1', recovered['stale_tests'])
        self.assertFalse(recovered['ready_to_resume'])

    def test_default_checks_do_not_create_files_or_database(self):
        before = self.filesystem()
        self.assertNotEqual(progress.check(str(self.root))['exit_code'], 0)
        recovered = progress.recover(str(self.root))
        self.assertEqual(recovered['status'], 'RECOVERY_INFO_ONLY', recovered)
        self.assertEqual(recovered['progress_ledger']['status'], 'NOT_INITIALIZED')
        self.assertEqual(recovered['current_head'], self.commit)
        self.assertFalse(recovered['ready_to_resume'])
        self.assertEqual(self.filesystem(), before)
        self.assertFalse((self.root/'.maef').exists())
        self.initialize(); self.record(self.snapshot())
        before = self.filesystem()
        self.assertEqual(progress.check(str(self.root))['exit_code'], 0)
        self.assertTrue(progress.recover(str(self.root))['ready_to_resume'])
        self.assertEqual(self.filesystem(), before)
        self.assertFalse(list(self.root.rglob('*.sqlite3')))

    def test_feature_branch_on_main_without_ledger_is_discovered(self):
        self.git('switch', '-c', 'feature/sensor-cli')
        self.write('src/feature.py', 'sensor = True\n')
        feature_commit = self.make_commit('implement sensor CLI', 'src/feature.py')
        self.git('switch', 'main')
        recovered = progress.recover(str(self.root))
        self.assertEqual(recovered['current_branch'], 'main')
        self.assertEqual(recovered['progress_ledger']['status'], 'NOT_INITIALIZED')
        branch = next(item for item in recovered['mainline_integration']['branches'] if item['name'] == 'feature/sensor-cli')
        self.assertEqual(branch['commit'], feature_commit)
        self.assertIn('feature/sensor-cli', recovered['actual_development']['candidate_branches'])
        self.assertFalse(recovered['ready_to_resume'])

    def test_worktree_ahead_of_remote_is_reported_without_switching(self):
        bare = Path(self.tmp.name) / 'remote.git'
        subprocess.run(['git', 'init', '--bare', str(bare)], check=True, capture_output=True)
        self.git('remote', 'add', 'origin', str(bare))
        self.git('push', '-u', 'origin', 'main')
        self.git('switch', '-c', 'feature/worktree')
        self.git('push', '-u', 'origin', 'feature/worktree')
        self.git('switch', 'main')
        linked = Path(self.tmp.name) / 'linked worktree'
        self.git('worktree', 'add', str(linked), 'feature/worktree')
        with (linked / 'src/app.py').open('a') as handle:
            handle.write('linked = True\n')
        subprocess.run(['git', '-C', str(linked), 'add', 'src/app.py'], check=True, capture_output=True)
        subprocess.run(['git', '-C', str(linked), '-c', 'user.name=Fixture', '-c', 'user.email=fixture@example.invalid',
                        '-c', 'commit.gpgsign=false', 'commit', '-m', 'linked worktree implementation'],
                       check=True, capture_output=True)
        main_head_before = self.git('rev-parse', 'HEAD')
        linked_head_before = subprocess.run(['git', '-C', str(linked), 'rev-parse', 'HEAD'], check=True,
                                            capture_output=True, text=True).stdout.strip()
        main_status_before = self.git('status', '--porcelain')
        linked_status_before = subprocess.run(['git', '-C', str(linked), 'status', '--porcelain'], check=True,
                                              capture_output=True, text=True).stdout.strip()
        recovered = progress.recover(str(self.root))
        self.assertEqual(recovered['current_branch'], 'main')
        linked_worktree = next(
            item for item in recovered['actual_development']['worktrees']
            if Path(item['path']).resolve() == linked.resolve()
        )
        self.assertEqual(linked_worktree['branch'], 'feature/worktree')
        self.assertEqual(linked_worktree['HEAD'], linked_head_before)
        self.assertEqual(linked_worktree['status'], 'CLEAN')
        self.assertEqual(linked_worktree['dirty_paths'], [])
        branch = next(item for item in recovered['mainline_integration']['branches'] if item['name'] == 'feature/worktree')
        self.assertEqual(branch['ahead_of_cached_upstream'], 1)
        self.assertEqual(branch['sync_state'], 'AHEAD_OF_CACHED_UPSTREAM')
        self.assertEqual(self.git('branch', '--show-current'), 'main')
        self.assertEqual(self.git('rev-parse', 'HEAD'), main_head_before)
        self.assertEqual(self.git('status', '--porcelain'), main_status_before)
        self.assertEqual(subprocess.run(['git', '-C', str(linked), 'branch', '--show-current'], check=True,
                                        capture_output=True, text=True).stdout.strip(), 'feature/worktree')
        self.assertEqual(subprocess.run(['git', '-C', str(linked), 'rev-parse', 'HEAD'], check=True,
                                        capture_output=True, text=True).stdout.strip(), linked_head_before)
        self.assertEqual(subprocess.run(['git', '-C', str(linked), 'status', '--porcelain'], check=True,
                                        capture_output=True, text=True).stdout.strip(), linked_status_before)

        dirty_file = linked / 'src/dirty path.py'
        dirty_file.write_text('uncommitted = True\n')
        linked_dirty_before = subprocess.run(['git', '-C', str(linked), 'status', '--porcelain'], check=True,
                                             capture_output=True, text=True).stdout.strip()
        dirty_recovered = progress.recover(str(self.root))
        dirty_worktree = next(
            item for item in dirty_recovered['actual_development']['worktrees']
            if Path(item['path']).resolve() == linked.resolve()
        )
        self.assertEqual(dirty_worktree['branch'], 'feature/worktree')
        self.assertEqual(dirty_worktree['HEAD'], linked_head_before)
        self.assertEqual(dirty_worktree['status'], 'DIRTY')
        self.assertEqual(dirty_worktree['dirty_paths'], ['src/dirty path.py'])
        self.assertEqual(dirty_file.read_text(), 'uncommitted = True\n')
        self.assertEqual(self.git('branch', '--show-current'), 'main')
        self.assertEqual(self.git('rev-parse', 'HEAD'), main_head_before)
        self.assertEqual(self.git('status', '--porcelain'), main_status_before)
        self.assertEqual(subprocess.run(['git', '-C', str(linked), 'branch', '--show-current'], check=True,
                                        capture_output=True, text=True).stdout.strip(), 'feature/worktree')
        self.assertEqual(subprocess.run(['git', '-C', str(linked), 'rev-parse', 'HEAD'], check=True,
                                        capture_output=True, text=True).stdout.strip(), linked_head_before)
        self.assertEqual(subprocess.run(['git', '-C', str(linked), 'status', '--porcelain'], check=True,
                                        capture_output=True, text=True).stdout.strip(), linked_dirty_before)

    def test_remote_tracking_only_feature_is_discovered(self):
        bare = Path(self.tmp.name) / 'remote-only.git'
        subprocess.run(['git', 'init', '--bare', str(bare)], check=True, capture_output=True)
        self.git('remote', 'add', 'origin', str(bare))
        self.git('push', '-u', 'origin', 'main')
        self.git('switch', '-c', 'feature/remote-only')
        self.write('src/remote.py', 'remote = True\n')
        self.make_commit('remote-only implementation', 'src/remote.py')
        self.git('push', '-u', 'origin', 'feature/remote-only')
        self.git('switch', 'main')
        self.git('branch', '-D', 'feature/remote-only')
        recovered = progress.recover(str(self.root))
        self.assertIn('origin/feature/remote-only', recovered['actual_development']['candidate_branches'])

    def test_narrow_refspec_recovers_remote_heads_and_squash_without_project_writes(self):
        bare = Path(self.tmp.name) / 'remote.git'
        self.git('init', '--bare', str(bare))
        self.git('remote', 'add', '-t', 'main', 'origin', str(bare))
        self.git('switch', '-c', 'feature/squash-two')
        self.write('src/a.py', 'a = 1\n')
        self.make_commit('feature piece A', 'src/a.py')
        self.write('src/b.py', 'b = 2\n')
        head = self.make_commit('feature piece B', 'src/b.py')
        self.git('push', 'origin', 'feature/squash-two')
        self.git('switch', 'main')
        self.git('merge', '--squash', 'feature/squash-two')
        merged = self.make_commit('combined patch', 'src/a.py', 'src/b.py')
        self.git('push', 'origin', 'main')
        self.git('switch', '-c', 'feature/unique')
        self.write('src/unique.py', 'unique = True\n')
        unique = self.make_commit('combined patch', 'src/unique.py')
        self.git('push', 'origin', 'feature/unique')
        self.git('switch', 'main')
        self.git('branch', '-D', 'feature/squash-two', 'feature/unique')
        # Clone only main so the development objects are genuinely missing.
        clone = Path(self.tmp.name) / 'narrow'
        self.git('clone', '--no-local', '--single-branch', '--branch', 'main', str(bare), str(clone))
        self.root = clone
        before = self.filesystem()
        prs = [
            dict(number=26, state='MERGED', baseRefName='main', headRefOid=head,
                 headRefName='feature/squash-two', mergeCommit=dict(oid=merged)),
            dict(number=28, state='OPEN', baseRefName='main', headRefOid=unique,
                 headRefName='feature/unique', ci_evidence=dict(status='REPORTED', head_commit=unique)),
        ]
        with patch.object(progress, '_pull_requests', return_value=dict(requested=True, status='AVAILABLE', items=prs)):
            result = progress.recover(str(clone), remote=True)
        self.assertEqual(result['remote_sync']['ref_query']['status'], 'AVAILABLE', result)
        self.assertEqual(len(result['remote_sync']['live_refs']), 3)
        self.assertEqual(len(result['remote_sync']['tracking_refs']), 1)
        branches = {item['name']: item for item in result['mainline_integration']['branches']}
        self.assertEqual(branches['origin/feature/squash-two']['integration_state'], 'TREE_EQUIVALENT_TO_KNOWN_MAINLINE')
        self.assertEqual(branches['origin/feature/unique']['integration_state'], 'OPEN_PULL_REQUEST')
        self.assertEqual(branches['origin/feature/unique']['commits_not_in_mainline_ref'], 1)
        self.assertEqual(result['actual_development']['candidate_branches'], ['origin/feature/unique'])
        self.assertEqual(result['remote_sync']['other_device_results'], 'UNKNOWN')
        self.assertEqual(self.filesystem(), before)

    def test_unreachable_remote_keeps_cached_evidence_and_marks_live_unknown(self):
        self.initialize()
        self.record(self.snapshot())
        self.assertTrue(progress.recover(str(self.root))['ready_to_resume'])
        self.git('remote', 'add', 'origin', str(self.root / 'missing.git'))
        self.git('update-ref', 'refs/remotes/origin/main', self.commit)
        result = progress.recover(str(self.root), remote=True)
        self.assertEqual(result['remote_sync']['ref_query']['status'], 'UNKNOWN')
        self.assertFalse(result['remote_sync']['live_remote_refs_checked'])
        self.assertEqual(result['remote_sync']['tracking_refs'][0]['commit'], self.commit)
        self.assertEqual(result['remote_sync']['other_device_results'], 'UNKNOWN')
        self.assertTrue(result['revalidation_required'])
        self.assertFalse(result['ready_to_resume'])

    def test_uim_same_day_history_does_not_override_current_summary(self):
        self.write('HANDOVER.md', """# 当前交接摘要（2026-12-02，更新）

PR #26 已合入。

## 2026-12-02 当前主线检查点

PR #18 已合入。

## 2026-12-02 当前交接：历史试验

PR #18 仍 open；PR #19 已合入。
""")
        before = self.filesystem()
        prs = [dict(number=number, state='MERGED', baseRefName='main') for number in range(18, 27)]
        with patch.object(progress, '_pull_requests', return_value=dict(requested=True, status='AVAILABLE', items=prs)):
            result = progress.recover(str(self.root), remote=True)
        self.assertEqual(result['handover']['latest']['selection'], 'EXPLICIT_CURRENT')
        self.assertIn('PR #26', result['handover']['latest']['excerpt'])
        history = result['handover']['consistency']['historical_conflicts']
        self.assertEqual([(item['number'], item['recorded'], item['observed']) for item in history], [(18, 'OPEN', 'MERGED')])
        self.assertEqual(self.filesystem(), before)

    def test_leading_current_summary_supersedes_obsolete_current_marker(self):
        self.write('HANDOVER.md', """# Handover

## Current work: PR #45

PR #45 review-trigger implementation is in progress.

## 2026-12-05 older checkpoint
<!-- maef:current -->

Old checkpoint selected by a stale marker.
""")
        recovered = progress.recover(str(self.root))
        self.assertEqual(recovered['handover']['latest']['section'], 'Current work: PR #45')
        self.assertEqual(recovered['handover']['latest']['selection'], 'EXPLICIT_CURRENT')

    def test_merged_pr_in_current_summary_is_reconciled_without_inventing_acceptance(self):
        self.write('HANDOVER.md', """# Handover

## Current work: PR #45

PR #45 review-trigger implementation is in progress; the summary was not updated after integration.
""")
        before = self.filesystem()
        pr = dict(number=45, title='review trigger', state='MERGED', url='https://github.com/fixture/project/pull/45',
                  headRefName='feature/review-trigger', headRefOid=self.commit, headRepository=None,
                  baseRefName='main', mergedAt='2026-12-05T00:00:00Z', updatedAt=None,
                  mergeCommit={'oid': self.commit})
        with patch.object(progress, '_pull_requests', return_value=dict(requested=True, status='AVAILABLE',
               repository='fixture/project', items=[pr], message='fixture', truncated=False)):
            recovered = progress.recover(str(self.root), remote=True)
        consistency = recovered['handover']['consistency']
        self.assertEqual(consistency['status'], 'STALE_CURRENT_SUMMARY_RECONCILED')
        self.assertEqual(consistency['conflicts'], [])
        self.assertEqual(len(consistency['stale_current_summaries']), 1)
        finding = consistency['stale_current_summaries'][0]
        self.assertEqual((finding['number'], finding['merge_sha'], finding['mainline_integration']),
                         (45, self.commit, 'VERIFIED'))
        self.assertEqual(finding['formal_acceptance'], 'UNKNOWN_NOT_INFERRED')
        self.assertEqual(recovered['formal_acceptance']['status'], 'UNKNOWN_NOT_INFERRED')
        self.assertTrue(any('without creating a merge-only PR' in warning
                            for warning in recovered['warnings']))
        self.assertEqual(self.filesystem(), before)

    def test_merged_pr_summary_not_in_mainline_stays_blocked(self):
        self.write('HANDOVER.md', """# Handover

## Current work: PR #45

PR #45 review-trigger implementation is in progress.
""")
        pr = dict(number=45, title='review trigger', state='MERGED', url='https://github.com/fixture/project/pull/45',
                  headRefName='feature/review-trigger', headRefOid=self.commit, headRepository=None,
                  baseRefName='main', mergedAt='2026-12-05T00:00:00Z', updatedAt=None,
                  mergeCommit={'oid': 'a' * 40})
        with patch.object(progress, '_pull_requests', return_value=dict(requested=True, status='AVAILABLE',
               repository='fixture/project', items=[pr], message='fixture', truncated=False)):
            recovered = progress.recover(str(self.root), remote=True)
        consistency = recovered['handover']['consistency']
        self.assertEqual(consistency['status'], 'DISCREPANCIES_NEED_REVIEW')
        self.assertEqual(consistency['conflicts'][0]['kind'], 'CURRENT_SUMMARY_PR_MERGE_NOT_IN_MAINLINE')
        self.assertEqual(consistency['conflicts'][0]['formal_acceptance'], 'UNKNOWN_NOT_INFERRED')
        self.assertFalse(recovered['ready_to_resume'])

    def test_current_summary_older_than_unmentioned_mainline_merge_is_reported(self):
        self.write('HANDOVER.md', """# Handover

## 当前状态

Work is complete; next task is ready to be selected.
""")
        checkpoint = self.make_commit('save current handover', 'HANDOVER.md')
        self.write('src/app.py', 'value = 2\n')
        merge_commit = self.make_commit('integrate next authorized PR')
        pr = dict(number=46, title='another completed batch', state='MERGED',
                  url='https://github.com/fixture/project/pull/46', headRefName='feature/next',
                  headRefOid=merge_commit, headRepository=None, baseRefName='main',
                  mergedAt='2026-12-05T00:00:00Z', updatedAt=None, mergeCommit={'oid': merge_commit})
        with patch.object(progress, '_pull_requests', return_value=dict(requested=True, status='AVAILABLE',
               repository='fixture/project', items=[pr], message='fixture', truncated=False)):
            recovered = progress.recover(str(self.root), remote=True)
        consistency = recovered['handover']['consistency']
        self.assertEqual(recovered['handover']['latest']['section'], '当前状态')
        self.assertEqual(consistency['status'], 'STALE_CURRENT_SUMMARY_RECONCILED')
        finding, = consistency['stale_current_summaries']
        self.assertEqual((finding['checkpoint_commit'], finding['number'], finding['merge_sha']),
                         (checkpoint, 46, merge_commit))
        self.assertEqual(finding['formal_acceptance'], 'UNKNOWN_NOT_INFERRED')
        self.assertFalse(any('缺' in item for item in consistency['conflicts']))

    def test_squash_merged_pr_number_in_pending_summary_is_reconciled(self):
        self.git('switch', '-c', 'feature/pending-summary')
        self.write('HANDOVER.md', """# Handover

## Current task: P0 recovery

PR #51: 待评审与合并。产品验收保持未知。
""")
        self.write('src/change.py', 'changed = True\n')
        self.make_commit('prepare implementation and pending handover', 'HANDOVER.md', 'src/change.py')
        self.git('switch', 'main')
        self.git('merge', '--squash', 'feature/pending-summary')
        merge_commit = self.make_commit('squash merge recovery PR', 'HANDOVER.md', 'src/change.py')
        pr = dict(number=51, title='recovery', state='MERGED', url='https://github.com/fixture/project/pull/51',
                  headRefName='feature/pending-summary', headRefOid=merge_commit, headRepository=None,
                  baseRefName='main', mergedAt='2026-12-05T00:00:00Z', updatedAt=None,
                  mergeCommit={'oid': merge_commit})
        with patch.object(progress, '_pull_requests', return_value=dict(requested=True, status='AVAILABLE',
               repository='fixture/project', items=[pr], message='fixture', truncated=False)):
            recovered = progress.recover(str(self.root), remote=True, pr_numbers=(51,))
        consistency = recovered['handover']['consistency']
        self.assertEqual(consistency['status'], 'STALE_CURRENT_SUMMARY_RECONCILED')
        finding, = consistency['stale_current_summaries']
        self.assertEqual((finding['kind'], finding['number'], finding['merge_sha']),
                         ('CURRENT_SUMMARY_PR_ALREADY_MERGED', 51, merge_commit))
        self.assertEqual(finding['formal_acceptance'], 'UNKNOWN_NOT_INFERRED')
        self.assertEqual(recovered['formal_acceptance']['status'], 'UNKNOWN_NOT_INFERRED')

    def test_pending_different_pr_is_not_attributed_to_merged_pr(self):
        self.write('HANDOVER.md', """# Handover

## Current task: follow-up

PR #50 已合并。当前 PR #51 待评审。
""")
        pr = dict(number=50, title='previous work', state='MERGED',
                  url='https://github.com/fixture/project/pull/50', headRefName='feature/previous',
                  headRefOid=self.commit, headRepository=None, baseRefName='main',
                  mergedAt='2026-12-05T00:00:00Z', updatedAt=None, mergeCommit={'oid': self.commit})
        with patch.object(progress, '_pull_requests', return_value=dict(requested=True, status='AVAILABLE',
               repository='fixture/project', items=[pr], message='fixture', truncated=False)):
            recovered = progress.recover(str(self.root), remote=True, pr_numbers=(50,))
        consistency = recovered['handover']['consistency']
        self.assertEqual(consistency['stale_current_summaries'], [])

    def test_ambiguous_same_day_handover_requires_revalidation(self):
        self.initialize()
        self.record(self.snapshot())
        self.write('HANDOVER.md', '# 2026-12-02 first\n\na\n## 2026-12-02 second\n\nb\n')
        result = progress.recover(str(self.root))
        self.assertIsNone(result['handover']['latest'])
        self.assertEqual(result['handover']['consistency']['status'], 'CURRENT_RECORD_UNKNOWN')
        self.assertFalse(result['ready_to_resume'])

    def test_stale_same_name_merged_pr_does_not_mark_new_head_merged(self):
        self.git('switch', '-c', 'feature/reused')
        self.write('src/first.py', 'first = True\n')
        old_head = self.make_commit('first feature commit', 'src/first.py')
        self.write('src/second.py', 'second = True\n')
        new_head = self.make_commit('later feature commit', 'src/second.py')
        self.git('switch', 'main')
        pr = dict(number=12, title='old feature', state='MERGED', url='https://github.com/fixture/project/pull/12',
                  headRefName='feature/reused', headRefOid=old_head, headRepository=None, baseRefName='main',
                  mergedAt='2026-12-01T00:00:00Z', updatedAt=None)
        with patch.object(progress, '_pull_requests', return_value=dict(requested=True, status='AVAILABLE',
               repository='fixture/project', items=[pr], message='fixture', truncated=False)):
            recovered = progress.recover(str(self.root), remote=True)
        branch = next(item for item in recovered['mainline_integration']['branches'] if item['name'] == 'feature/reused')
        self.assertEqual(branch['commit'], new_head)
        self.assertEqual(branch['integration_state'], 'RELATED_PR_HEAD_DIFFERS')
        self.assertIn('feature/reused', recovered['actual_development']['candidate_branches'])

    def test_pr_merged_into_other_target_is_not_mainline_integration(self):
        self.git('switch', '-c', 'feature/release-only')
        self.write('src/release.py', 'release = True\n')
        head = self.make_commit('release-only change', 'src/release.py')
        self.git('switch', 'main')
        pr = dict(number=13, title='release target', state='MERGED', url='https://github.com/fixture/project/pull/13',
                  headRefName='feature/release-only', headRefOid=head, headRepository=None, baseRefName='release',
                  mergedAt='2026-12-01T00:00:00Z', updatedAt=None)
        with patch.object(progress, '_pull_requests', return_value=dict(requested=True, status='AVAILABLE',
               repository='fixture/project', items=[pr], message='fixture', truncated=False)):
            recovered = progress.recover(str(self.root), remote=True)
        branch = next(item for item in recovered['mainline_integration']['branches'] if item['name'] == 'feature/release-only')
        self.assertEqual(branch['integration_state'], 'PR_TARGET_NOT_KNOWN_MAINLINE')
        self.assertIn('feature/release-only', recovered['actual_development']['candidate_branches'])

    def test_historical_archive_is_read_only_and_binds_only_declared_sources(self):
        actual = self.commit
        test_log = '100% tests passed, 0 tests failed out of 2\n'
        report = f'# Archived results\n\nTested commit: `{actual}`\n'
        self.write('archive/debug-ctest.log', test_log)
        self.write('archive/result.md', report)
        self.write('archive/mismatched.json', json.dumps({'tested_commit': actual}))
        self.write('archive/unresolved.json', json.dumps({'tested_commit': 'a' * 40}))
        self.write('archive/invalid.json', json.dumps({'tested_commit': 'not a SHA'}))
        self.write('archive/input.json', json.dumps({'commit': actual, 'stdout': 'inline output\n', 'stderr': ''}))
        self.write('archive/metadata.json', json.dumps({
            'tested_commit': actual, 'task_ids': ['TASK-1'], 'stdout': 'debug-ctest.log',
            'stderr': 'missing-ctest.log', 'exit_code': 0,
        }))
        self.write('archive/SHA256SUMS', ''.join(
            hashlib.sha256(data.encode()).hexdigest() + '  ' + path + '\n'
            for data, path in ((test_log, 'debug-ctest.log'), (report, 'result.md'), ('wrong', 'mismatched.json'))
        ))
        archive_sha = self.make_commit('archive historical results', 'archive')
        self.write('archive/debug-ctest.log', 'changed working copy')
        before = self.filesystem()
        args = dict(evidence_paths=('archive', 'archive', 'missing'))
        result = progress.recover(self.root, **args)['historical_evidence']
        self.assertEqual(result, progress.recover(self.root, **args)['historical_evidence'])
        self.assertEqual(self.filesystem(), before)
        entries = {item['path']: item for item in result['entries']}
        log = entries['archive/debug-ctest.log']
        self.assertEqual(log['status'], 'LINKED')
        self.assertEqual(log['task_ids'], ['TASK-1'])
        self.assertEqual(log['archive_sha'], archive_sha)
        self.assertEqual(log['tested_commits'][0]['sha'], actual)
        self.assertEqual(log['recorded_observations'], [{'failed': 0, 'total': 2}])
        self.assertEqual(entries['archive/result.md']['format'], 'REPORT')
        self.assertEqual(entries['archive/result.md']['status'], 'LINKED')
        self.assertEqual(entries['archive/mismatched.json']['status'], 'CONFLICT')
        self.assertEqual(entries['archive/unresolved.json']['tested_commits'][0]['status'], 'UNKNOWN')
        self.assertEqual(entries['archive/metadata.json']['digest_status'], 'UNKNOWN')
        self.assertEqual(entries['archive/input.json']['tested_commits'], [])
        self.assertEqual({i['kind'] for i in result['issues']},
                         {'EVIDENCE_PATH_UNAVAILABLE', 'REFERENCED_EVIDENCE_UNAVAILABLE', 'INVALID_TESTED_SHA'})
        self.assertEqual(result['current_run'], 'NOT_RUN')
        self.assertEqual(result['formal_acceptance'], 'UNKNOWN_NOT_INFERRED')

    def test_handover_base_is_not_pr_head_and_historical_implementation_is_valid(self):
        base = self.commit
        implementation, old_head, current_head, merge = ('a' * 40, 'b' * 40, 'c' * 40, 'd' * 40)
        self.write('HANDOVER.md', f"""# Current handover
Branch feature/actual based on main / origin/main `{base}`
Branch feature/actual implementation_sha: `{implementation}`, implementation_sha: `{old_head}`
Branch feature/actual PR #22 pr_head_sha: `{old_head}`
Branch feature/actual merge_sha: `{merge}`
""")
        pr = dict(number=22, headRefName='feature/actual', headRefOid=current_head,
                  mergeCommit={'oid': merge}, state='MERGED', baseRefName='main')
        other = dict(pr, number=23, headRefOid=old_head)
        history = {22: dict(status='AVAILABLE', commit_shas=[implementation, old_head, current_head])}
        with patch.object(progress, '_pull_requests', return_value=dict(requested=True, status='AVAILABLE', items=[pr, other])), \
             patch.object(progress, '_pr_history', return_value=history):
            result = progress.recover(self.root, remote=True, pr_numbers=(22,))
        consistency = result['handover']['consistency']
        roles = [(item['role'], item['value']) for item in consistency['references'] if item['kind'] == 'commit']
        self.assertIn(('base_sha', base), roles)
        self.assertIn(('implementation_sha', implementation), roles)
        self.assertIn(('implementation_sha', old_head), roles)
        self.assertIn(('pr_head_sha', old_head), roles)
        self.assertIn(('merge_sha', merge), roles)
        head_conflicts = [item['value']['commit'] for item in consistency['conflicts']
                          if item['kind'] == 'HANDOVER_SHA_DIFFERS_FROM_KNOWN_PR_HEAD']
        self.assertEqual(head_conflicts, [old_head])
        self.assertNotIn(implementation, [item['value'] for item in consistency['conflicts']])
        self.assertNotIn(merge, [item['value'] for item in consistency['conflicts']])

    def test_explicit_pr_cannot_borrow_same_named_local_branch_tip(self):
        actual, pr_head = self.commit, 'b' * 40
        self.git('branch', 'feature/reused')
        self.write('HANDOVER.md', f"# Current handover\nBranch feature/reused baseline commit {actual}\n"
                   f"Branch feature/reused PR #22 implementation_sha: {actual}\n")
        pr = dict(number=22, headRefName='feature/reused', headRefOid=pr_head)
        history = {22: dict(status='AVAILABLE', commit_shas=[pr_head])}
        with patch.object(progress, '_pull_requests', return_value=dict(requested=True, status='AVAILABLE', items=[pr])), \
             patch.object(progress, '_pr_history', return_value=history):
            result = progress.recover(self.root, remote=True, pr_numbers=(22,))
        consistency = result['handover']['consistency']
        self.assertEqual([r['role'] for r in consistency['references'] if r['kind'] == 'commit'],
                         ['base_sha', 'implementation_sha'])
        self.assertEqual([item['kind'] for item in consistency['conflicts']],
                         ['HANDOVER_SHA_NOT_ON_REFERENCED_BRANCH'])

    def test_pr_history_requires_same_head_and_preserves_multiple_commits(self):
        from subprocess import CompletedProcess

        commits = ['1' * 40, '2' * 40, '3' * 40]
        query = dict(status='AVAILABLE', repository='owner/repo', items=[
            dict(number=22, headRefOid=commits[-1], mergeCommit={'oid': '4' * 40}, state='MERGED'),
        ])
        completed = CompletedProcess([], 0, '\n'.join(commits), '')
        with patch.object(progress.subprocess, 'run', return_value=completed):
            result = progress._pr_history(query, [22])[22]
            self.assertEqual(result['commit_shas'], commits)
            self.assertEqual(result['merge_sha'], '4' * 40)
            query['items'][0]['headRefOid'] = '5' * 40
            changed = progress._pr_history(query, [22])[22]
            self.assertEqual(changed['status'], 'UNKNOWN')
            self.assertEqual(changed['commit_shas'], [])
        query['items'][0]['headRefOid'] = commits[-1]
        transient = CompletedProcess([], 1, '', 'temporarily unavailable')
        with patch.object(progress.subprocess, 'run', side_effect=[transient, completed]) as run:
            self.assertEqual(progress._pr_history(query, [22])[22]['status'], 'AVAILABLE')
            self.assertEqual(run.call_count, 2)

    def test_handover_sha_must_belong_to_referenced_branch(self):
        self.git('switch', '-c', 'feature/stale-reference')
        self.write('src/stale.py', 'stale = True\n')
        stale_commit = self.make_commit('unrelated recorded commit', 'src/stale.py')
        self.git('switch', 'main')
        self.git('switch', '-c', 'feature/current')
        self.write('src/new.py', 'new = True\n')
        self.make_commit('current feature commit', 'src/new.py')
        self.write('HANDOVER.md', f'# Current\n\nBranch feature/current commit {stale_commit}\n')
        recovered = progress.recover(str(self.root))
        conflicts = recovered['handover']['consistency']['conflicts']
        self.assertIn('HANDOVER_SHA_NOT_ON_REFERENCED_BRANCH', [item['kind'] for item in conflicts])

    def test_pr_query_truncation_keeps_integration_unknown(self):
        self.git('switch', '-c', 'feature/possibly-merged')
        self.write('src/change.py', 'changed = True\n')
        self.make_commit('candidate', 'src/change.py')
        self.git('switch', 'main')
        with patch.object(progress, '_pull_requests', return_value=dict(requested=True, status='AVAILABLE',
               repository='fixture/project', items=[], message='truncated fixture', truncated=True)):
            recovered = progress.recover(str(self.root), remote=True)
        branch = next(item for item in recovered['mainline_integration']['branches'] if item['name'] == 'feature/possibly-merged')
        self.assertEqual(branch['integration_state'], 'REMOTE_PR_HISTORY_TRUNCATED_UNKNOWN')

    def test_newer_handover_source_wins_and_both_sources_are_reported(self):
        self.write('.maef/HANDOVER.md', '# 2026-11-30 old checkpoint\n\nold\n')
        self.write('HANDOVER.md', '# 2026-12-01 latest checkpoint\n\nnew\n')
        recovered = progress.recover(str(self.root))
        self.assertEqual(recovered['handover']['latest']['path'], 'HANDOVER.md')
        self.assertEqual(len(recovered['handover']['sources']), 2)

    def test_handover_mismatch_is_unknown_not_absent(self):
        self.write('HANDOVER.md', '# Handover\n\nBranch: `feature/missing-demo`\nCommit: `aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa`\n')
        recovered = progress.recover(str(self.root))
        consistency = recovered['handover']['consistency']
        self.assertEqual(consistency['status'], 'DISCREPANCIES_NEED_REVIEW')
        self.assertTrue(all('Could be' in item['interpretation'] for item in consistency['conflicts']))
        self.assertIn('feature/missing-demo', [item['value'] for item in consistency['conflicts']])

    def test_remote_unavailable_keeps_local_recovery_and_marks_pr_unknown(self):
        with patch.object(progress, '_pull_requests', return_value=dict(requested=True, status='UNAVAILABLE',
               repository='fixture/project', items=[], message='offline')):
            recovered = progress.recover(str(self.root), remote=True)
        self.assertEqual(recovered['remote_sync']['query_status'], 'UNAVAILABLE')
        self.assertTrue(any('unknown' in warning for warning in recovered['warnings']))
        self.assertEqual(recovered['current_head'], self.commit)

    def test_old_test_evidence_and_open_pr_are_distinguished(self):
        old = self.commit
        self.write('src/app.py', 'value = 2\n')
        self.commit = self.make_commit('new implementation')
        self.git('switch', '-c', 'feature/sensor-cli')
        self.initialize()
        data = self.snapshot()
        data['tests']['TEST-1']['commit'] = old
        data['tasks']['TASK-1']['stage'] = 'VERIFYING'
        legacy = dict(schema_version=2, project_id='fixture-project', revision=1, snapshot=data,
                      last_note='legacy test record without execution snapshot', migration_backup_sha256=None)
        progress._write(self.root, legacy)
        pr = dict(number=7, title='sensor demo', state='OPEN', url='https://github.com/fixture/project/pull/7',
                  headRefName='feature/sensor-cli', headRefOid=self.commit, baseRefName='main', mergedAt=None, updatedAt=None)
        with patch.object(progress, '_pull_requests', return_value=dict(requested=True, status='AVAILABLE',
               repository='fixture/project', items=[pr], message='fixture')):
            recovered = progress.recover(str(self.root), remote=True)
        self.assertIn('TEST-1', recovered['unknown_tests'])
        evidence = next(item for item in recovered['test_evidence'] if item['test_id'] == 'TEST-1')
        self.assertEqual(evidence['result'], 'PASS')
        self.assertEqual(evidence['applicability_status'], 'UNKNOWN_NEEDS_REVIEW')
        feature = next(item for item in recovered['mainline_integration']['branches'] if item['name'] == 'feature/sensor-cli')
        self.assertEqual(feature['integration_state'], 'IN_KNOWN_MAINLINE_REF')
        self.assertEqual(feature['pull_requests'][0]['state'], 'OPEN')
        # This worktree contains uncommitted test and ledger changes.
        self.assertIn('feature/sensor-cli', recovered['actual_development']['candidate_branches'])

    def test_merged_feature_is_not_a_development_candidate(self):
        self.git('switch', '-c', 'feature/merged')
        self.write('src/merged.py', 'done = True\n')
        self.make_commit('completed feature', 'src/merged.py')
        self.git('switch', 'main')
        self.git('-c', 'user.name=Progress fixture', '-c', 'user.email=fixture@example.invalid',
                 '-c', 'commit.gpgsign=false', 'merge', '--no-ff', '-m', 'merge feature', 'feature/merged')
        recovered = progress.recover(str(self.root))
        branch = next(item for item in recovered['mainline_integration']['branches'] if item['name'] == 'feature/merged')
        self.assertEqual(branch['integration_state'], 'IN_KNOWN_MAINLINE_REF')
        self.assertNotIn('feature/merged', recovered['actual_development']['candidate_branches'])
        self.assertEqual(recovered['mainline_integration']['commits_since_current_head'][0]['commits_ahead_of_current_head'], 0)

    def test_squash_merged_feature_is_not_a_development_candidate(self):
        self.git('switch', '-c', 'feature/squashed')
        self.write('src/squashed.py', 'squashed = True\n')
        self.make_commit('squashed feature change', 'src/squashed.py')
        self.git('switch', 'main')
        self.git('merge', '--squash', 'feature/squashed')
        self.git('-c', 'user.name=Progress fixture', '-c', 'user.email=fixture@example.invalid',
                 '-c', 'commit.gpgsign=false', 'commit', '-m', 'squash merge feature')
        recovered = progress.recover(str(self.root))
        branch = next(item for item in recovered['mainline_integration']['branches'] if item['name'] == 'feature/squashed')
        self.assertEqual(branch['integration_state'], 'PATCH_EQUIVALENT_TO_KNOWN_MAINLINE')
        self.assertNotIn('feature/squashed', recovered['actual_development']['candidate_branches'])

    def test_metadata_commit_keeps_evidence_but_changed_code_is_stale(self):
        self.initialize(); self.record(self.snapshot())
        self.write('notes.md', 'checkpoint documentation\n')
        self.make_commit('metadata only', 'notes.md', '.maef/progress.json')
        recovered = progress.recover(str(self.root))
        self.assertTrue(recovered['ready_to_resume'], recovered)
        self.write('src/app.py', 'value = 2\n')
        self.make_commit('changed code', 'src/app.py')
        recovered = progress.recover(str(self.root))
        self.assertTrue(recovered['revalidation_required'], recovered)
        self.assertFalse(recovered['ready_to_resume'], recovered)
        self.assertIn('TASK-1', recovered['stale_tasks'])
        self.assertEqual(recovered['task_stages']['TASK-1'], 'DONE')
        self.assertEqual(recovered['task_verification']['TASK-1']['status'], 'STALE')

    def test_allowed_paths_do_not_determine_verification_applicability(self):
        self.initialize()
        data = self.snapshot()
        data['tasks']['TASK-1']['allowed_paths'] = ['src/*']
        data['tasks']['TASK-1']['verification_inputs'] = ['docs/requirements.md']
        self.record(data)
        self.write('src/app.py', 'value = 2\n')
        self.make_commit('write-scope-only source edit', 'src/app.py')
        result = progress.recover(str(self.root))
        self.assertEqual(result['task_verification']['TASK-1']['status'], 'CURRENT')
        self.assertEqual(result['stale_tasks'], [])
        self.assertEqual(result['test_results']['TEST-1'], 'PASS')
        self.assertEqual(next(item for item in result['test_evidence'] if item['test_id'] == 'TEST-1')['applicability_status'], 'CURRENT')
        self.write('docs/requirements.md', 'changed acceptance input\n')
        self.make_commit('change declared requirement input', 'docs/requirements.md')
        self.assertEqual(progress.check(str(self.root))['status'], 'VALID')
        result = progress.recover(str(self.root))
        self.assertEqual(result['task_verification']['TASK-1']['status'], 'STALE')
        self.assertIn('TASK-1', result['stale_tasks'])
        evidence = next(item for item in result['test_evidence'] if item['test_id'] == 'TEST-1')
        self.assertTrue(evidence['matches_implementation'])
        self.assertEqual(evidence['applicability_status'], 'STALE')

    def test_legacy_task_without_verification_inputs_is_unknown_not_stale(self):
        self.initialize()
        data = self.snapshot()
        del data['tasks']['TASK-1']['verification_inputs']
        self.record(data)
        self.write('src/app.py', 'value = 2\n')
        self.make_commit('legacy task input changed', 'src/app.py')
        result = progress.recover(str(self.root))
        self.assertEqual(progress.check(str(self.root))['exit_code'], 0)
        self.assertEqual(result['task_stages']['TASK-1'], 'DONE')
        self.assertEqual(result['test_results']['TEST-1'], 'PASS')
        self.assertEqual(result['task_verification']['TASK-1']['status'], 'UNKNOWN_NEEDS_REVIEW')
        self.assertEqual(result['stale_tasks'], [])
        self.assertEqual(result['unknown_tasks'], ['TASK-1'])
        self.assertEqual(result['stale_tests'], [])
        self.assertEqual(result['unknown_tests'], ['TEST-1'])
        self.assertEqual(next(item for item in result['test_evidence'] if item['test_id'] == 'TEST-1')['evidence_status'], 'REQUIRED_UNKNOWN')
        self.assertFalse(result['ready_to_resume'])

    def test_missing_verification_inputs_is_unknown_without_changes_in_v1(self):
        self.initialize()
        progress._write(self.root, dict(schema_version=1, project_id='fixture-project', revision=0, history=[]))
        data = self.snapshot()
        del data['tasks']['TASK-1']['verification_inputs']
        self.assertEqual(self.record(data)['exit_code'], 0)
        recovered = progress.recover(str(self.root))
        self.assertEqual(recovered['task_verification']['TASK-1']['status'], 'UNKNOWN_NEEDS_REVIEW')
        self.assertEqual(recovered['test_results']['TEST-1'], 'PASS')
        self.assertEqual(recovered['unknown_tests'], ['TEST-1'])
        self.assertFalse(recovered['ready_to_resume'])

    def test_missing_verification_inputs_is_unknown_without_changes_in_v2(self):
        self.initialize()
        data = self.snapshot()
        del data['tasks']['TASK-1']['verification_inputs']
        self.assertEqual(self.record(data)['exit_code'], 0)
        recovered = progress.recover(str(self.root))
        self.assertEqual(recovered['task_verification']['TASK-1']['status'], 'UNKNOWN_NEEDS_REVIEW')
        self.assertEqual(recovered['test_results']['TEST-1'], 'PASS')
        self.assertEqual(recovered['unknown_tests'], ['TEST-1'])
        self.assertFalse(recovered['ready_to_resume'])

    def test_missing_verification_inputs_is_unknown_without_changes_in_v3(self):
        self.initialize_v3()
        progress.project_record(str(self.root), str(self.v3_project_update()), 0, 'Add authorized change')
        task = self.v3_task(stage='VERIFYING')
        del task['verification_inputs']
        progress.task_record(str(self.root), 'TASK-1', str(self.json_input('missing-input-task', task)), 0)
        progress.test_record(str(self.root), 'TEST-1', str(self.json_input('missing-input-test', self.v3_test())))
        task['stage'] = 'DONE'
        task['required_tests'] = ['TEST-1']
        progress.task_record(str(self.root), 'TASK-1', str(self.json_input('missing-input-done', task)), 1)
        recovered = progress.recover(str(self.root))
        self.assertEqual(recovered['task_verification']['TASK-1']['status'], 'UNKNOWN_NEEDS_REVIEW')
        self.assertEqual(recovered['test_results']['TEST-1'], 'PASS')
        self.assertEqual(recovered['unknown_tests'], ['TEST-1'])
        self.assertFalse(recovered['ready_to_resume'])

    def test_verification_revision_prevents_old_pass_reactivation_after_narrowing_and_reversal(self):
        self.initialize()
        data = self.snapshot()
        data['tasks']['TASK-1']['verification_inputs'] = ['docs/**']
        self.record(data)
        original_snapshot = copy.deepcopy(progress._ledger(self.root)['snapshot']['tests']['TEST-1']['evidence_snapshot'])
        self.write('docs/requirements.md', 'changed requirement\n')
        self.make_commit('change original test input', 'docs/requirements.md')

        narrowed = self.snapshot()
        narrowed['tasks']['TASK-1']['verification_inputs'] = ['src/**']
        self.record(narrowed, revision=1)
        revision_after_narrowing = progress._ledger(self.root)['snapshot']['tasks']['TASK-1']['verification_revision']
        evidence = next(item for item in progress.recover(str(self.root))['test_evidence'] if item['test_id'] == 'TEST-1')
        self.assertEqual(evidence['result'], 'PASS')
        self.assertEqual(evidence['applicability_status'], 'STALE')
        restored = self.snapshot()
        restored['tasks']['TASK-1']['verification_inputs'] = ['docs/**']
        self.record(restored, revision=2)
        current_ledger = progress._ledger(self.root)
        self.assertGreater(current_ledger['snapshot']['tasks']['TASK-1']['verification_revision'], revision_after_narrowing)
        self.assertEqual(current_ledger['snapshot']['tests']['TEST-1']['evidence_snapshot'], original_snapshot)
        evidence = next(item for item in progress.recover(str(self.root))['test_evidence'] if item['test_id'] == 'TEST-1')
        self.assertEqual(evidence['result'], 'PASS')
        self.assertEqual(evidence['applicability_status'], 'STALE')

    def test_v3_verification_revision_prevents_old_pass_reactivation_after_narrowing(self):
        self.initialize_v3()
        progress.project_record(str(self.root), str(self.v3_project_update()), 0, 'Add authorized change')
        task = self.v3_task(stage='VERIFYING')
        progress.task_record(str(self.root), 'TASK-1', str(self.json_input('v3-snapshot-task', task)), 0)
        progress.test_record(str(self.root), 'TEST-1', str(self.json_input('v3-snapshot-test', self.v3_test())))
        original_path = self.root / progress.V3_TESTS / 'TEST-1.json'
        original_bytes = original_path.read_bytes()

        self.write('src/app.py', 'value = 2\n')
        self.make_commit('change declared v3 input', 'src/app.py')
        narrowed = self.v3_task(inputs=('docs/**',), stage='VERIFYING')
        progress.task_record(str(self.root), 'TASK-1', str(self.json_input('v3-narrowed-task', narrowed)), 1)
        first = progress.recover(str(self.root))
        self.assertEqual(first['test_results']['TEST-1'], 'PASS')
        self.assertIn('TEST-1', first['stale_tests'])

        restored = self.v3_task(stage='VERIFYING')
        progress.task_record(str(self.root), 'TASK-1', str(self.json_input('v3-restored-task', restored)), 2)
        second = progress.recover(str(self.root))
        self.assertEqual(second['test_results']['TEST-1'], 'PASS')
        self.assertIn('TEST-1', second['stale_tests'])
        self.assertEqual(original_path.read_bytes(), original_bytes)

    def test_transitive_dependency_change_stales_downstream_test_evidence(self):
        self.initialize()
        data = self.snapshot(stage='PLANNED')
        data['tasks']['TASK-1'].update(dependencies=['TASK-2'], required_tests=[])
        data['tasks']['TASK-2'] = dict(
            title='Intermediate task', change_ids=['CHG-1'], dependencies=['TASK-3'],
            allowed_paths=['src/*'], owner='developer', run_id='run-2', stage='PLANNED',
            implementation_commit=self.commit, verification_inputs=['src/**'], required_tests=[])
        data['tasks']['TASK-3'] = dict(
            title='Upstream task', change_ids=['CHG-1'], dependencies=[],
            allowed_paths=['src/*'], owner='developer', run_id='run-3', stage='PLANNED',
            implementation_commit=self.commit, verification_inputs=['src/**'], required_tests=[])
        data['tests']['TEST-1']['task_ids'] = ['TASK-1']
        self.assertEqual(self.record(data)['exit_code'], 0)
        snapshot = progress._ledger(self.root)['snapshot']['tests']['TEST-1']['evidence_snapshot']
        self.assertEqual(set(snapshot['tasks']['TASK-1']['dependencies']), {'TASK-2', 'TASK-3'})

        changed = copy.deepcopy(data)
        changed['tasks']['TASK-1'].update(dependencies=['TASK-2'], required_tests=[])
        changed['tasks']['TASK-2'] = copy.deepcopy(data['tasks']['TASK-2'])
        changed['tasks']['TASK-3'] = copy.deepcopy(data['tasks']['TASK-3'])
        changed['tasks']['TASK-3']['title'] = 'Upstream task revised'
        changed['tests']['TEST-1']['task_ids'] = ['TASK-1']
        self.assertEqual(self.record(changed, revision=1)['exit_code'], 0)
        recovered = progress.recover(str(self.root))
        self.assertEqual(recovered['test_results']['TEST-1'], 'PASS')
        self.assertIn('TEST-1', recovered['stale_tests'])

    def test_dependency_graph_change_keeps_ledger_readable_and_stales_evidence(self):
        self.initialize()
        data = self.snapshot(stage='PLANNED')
        data['tasks']['TASK-1']['required_tests'] = []
        data['tasks']['TASK-1']['dependencies'] = ['TASK-2']
        data['tasks']['TASK-2'] = dict(
            title='Dependency task', change_ids=['CHG-1'], dependencies=[],
            allowed_paths=['src/*'], owner='developer', run_id='run-2', stage='PLANNED',
            implementation_commit=self.commit, verification_inputs=['src/**'], required_tests=[])
        self.assertEqual(self.record(data)['exit_code'], 0)

        changed = copy.deepcopy(data)
        changed['tasks']['TASK-1']['required_tests'] = []
        changed['tasks']['TASK-1']['dependencies'] = []
        changed['tests']['TEST-1']['task_ids'] = ['TASK-1']
        self.assertEqual(self.record(changed, revision=1)['exit_code'], 0)
        self.assertEqual(progress.check(str(self.root))['status'], 'VALID')
        recovered = progress.recover(str(self.root))
        self.assertEqual(recovered['test_results']['TEST-1'], 'PASS')
        self.assertIn('TEST-1', recovered['stale_tests'])

    def test_explicit_empty_verification_inputs_is_distinct_and_usable(self):
        self.initialize()
        data = self.snapshot()
        data['tasks']['TASK-1']['verification_inputs'] = []
        self.assertEqual(self.record(data)['exit_code'], 0)
        ledger = progress._ledger(self.root)
        task = ledger['snapshot']['tasks']['TASK-1']
        evidence_snapshot = ledger['snapshot']['tests']['TEST-1']['evidence_snapshot']
        self.assertEqual(task['verification_inputs'], [])
        self.assertEqual(evidence_snapshot['tasks']['TASK-1']['verification_inputs_state'], 'DECLARED_EMPTY')
        recovered = progress.recover(str(self.root))
        self.assertEqual(recovered['task_verification']['TASK-1']['status'], 'CURRENT')
        self.assertEqual(next(item for item in recovered['test_evidence'] if item['test_id'] == 'TEST-1')['applicability_status'], 'CURRENT')

    def test_v3_explicit_empty_inputs_and_repeat_test_create_distinct_snapshots(self):
        self.initialize_v3()
        progress.project_record(str(self.root), str(self.v3_project_update()), 0, 'Add authorized change')
        task = self.v3_task(inputs=(), stage='VERIFYING')
        progress.task_record(str(self.root), 'TASK-1', str(self.json_input('empty-v3-task', task)), 0)
        first = self.json_input('empty-v3-test-a', self.v3_test())
        progress.test_record(str(self.root), 'TEST-1', str(first))
        first_path = self.root / progress.V3_TESTS / 'TEST-1.json'
        first_bytes = first_path.read_bytes()
        progress.test_record(str(self.root), 'TEST-2', str(self.json_input('empty-v3-test-b', self.v3_test())))
        self.assertEqual(first_path.read_bytes(), first_bytes)
        records = progress._snapshot(self.root, progress._ledger(self.root))['tests']
        self.assertEqual(records['TEST-1']['evidence_snapshot']['tasks']['TASK-1']['verification_inputs_state'],
                         'DECLARED_EMPTY')
        self.assertEqual(records['TEST-2']['evidence_snapshot']['tasks']['TASK-1']['verification_inputs_state'],
                         'DECLARED_EMPTY')
        task['stage'] = 'DONE'
        task['required_tests'] = ['TEST-1', 'TEST-2']
        progress.task_record(str(self.root), 'TASK-1', str(self.json_input('empty-v3-done', task)), 1)
        recovered = progress.recover(str(self.root))
        self.assertEqual(recovered['stale_tests'], [])
        self.assertEqual(recovered['unknown_tests'], [])
        self.assertEqual(recovered['task_verification']['TASK-1']['status'], 'CURRENT')

    def test_v3_descendant_execution_revalidates_parent_task_without_rewriting_history(self):
        self.initialize_v3()
        progress.project_record(str(self.root), str(self.v3_project_update()), 0, 'Add authorized change')
        task = self.v3_task(stage='VERIFYING')
        progress.task_record(str(self.root), 'TASK-1', str(self.json_input('descendant-base-task', task)), 0)
        progress.test_record(str(self.root), 'TEST-BASE',
                             str(self.json_input('descendant-base-test', self.v3_test())))
        task['required_tests'] = ['TEST-BASE']
        progress.task_record(str(self.root), 'TASK-1',
                             str(self.json_input('descendant-required-base-test', task)), 1)
        base_record = (self.root / progress.V3_TESTS / 'TEST-BASE.json').read_bytes()

        self.write('src/app.py', 'value = 2\n')
        descendant = self.make_commit('descendant changes parent verification input', 'src/app.py')
        second_task = self.v3_task(stage='VERIFYING')
        second_task.update(title='Task implemented at the descendant head', implementation_commit=descendant)
        progress.task_record(str(self.root), 'TASK-2',
                             str(self.json_input('descendant-second-task', second_task)), 0)
        rerun = self.v3_test(commit=descendant)
        rerun['task_ids'] = ['TASK-1', 'TASK-2']
        rerun['environment_fingerprint'] = 'a' * 64
        progress.test_record(str(self.root), 'TEST-DESCENDANT',
                             str(self.json_input('descendant-rerun', rerun)))
        task['stage'] = 'DONE'
        task['required_tests'] = ['TEST-DESCENDANT']
        progress.task_record(str(self.root), 'TASK-1',
                             str(self.json_input('descendant-completed-task', task)), 2)
        second_task['required_tests'] = ['TEST-DESCENDANT']
        progress.task_record(str(self.root), 'TASK-2',
                             str(self.json_input('descendant-completed-second-task', second_task)), 1)
        checkpoint = dict(changes={'CHG-1': dict(title='Authorized fixture change', source_ref='request-1',
                                                  status='AUTHORIZED')},
                          checkpoint=dict(coordinator='test', run_id='descendant-run',
                                          head_commit=descendant, current_task='TASK-1',
                                          next_action='Continue after descendant verification', blockers=[]))
        progress.project_record(str(self.root), str(self.json_input('descendant-checkpoint', checkpoint)), 1,
                                'Checkpoint descendant revalidation')

        recovered = progress.recover(str(self.root))
        evidence = {item['test_id']: item for item in recovered['test_evidence']}
        self.assertEqual(evidence['TEST-BASE']['result'], 'PASS')
        self.assertEqual(evidence['TEST-BASE']['evidence_status'], 'SUPERSEDED')
        self.assertEqual(evidence['TEST-DESCENDANT']['applicability_status'], 'CURRENT')
        self.assertFalse(evidence['TEST-DESCENDANT']['matches_implementation'])
        self.assertEqual(evidence['TEST-DESCENDANT']['task_comparisons'][0]['execution_relation'],
                         'DESCENDANT_OF_IMPLEMENTATION')
        self.assertEqual([item['task_id'] for item in evidence['TEST-DESCENDANT']['task_comparisons']],
                         ['TASK-1', 'TASK-2'])
        self.assertEqual(evidence['TEST-DESCENDANT']['task_comparisons'][1]['execution_relation'],
                         'EXACT_IMPLEMENTATION')
        self.assertEqual(evidence['TEST-DESCENDANT']['execution_environment_state'], 'DECLARED')
        self.assertEqual(evidence['TEST-DESCENDANT']['execution_environment_fingerprint'], 'a' * 64)
        self.assertIsNotNone(evidence['TEST-DESCENDANT']['test_definition_sha256'])
        self.assertEqual(recovered['task_recovery']['TASK-1']['input_applicability'],
                         'REVALIDATED_BY_CURRENT_REQUIRED_TESTS')
        self.assertNotIn('TASK-1', recovered['stale_tasks'])
        self.assertTrue(recovered['ready_to_resume'], recovered)
        self.assertEqual((self.root / progress.V3_TESTS / 'TEST-BASE.json').read_bytes(), base_record)

        self.write('src/app.py', 'value = 3\n')
        self.make_commit('change verification input after descendant test', 'src/app.py')
        after_change = progress.recover(str(self.root))
        updated_evidence = next(item for item in after_change['test_evidence']
                                if item['test_id'] == 'TEST-DESCENDANT')
        self.assertEqual(updated_evidence['applicability_status'], 'STALE')
        self.assertIn('TASK-1', after_change['stale_tasks'])

    def test_v3_descendant_execution_requires_task_implementation_ancestry(self):
        self.initialize_v3()
        progress.project_record(str(self.root), str(self.v3_project_update()), 0, 'Add authorized change')
        self.write('src/app.py', 'value = 2\n')
        implementation = self.make_commit('parent implementation commit', 'src/app.py')
        task = self.v3_task(stage='VERIFYING')
        task['implementation_commit'] = implementation
        progress.task_record(str(self.root), 'TASK-1', str(self.json_input('non-descendant-task', task)), 0)
        self.git('checkout', '--detach', self.commit)
        self.write('src/app.py', 'value = 2\n')
        unrelated = self.make_commit('non-descendant test execution', 'src/app.py')
        test = self.v3_test(commit=unrelated)
        with self.assertRaises(MAEFError):
            progress.test_record(str(self.root), 'TEST-NON-DESCENDANT',
                                 str(self.json_input('non-descendant-test', test)))
        self.assertNotEqual(implementation, unrelated)

    def test_verification_inputs_reject_escaping_paths(self):
        self.initialize()
        for inputs in (['../outside/*'], ['/absolute/path'], ['safe/*', '../escape']):
            with self.subTest(inputs=inputs):
                data = self.snapshot()
                data['tasks']['TASK-1']['verification_inputs'] = inputs
                self.reject(data)

    def test_dirty_code_and_untracked_code_are_stale(self):
        self.initialize(); self.record(self.snapshot())
        self.write('src/app.py', 'value = 3\n')
        recovered = progress.recover(str(self.root))
        self.assertTrue(recovered['revalidation_required'], recovered)
        self.assertFalse(recovered['ready_to_resume'], recovered)
        self.write('src/app.py', 'value = 1\n')
        self.write('src/new.py', 'value = 3\n')
        self.assertIn('TASK-1', progress.recover(str(self.root))['stale_tasks'])

    def test_no_checkpoint_is_not_ready_and_recorded_command_is_not_run(self):
        self.initialize()
        data = self.snapshot()
        data['checkpoint'] = None
        marker = self.root / 'MUST-NOT-EXIST'
        data['tests']['TEST-1']['command'] = [sys.executable, '-c', f'open({str(marker)!r},"w").write("bad")']
        self.record(data)
        result = progress.recover(str(self.root))
        self.assertFalse(result['ready_to_resume'], result)
        self.assertFalse(marker.exists())

    def test_evidence_path_escape_and_symlink_rejected(self):
        self.initialize()
        outside = Path(self.tmp.name)/'outside.stdout'; outside.write_text('outside\n')
        data = self.snapshot()
        data['tests']['TEST-1']['artifact'] = {'path':'../outside.stdout','sha256':hashlib.sha256(outside.read_bytes()).hexdigest()}
        self.reject(data)
        link = self.root/'quality/link.stdout'; link.symlink_to(self.root/'quality/test.stdout')
        data = self.snapshot(); data['tests']['TEST-1']['artifact']['path'] = 'quality/link.stdout'
        self.reject(data)

    def test_fake_commit_and_empty_note_rejected_without_write(self):
        self.initialize()
        data = self.snapshot(); data['tests']['TEST-1']['commit'] = 'f'*40
        self.reject(data)
        before = self.ledger.read_bytes()
        with self.assertRaises(MAEFError): self.record(self.snapshot(), note=' ')
        self.assertEqual(self.ledger.read_bytes(), before)


    def test_invalid_snapshot_types_and_done_requirements_rejected(self):
        self.initialize()
        cases = []
        data = self.snapshot(); data['tests']['TEST-1']['exit_code'] = True; cases.append(data)
        data = self.snapshot(); data['tests']['TEST-1']['command'] = 'echo invalid'; cases.append(data)
        data = self.snapshot(); data['tasks']['TASK-1']['required_tests'] = []; cases.append(data)
        data = self.snapshot(); data['tasks']['TASK-1']['allowed_paths'] = ['../outside/*']; cases.append(data)
        data = self.snapshot(); data['tasks']['TASK-1']['dependencies'] = ['TASK-1','TASK-1']; cases.append(data)
        data = self.snapshot(); data['checkpoint']['head_commit'] = 'f'*40; cases.append(data)
        for data in cases:
            with self.subTest(snapshot=data): self.reject(data)

    def test_malformed_ledger_is_not_silently_reinitialized(self):
        self.initialize(); self.record(self.snapshot())
        self.ledger.write_text('{broken json')
        before = self.ledger.read_bytes()
        self.assertEqual(progress.check(str(self.root))['exit_code'], 2)
        recovered = progress.recover(str(self.root))
        self.assertEqual(recovered['exit_code'], 2)
        self.assertFalse(recovered['ready_to_resume'])
        self.assertEqual(self.ledger.read_bytes(), before)


    def test_competing_cli_records_with_same_revision_do_not_lose_current_state(self):
        self.initialize()
        self.input.write_text(json.dumps(self.snapshot()))
        env = dict(os.environ, PYTHONPATH=str(SOURCE), PYTHONDONTWRITEBYTECODE='1')
        command = [sys.executable, '-m', 'maef', 'progress', 'record', '--project', str(self.root),
                   '--input', str(self.input), '--expected-revision', '0', '--note']
        processes = [subprocess.Popen(command + [note], env=env, text=True,
                                      stdout=subprocess.PIPE, stderr=subprocess.PIPE)
                     for note in ['coordinator attempt A', 'coordinator attempt B']]
        outputs = []
        try:
            for p in processes:
                stdout, stderr = p.communicate(timeout=15)
                outputs.append((p.returncode, stdout, stderr))
        finally:
            for p in processes:
                if p.poll() is None:
                    p.kill(); p.communicate()
        self.assertEqual(sorted(x[0] for x in outputs), [0, 2], outputs)
        ledger = json.loads(self.ledger.read_text())
        self.assertEqual(ledger['revision'], 1)
        self.assertEqual(ledger['schema_version'], 2)
        self.assertEqual(ledger['snapshot']['tasks']['TASK-1']['stage'], 'DONE')
        self.assertEqual(progress.check(str(self.root))['exit_code'], 0)


    def test_schema_v1_is_readable_and_remains_v1_when_recorded(self):
        self.initialize(); self.record(self.snapshot())
        ledger = json.loads(self.ledger.read_text())
        v1 = dict(schema_version=1, project_id=ledger['project_id'], revision=1,
                  history=[dict(revision=1, note='legacy snapshot', snapshot=ledger['snapshot'])])
        self.ledger.write_text(json.dumps(v1))
        self.assertEqual(progress.check(str(self.root))['exit_code'], 0)
        self.assertTrue(progress.recover(str(self.root))['ready_to_resume'])
        self.record(ledger['snapshot'], revision=1, note='continue legacy ledger')
        updated = json.loads(self.ledger.read_text())
        self.assertEqual(updated['schema_version'], 1)
        self.assertEqual(len(updated['history']), 2)


    def test_v2_repeated_records_replace_one_current_snapshot_without_history_growth(self):
        self.initialize()
        snapshot = self.snapshot(stage='VERIFYING')
        for revision in range(80):
            snapshot['checkpoint']['next_action'] = f'continue synthetic verification {revision:03d}'
            self.record(snapshot, revision=revision, note=f'current state {revision + 1:03d}')
            if revision == 0:
                size_after_first_record = self.ledger.stat().st_size
        data = json.loads(self.ledger.read_text())
        self.assertEqual(data['schema_version'], 2)
        self.assertEqual(data['revision'], 80)
        self.assertNotIn('history', data)
        self.assertEqual(data['snapshot']['checkpoint']['next_action'], 'continue synthetic verification 079')
        self.assertLessEqual(self.ledger.stat().st_size, size_after_first_record + 4)


    def test_explicit_v1_migration_equivalence_backup_and_exact_rollback(self):
        self.initialize(); self.record(self.snapshot())
        current = json.loads(self.ledger.read_text())
        legacy = dict(schema_version=1, project_id=current['project_id'], revision=current['revision'],
                      history=[dict(revision=1, note='legacy current', snapshot=current['snapshot'])])
        self.ledger.write_text(json.dumps(legacy, ensure_ascii=False, indent=2) + '\n')
        original = self.ledger.read_bytes()
        before_check = progress.check(str(self.root))
        before_recover = progress.recover(str(self.root))
        migrated = progress.migrate(str(self.root), 2, expected_revision=1)
        self.assertEqual(migrated['status'], 'MIGRATED')
        backup = self.root / progress.V1_BACKUP
        self.assertEqual(backup.read_bytes(), original)
        v2 = json.loads(self.ledger.read_text())
        self.assertEqual(v2['schema_version'], 2)
        self.assertEqual(v2['revision'], 1)
        self.assertEqual(v2['snapshot'], legacy['history'][-1]['snapshot'])
        after_check = progress.check(str(self.root))
        after_recover = progress.recover(str(self.root))
        self.assertEqual((after_check['status'], after_check['execution'], after_check['counts']),
                         (before_check['status'], before_check['execution'], before_check['counts']))
        for key in ('status','revision','checkpoint','task_stages','test_results','test_evidence',
                    'stale_tests','stale_tasks','issues','ready_to_resume','revalidation_required',
                    'formal_acceptance'):
            self.assertEqual(after_recover[key], before_recover[key], key)
        rolled_back = progress.rollback(str(self.root))
        self.assertEqual(rolled_back['status'], 'ROLLED_BACK')
        self.assertEqual(self.ledger.read_bytes(), original)
        self.assertEqual(backup.read_bytes(), original)


    def test_migration_preserves_invalid_git_reference_without_promoting_validity(self):
        self.initialize(); self.record(self.snapshot())
        current = json.loads(self.ledger.read_text())
        snapshot = copy.deepcopy(current['snapshot'])
        snapshot['tasks']['TASK-1']['implementation_commit'] = 'f' * 40
        snapshot['checkpoint']['head_commit'] = 'f' * 40
        legacy = dict(schema_version=1, project_id=current['project_id'], revision=1,
                      history=[dict(revision=1, note='legacy invalid ref', snapshot=snapshot)])
        self.ledger.write_text(json.dumps(legacy))
        original = self.ledger.read_bytes()
        before = progress.check(str(self.root))
        migrated = progress.migrate(str(self.root), 2, expected_revision=1)
        after = progress.check(str(self.root))
        self.assertEqual(migrated['source_state_status'], 'INVALID_PRESERVED')
        self.assertEqual(migrated['preserved_issues'], before['issues'])
        self.assertEqual((after['status'], after['exit_code'], after['issues']),
                         (before['status'], before['exit_code'], before['issues']))
        self.assertEqual(progress.rollback(str(self.root))['status'], 'ROLLED_BACK')
        self.assertEqual(self.ledger.read_bytes(), original)


    def test_cli_exposes_explicit_migrate_and_rollback(self):
        self.initialize(); self.record(self.snapshot())
        current = json.loads(self.ledger.read_text())
        legacy = dict(schema_version=1, project_id=current['project_id'], revision=1,
                      history=[dict(revision=1, note='legacy', snapshot=current['snapshot'])])
        self.ledger.write_text(json.dumps(legacy))
        env = dict(os.environ, PYTHONPATH=str(SOURCE), PYTHONDONTWRITEBYTECODE='1')
        migrate = subprocess.run([sys.executable, '-m', 'maef', 'progress', 'migrate', '--project', str(self.root),
                                  '--to', '2', '--expected-revision', '1'], env=env, text=True,
                                 capture_output=True, timeout=15)
        self.assertEqual(migrate.returncode, 0, (migrate.stdout, migrate.stderr))
        self.assertEqual(json.loads(migrate.stdout)['status'], 'MIGRATED')
        rollback = subprocess.run([sys.executable, '-m', 'maef', 'progress', 'rollback', '--project', str(self.root)],
                                  env=env, text=True, capture_output=True, timeout=15)
        self.assertEqual(rollback.returncode, 0, (rollback.stdout, rollback.stderr))
        self.assertEqual(json.loads(rollback.stdout)['status'], 'ROLLED_BACK')


    def test_migration_refuses_stale_revision_and_rollback_after_new_record(self):
        self.initialize(); self.record(self.snapshot())
        ledger = json.loads(self.ledger.read_text())
        legacy = dict(schema_version=1, project_id=ledger['project_id'], revision=1,
                      history=[dict(revision=1, note='legacy current', snapshot=ledger['snapshot'])])
        self.ledger.write_text(json.dumps(legacy))
        original = self.ledger.read_bytes()
        with self.assertRaises(MAEFError): progress.migrate(str(self.root), 2, expected_revision=0)
        self.assertEqual(self.ledger.read_bytes(), original)
        self.assertFalse((self.root / progress.V1_BACKUP).exists())
        progress.migrate(str(self.root), 2, expected_revision=1)
        self.record(ledger['snapshot'], revision=1, note='post migration record')
        before = self.ledger.read_bytes()
        with self.assertRaises(MAEFError): progress.rollback(str(self.root))
        self.assertEqual(self.ledger.read_bytes(), before)
        self.assertEqual(progress.check(str(self.root))['revision'], 2)


    def test_rollback_rejects_modified_backup(self):
        self.initialize(); self.record(self.snapshot())
        ledger = json.loads(self.ledger.read_text())
        legacy = dict(schema_version=1, project_id=ledger['project_id'], revision=1,
                      history=[dict(revision=1, note='legacy current', snapshot=ledger['snapshot'])])
        self.ledger.write_text(json.dumps(legacy))
        progress.migrate(str(self.root), 2, expected_revision=1)
        backup = self.root / progress.V1_BACKUP
        tampered = json.loads(backup.read_text())
        tampered['history'][0]['note'] = 'altered historical note'
        backup.write_text(json.dumps(tampered))
        before = self.ledger.read_bytes()
        with self.assertRaises(MAEFError): progress.rollback(str(self.root))
        self.assertEqual(self.ledger.read_bytes(), before)


    def test_migration_replace_interruption_keeps_v1_and_retry_uses_original_backup(self):
        self.initialize(); self.record(self.snapshot())
        ledger = json.loads(self.ledger.read_text())
        legacy = dict(schema_version=1, project_id=ledger['project_id'], revision=1,
                      history=[dict(revision=1, note='legacy current', snapshot=ledger['snapshot'])])
        self.ledger.write_text(json.dumps(legacy))
        original = self.ledger.read_bytes()
        with patch.object(progress.os, 'replace', side_effect=OSError('injected migration replace failure')):
            with self.assertRaises(MAEFError): progress.migrate(str(self.root), 2, expected_revision=1)
        self.assertEqual(self.ledger.read_bytes(), original)
        self.assertEqual((self.root / progress.V1_BACKUP).read_bytes(), original)
        self.assertEqual(progress._ledger(self.root)['schema_version'], 1)
        self.assertEqual(list(self.ledger.parent.glob('.progress-*')), [])
        self.assertEqual(progress.migrate(str(self.root), 2, expected_revision=1)['status'], 'MIGRATED')


    def test_historical_failure_is_retained_and_marked_superseded_by_current_pass(self):
        self.initialize()
        failed = self.snapshot(stage='VERIFYING', result='FAIL')
        self.record(failed)
        current = copy.deepcopy(failed)
        current['tests']['TEST-1']['result'] = 'PASS'
        current['tests']['TEST-1']['exit_code'] = 0
        # A failed record is immutable, so a new current test is needed to supersede it.
        current['tests']['TEST-1'] = copy.deepcopy(failed['tests']['TEST-1'])
        current['tests']['TEST-2'] = copy.deepcopy(failed['tests']['TEST-1'])
        current['tests']['TEST-2'].update(result='PASS', exit_code=0)
        current['tasks']['TASK-1']['required_tests'] = ['TEST-2']
        self.record(current, revision=1)
        recovered = progress.recover(str(self.root))
        old = next(item for item in recovered['test_evidence'] if item['test_id'] == 'TEST-1')
        self.assertEqual(old['evidence_status'], 'SUPERSEDED')
        self.assertEqual(old['result'], 'FAIL')
        self.assertNotIn('TEST-1', recovered['stale_tests'])
        self.assertEqual(next(item for item in recovered['test_evidence'] if item['test_id']=='TEST-2')['evidence_status'],
                         'REQUIRED_CURRENT')


    def test_unreplaced_historical_failure_remains_a_recovery_blocker(self):
        self.initialize()
        failed = self.snapshot(stage='VERIFYING', result='FAIL')
        self.record(failed)
        current = copy.deepcopy(failed)
        current['tasks']['TASK-1']['required_tests'] = []
        self.write('src/app.py', 'value = 2\n')
        new_commit = self.make_commit('new implementation without replacement test')
        current['tasks']['TASK-1']['implementation_commit'] = new_commit
        current['checkpoint']['head_commit'] = new_commit
        self.record(current, revision=1, note='unresolved failure retained')
        recovered = progress.recover(str(self.root))
        evidence = next(item for item in recovered['test_evidence'] if item['test_id'] == 'TEST-1')
        self.assertEqual(evidence['result'], 'FAIL')
        self.assertEqual(evidence['evidence_status'], 'HISTORICAL_STALE')
        self.assertIn('TEST-1', recovered['stale_tests'])
        self.assertFalse(recovered['ready_to_resume'])


    def test_ledger_metadata_commit_is_ignored_even_with_broad_scope(self):
        self.commit = self.make_commit('baseline with evidence', 'quality/test.stdout')
        self.initialize()
        data = self.snapshot()
        data['tasks']['TASK-1']['allowed_paths'] = ['*']
        self.record(data)
        self.make_commit('persist progress checkpoint', '.maef/progress.json')
        recovered = progress.recover(str(self.root))
        self.assertTrue(recovered['ready_to_resume'], recovered)
        self.assertFalse(recovered['revalidation_required'], recovered)
        self.assertEqual(recovered['stale_tasks'], [])


    def test_looping_project_path_has_explicit_error_recovery(self):
        loop = Path(self.tmp.name) / 'loop-project'
        loop.symlink_to(loop.name)
        for operation in [progress.check, progress.recover]:
            with self.subTest(operation=operation.__name__):
                result = operation(str(loop))
                self.assertEqual(result['exit_code'], 2)
                self.assertFalse(result['ready_to_resume'])
                self.assertTrue(result['revalidation_required'])
        env = dict(os.environ, PYTHONPATH=str(SOURCE), PYTHONDONTWRITEBYTECODE='1')
        for name in ['check', 'recover']:
            with self.subTest(cli=name):
                proc = subprocess.run([sys.executable, '-m', 'maef', 'progress', name, '--project', str(loop)],
                                      env=env, text=True, capture_output=True, timeout=15)
                self.assertEqual(proc.returncode, 2, (proc.stdout, proc.stderr))
                self.assertNotIn('Traceback', proc.stderr)
                self.assertFalse(json.loads(proc.stdout)['ready_to_resume'])

    def test_failed_atomic_replace_preserves_previous_revision(self):
        self.initialize(); self.record(self.snapshot())
        before = self.ledger.read_bytes()
        with patch.object(progress.os, 'replace', side_effect=OSError('injected replace failure')):
            with self.assertRaises(MAEFError): self.record(self.snapshot(), revision=1)
        self.assertEqual(self.ledger.read_bytes(), before)
        self.assertEqual(list(self.ledger.parent.glob('.progress-*')), [])
        self.assertEqual(progress.check(str(self.root))['exit_code'], 0)

    def test_v3_task_revisions_are_independent_and_stale_revision_cannot_overwrite(self):
        self.initialize_v3()
        project_update = self.v3_project_update()
        self.assertEqual(progress.project_record(str(self.root), str(project_update), 0, 'Add authorized change')['project_revision'], 1)
        task_a = self.json_input('task-a', self.v3_task())
        task_b = self.json_input('task-b', self.v3_task(inputs=('docs/**',)))
        progress.task_record(str(self.root), 'TASK-A', str(task_a), 0)
        progress.task_record(str(self.root), 'TASK-B', str(task_b), 0)
        checked = progress.check(str(self.root))
        self.assertEqual(checked['schema_version'], 3)
        self.assertEqual(checked['revision'], 1, 'Task writes do not advance the project revision')
        self.assertEqual(checked['task_revisions'], {'TASK-A': 1, 'TASK-B': 1})
        before = self.filesystem()
        with self.assertRaises(MAEFError):
            progress.task_record(str(self.root), 'TASK-A', str(task_a), 0)
        self.assertEqual(self.filesystem(), before)
        self.assertEqual(progress.check(str(self.root))['task_revisions'], {'TASK-A': 1, 'TASK-B': 1})

    def test_v3_task_update_cannot_invalidate_done_dependent(self):
        self.initialize_v3()
        project_update = self.v3_project_update()
        progress.project_record(str(self.root), str(project_update), 0, 'Add authorized change')
        parent = self.json_input('parent-initial', self.v3_task(stage='IN_PROGRESS'))
        progress.task_record(str(self.root), 'TASK-A', str(parent), 0)
        parent_test = self.json_input('parent-test', self.v3_test(('TASK-A',)))
        progress.test_record(str(self.root), 'TEST-A', str(parent_test))
        parent_done = self.v3_task(stage='DONE', required_tests=('TEST-A',))
        progress.task_record(str(self.root), 'TASK-A', str(self.json_input('parent-done', parent_done)), 1)

        child = self.v3_task(stage='PLANNED')
        child['dependencies'] = ['TASK-A']
        progress.task_record(str(self.root), 'TASK-B', str(self.json_input('child-initial', child)), 0)
        child_test = self.json_input('child-test', self.v3_test(('TASK-B',)))
        progress.test_record(str(self.root), 'TEST-B', str(child_test))
        child_done = self.v3_task(stage='DONE', required_tests=('TEST-B',))
        child_done['dependencies'] = ['TASK-A']
        progress.task_record(str(self.root), 'TASK-B', str(self.json_input('child-done', child_done)), 1)
        self.assertEqual(progress.check(str(self.root))['status'], 'VALID')

        parent_path = self.root / progress.V3_TASKS / 'TASK-A.json'
        before = parent_path.read_bytes()
        parent_blocked = self.v3_task(stage='BLOCKED', required_tests=('TEST-A',))
        with self.assertRaises(MAEFError):
            progress.task_record(str(self.root), 'TASK-A',
                                 str(self.json_input('parent-blocked', parent_blocked)), 2)
        self.assertEqual(parent_path.read_bytes(), before)
        self.assertEqual(progress.check(str(self.root))['status'], 'VALID')

    def test_v3_cli_initialization_and_task_file_update_are_atomic(self):
        env = dict(os.environ, PYTHONPATH=str(SOURCE), PYTHONDONTWRITEBYTECODE='1')
        init = subprocess.run([sys.executable, '-m', 'maef', 'progress', 'init', '--project', str(self.root),
                               '--project-id', 'fixture-project', '--schema-version', '3'],
                              env=env, text=True, capture_output=True, timeout=15)
        self.assertEqual(init.returncode, 0, (init.stdout, init.stderr))
        project_update = self.v3_project_update()
        progress.project_record(str(self.root), str(project_update), 0, 'Add authorized change')
        initial = self.json_input('atomic-task', self.v3_task())
        progress.task_record(str(self.root), 'TASK-1', str(initial), 0)
        task_path = self.root / progress.V3_TASKS / 'TASK-1.json'
        before = task_path.read_bytes()
        updated = self.v3_task()
        updated['title'] = 'Updated task title'
        update_input = self.json_input('atomic-task-update', updated)
        with patch.object(progress.os, 'replace', side_effect=OSError('injected task replace interruption')):
            with self.assertRaises(MAEFError):
                progress.task_record(str(self.root), 'TASK-1', str(update_input), 1)
        self.assertEqual(task_path.read_bytes(), before)
        self.assertEqual(progress.check(str(self.root))['task_revisions'], {'TASK-1': 1})

    def test_cli_init_defaults_to_v3_and_explicit_v2_is_unchanged(self):
        env = dict(os.environ, PYTHONPATH=str(SOURCE), PYTHONDONTWRITEBYTECODE='1')
        default_root = Path(self.tmp.name) / 'cli-default-v3'
        default_root.mkdir()
        subprocess.run(['git', '-C', str(default_root), 'init', '-b', 'main'], check=True,
                       capture_output=True, text=True)
        default = subprocess.run([sys.executable, '-m', 'maef', 'progress', 'init',
                                  '--project', str(default_root), '--project-id', 'default-project'],
                                 env=env, text=True, capture_output=True, timeout=15)
        self.assertEqual(default.returncode, 0, (default.stdout, default.stderr))
        self.assertEqual(json.loads(default.stdout)['schema_version'], 3)
        self.assertEqual(json.loads((default_root / '.maef/progress.json').read_text())['schema_version'], 3)

        v2_root = Path(self.tmp.name) / 'cli-explicit-v2'
        v2_root.mkdir()
        subprocess.run(['git', '-C', str(v2_root), 'init', '-b', 'main'], check=True,
                       capture_output=True, text=True)
        explicit = subprocess.run([sys.executable, '-m', 'maef', 'progress', 'init',
                                   '--project', str(v2_root), '--project-id', 'v2-project',
                                   '--schema-version', '2'],
                                  env=env, text=True, capture_output=True, timeout=15)
        self.assertEqual(explicit.returncode, 0, (explicit.stdout, explicit.stderr))
        self.assertEqual(json.loads(explicit.stdout)['schema_version'], 2)
        self.assertEqual(json.loads((v2_root / '.maef/progress.json').read_text())['schema_version'], 2)

    def test_v3_interrupted_test_creation_resumes_only_matching_immutable_record(self):
        self.initialize_v3()
        project_update = self.v3_project_update()
        progress.project_record(str(self.root), str(project_update), 0, 'Add authorized change')
        task = self.json_input('test-owner-task', self.v3_task())
        progress.task_record(str(self.root), 'TASK-1', str(task), 0)
        test = self.json_input('interrupted-test', self.v3_test())
        atomic_write = progress._atomic_write
        calls = 0

        def fail_after_test_identity(*args, **kwargs):
            nonlocal calls
            calls += 1
            if calls == 2:
                raise OSError('injected interruption after test identity write')
            return atomic_write(*args, **kwargs)

        with patch.object(progress, '_atomic_write', side_effect=fail_after_test_identity):
            with self.assertRaises(MAEFError):
                progress.test_record(str(self.root), 'TEST-1', str(test))
        changed = copy.deepcopy(self.v3_test())
        changed['command'] = [sys.executable, '-m', 'pytest', '-x']
        with self.assertRaises(MAEFError):
            progress.test_record(str(self.root), 'TEST-1', str(self.json_input('different-test', changed)))
        self.assertEqual(progress.test_record(str(self.root), 'TEST-1', str(test))['status'],
                         'RECORDED_IMMUTABLE')
        self.assertEqual(progress.check(str(self.root))['counts']['tests'], 1)

    def test_v3_archived_test_run_binds_original_artifact_from_git_snapshot(self):
        self.initialize_v3()
        project_update = self.v3_project_update()
        progress.project_record(str(self.root), str(project_update), 0, 'Add authorized change')
        task = self.json_input('archived-task', self.v3_task(stage='VERIFYING'))
        progress.task_record(str(self.root), 'TASK-1', str(task), 0)
        test = self.json_input('archived-test', self.v3_test())
        progress.test_record(str(self.root), 'TEST-1', str(test))
        archive_commit = self.make_commit('record task-local test evidence', '.maef', 'quality/test.stdout')
        result = progress._recover_archive(self.root, archive_commit, ('quality/test.stdout',), [], {})
        self.assertEqual(result['status'], 'AVAILABLE', result)
        self.assertEqual(result['entries'][0]['path'], 'quality/test.stdout')
        self.assertEqual(result['entries'][0]['digest_status'], 'MATCH')
        self.assertEqual(result['entries'][0]['tested_commits'][0]['sha'], self.commit)
        self.assertEqual(result['entries'][0]['task_ids'], ['TASK-1'])

    def test_v3_test_runs_are_create_only_immutable_files(self):
        self.initialize_v3()
        project_update = self.v3_project_update()
        progress.project_record(str(self.root), str(project_update), 0, 'Add authorized change')
        task = self.json_input('task', self.v3_task())
        progress.task_record(str(self.root), 'TASK-1', str(task), 0)
        run = self.json_input('test', self.v3_test())
        result = progress.test_record(str(self.root), 'TEST-1', str(run))
        self.assertEqual(result['status'], 'RECORDED_IMMUTABLE')
        path = self.root / progress.V3_TESTS / 'TEST-1.json'
        before = path.read_bytes()
        changed = copy.deepcopy(self.v3_test())
        changed['result'], changed['exit_code'] = 'FAIL', 1
        changed_input = self.json_input('changed-test', changed)
        with self.assertRaises(MAEFError):
            progress.test_record(str(self.root), 'TEST-1', str(changed_input))
        self.assertEqual(path.read_bytes(), before)

    def test_v3_first_test_record_recreates_untracked_empty_worktree_directories(self):
        self.commit = self.make_commit('include test artifact', 'src/app.py', 'quality/test.stdout')
        self.initialize_v3()
        progress.project_record(str(self.root), str(self.v3_project_update()), 0, 'Add authorized change')
        task = self.json_input('worktree-task', self.v3_task(stage='IN_PROGRESS'))
        progress.task_record(str(self.root), 'TASK-1', str(task), 0)
        self.make_commit('Persist task before parallel work', '.maef')

        checkout = Path(self.tmp.name) / 'fresh task worktree'
        self.git('worktree', 'add', '--detach', str(checkout), self.git('rev-parse', 'HEAD'))
        self.assertFalse((checkout / progress.V3_TESTS).exists())
        self.assertFalse((checkout / progress.V3_TEST_INDEX).exists())

        recorded = progress.test_record(str(checkout), 'TEST-1',
                                        str(self.json_input('worktree-test', self.v3_test())))
        self.assertEqual(recorded['status'], 'RECORDED_IMMUTABLE')
        self.assertTrue((checkout / progress.V3_TESTS).is_dir())
        self.assertTrue((checkout / progress.V3_TEST_INDEX).is_dir())
        self.assertEqual(progress.check(str(checkout))['status'], 'VALID')

    def test_v3_test_record_does_not_recreate_missing_tracked_test_directories(self):
        self.commit = self.make_commit('include test artifact', 'src/app.py', 'quality/test.stdout')
        self.initialize_v3()
        progress.project_record(str(self.root), str(self.v3_project_update()), 0, 'Add authorized change')
        task = self.json_input('tracked-task', self.v3_task(stage='IN_PROGRESS'))
        progress.task_record(str(self.root), 'TASK-1', str(task), 0)
        progress.test_record(str(self.root), 'TEST-1',
                             str(self.json_input('tracked-test', self.v3_test())))
        self.make_commit('Persist task and test indexes', '.maef')

        checkout = Path(self.tmp.name) / 'damaged test worktree'
        self.git('worktree', 'add', '--detach', str(checkout), self.git('rev-parse', 'HEAD'))
        shutil.rmtree(checkout / progress.V3_TESTS)
        shutil.rmtree(checkout / progress.V3_TEST_INDEX)
        before = {str(path.relative_to(checkout)): path.read_bytes()
                  for path in checkout.rglob('*') if path.is_file() and not path.is_symlink()}

        with self.assertRaisesRegex(MAEFError, 'Tracked test records are missing'):
            progress.test_record(str(checkout), 'TEST-2',
                                 str(self.json_input('new-test', self.v3_test())))

        after = {str(path.relative_to(checkout)): path.read_bytes()
                 for path in checkout.rglob('*') if path.is_file() and not path.is_symlink()}
        self.assertEqual(after, before)
        self.assertFalse((checkout / progress.V3_TESTS).exists())
        self.assertFalse((checkout / progress.V3_TEST_INDEX).exists())

    def test_v3_local_recovery_reports_unrelated_task_clear_without_global_release(self):
        self.initialize_v3()
        project_update = self.v3_project_update()
        progress.project_record(str(self.root), str(project_update), 0, 'Add authorized change')
        for task_id, inputs in (('TASK-A', ('src/**',)), ('TASK-B', ('docs/**',))):
            task = self.json_input(f'{task_id}-initial', self.v3_task(inputs=inputs, stage='VERIFYING'))
            progress.task_record(str(self.root), task_id, str(task), 0)
            test = self.json_input(f'{task_id}-test', self.v3_test((task_id,)))
            progress.test_record(str(self.root), f'TEST-{task_id}', str(test))
            complete = self.json_input(f'{task_id}-complete', self.v3_task(
                inputs=inputs, stage='DONE', required_tests=(f'TEST-{task_id}',)))
            progress.task_record(str(self.root), task_id, str(complete), 1)
        self.write('src/app.py', 'value = 2\n')
        self.make_commit('change source used by only one task')
        result = progress.recover(str(self.root))
        self.assertFalse(result['ready_to_resume'])
        self.assertEqual(result['task_recovery']['TASK-A']['local_status'], 'LOCAL_EVIDENCE_UNRESOLVED')
        self.assertEqual(result['task_recovery']['TASK-B']['local_status'], 'LOCAL_EVIDENCE_CLEAR')
        self.assertEqual(result['task_recovery']['TASK-B']['input_applicability'], 'CURRENT')
        self.assertIn('task_recovery', _progress_recovery_summary(result))

    def test_tasks_exposes_ready_unrelated_work_while_global_recovery_has_historical_blocker(self):
        self.initialize_v3()
        progress.project_record(str(self.root), str(self.v3_project_update()), 0, 'Add authorized change')
        for task_id, stage, inputs in (
                ('TASK-HISTORY', 'IN_PROGRESS', ('src/**',)),):
            task = self.v3_task(inputs=inputs, stage=stage)
            progress.task_record(str(self.root), task_id,
                                 str(self.json_input(task_id + '-initial', task)), 0)
        product_initial = self.v3_task(inputs=('docs/**',), stage='IN_PROGRESS')
        progress.task_record(str(self.root), 'TASK-PRODUCT',
                             str(self.json_input('TASK-PRODUCT-initial', product_initial)), 0)
        progress.test_record(str(self.root), 'TEST-PRODUCT',
                             str(self.json_input('product-test', self.v3_test(('TASK-PRODUCT',)))))
        product_task = self.v3_task(inputs=('docs/**',), stage='READY', required_tests=('TEST-PRODUCT',))
        progress.task_record(str(self.root), 'TASK-PRODUCT',
                             str(self.json_input('product-test-required', product_task)), 1)
        old_test_input = self.json_input('stale-history', self.v3_test(('TASK-HISTORY',)))
        progress.test_record(str(self.root), 'TEST-HISTORY', str(old_test_input))
        self.write('src/app.py', 'value = 2\n')
        self.make_commit('change historical task verification input', 'src/app.py')
        historical_task = self.v3_task(inputs=('src/**',), stage='IN_PROGRESS', required_tests=('TEST-HISTORY',))
        progress.task_record(str(self.root), 'TASK-HISTORY',
                             str(self.json_input('TASK-HISTORY-required', historical_task)), 1)

        recovered = progress.recover(str(self.root))
        self.assertFalse(recovered['ready_to_resume'])
        self.assertIn('TASK-HISTORY', recovered['task_recovery'])
        self.assertEqual(recovered['task_recovery']['TASK-PRODUCT']['local_status'], 'LOCAL_EVIDENCE_CLEAR')
        product = recovered['task_recovery']['TASK-PRODUCT']
        self.assertEqual(product['local_status'], 'LOCAL_EVIDENCE_CLEAR')
        self.assertTrue(product['execution_candidate'])

    def test_task_execution_candidates_respect_authority_dependencies_and_required_tests(self):
        snapshot = dict(
            changes={'CHG-OK': {'status': 'AUTHORIZED'}, 'CHG-REVOKED': {'status': 'PROPOSED'}},
            tasks={
                'READY': dict(stage='READY', change_ids=['CHG-OK'], dependencies=[], required_tests=['TEST-READY']),
                'STALE': dict(stage='IN_PROGRESS', change_ids=['CHG-OK'], dependencies=[],
                              required_tests=['TEST-STALE']),
                'DEP': dict(stage='READY', change_ids=['CHG-OK'], dependencies=['MISSING'], required_tests=[]),
                'REVOKED': dict(stage='READY', change_ids=['CHG-REVOKED'], dependencies=[], required_tests=[]),
                'TEST-OK': dict(stage='IN_PROGRESS', change_ids=['CHG-OK'], dependencies=[],
                                required_tests=['TEST-OK-1']),
                'NO-ENTRY': dict(stage='READY', change_ids=['CHG-OK'], dependencies=[], required_tests=[]),
            },
            tests={'TEST-READY': {'task_ids': ['READY']}, 'TEST-STALE': {'task_ids': ['STALE']},
                   'TEST-OK-1': {'task_ids': ['TEST-OK']}})
        verification = {task_id: {'status': 'CURRENT'} for task_id in snapshot['tasks']}
        evidence = [
            {'test_id': 'TEST-STALE', 'evidence_status': 'REQUIRED_STALE'},
            {'test_id': 'TEST-READY', 'evidence_status': 'REQUIRED_CURRENT'},
            {'test_id': 'TEST-OK-1', 'evidence_status': 'REQUIRED_CURRENT'},
            {'test_id': 'HISTORY-UNKNOWN', 'evidence_status': 'HISTORICAL_UNKNOWN'},
            {'test_id': 'HISTORY-STALE', 'evidence_status': 'HISTORICAL_STALE'},
        ]
        recovery = progress._local_task_recovery(snapshot, verification, evidence)
        self.assertTrue(recovery['READY']['execution_candidate'])
        self.assertFalse(recovery['STALE']['execution_candidate'])
        self.assertIn('REQUIRED_TEST_UNRESOLVED:TEST-STALE:REQUIRED_STALE', recovery['STALE']['blockers'])
        self.assertFalse(recovery['DEP']['execution_candidate'])
        self.assertFalse(recovery['REVOKED']['execution_candidate'])
        self.assertTrue(recovery['TEST-OK']['execution_candidate'])
        self.assertTrue(recovery['NO-ENTRY']['execution_candidate'])  # MAEF does not infer missing acceptance entrypoints.

    def test_task_candidates_block_unknown_inputs_and_unfinished_dependency(self):
        snapshot = dict(changes={'C': {'status': 'AUTHORIZED'}}, tasks={
            'UNKNOWN': dict(stage='READY', change_ids=['C'], dependencies=[], required_tests=['T-U']),
            'CHILD': dict(stage='READY', change_ids=['C'], dependencies=['PARENT'], required_tests=['T-C']),
            'PARENT': dict(stage='IN_PROGRESS', change_ids=['C'], dependencies=[], required_tests=[]),
        }, tests={})
        recovery = progress._local_task_recovery(
            snapshot,
            {'UNKNOWN': {'status': 'UNKNOWN_NEEDS_REVIEW'}, 'CHILD': {'status': 'CURRENT'},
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

    def test_descendant_revalidation_commit_can_be_verified_in_merged_pr_history(self):
        implementation = self.commit
        self.write('src/app.py', 'value = 2\n')
        execution = self.make_commit('descendant test execution')
        task = {'implementation_commit': implementation,
                'pull_requests': [{'repository': 'owner/repo', 'number': 17, 'base_branch': 'main'}]}
        test = {'commit': execution, 'task_ids': ['TASK-1'], 'test_contract_version': 2,
                'evidence_snapshot': {'schema_version': 2, 'source_commit': execution,
                                      'tasks': {'TASK-1': {'implementation_commit': implementation}}}}
        evidence = [{'test_id': 'TEST-DESCENDANT', 'commit': execution}]
        reconciliation = {'TASK-1': [dict(number=17, state='MERGED', merge_sha=execution,
                                           mainline_integration='VERIFIED')]}
        histories = {17: {'status': 'AVAILABLE', 'commit_shas': [execution]}}
        result = progress._test_integration_relationship(
            {'tests': {'TEST-DESCENDANT': test}, 'tasks': {'TASK-1': task}}, evidence,
            histories, reconciliation, self.root)['TEST-DESCENDANT']
        self.assertEqual(result['status'], 'ANCESTOR_VERIFIED', result)
        self.assertEqual(result['relations'][0]['status'], 'ANCESTOR_VERIFIED')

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
        no_tasks = progress._mainline_impact(
            self.root, unrelated_sha, affected_sha, {'tasks': {}})
        self.assertEqual(no_tasks['status'], 'MAINLINE_IMPACT_NOT_APPLICABLE')
        self.assertEqual(no_tasks['reason'], 'NO_FORMAL_TASKS_TO_ASSESS')
        self.assertEqual(no_tasks['task_impacts'], {})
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
