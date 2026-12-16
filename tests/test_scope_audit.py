"""Real temporary Git worktrees; no UIM, runtime database or model task."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from maef.scope_audit import audit


class ScopeAuditTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix='maef scope audit ')
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.env = {k: v for k, v in os.environ.items() if not k.startswith('GIT_')}
        self.env.update(GIT_CONFIG_NOSYSTEM='1', GIT_CONFIG_GLOBAL=os.devnull)
        self.git('init', '-b', 'main')
        self.git('config', 'user.name', 'Temporary Test')
        self.git('config', 'user.email', 'test@example.invalid')
        self.git('config', 'commit.gpgsign', 'false')
        self.task = dict(id='TASK-001', status='approved', category='implementation',
                         acceptance_criteria=['fixture'], allowed_paths=['src/*'])
        self.task_path = 'tasks/approved/TASK-001.json'
        self.put(self.task_path, json.dumps(self.task))
        self.put('src/old.py', 'old\n')
        self.base = self.commit('baseline')
        self.put('src/new.py', 'new\n')
        self.head = self.commit('change')

    def git(self, *args):
        return subprocess.check_output(['git', *args], cwd=self.root, env=self.env, stderr=subprocess.PIPE).decode().strip()

    def put(self, path, text):
        p = self.root / path
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text)

    def commit(self, message):
        self.git('add', '.')
        self.git('commit', '--allow-empty', '-m', message)
        return self.git('rev-parse', 'HEAD')

    def run_audit(self, **kwargs):
        return audit(**dict(project=str(self.root), base=self.base, head=self.head, task_ids=['TASK-001'], **kwargs))

    def check_code(self, r, status, code):
        self.assertEqual(r['status'], status, r)
        self.assertIn(code, [i['code'] for i in r['issues']], r)

    def new_baseline(self, task):
        self.git('checkout', '-b', 'new-baseline', self.base)
        self.put(self.task_path, json.dumps(task))
        self.base = self.commit('baseline variant')
        self.put('src/new.py', 'new\n')
        self.head = self.commit('implementation')

    def test_valid_and_space_path_pinned_shas(self):
        r = self.run_audit()
        self.assertEqual((r['status'], r['exit_code']), ('PASS', 0))
        self.assertEqual(r['base_sha'], self.base)
        self.assertEqual(r['head_sha'], self.head)
        self.assertEqual(r['merge_base_sha'], self.base)
        self.assertEqual(r['task_source']['commit_sha'], self.base)
        self.assertEqual(r['task_source']['sha256'], hashlib.sha256((self.root/self.task_path).read_bytes()).hexdigest())
        self.assertIn('does not establish', r['notice'])

    def test_missing_selection(self):
        r = audit(str(self.root), self.base, self.head, [])
        self.check_code(r, 'ERROR', 'TASK_SELECTION')

    def test_duplicate_selection(self):
        for ids in (['TASK-001', 'TASK-001'], ['TASK-001', 'TASK-002']):
            self.check_code(audit(str(self.root), self.base, self.head, ids), 'ERROR', 'TASK_SELECTION')

    def test_invalid_selection(self):
        self.check_code(audit(str(self.root), self.base, self.head, ['../TASK-001']), 'ERROR', 'TASK_SELECTION')

    def test_task_absent(self):
        self.check_code(audit(str(self.root), self.base, self.head, ['TASK-999']), 'ERROR', 'TASK_UNAVAILABLE')

    def test_unapproved_task(self):
        self.new_baseline(dict(self.task, status='proposed'))
        self.check_code(self.run_audit(), 'BLOCK', 'TASK_NOT_APPROVED')

    def test_revoked_task_status_in_trusted_baseline_blocks_execution(self):
        self.new_baseline(dict(self.task, status='revoked'))
        self.check_code(self.run_audit(), 'BLOCK', 'TASK_NOT_APPROVED')

    def test_head_cannot_approve_task(self):
        self.new_baseline(dict(self.task, status='proposed', allowed_paths=['*']))
        self.put(self.task_path, json.dumps(dict(self.task, allowed_paths=['*'])))
        self.head = self.commit('self approve')
        self.check_code(self.run_audit(), 'BLOCK', 'TASK_NOT_APPROVED')

    def test_head_cannot_expand_scope(self):
        self.put(self.task_path, json.dumps(dict(self.task, allowed_paths=['*'])))
        self.put('outside.py', 'escape')
        self.head = self.commit('self widen')
        r = self.run_audit()
        self.check_code(r, 'BLOCK', 'OUT_OF_SCOPE')
        self.assertIn('outside.py', r['out_of_scope'])
        self.assertEqual(r['allowed_paths'], ['src/*'])

    def test_governance_path(self):
        self.new_baseline(dict(self.task, allowed_paths=['*']))
        self.put('.github/workflows/test.yml', 'no commands')
        self.head = self.commit('governance change')
        self.check_code(self.run_audit(), 'BLOCK', 'GOVERNANCE_REQUIRED')

    def test_governance_category_with_scope(self):
        self.new_baseline(dict(self.task, allowed_paths=['*'], category='governance'))
        self.put('AGENTS.md', 'fixture')
        self.head = self.commit('governance change')
        self.assertEqual(self.run_audit()['status'], 'PASS')

    def test_governance_filename_not_prefix(self):
        self.new_baseline(dict(self.task, allowed_paths=['*']))
        self.put('AGENTS.md.example', 'fixture')
        self.head = self.commit('ordinary file')
        self.assertEqual(self.run_audit()['status'], 'PASS')

    def test_deletion_checked(self):
        self.new_baseline(dict(self.task, allowed_paths=['src/new.py']))
        (self.root/'src/old.py').unlink()
        self.head = self.commit('delete outside scope')
        r = self.run_audit()
        self.check_code(r, 'BLOCK', 'OUT_OF_SCOPE')
        self.assertIn(dict(change='D', path='src/old.py'), r['changes'])

    def test_rename_both_endpoints(self):
        for source, target, allowed, blocked in (
            ('src/old.py', 'outside.py', ['src/*'], 'outside.py'),
            ('src/old.py', 'src/newname.py', ['src/new*'], 'src/old.py'),
        ):
            with self.subTest(target=target):
                self.git('checkout', '--detach', self.base)
                # baseline allowed_paths must vary without trusting head
                self.put(self.task_path, json.dumps(dict(self.task, allowed_paths=allowed)))
                base = self.commit('rename scope')
                self.git('mv', source, target)
                head = self.commit('rename')
                r = audit(str(self.root), base, head, ['TASK-001'])
                self.check_code(r, 'BLOCK', 'OUT_OF_SCOPE')
                self.assertIn(blocked, r['out_of_scope'])
                self.assertIn(dict(change='D', path=source), r['changes'])
                self.assertIn(dict(change='A', path=target), r['changes'])

    def test_invalid_refs(self):
        for ref in ('missing-ref', 'f'*40, '--all', 'HEAD:src/old.py'):
            with self.subTest(ref=ref):
                self.check_code(audit(str(self.root), ref, self.head, ['TASK-001']), 'ERROR', 'INVALID_REF')
                self.check_code(audit(str(self.root), self.base, ref, ['TASK-001']), 'ERROR', 'INVALID_REF')

    def test_no_common_ancestor(self):
        self.git('checkout', '--orphan', 'unrelated')
        self.head = self.commit('unrelated root')
        self.check_code(self.run_audit(), 'ERROR', 'NO_COMMON_ANCESTOR')

    def test_diverged_base_uses_merge_base_for_diff_but_base_for_task(self):
        original = self.base
        self.git('checkout', '-b', 'advanced-base', original)
        self.put('base-only.txt', 'parallel')
        self.base = self.commit('parallel base')
        r = self.run_audit()
        self.assertEqual(r['status'], 'PASS', r)
        self.assertEqual(r['merge_base_sha'], original)
        self.assertEqual(r['task_source']['commit_sha'], self.base)
        self.assertNotIn('base-only.txt', [c['path'] for c in r['changes']])

    def test_no_changes(self):
        self.head = self.base
        self.check_code(self.run_audit(), 'BLOCK', 'NO_CHANGES')

    def test_invalid_task_fields(self):
        for field, value in (('id', 'TASK-002'), ('category', 'unknown'),
                             ('allowed_paths', ['../escape']), ('allowed_paths', []),
                             ('allowed_paths', [42]), ('acceptance_criteria', [])):
            with self.subTest(field=field, value=value):
                self.git('checkout', '--detach', self.base)
                self.put(self.task_path, json.dumps(dict(self.task, **{field: value})))
                base = self.commit('invalid task')
                self.check_code(audit(str(self.root), base, self.head, ['TASK-001']), 'ERROR', 'TASK_INVALID')

    def test_duplicate_json_fields(self):
        self.git('checkout', '--detach', self.base)
        self.put(self.task_path, '{"id":"TASK-001","id":"TASK-002"}')
        base = self.commit('duplicate fields')
        self.check_code(audit(str(self.root), base, self.head, ['TASK-001']), 'ERROR', 'TASK_INVALID')

    def test_read_only_even_dirty_with_hooks_and_external_tools(self):
        script = self.root/'forbidden.sh'
        script.write_text('#!/bin/sh\ntouch "'+str(self.root/'HOOK_EXECUTED')+'"\n')
        script.chmod(0o755)
        for key in ('core.fsmonitor', 'diff.external', 'diff.fixture.textconv'):
            self.git('config', key, str(script))
        self.git('config', 'core.hooksPath', str(self.root/'hooks'))
        self.put('hooks/post-checkout', script.read_text())
        (self.root/'hooks/post-checkout').chmod(0o755)
        self.put('.gitattributes', '*.py diff=fixture\n')
        self.put('src/old.py', 'dirty not committed')
        self.put('untracked.txt', 'untouched')
        def snapshot():
            return {str(p.relative_to(self.root)): (p.read_bytes(), p.stat().st_mode, p.stat().st_mtime_ns)
                    for p in self.root.rglob('*') if p.is_file()}
        before = snapshot()
        r = self.run_audit()
        self.assertEqual(r['status'], 'PASS', r)
        self.assertEqual(snapshot(), before)
        self.assertFalse((self.root/'.maef').exists())
        self.assertFalse((self.root/'HOOK_EXECUTED').exists())

    def test_cli_json_and_exit_codes(self):
        for args, status, code in ((['--task-id', 'TASK-001'], 'PASS', 0),
                                   ([], 'ERROR', 2),
                                   (['--task-id','TASK-001','--task-id','TASK-001'], 'ERROR', 2)):
            p = subprocess.run([sys.executable, '-m', 'maef.cli', 'project', 'scope-audit',
                                '--path', str(self.root), '--base', self.base, '--head', self.head, *args],
                               capture_output=True, text=True)
            self.assertEqual(p.returncode, code, p.stderr)
            self.assertEqual(json.loads(p.stdout)['status'], status)
        self.put('escape.py', 'outside')
        self.head = self.commit('outside')
        p = subprocess.run([sys.executable, '-m', 'maef.cli', 'project', 'scope-audit',
                            '--path', str(self.root), '--base', self.base, '--head', self.head,
                            '--task-id','TASK-001'], capture_output=True, text=True)
        self.assertEqual(p.returncode, 1)
        self.assertEqual(json.loads(p.stdout)['status'], 'BLOCK')

    def test_ambiguous_merge_base(self):
        tree = self.git('rev-parse', self.base + '^{tree}')
        left = self.git('commit-tree', tree, '-p', self.base, '-m', 'left')
        right = self.git('commit-tree', tree, '-p', self.base, '-m', 'right')
        base = self.git('commit-tree', tree, '-p', left, '-p', right, '-m', 'merge one')
        head = self.git('commit-tree', tree, '-p', right, '-p', left, '-m', 'merge two')
        self.check_code(audit(str(self.root), base, head, ['TASK-001']), 'ERROR', 'AMBIGUOUS_MERGE_BASE')

    def test_submodule_change_not_hidden_by_local_config(self):
        self.git('config', 'diff.ignoreSubmodules', 'all')
        self.git('update-index', '--add', '--cacheinfo', '160000,' + self.base + ',modules/example')
        self.git('commit', '-m', 'gitlink fixture')
        self.head = self.git('rev-parse', 'HEAD')
        r = self.run_audit()
        self.check_code(r, 'BLOCK', 'OUT_OF_SCOPE')
        self.assertIn('modules/example', r['out_of_scope'])

    def test_named_refs_resolve_to_commit(self):
        self.git('tag', 'baseline', self.base)
        r = audit(str(self.root), 'baseline', 'HEAD', ['TASK-001'])
        self.assertEqual(r['base_sha'], self.base)
        self.assertEqual(r['head_sha'], self.head)
        self.assertEqual(r['status'], 'PASS')

    def test_missing_required_inputs_json(self):
        self.check_code(audit(None, None, None, []), 'ERROR', 'INPUT_REQUIRED')


if __name__ == '__main__':
    unittest.main()
