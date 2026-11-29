"""Independent acceptance for file progress tracking, using real Git objects."""
import copy
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from maef import progress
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
                                         implementation_commit=self.commit, required_tests=['TEST-1'])},
                    tests={'TEST-1': test},
                    checkpoint=dict(coordinator='parent', run_id='native-parent-1', head_commit=self.commit,
                                    current_task='TASK-1', next_action='Independent review before integration', blockers=[]))

    def initialize(self):
        return progress.initialize(str(self.root), 'fixture-project')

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

    def test_not_run_and_old_commit_cannot_complete_new_implementation(self):
        self.initialize()
        self.reject(self.snapshot(result='NOT_RUN'))
        old = self.commit
        self.write('src/app.py', 'value = 2\n')
        self.commit = self.make_commit('new implementation')
        data = self.snapshot()
        data['tests']['TEST-1']['commit'] = old
        self.reject(data)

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
        self.assertEqual(data['history'][0]['snapshot']['tests']['TEST-1']['result'], 'FAIL')
        changed = copy.deepcopy(second)
        changed['tests']['TEST-1']['result'] = 'PASS'
        changed['tests']['TEST-1']['exit_code'] = 0
        self.reject(changed, revision=2)
        removed = copy.deepcopy(second); del removed['tests']['TEST-1']
        self.reject(removed, revision=2)
        removed = copy.deepcopy(second); del removed['tasks']['TASK-1']
        self.reject(removed, revision=2)

    def test_default_checks_do_not_create_files_or_database(self):
        before = self.filesystem()
        self.assertNotEqual(progress.check(str(self.root))['exit_code'], 0)
        self.assertNotEqual(progress.recover(str(self.root))['exit_code'], 0)
        self.assertEqual(self.filesystem(), before)
        self.assertFalse((self.root/'.maef').exists())
        self.initialize(); self.record(self.snapshot())
        before = self.filesystem()
        self.assertEqual(progress.check(str(self.root))['exit_code'], 0)
        self.assertTrue(progress.recover(str(self.root))['ready_to_resume'])
        self.assertEqual(self.filesystem(), before)
        self.assertFalse(list(self.root.rglob('*.sqlite3')))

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


    def test_competing_cli_records_with_same_revision_do_not_lose_history(self):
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
        self.assertEqual(len(ledger['history']), 1)
        self.assertEqual(progress.check(str(self.root))['exit_code'], 0)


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


if __name__ == '__main__': unittest.main()
