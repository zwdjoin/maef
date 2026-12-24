from __future__ import annotations
import json
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from unittest.mock import patch
from concurrent.futures import ThreadPoolExecutor

from maef.common import MAEFError, under
from maef.storage import Store
from maef import projects, knowledge, tasks, feedback, context, requirements, progress
from maef.cli import make_parser


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name) / 'sample-product'
        self.root.mkdir()
        subprocess.run(['git','-C',str(self.root),'init','-q'],check=True)
        subprocess.run(['git','-C',str(self.root),'config','user.name','MAEF Test'],check=True)
        subprocess.run(['git','-C',str(self.root),'config','user.email','maef@example.invalid'],check=True)
        (self.root/'README.md').write_text('# Sample Product\n',encoding='utf-8')
        subprocess.run(['git','-C',str(self.root),'add','.'],check=True)
        subprocess.run(['git','-C',str(self.root),'commit','-qm','baseline'],check=True)
        projects.initialize(str(self.root),'sample-product')
        self.store = Store(self.root)
        self.addCleanup(self.store.close)


class ProjectTests(Base):
    def _fresh_repo(self, name):
        root = Path(self.tmp.name) / name
        root.mkdir()
        subprocess.run(['git','-C',str(root),'init','-q'],check=True)
        subprocess.run(['git','-C',str(root),'config','user.name','MAEF Test'],check=True)
        subprocess.run(['git','-C',str(root),'config','user.email','maef@example.invalid'],check=True)
        (root/'README.md').write_text('# Fresh project\n',encoding='utf-8')
        subprocess.run(['git','-C',str(root),'add','.'],check=True)
        subprocess.run(['git','-C',str(root),'commit','-qm','baseline'],check=True)
        return root

    def test_project_init_cli_defaults_to_standard_label(self):
        parsed = make_parser().parse_args(['project', 'init', '--path', '.', '--name', 'sample'])
        self.assertEqual(parsed.mode, 'standard')

    def test_init_default_is_standard_metadata_only(self):
        root = Path(self.tmp.name) / 'metadata-only'
        root.mkdir()
        subprocess.run(['git','-C',str(root),'init','-q'],check=True)
        result = projects.initialize(str(root), 'metadata-only')
        self.assertEqual(result['mode'], 'standard')
        config = json.loads((root/'.maef/project.json').read_text())
        self.assertEqual(config['mode'], 'standard')
        self.assertFalse((root/'.maef/state.db').exists())

    def test_init_mode_labels_do_not_change_project_record_layout(self):
        layouts = []
        for mode in ('simple', 'standard', 'strict'):
            root = Path(self.tmp.name) / f'mode-{mode}'
            root.mkdir()
            subprocess.run(['git','-C',str(root),'init','-q'],check=True)
            projects.initialize(str(root), f'mode-{mode}', mode)
            layouts.append(sorted(str(p.relative_to(root)) for p in (root/'.maef').rglob('*')))
        self.assertEqual(layouts[0], layouts[1])
        self.assertEqual(layouts[1], layouts[2])

    def test_init_non_destructive(self):
        before = (self.root/'README.md').read_text()
        projects.initialize(str(self.root),'sample-product')
        self.assertEqual((self.root/'README.md').read_text(),before)
        with self.assertRaises(MAEFError): projects.initialize(str(self.root),'different')

    def test_init_preflights_blocking_file_before_config_and_retry_completes(self):
        root = self._fresh_repo('init-retry')
        (root/'knowledge').mkdir()
        blocker = root/'knowledge/inbox'
        blocker.write_text('user data',encoding='utf-8')
        config = root/'.maef/project.json'

        with self.assertRaises(MAEFError):
            projects.initialize(str(root),'init-retry')
        self.assertFalse(config.exists())
        self.assertFalse((root/'knowledge/sessions').exists())
        self.assertEqual(blocker.read_text(), 'user data')

        blocker.unlink()
        result = projects.initialize(str(root),'init-retry')
        self.assertEqual(result['mode'], 'standard')
        self.assertTrue(config.is_file())
        for relative in ('knowledge/inbox','knowledge/sessions','.maef/feedback','.maef/runtime'):
            self.assertTrue((root/relative).is_dir(), relative)
        self.assertTrue((root/'.maef/runtime/.gitignore').is_file())
        self.assertTrue(projects.initialize(str(root),'init-retry')['already_initialized'])

    def test_init_config_write_failure_leaves_retryable_directories(self):
        root = self._fresh_repo('init-config-write-failure')
        config = root/'.maef/project.json'
        fsync = os.fsync
        calls = 0
        def fail_config_fsync(fd):
            nonlocal calls
            calls += 1
            if calls == 2:
                raise OSError('injected config fsync failure')
            return fsync(fd)

        with patch('maef.projects.os.fsync',side_effect=fail_config_fsync):
            with self.assertRaisesRegex(MAEFError,'无法安全写入项目初始化配置'):
                projects.initialize(str(root),'init-config-write-failure')
        self.assertFalse(config.exists())
        self.assertEqual(list((root/'.maef').glob('.project.json.*.tmp')),[])
        for relative in ('knowledge/inbox','knowledge/sessions','.maef/feedback','.maef/runtime'):
            self.assertTrue((root/relative).is_dir(), relative)

        self.assertEqual(projects.initialize(str(root),'init-config-write-failure')['mode'],'standard')
        self.assertTrue(config.is_file())

    def test_init_repairs_missing_dirs_for_valid_config_without_overwriting_user_files(self):
        root = self._fresh_repo('init-repair')
        projects.initialize(str(root),'init-repair')
        config = root/'.maef/project.json'
        original_config = config.read_bytes()
        user_file = root/'knowledge/inbox/keep.md'
        user_file.write_text('keep me',encoding='utf-8')
        shutil.rmtree(root/'knowledge/sessions')
        shutil.rmtree(root/'.maef/feedback')
        shutil.rmtree(root/'.maef/runtime')

        result = projects.initialize(str(root),'init-repair')

        self.assertTrue(result['already_initialized'])
        self.assertEqual(config.read_bytes(), original_config)
        self.assertEqual(user_file.read_text(), 'keep me')
        self.assertTrue((root/'knowledge/sessions').is_dir())
        self.assertTrue((root/'.maef/feedback').is_dir())
        self.assertTrue((root/'.maef/runtime/.gitignore').is_file())

    def test_init_keeps_legacy_name_and_mode_config_compatible(self):
        root = self._fresh_repo('init-legacy-config')
        config = root/'.maef/project.json'
        config.parent.mkdir()
        legacy = {'name':'init-legacy-config','mode':'standard','legacy':'preserve'}
        config.write_text(json.dumps(legacy),encoding='utf-8')
        original = config.read_bytes()

        result = projects.initialize(str(root),'init-legacy-config')

        self.assertTrue(result['already_initialized'])
        self.assertEqual(config.read_bytes(), original)
        self.assertTrue((root/'knowledge/inbox').is_dir())
        self.assertTrue((root/'.maef/runtime/.gitignore').is_file())

    def test_init_rejects_corrupt_config_and_mode_conflict_without_rewrite(self):
        root = self._fresh_repo('init-invalid')
        projects.initialize(str(root),'init-invalid')
        config = root/'.maef/project.json'
        config.write_text('{broken',encoding='utf-8')
        corrupt = config.read_bytes()
        shutil.rmtree(root/'knowledge/sessions')
        with self.assertRaisesRegex(MAEFError,'配置损坏'):
            projects.initialize(str(root),'init-invalid')
        self.assertEqual(config.read_bytes(), corrupt)
        self.assertFalse((root/'knowledge/sessions').exists())
        config.write_text(json.dumps({'schema_version':True,'name':'init-invalid','mode':'standard'}),
                          encoding='utf-8')
        invalid_version = config.read_bytes()
        with self.assertRaisesRegex(MAEFError,'配置无效'):
            projects.initialize(str(root),'init-invalid')
        self.assertEqual(config.read_bytes(), invalid_version)
        self.assertFalse((root/'knowledge/sessions').exists())

        other = self._fresh_repo('init-mode-conflict')
        projects.initialize(str(other),'init-mode-conflict','standard')
        config = other/'.maef/project.json'
        original = config.read_bytes()
        with self.assertRaisesRegex(MAEFError,'禁止覆盖'):
            projects.initialize(str(other),'init-mode-conflict','strict')
        self.assertEqual(config.read_bytes(), original)

    def test_init_rejects_file_occupied_parent_before_any_directory_creation(self):
        root = self._fresh_repo('init-parent-conflict')
        blocker = root/'.maef'
        blocker.write_text('user data',encoding='utf-8')
        with self.assertRaises(MAEFError):
            projects.initialize(str(root),'init-parent-conflict')
        self.assertEqual(blocker.read_text(), 'user data')
        self.assertFalse((root/'knowledge').exists())

    def test_init_rejects_outside_symlink_and_preserves_target(self):
        root = self._fresh_repo('init-symlink')
        outside = Path(self.tmp.name)/'init-outside'
        outside.mkdir()
        marker = outside/'keep.txt'
        marker.write_text('keep',encoding='utf-8')
        (root/'knowledge').symlink_to(outside,target_is_directory=True)
        with self.assertRaises(MAEFError):
            projects.initialize(str(root),'init-symlink')
        self.assertEqual(marker.read_text(), 'keep')
        self.assertFalse((root/'.maef/project.json').exists())

    def test_scaffold_only_adds_missing_directories(self):
        preview=projects.scaffold(str(self.root),False)
        self.assertIn('docs/vision',preview['missing_directories'])
        self.assertFalse((self.root/'docs/vision').exists())
        projects.scaffold(str(self.root),True)
        self.assertTrue((self.root/'docs/vision/.gitkeep').is_file())
        self.assertEqual((self.root/'README.md').read_text(),'# Sample Product\n')
        self.assertEqual(projects.scaffold(str(self.root),True)['created'],[])

    def test_readonly_audit(self):
        report=projects.audit(str(self.root))
        self.assertEqual(report['files']['.maef/project.json'],True)
        self.assertTrue(report['dirty'])


    def test_legacy_candidate_lock_is_preserved_and_blocks_replacement(self):
        old = self.root/'.maef/framework.lock.json'
        old.write_text(json.dumps({'framework':'maef-core','version':'0.1.0','approved':False}))
        repo = Path(self.tmp.name)/'legacy-framework'
        repo.mkdir()
        subprocess.run(['git','-C',str(repo),'init','-q'],check=True)
        subprocess.run(['git','-C',str(repo),'config','user.name','MAEF Test'],check=True)
        subprocess.run(['git','-C',str(repo),'config','user.email','maef@example.invalid'],check=True)
        (repo/'README.md').write_text('MAEF')
        subprocess.run(['git','-C',str(repo),'add','.'],check=True)
        subprocess.run(['git','-C',str(repo),'commit','-qm','baseline'],check=True)
        with self.assertRaises(MAEFError):
            projects.integrate(str(self.root), str(repo), True)
        self.assertEqual(json.loads(old.read_text())['framework'], 'maef-core')
        self.assertFalse((self.root/'.maef/integration.json').exists())

    def test_core_and_default_templates_are_consumer_neutral(self):
        repo = Path(__file__).resolve().parents[1]
        candidates = list((repo/'src/maef').glob('*.py')) + list((repo/'templates').glob('*.md'))
        candidates += [repo/name for name in ('README.md','AGENTS.md','CONTEXT.md','PROJECT_STATUS.md','HANDOVER.md')]
        candidates += [repo/'docs/architecture/ARCHITECTURE.md', repo/'docs/vision/VISION.md']
        for path in candidates:
            text = path.read_text(encoding='utf-8')
            self.assertNotIn('UIM', text, str(path))
            self.assertNotIn('SPEC-001', text, str(path))
            self.assertNotIn('171 个候选任务', text, str(path))

    def test_two_projects_integrate_independently_with_generic_proposals(self):
        repo = Path(self.tmp.name)/'framework'
        repo.mkdir()
        subprocess.run(['git','-C',str(repo),'init','-q'],check=True)
        subprocess.run(['git','-C',str(repo),'config','user.name','MAEF Test'],check=True)
        subprocess.run(['git','-C',str(repo),'config','user.email','maef@example.invalid'],check=True)
        (repo/'README.md').write_text('MAEF')
        subprocess.run(['git','-C',str(repo),'add','.'],check=True)
        subprocess.run(['git','-C',str(repo),'commit','-qm','baseline'],check=True)
        outputs = []
        for name in ('orbit-suite', 'ledger_tool'):
            root = Path(self.tmp.name)/name
            root.mkdir()
            subprocess.run(['git','-C',str(root),'init','-q'],check=True)
            subprocess.run(['git','-C',str(root),'config','user.name','MAEF Test'],check=True)
            subprocess.run(['git','-C',str(root),'config','user.email','maef@example.invalid'],check=True)
            (root/'README.md').write_text(f'# {name}\n')
            subprocess.run(['git','-C',str(root),'add','.'],check=True)
            subprocess.run(['git','-C',str(root),'commit','-qm','baseline'],check=True)
            projects.initialize(str(root), name)
            result = projects.integrate(str(root), str(repo), True)
            proposal = Path(result['created'][2])
            text = proposal.read_text()
            self.assertIn(name, text)
            self.assertNotIn('UIM', text)
            outputs.append(proposal)
        self.assertNotEqual(outputs[0], outputs[1])
        self.assertTrue(outputs[0].is_file() and outputs[1].is_file())

    def test_project_integrate_previews_and_refuses_overwrite(self):
        repo = Path(self.tmp.name)/'maef'
        repo.mkdir()
        subprocess.run(['git','-C',str(repo),'init','-q'],check=True)
        subprocess.run(['git','-C',str(repo),'config','user.name','MAEF Test'],check=True)
        subprocess.run(['git','-C',str(repo),'config','user.email','maef@example.invalid'],check=True)
        (repo/'README.md').write_text('MAEF')
        subprocess.run(['git','-C',str(repo),'add','.'],check=True)
        subprocess.run(['git','-C',str(repo),'commit','-qm','baseline'],check=True)
        preview=projects.integrate(str(self.root),str(repo),False)
        self.assertTrue(preview['dry_run'])
        self.assertFalse((self.root/'.maef/framework.lock.json').exists())
        result=projects.integrate(str(self.root),str(repo),True)
        self.assertEqual(len(result['created']),3)
        proposal = self.root/'.maef/compatibility/SAMPLE-PRODUCT_MAEF_INTEGRATION_PROPOSAL.md'
        self.assertTrue(proposal.is_file())
        self.assertIn('# MAEF 集成提案：sample-product', proposal.read_text())
        self.assertNotIn('UIM', proposal.read_text())
        adapter = json.loads((self.root/'.maef/adapter.json').read_text())
        self.assertEqual(adapter['project'], 'sample-product')
        self.assertTrue((self.root/'.maef/integration.json').is_file())
        with self.assertRaises(MAEFError): projects.integrate(str(self.root),str(repo),True)
        self.assertFalse((self.root/'engineering/framework.lock.yaml').exists())


class KnowledgeTests(Base):
    def _approved(self, content='approved content', source_ref='publish-recovery'):
        item = knowledge.capture(self.store,self.root,content,category='research',source='codex',source_ref=source_ref)
        target = f'docs/research/{item["id"]}.md'
        knowledge.propose(self.store,item['id'],target)
        knowledge.approve(self.store,self.root,item['id'],'user',f'approval-{item["id"]}')
        expected = f'<!-- Knowledge: {item["id"]}; Approval: approval-{item["id"]} -->\n\n{content}\n'
        return item, target, expected

    def test_approval_publish_and_no_overwrite(self):
        item=knowledge.capture(self.store,self.root,'# 远景\n正文',category='vision',source='chatgpt',source_ref='session-abc')
        with self.assertRaises(MAEFError): knowledge.publish(self.store,self.root,item['id'])
        knowledge.propose(self.store,item['id'],'docs/vision/VISION-001.md')
        with self.assertRaises(MAEFError): knowledge.publish(self.store,self.root,item['id'])
        knowledge.approve(self.store,self.root,item['id'],'user','chat-confirmation-abc')
        knowledge.publish(self.store,self.root,item['id'])
        self.assertTrue((self.root/'docs/vision/VISION-001.md').is_file())
        self.assertTrue(knowledge.reconcile(self.store,self.root)['ok'])
        with self.assertRaises(MAEFError): knowledge.publish(self.store,self.root,item['id'])

    def test_changed_evidence_invalidates_approval(self):
        item=knowledge.capture(self.store,self.root,'内容',category='research',source='codex',source_ref='run-1')
        knowledge.propose(self.store,item['id'],'docs/research/POC.md')
        (self.root/item['path']).write_text('伪造修改',encoding='utf-8')
        with self.assertRaises(MAEFError): knowledge.approve(self.store,self.root,item['id'],'user','test')

    def test_capture_with_newline_is_stable(self):
        x=knowledge.capture(self.store,self.root,'hello\n',category='general',source='chatgpt',source_ref='line-break')
        knowledge.propose(self.store,x['id'],'docs/research/R.md')
        knowledge.approve(self.store,self.root,x['id'],'user','explicit-review-record')
        knowledge.publish(self.store,self.root,x['id'])
        self.assertTrue(knowledge.reconcile(self.store,self.root)['ok'])

    def test_source_dedupe(self):
        knowledge.capture(self.store,self.root,'hello',category='general',source='chatgpt',source_ref='turn-1')
        with self.assertRaises(MAEFError):
            knowledge.capture(self.store,self.root,'hello',category='general',source='chatgpt',source_ref='turn-1')

    def test_capture_transaction_failure_is_reported_and_retry_stops_before_duplicate(self):
        original = Store.event
        failed = False
        def fail_capture_once(con,event_type,entity_id,payload):
            nonlocal failed
            if event_type == 'knowledge.captured' and not failed:
                failed = True
                raise RuntimeError('injected capture DB failure')
            return original(con,event_type,entity_id,payload)

        with patch('maef.knowledge.Store.event',side_effect=fail_capture_once):
            with self.assertRaisesRegex(RuntimeError,'injected capture DB failure'):
                knowledge.capture(self.store,self.root,'capture body',category='research',
                                  source='codex',source_ref='capture-failure')
        files = list((self.root/'knowledge/inbox').glob('KNOW-*.md'))
        self.assertEqual(len(files),1)
        self.assertEqual(self.store.con.execute('SELECT COUNT(*) FROM knowledge').fetchone()[0],0)

        first = knowledge.reconcile(self.store,self.root)
        second = knowledge.reconcile(self.store,self.root)
        self.assertEqual(first,second)
        self.assertFalse(first['ok'])
        self.assertIn('source_ref 未持久化',first['issues'][0])
        with self.assertRaisesRegex(MAEFError,'source_ref 未保存在文件中'):
            knowledge.capture(self.store,self.root,'capture body',category='research',
                              source='codex',source_ref='capture-failure')
        self.assertEqual(len(list((self.root/'knowledge/inbox').glob('KNOW-*.md'))),1)

    def test_capture_does_not_associate_or_approve_unregistered_file(self):
        original = Store.event
        with patch('maef.knowledge.Store.event',side_effect=RuntimeError('injected DB failure')):
            with self.assertRaises(RuntimeError):
                knowledge.capture(self.store,self.root,'orphan body',category='general',
                                  source='chatgpt',source_ref='orphan-ref')
        self.assertEqual(self.store.con.execute('SELECT COUNT(*) FROM approvals').fetchone()[0],0)
        self.assertEqual(self.store.con.execute('SELECT COUNT(*) FROM knowledge').fetchone()[0],0)
        # A distinct capture remains allowed; the unresolved file is not silently promoted.
        result = knowledge.capture(self.store,self.root,'different body',category='general',
                                   source='chatgpt',source_ref='different-ref')
        self.assertEqual(result['state'],'CAPTURED')
        report = knowledge.reconcile(self.store,self.root)
        self.assertFalse(report['ok'])
        self.assertEqual(self.store.con.execute('SELECT COUNT(*) FROM approvals').fetchone()[0],0)

    def test_publish_db_failure_is_reconciled_only_for_exact_approved_target(self):
        item,target,expected = self._approved()
        original = Store.event
        failed = False
        def fail_publish_once(con,event_type,entity_id,payload):
            nonlocal failed
            if event_type == 'knowledge.published' and not failed:
                failed = True
                raise RuntimeError('injected publish DB failure')
            return original(con,event_type,entity_id,payload)

        with patch('maef.knowledge.Store.event',side_effect=fail_publish_once):
            with self.assertRaisesRegex(RuntimeError,'injected publish DB failure'):
                knowledge.publish(self.store,self.root,item['id'])
        self.assertEqual(knowledge.get(self.store,item['id'])['state'],'APPROVED')
        target_path = self.root/target
        self.assertEqual(target_path.read_text(),expected)

        recovered = knowledge.reconcile(self.store,self.root)
        self.assertTrue(recovered['ok'],recovered['issues'])
        self.assertEqual(knowledge.get(self.store,item['id'])['state'],'PUBLISHED')
        again = knowledge.reconcile(self.store,self.root)
        self.assertEqual(again,recovered)
        self.assertEqual(target_path.read_text(),expected)

    def test_publish_retry_recovers_exact_target_after_db_failure(self):
        item,target,expected = self._approved(source_ref='publish-retry')
        original = Store.event
        failed = False
        def fail_once(con,event_type,entity_id,payload):
            nonlocal failed
            if event_type == 'knowledge.published' and not failed:
                failed = True
                raise RuntimeError('injected publish failure')
            return original(con,event_type,entity_id,payload)
        with patch('maef.knowledge.Store.event',side_effect=fail_once):
            with self.assertRaisesRegex(RuntimeError,'injected publish failure'):
                knowledge.publish(self.store,self.root,item['id'])
        self.assertEqual((self.root/target).read_text(),expected)

        result = knowledge.publish(self.store,self.root,item['id'])
        self.assertEqual(result['state'],'PUBLISHED')
        self.assertEqual((self.root/target).read_text(),expected)

    def test_approved_target_conflict_is_never_overwritten_or_marked_published(self):
        item,target,_ = self._approved(source_ref='publish-conflict')
        target_path = self.root/target
        target_path.parent.mkdir(parents=True,exist_ok=True)
        target_path.write_text('user-owned conflicting content',encoding='utf-8')

        report = knowledge.reconcile(self.store,self.root)
        self.assertFalse(report['ok'])
        self.assertIn('内容不符',report['issues'][0])
        with self.assertRaisesRegex(MAEFError,'内容不同，禁止覆盖'):
            knowledge.publish(self.store,self.root,item['id'])
        self.assertEqual(target_path.read_text(),'user-owned conflicting content')
        self.assertEqual(knowledge.get(self.store,item['id'])['state'],'APPROVED')

    def test_published_missing_and_modified_targets_are_reported_without_rewrite(self):
        missing,m_target,_ = self._approved(source_ref='published-missing')
        knowledge.publish(self.store,self.root,missing['id'])
        (self.root/m_target).unlink()
        report = knowledge.reconcile(self.store,self.root)
        self.assertFalse(report['ok'])
        self.assertTrue(any('已发布但目标文件缺失' in issue for issue in report['issues']))
        self.assertEqual(knowledge.get(self.store,missing['id'])['state'],'PUBLISHED')
        self.assertFalse((self.root/m_target).exists())

        changed,c_target,c_expected = self._approved(source_ref='published-modified')
        knowledge.publish(self.store,self.root,changed['id'])
        changed_path = self.root/c_target
        changed_path.write_text('user modification',encoding='utf-8')
        report = knowledge.reconcile(self.store,self.root)
        self.assertTrue(any('目标内容已变化' in issue for issue in report['issues']))
        self.assertEqual(knowledge.get(self.store,changed['id'])['state'],'PUBLISHED')
        self.assertEqual(changed_path.read_text(),'user modification')
        self.assertNotEqual(changed_path.read_text(),c_expected)

    def test_unapproved_knowledge_cannot_be_reconciled_to_published(self):
        item = knowledge.capture(self.store,self.root,'unapproved body',category='research',
                                 source='codex',source_ref='unapproved-recovery')
        knowledge.propose(self.store,item['id'],'docs/research/unapproved.md')
        target = self.root/'docs/research/unapproved.md'
        target.parent.mkdir(parents=True,exist_ok=True)
        target.write_text(f'<!-- Knowledge: {item["id"]}; Approval: guessed -->\n\nunapproved body',
                          encoding='utf-8')
        report = knowledge.reconcile(self.store,self.root)
        self.assertEqual(knowledge.get(self.store,item['id'])['state'],'PROPOSED')
        self.assertEqual(self.store.con.execute('SELECT COUNT(*) FROM approvals').fetchone()[0],0)
        with self.assertRaises(MAEFError):
            knowledge.publish(self.store,self.root,item['id'])
        self.assertIn('guessed',target.read_text())

    def test_knowledge_storage_schema_is_unchanged(self):
        columns = [row['name'] for row in self.store.con.execute('PRAGMA table_info(knowledge)')]
        self.assertEqual(columns,['id','category','source','source_ref','sha256','rel_path',
                                  'state','proposed_target','created'])

    def test_symlink_escape_rejected(self):
        external = Path(self.tmp.name) / 'outside'
        external.mkdir()
        (self.root/'docs').symlink_to(external, target_is_directory=True)
        with self.assertRaises(MAEFError): under(self.root,'docs/new.md')
        with self.assertRaises(MAEFError): projects.scaffold(str(self.root),False)

    def test_path_escape_rejected(self):
        with self.assertRaises(MAEFError): under(self.root,'../escape')
        item=knowledge.capture(self.store,self.root,'hello',category='general',source='chatgpt',source_ref='turn-2')
        with self.assertRaises(MAEFError): knowledge.propose(self.store,item['id'],'../bad.md')


class TaskTests(Base):
    def _json_input(self, name, value):
        path = Path(self.tmp.name) / f'{name}.json'
        path.write_text(json.dumps(value), encoding='utf-8')
        return path

    def _record_current_test(self, task_id, test_id, task_revision):
        artifact = self.root / 'quality/reports/current-test.txt'
        artifact.parent.mkdir(parents=True, exist_ok=True)
        artifact.write_text(f'{test_id}: PASS\n', encoding='utf-8')
        commit = subprocess.run(['git', '-C', str(self.root), 'rev-parse', 'HEAD'], check=True,
                                capture_output=True, text=True).stdout.strip()
        task = dict(title='Task API evidence fixture', change_ids=['CHG-1'], dependencies=[],
                    allowed_paths=['README.md'], owner='developer', run_id='task-api-evidence',
                    stage='VERIFYING', implementation_commit=commit, verification_inputs=['README.md'],
                    required_tests=[])
        if task_revision is None:
            progress.initialize(str(self.root), 'task-api-evidence', schema_version=3)
            project = self._json_input('task-api-project', dict(
                changes={'CHG-1': dict(title='Evidence-gated task', source_ref='authorized-test',
                                       status='AUTHORIZED')}, checkpoint=None))
            progress.project_record(str(self.root), str(project), 0, 'authorize isolated evidence fixture')
            progress.task_record(str(self.root), task_id,
                                 str(self._json_input('task-api-task-initial', task)), 0)
            task_revision = 1
        else:
            progress.task_record(str(self.root), task_id,
                                 str(self._json_input(f'task-api-task-detach-{test_id}', task)), task_revision)
            task_revision += 1

        test = dict(task_ids=[task_id], commit=commit, command=['python', '-m', 'unittest'],
                    result='PASS', exit_code=0,
                    artifact=dict(path='quality/reports/current-test.txt',
                                  sha256=hashlib.sha256(artifact.read_bytes()).hexdigest()))
        progress.test_record(str(self.root), test_id,
                             str(self._json_input(f'task-api-{test_id}', test)))
        task['required_tests'] = [test_id]
        progress.task_record(str(self.root), task_id,
                             str(self._json_input(f'task-api-task-{test_id}', task)), task_revision)
        return 'quality/reports/current-test.txt', task_revision + 1

    def _record_recovery_evidence(self, task_id, relative_path, resolution):
        current_status = tasks.get(self.store, task_id)['status']
        blocker = None
        for row in self.store.con.execute(
                'SELECT id,event_type,payload FROM events WHERE entity_id=? ORDER BY id DESC', (task_id,)).fetchall():
            payload = json.loads(row['payload'])
            if ((row['event_type'] == 'task.recovered' and current_status == 'BLOCKED') or
                    (row['event_type'] == 'task.transition' and payload.get('to') == current_status)):
                blocker = row
                break
        if blocker is None:
            raise AssertionError(f'No current blocker event for {task_id}')
        artifact = self.root / relative_path
        artifact.parent.mkdir(parents=True, exist_ok=True)
        artifact.write_text(json.dumps(dict(schema_version=1, task_id=task_id,
                                            blocked_event_id=blocker['id'], result='RESOLVED',
                                            resolution=resolution, verified_by='operator',
                                            verified_at_utc='2026-12-25T12:00:00Z')) + '\n', encoding='utf-8')
        return relative_path

    def test_task_lifecycle_and_evidence(self):
        tasks.create(self.store,'T-01','测试任务','docs/requirements/REQ-01.md')
        with self.assertRaises(MAEFError): tasks.lease(self.store,'T-01','agent',60,0)
        t=tasks.transition(self.store,'T-01','READY',0,'任务定义已审核')
        self.assertEqual(t['revision'],1)
        evidence_path, _ = self._record_current_test('T-01', 'TEST-01', None)
        token=tasks.lease(self.store,'T-01','agent',60,1)['fencing_token']
        tasks.start(self.store,'T-01',token,'agent',2)
        tasks.verify(self.store,'T-01',token,'agent',3,'TEST-01')
        with self.assertRaises(MAEFError):
            tasks.finish(self.store,self.root,'T-01',token,'agent',4,'quality/not-real.md','TEST-01')
        self.assertEqual(tasks.finish(self.store,self.root,'T-01',token,'agent',4,evidence_path,'TEST-01')['status'],'DONE')
        event_count=self.store.con.execute('SELECT COUNT(*) FROM outbox').fetchone()[0]
        self.assertGreaterEqual(event_count,6)

    def test_stale_test_record_is_rejected_by_verify_and_finish_without_state_change(self):
        tasks.create(self.store, 'T-EVIDENCE', 'evidence-bound task')
        tasks.transition(self.store, 'T-EVIDENCE', 'READY', 0, 'ready')
        evidence_path, task_revision = self._record_current_test('T-EVIDENCE', 'TEST-OLD', None)
        token = tasks.lease(self.store, 'T-EVIDENCE', 'agent', 60, 1)['fencing_token']
        tasks.start(self.store, 'T-EVIDENCE', token, 'agent', 2)

        (self.root / 'README.md').write_text('# Changed implementation\n', encoding='utf-8')
        subprocess.run(['git', '-C', str(self.root), 'add', 'README.md'], check=True)
        subprocess.run(['git', '-C', str(self.root), 'commit', '-qm', 'change implementation after test'], check=True)
        before = tasks.get(self.store, 'T-EVIDENCE')
        events_before = self.store.con.execute("SELECT COUNT(*) FROM events WHERE entity_id=?",
                                               ('T-EVIDENCE',)).fetchone()[0]
        with self.assertRaisesRegex(MAEFError, 'Test Record 未通过'):
            tasks.verify(self.store, 'T-EVIDENCE', token, 'agent', 3, 'TEST-OLD')
        self.assertEqual(tasks.get(self.store, 'T-EVIDENCE'), before)
        self.assertEqual(self.store.con.execute("SELECT COUNT(*) FROM events WHERE entity_id=?",
                                                ('T-EVIDENCE',)).fetchone()[0], events_before)

        evidence_path, task_revision = self._record_current_test('T-EVIDENCE', 'TEST-CURRENT', task_revision)
        self.assertEqual(tasks.verify(self.store, 'T-EVIDENCE', token, 'agent', 3, 'TEST-CURRENT')['status'], 'VERIFYING')
        verified = tasks.get(self.store, 'T-EVIDENCE')
        (self.root / 'README.md').write_text('# Changed again after verify\n', encoding='utf-8')
        subprocess.run(['git', '-C', str(self.root), 'add', 'README.md'], check=True)
        subprocess.run(['git', '-C', str(self.root), 'commit', '-qm', 'change implementation after verify'], check=True)
        events_before_finish = self.store.con.execute("SELECT COUNT(*) FROM events WHERE entity_id=?",
                                                      ('T-EVIDENCE',)).fetchone()[0]
        outbox_before_finish = self.store.con.execute(
            "SELECT COUNT(*) FROM outbox WHERE event_id IN (SELECT id FROM events WHERE entity_id=?)",
            ('T-EVIDENCE',)).fetchone()[0]
        with self.assertRaisesRegex(MAEFError, 'Test Record 未通过'):
            tasks.finish(self.store, self.root, 'T-EVIDENCE', token, 'agent', 4, evidence_path, 'TEST-CURRENT')
        self.assertEqual(tasks.get(self.store, 'T-EVIDENCE'), verified)
        self.assertEqual(self.store.con.execute("SELECT COUNT(*) FROM events WHERE entity_id=?",
                                                ('T-EVIDENCE',)).fetchone()[0], events_before_finish)
        self.assertEqual(self.store.con.execute(
            "SELECT COUNT(*) FROM outbox WHERE event_id IN (SELECT id FROM events WHERE entity_id=?)",
            ('T-EVIDENCE',)).fetchone()[0], outbox_before_finish)

        evidence_path, task_revision = self._record_current_test('T-EVIDENCE', 'TEST-FINAL', task_revision)
        self.assertEqual(tasks.finish(self.store, self.root, 'T-EVIDENCE', token, 'agent', 4,
                                      evidence_path, 'TEST-FINAL')['status'], 'DONE')

    def test_completion_requires_progress_test_record_and_does_not_use_candidate_as_authority(self):
        tasks.create(self.store, 'T-NO-RECORD', 'missing progress evidence')
        tasks.transition(self.store, 'T-NO-RECORD', 'READY', 0, 'ready')
        token = tasks.lease(self.store, 'T-NO-RECORD', 'agent', 60, 1)['fencing_token']
        tasks.start(self.store, 'T-NO-RECORD', token, 'agent', 2)
        before = tasks.get(self.store, 'T-NO-RECORD')
        with self.assertRaisesRegex(MAEFError, 'Test Record 必须存在'):
            tasks.verify(self.store, 'T-NO-RECORD', token, 'agent', 3, 'TEST-NOT-RECORDED')
        self.assertEqual(tasks.get(self.store, 'T-NO-RECORD'), before)

    def test_modified_test_artifact_is_rejected_by_completion_gate(self):
        tasks.create(self.store, 'T-ARTIFACT', 'artifact-integrity task')
        tasks.transition(self.store, 'T-ARTIFACT', 'READY', 0, 'ready')
        evidence_path, _ = self._record_current_test('T-ARTIFACT', 'TEST-ARTIFACT', None)
        token = tasks.lease(self.store, 'T-ARTIFACT', 'agent', 60, 1)['fencing_token']
        tasks.start(self.store, 'T-ARTIFACT', token, 'agent', 2)
        before = tasks.get(self.store, 'T-ARTIFACT')
        (self.root / evidence_path).write_text('tampered after PASS\n', encoding='utf-8')
        with self.assertRaises(MAEFError):
            tasks.verify(self.store, 'T-ARTIFACT', token, 'agent', 3, 'TEST-ARTIFACT')
        self.assertEqual(tasks.get(self.store, 'T-ARTIFACT'), before)

    def test_current_test_record_can_be_reused_after_explicitly_unrelated_change(self):
        tasks.create(self.store, 'T-UNRELATED', 'unrelated-change evidence fixture')
        tasks.transition(self.store, 'T-UNRELATED', 'READY', 0, 'ready')
        evidence_path, _ = self._record_current_test('T-UNRELATED', 'TEST-UNRELATED', None)
        token = tasks.lease(self.store, 'T-UNRELATED', 'agent', 60, 1)['fencing_token']
        tasks.start(self.store, 'T-UNRELATED', token, 'agent', 2)

        unrelated = self.root / 'docs/unrelated.md'
        unrelated.parent.mkdir(parents=True)
        unrelated.write_text('This path is outside verification_inputs.\n', encoding='utf-8')
        subprocess.run(['git', '-C', str(self.root), 'add', 'docs/unrelated.md'], check=True)
        subprocess.run(['git', '-C', str(self.root), 'commit', '-qm', 'unrelated documentation change'], check=True)

        self.assertEqual(tasks.verify(self.store, 'T-UNRELATED', token, 'agent', 3, 'TEST-UNRELATED')['status'], 'VERIFYING')
        self.assertEqual(tasks.finish(self.store, self.root, 'T-UNRELATED', token, 'agent', 4,
                                      evidence_path, 'TEST-UNRELATED')['status'], 'DONE')

    def test_revision_conflict(self):
        tasks.create(self.store,'T-02','test')
        tasks.transition(self.store,'T-02','READY',0,'go')
        with self.assertRaises(MAEFError): tasks.transition(self.store,'T-02','BLOCKED',0,'stale')

    def test_task_transition_matrix_covers_every_edge_and_rejects_invalid_edges(self):
        expected = {
            'CREATED': {'READY', 'BLOCKED', 'CANCELLED'},
            'READY': {'BLOCKED', 'CANCELLED'},
            'LEASED': {'READY', 'BLOCKED'},
            'RUNNING': {'VERIFYING', 'FAILED', 'BLOCKED'},
            'VERIFYING': {'DONE', 'FAILED'},
            'FAILED': {'READY', 'CANCELLED'},
            'BLOCKED': {'READY', 'CANCELLED'},
            'DONE': set(),
            'CANCELLED': set(),
        }
        self.assertEqual(tasks.ALLOWED, expected)
        owner, token = 'matrix-agent', 1

        def seed(ident, status):
            tasks.create(self.store, ident, 'transition matrix fixture')
            revision = 0
            if status != 'CREATED':
                revision = 1
                with self.store.transaction() as con:
                    con.execute('UPDATE tasks SET status=?,revision=? WHERE id=?', (status, revision, ident))
                    if status in ('LEASED', 'RUNNING', 'VERIFYING'):
                        con.execute('INSERT INTO leases(task_id,token,owner,expires_at) VALUES(?,?,?,?)',
                                    (ident, token, owner, time.time() + 60))
                    Store.event(con, 'task.transition', ident,
                                {'from': 'CREATED', 'to': status, 'reason': 'matrix fixture'})
            return revision

        allowed_edges = [
            ('CREATED', 'READY'), ('CREATED', 'BLOCKED'), ('CREATED', 'CANCELLED'),
            ('READY', 'BLOCKED'), ('READY', 'CANCELLED'),
            ('LEASED', 'READY'), ('LEASED', 'BLOCKED'),
            ('RUNNING', 'FAILED'), ('RUNNING', 'BLOCKED'), ('VERIFYING', 'FAILED'),
            ('FAILED', 'READY'), ('FAILED', 'CANCELLED'),
            ('BLOCKED', 'READY'), ('BLOCKED', 'CANCELLED'),
        ]
        for index, (source, target) in enumerate(allowed_edges):
            with self.subTest(allowed=f'{source}->{target}'):
                ident = f'T-MATRIX-ALLOW-{index}'
                revision = seed(ident, source)
                recovery = None
                if source in ('FAILED', 'BLOCKED') and target == 'READY':
                    recovery = self._record_recovery_evidence(ident, f'quality/reports/{ident}.json', 'resolved')
                result = tasks.transition(self.store, ident, target, revision, 'matrix positive case',
                                          owner if source in ('LEASED', 'RUNNING', 'VERIFYING') else None,
                                          token if source in ('LEASED', 'RUNNING', 'VERIFYING') else None,
                                          recovery)
                self.assertEqual((result['status'], result['revision']), (target, revision + 1))

        # RUNNING->VERIFYING and VERIFYING->DONE are legal lifecycle edges,
        # but only their evidence-aware dedicated APIs may perform them.
        ident = 'T-MATRIX-VERIFY'
        revision = seed(ident, 'RUNNING')
        evidence_path, _ = self._record_current_test(ident, 'TEST-MATRIX-VERIFY', None)
        before = tasks.get(self.store, ident)
        with self.assertRaisesRegex(MAEFError, 'verify/finish 专用操作'):
            tasks.transition(self.store, ident, 'VERIFYING', revision, 'bypass verify', owner, token)
        self.assertEqual(tasks.get(self.store, ident), before)
        tasks.verify(self.store, ident, token, owner, revision, 'TEST-MATRIX-VERIFY')
        finished = tasks.finish(self.store, self.root, ident, token, owner, revision + 1,
                                evidence_path, 'TEST-MATRIX-VERIFY')
        self.assertEqual((finished['status'], finished['revision']), ('DONE', revision + 2))

        state_names = tuple(expected)
        for index, source in enumerate(state_names):
            for target in state_names:
                if target in expected[source]:
                    continue
                with self.subTest(invalid=f'{source}->{target}'):
                    ident = f'T-MATRIX-REJECT-{index}-{target}'
                    revision = seed(ident, source)
                    before = tasks.get(self.store, ident)
                    counts = self.store.con.execute(
                        'SELECT (SELECT COUNT(*) FROM events WHERE entity_id=?), '
                        '(SELECT COUNT(*) FROM outbox WHERE event_id IN '
                        '(SELECT id FROM events WHERE entity_id=?))', (ident, ident)).fetchone()
                    with self.assertRaises(MAEFError):
                        tasks.transition(self.store, ident, target, revision, 'matrix negative case',
                                          owner if source in ('LEASED', 'RUNNING', 'VERIFYING') else None,
                                          token if source in ('LEASED', 'RUNNING', 'VERIFYING') else None)
                    self.assertEqual(tasks.get(self.store, ident), before)
                    after_counts = self.store.con.execute(
                        'SELECT (SELECT COUNT(*) FROM events WHERE entity_id=?), '
                        '(SELECT COUNT(*) FROM outbox WHERE event_id IN '
                        '(SELECT id FROM events WHERE entity_id=?))', (ident, ident)).fetchone()
                    self.assertEqual(tuple(after_counts), tuple(counts))

    def test_fencing_and_recovery(self):
        tasks.create(self.store,'T-03','test')
        tasks.transition(self.store,'T-03','READY',0,'go')
        first=tasks.lease(self.store,'T-03','agent1',1,1)['fencing_token']
        # Simulate an expired lease, no sleeps in CI.
        self.store.con.execute('UPDATE leases SET expires_at=? WHERE task_id=?',(time.time()-5,'T-03'))
        tasks.recover(self.store,'T-03','agent stopped',2,'operator')
        recovery = self._record_recovery_evidence('T-03', 'quality/reports/recovery-T-03.json',
                                                  'expired lease reviewed; retry approved')
        tasks.transition(self.store,'T-03','READY',3,'retry',recovery_evidence=recovery)
        second=tasks.lease(self.store,'T-03','agent2',60,4)['fencing_token']
        self.assertGreater(second,first)
        with self.assertRaises(MAEFError): tasks.start(self.store,'T-03',first,'agent1',5)
        tasks.start(self.store,'T-03',second,'agent2',5)

    def test_expired_verifying_task_cross_process_recovery_and_revalidation(self):
        tasks.create(self.store, 'T-VERIFY-RECOVER', 'expired verification')
        tasks.transition(self.store, 'T-VERIFY-RECOVER', 'READY', 0, 'ready')
        evidence_path, _ = self._record_current_test('T-VERIFY-RECOVER', 'TEST-RECOVER', None)
        first = tasks.lease(self.store, 'T-VERIFY-RECOVER', 'old-agent', 60, 1)['fencing_token']
        tasks.start(self.store, 'T-VERIFY-RECOVER', first, 'old-agent', 2)
        tasks.verify(self.store, 'T-VERIFY-RECOVER', first, 'old-agent', 3, 'TEST-RECOVER')
        self.store.con.execute('UPDATE leases SET expires_at=? WHERE task_id=?',
                               (time.time() - 1, 'T-VERIFY-RECOVER'))

        # A fresh CLI process revokes the expired verifier. Resuming requires
        # an explicit BLOCKED -> READY decision and a new lease/token.
        source = Path(__file__).resolve().parents[1] / 'src'
        env = dict(os.environ, PYTHONPATH=str(source), PYTHONDONTWRITEBYTECODE='1')

        def cli(*args, expected=0):
            result = subprocess.run([sys.executable, '-m', 'maef', *args], env=env, text=True,
                                    capture_output=True, timeout=15)
            self.assertEqual(result.returncode, expected, (args, result.stdout, result.stderr))
            return result

        recovered = json.loads(cli('task', 'recover', '--project', str(self.root), '--id', 'T-VERIFY-RECOVER',
                                   '--expected-revision', '4', '--recovered-by', 'operator',
                                   '--reason', 'verification lease expired').stdout)
        self.assertEqual((recovered['status'], recovered['revision']), ('BLOCKED', 5))
        cli('task', 'recover', '--project', str(self.root), '--id', 'T-VERIFY-RECOVER',
            '--expected-revision', '5', '--recovered-by', 'operator', '--reason', 'duplicate',
            expected=2)
        self.assertEqual(tasks.get(self.store, 'T-VERIFY-RECOVER')['status'], 'BLOCKED')

        cli('task', 'finish', '--project', str(self.root), '--id', 'T-VERIFY-RECOVER', '--token', str(first),
            '--owner', 'old-agent', '--expected-revision', '5', '--evidence', evidence_path,
            '--test-id', 'TEST-RECOVER', expected=2)
        resolution = self._record_recovery_evidence('T-VERIFY-RECOVER',
                                                    'quality/reports/recovery-T-VERIFY-RECOVER.json',
                                                    'expired verification lease recovered; rerun test evidence')
        cli('task', 'transition', '--project', str(self.root), '--id', 'T-VERIFY-RECOVER', '--to', 'READY',
            '--expected-revision', '5', '--reason', 'revalidation assigned',
            '--recovery-evidence', resolution)
        second = json.loads(cli('task', 'lease', '--project', str(self.root), '--id', 'T-VERIFY-RECOVER',
                                '--owner', 'new-agent', '--ttl', '60', '--expected-revision', '6').stdout)['fencing_token']
        self.assertGreater(second, first)
        for command in ('start', 'verify'):
            args = ['task', command, '--project', str(self.root), '--id', 'T-VERIFY-RECOVER', '--token', str(first),
                    '--owner', 'old-agent', '--expected-revision', '7']
            if command == 'verify': args.extend(['--test-id', 'TEST-RECOVER'])
            cli(*args, expected=2)
        cli('task', 'finish', '--project', str(self.root), '--id', 'T-VERIFY-RECOVER', '--token', str(first),
            '--owner', 'old-agent', '--expected-revision', '7', '--evidence', evidence_path,
            '--test-id', 'TEST-RECOVER', expected=2)

        cli('task', 'start', '--project', str(self.root), '--id', 'T-VERIFY-RECOVER', '--token', str(second),
            '--owner', 'new-agent', '--expected-revision', '7')
        cli('task', 'verify', '--project', str(self.root), '--id', 'T-VERIFY-RECOVER', '--token', str(second),
            '--owner', 'new-agent', '--expected-revision', '8', '--test-id', 'TEST-RECOVER')
        finished = json.loads(cli('task', 'finish', '--project', str(self.root), '--id', 'T-VERIFY-RECOVER',
                                  '--token', str(second), '--owner', 'new-agent', '--expected-revision', '9',
                                  '--evidence', evidence_path,
                                  '--test-id', 'TEST-RECOVER').stdout)
        self.assertEqual(finished['status'], 'DONE')

    def test_concurrent_expired_verification_recovery_has_one_winner(self):
        ident = 'T-VERIFY-RACE'
        tasks.create(self.store, ident, 'concurrent verifier recovery')
        tasks.transition(self.store, ident, 'READY', 0, 'ready')
        self._record_current_test(ident, 'TEST-RACE', None)
        token = tasks.lease(self.store, ident, 'old-agent', 60, 1)['fencing_token']
        tasks.start(self.store, ident, token, 'old-agent', 2)
        tasks.verify(self.store, ident, token, 'old-agent', 3, 'TEST-RACE')
        self.store.con.execute('UPDATE leases SET expires_at=? WHERE task_id=?',
                               (time.time() - 1, ident))
        barrier = threading.Barrier(2)
        source = Path(__file__).resolve().parents[1] / 'src'
        env = dict(os.environ, PYTHONPATH=str(source), PYTHONDONTWRITEBYTECODE='1')

        def recover_from_process(owner):
            barrier.wait(timeout=10)
            return subprocess.run(
                [sys.executable, '-m', 'maef', 'task', 'recover', '--project', str(self.root),
                 '--id', ident, '--reason', owner, '--expected-revision', '4',
                 '--recovered-by', owner], env=env, text=True, capture_output=True, timeout=15,
            )

        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(recover_from_process, ('agent-a', 'agent-b')))
        self.assertEqual(sorted(result.returncode for result in results), [0, 2])
        self.assertEqual(tasks.get(self.store, ident)['status'], 'BLOCKED')
        count = self.store.con.execute(
            "SELECT COUNT(*) FROM events WHERE entity_id=? AND event_type='task.recovered'", (ident,)
        ).fetchone()[0]
        self.assertEqual(count, 1)

    def test_owner_and_revision_rejections_are_atomic_and_not_runtime_audited(self):
        ident = 'T-OWNER-REVISION'
        tasks.create(self.store, ident, 'owner and revision gate')
        tasks.transition(self.store, ident, 'READY', 0, 'ready')
        token = tasks.lease(self.store, ident, 'agent-a', 60, 1)['fencing_token']
        before = tasks.get(self.store, ident)
        events_before = self.store.con.execute('SELECT COUNT(*) FROM events WHERE entity_id=?', (ident,)).fetchone()[0]
        outbox_before = self.store.con.execute(
            'SELECT COUNT(*) FROM outbox WHERE event_id IN (SELECT id FROM events WHERE entity_id=?)', (ident,)
        ).fetchone()[0]

        with self.assertRaises(MAEFError):
            tasks.start(self.store, ident, token, 'agent-b', before['revision'])
        with self.assertRaises(MAEFError):
            tasks.start(self.store, ident, token, 'agent-a', before['revision'] - 1)
        self.assertEqual(tasks.get(self.store, ident), before)
        self.assertEqual(self.store.con.execute('SELECT COUNT(*) FROM events WHERE entity_id=?', (ident,)).fetchone()[0],
                         events_before)
        self.assertEqual(self.store.con.execute(
            'SELECT COUNT(*) FROM outbox WHERE event_id IN (SELECT id FROM events WHERE entity_id=?)', (ident,)
        ).fetchone()[0], outbox_before)

        running = tasks.start(self.store, ident, token, 'agent-a', before['revision'])
        with self.assertRaises(MAEFError):
            tasks.transition(self.store, ident, 'BLOCKED', running['revision'], 'wrong owner', 'agent-b', token)
        blocked = tasks.transition(self.store, ident, 'BLOCKED', running['revision'],
                                   'operator blocked task', 'agent-a', token)
        self.assertEqual((blocked['status'], blocked['revision']), ('BLOCKED', running['revision'] + 1))

    def test_blocked_recovery_requires_in_scope_evidence_and_records_digest(self):
        ident = 'T-BLOCKED-RECOVERY'
        tasks.create(self.store, ident, 'blocked recovery gate')
        tasks.transition(self.store, ident, 'READY', 0, 'ready')
        blocked = tasks.transition(self.store, ident, 'BLOCKED', 1, 'dependency was unavailable')
        before = tasks.get(self.store, ident)
        events_before = self.store.con.execute('SELECT COUNT(*) FROM events WHERE entity_id=?', (ident,)).fetchone()[0]
        with self.assertRaisesRegex(MAEFError, '恢复证据路径'):
            tasks.transition(self.store, ident, 'READY', before['revision'], 'dependency resolved')
        with self.assertRaises(MAEFError):
            tasks.transition(self.store, ident, 'READY', before['revision'], 'dependency resolved',
                             recovery_evidence='../escape')
        self.assertEqual(tasks.get(self.store, ident), before)
        self.assertEqual(self.store.con.execute('SELECT COUNT(*) FROM events WHERE entity_id=?', (ident,)).fetchone()[0],
                         events_before)

        recovery_path = self._record_recovery_evidence(ident, 'quality/reports/dependency-restored.json',
                                                       'Dependency endpoint is reachable; retry approved.')
        artifact = self.root / recovery_path
        artifact.parent.mkdir(parents=True, exist_ok=True)
        recovery = json.loads(artifact.read_text(encoding='utf-8'))
        ready = tasks.transition(self.store, ident, 'READY', blocked['revision'], 'dependency resolved',
                                 recovery_evidence=recovery_path)
        event = self.store.con.execute(
            "SELECT payload FROM events WHERE entity_id=? AND event_type='task.transition' ORDER BY id DESC LIMIT 1",
            (ident,)).fetchone()
        payload = json.loads(event['payload'])
        self.assertEqual((ready['status'], ready['revision']), ('READY', blocked['revision'] + 1))
        self.assertEqual(payload['recovery_evidence']['path'], recovery_path)
        self.assertEqual(payload['recovery_evidence']['sha256'], hashlib.sha256(artifact.read_bytes()).hexdigest())

        # Evidence for an older BLOCKED event cannot authorize a later retry.
        tasks.transition(self.store, ident, 'BLOCKED', ready['revision'], 'dependency failed again')
        latest = tasks.get(self.store, ident)
        latest_events = self.store.con.execute('SELECT COUNT(*) FROM events WHERE entity_id=?', (ident,)).fetchone()[0]
        with self.assertRaisesRegex(MAEFError, '未绑定当前阻塞事件'):
            tasks.transition(self.store, ident, 'READY', latest['revision'], 'stale recovery evidence',
                             recovery_evidence=recovery_path)
        self.assertEqual(tasks.get(self.store, ident), latest)
        self.assertEqual(self.store.con.execute('SELECT COUNT(*) FROM events WHERE entity_id=?', (ident,)).fetchone()[0],
                         latest_events)

    def test_recovery_evidence_rejects_malformed_or_mismatched_json(self):
        ident = 'T-RECOVERY-SHAPE'
        tasks.create(self.store, ident, 'recovery evidence schema')
        tasks.transition(self.store, ident, 'READY', 0, 'ready')
        blocked = tasks.transition(self.store, ident, 'BLOCKED', 1, 'dependency unavailable')
        artifact = self.root / 'quality/reports/recovery-malformed.json'
        artifact.parent.mkdir(parents=True, exist_ok=True)
        artifact.write_text('{not json', encoding='utf-8')
        before = tasks.get(self.store, ident)
        with self.assertRaisesRegex(MAEFError, '有效 UTF-8 JSON'):
            tasks.transition(self.store, ident, 'READY', blocked['revision'], 'resolved',
                             recovery_evidence='quality/reports/recovery-malformed.json')
        artifact.write_text(json.dumps(dict(schema_version=1, task_id='other-task',
                                            blocked_event_id=1, result='RESOLVED', resolution='resolved',
                                            verified_by='operator', verified_at_utc='2026-12-25T12:00:00Z')),
                            encoding='utf-8')
        with self.assertRaisesRegex(MAEFError, '未绑定当前阻塞事件'):
            tasks.transition(self.store, ident, 'READY', blocked['revision'], 'resolved',
                             recovery_evidence='quality/reports/recovery-malformed.json')
        recovery_path = self._record_recovery_evidence(ident, 'quality/reports/recovery-schema.json', 'resolved')
        recovery_file = self.root / recovery_path
        recovery_payload = json.loads(recovery_file.read_text(encoding='utf-8'))
        recovery_payload['schema_version'] = True
        recovery_file.write_text(json.dumps(recovery_payload), encoding='utf-8')
        with self.assertRaisesRegex(MAEFError, '未绑定当前阻塞事件'):
            tasks.transition(self.store, ident, 'READY', blocked['revision'], 'boolean schema version',
                             recovery_evidence=recovery_path)
        recovery_payload['schema_version'] = 1
        recovery_payload['verified_at_utc'] = '2026-12-25T12:00:00'
        recovery_file.write_text(json.dumps(recovery_payload), encoding='utf-8')
        with self.assertRaisesRegex(MAEFError, '必须包含 UTC 时区'):
            tasks.transition(self.store, ident, 'READY', blocked['revision'], 'timezone missing',
                             recovery_evidence=recovery_path)
        self.assertEqual(tasks.get(self.store, ident), before)

    def test_revision_and_lease_races_have_one_winner_for_50_rounds(self):
        def attempt(kind, ident, owner):
            local = Store(self.root)
            try:
                if kind == 'revision':
                    tasks.transition(local, ident, 'READY', 0, owner)
                else:
                    tasks.lease(local, ident, owner, 60, 1)
                return True
            except MAEFError:
                return False
            finally:
                local.close()

        for index in range(50):
            revision_id = f'T-REV-RACE-{index:02d}'
            tasks.create(self.store, revision_id, 'revision race')
            barrier = threading.Barrier(2)

            def transition_racer(owner):
                barrier.wait(timeout=10)
                return attempt('revision', revision_id, owner)

            with ThreadPoolExecutor(max_workers=2) as pool:
                outcomes = list(pool.map(transition_racer, ('agent-a', 'agent-b')))
            self.assertEqual(sorted(outcomes), [False, True])
            self.assertEqual((tasks.get(self.store, revision_id)['status'],
                              tasks.get(self.store, revision_id)['revision']), ('READY', 1))

            lease_id = f'T-LEASE-RACE-{index:02d}'
            tasks.create(self.store, lease_id, 'lease race')
            tasks.transition(self.store, lease_id, 'READY', 0, 'ready')
            barrier = threading.Barrier(2)

            def lease_racer(owner):
                barrier.wait(timeout=10)
                return attempt('lease', lease_id, owner)

            with ThreadPoolExecutor(max_workers=2) as pool:
                outcomes = list(pool.map(lease_racer, ('agent-a', 'agent-b')))
            self.assertEqual(sorted(outcomes), [False, True])
            row = tasks.get(self.store, lease_id)
            self.assertEqual((row['status'], row['revision']), ('LEASED', 2))
            count = self.store.con.execute(
                "SELECT COUNT(*) FROM events WHERE entity_id=? AND event_type='task.leased'", (lease_id,)
            ).fetchone()[0]
            self.assertEqual(count, 1)


class FeedbackTests(Base):
    def test_feedback_capture(self):
        result=feedback.capture(str(self.root),'quality','发现跨会话信息丢失','LOG-001')
        self.assertTrue((self.root/result['path']).is_file())

    def test_bounded_context(self):
        (self.root/'CONTEXT.md').write_text('A'*20000,encoding='utf-8')
        ctx=context.build(str(self.root),None,limit=4000)
        self.assertIn('CONTEXT.md',ctx)
        self.assertLess(len(ctx),4500)

    def test_context_includes_task_requirement_without_scanning_history(self):
        requirement=self.root/'docs/requirements/REQ-01.md'
        requirement.parent.mkdir(parents=True)
        requirement.write_text('Approved requirement text',encoding='utf-8')
        history=self.root/'archive/old-session.md'
        history.parent.mkdir()
        history.write_text('Unrelated historical context',encoding='utf-8')
        tasks.create(self.store,'T-CONTEXT','Scoped context','docs/requirements/REQ-01.md')

        ctx=context.build(str(self.root),'T-CONTEXT',limit=4000)

        self.assertIn('Approved requirement text',ctx)
        self.assertIn('docs/requirements/REQ-01.md',ctx)
        self.assertNotIn('Unrelated historical context',ctx)
        self.assertNotIn('archive/old-session.md',ctx)


class RequirementTests(Base):
    def test_registry_status_gates_and_duplicates(self):
        registry=self.root/'docs/requirements/README.md'
        registry.parent.mkdir(parents=True)
        registry.write_text('## REQ-001 One\n- 状态：PROPOSED\n',encoding='utf-8')
        self.assertEqual(requirements.check_registry(str(registry))['exit_code'],0)
        registry.write_text('## REQ-001 One\n- 状态：VERIFIED\n',encoding='utf-8')
        result=requirements.check_registry(str(registry))
        self.assertEqual(result['status'],'INVALID')
        self.assertEqual(result['requirements'][0]['product_acceptance'],'NOT_ASSESSED')
        self.assertTrue(any('批准依据' in issue for issue in result['issues']))
        registry.write_text('## REQ-001 One\n- 状态：PROPOSED\n## REQ-001 Duplicate\n- 状态：PROPOSED\n',encoding='utf-8')
        self.assertTrue(any('重复' in issue for issue in requirements.check_registry(str(registry))['issues']))

    def test_cli_reads_two_project_registries_without_shared_state(self):
        first=self.root/'product-a/requirements.md'; first.parent.mkdir()
        second=self.root/'product-b/reqs.md'; second.parent.mkdir()
        first.write_text('## REQ-A1 Alpha\n- 状态：PROPOSED\n',encoding='utf-8')
        second.write_text('## REQ-B1 Beta\n- 状态：PROPOSED\n',encoding='utf-8')
        from maef.cli import main
        with patch('sys.argv',['maef','requirement','check','--registry',str(first)]):
            self.assertEqual(main(),0)
        with patch('sys.argv',['maef','requirement','check','--registry',str(second)]):
            self.assertEqual(main(),0)
        second.write_text('## REQ-B1 Beta\n- 状态：VERIFIED\n',encoding='utf-8')
        with patch('sys.argv',['maef','requirement','check','--registry',str(second)]):
            self.assertEqual(main(),1)

    def test_project_specific_state_mapping_is_accepted(self):
        registry=self.root/'docs/requirements/README.md'; registry.parent.mkdir(parents=True)
        registry.write_text('状态映射：DRAFT IN_REVIEW ACCEPTED\n\n## REQ-X1 Example\n- 状态：IN_REVIEW\n',encoding='utf-8')
        self.assertEqual(requirements.check_registry(str(registry))['status'],'VALID')


if __name__ == '__main__': unittest.main()
