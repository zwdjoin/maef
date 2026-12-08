from __future__ import annotations

import json
import os
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import patch

from maef import context, feedback, knowledge, projects, requirements, tasks
from maef.cli import execute, make_parser
from maef.common import MAEFError, under
from maef.storage import Store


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
        reconciled=knowledge.reconcile(self.store,self.root)
        self.assertTrue(reconciled['ok'],reconciled['issues'])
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

    def test_concurrent_identical_capture_is_idempotently_rejected(self):
        barrier=threading.Barrier(2)
        def writer():
            store=Store(self.root)
            try:
                barrier.wait(timeout=5)
                return knowledge.capture(store,self.root,'same body',category='general',source='chatgpt',
                                         source_ref='same-turn')
            except MAEFError as exc:
                return str(exc)
            finally:
                store.close()
        with ThreadPoolExecutor(max_workers=2) as pool:
            results=list(pool.map(lambda _:writer(),range(2)))
        self.assertEqual(sum(isinstance(value,dict) for value in results),1)
        self.assertEqual(sum(isinstance(value,str) and '重复知识已归档' in value for value in results),1)
        self.assertEqual(self.store.con.execute('SELECT COUNT(*) FROM knowledge WHERE source_ref=?',
                                                ('same-turn',)).fetchone()[0],1)

    def test_topic_history_is_append_only_and_capture_metadata_is_durable(self):
        first = knowledge.capture(self.store,self.root,'事实：第一版',category='decision',source='chatgpt',
                                  source_ref='https://example.invalid/chat/1?x=a;b',
                                  topic_id='auth-policy',title='认证;策略',
                                  relations=[{'type':'issue','reference':'75'},
                                             {'type':'document','reference':'docs/architecture/auth.md'}])
        second = knowledge.capture(self.store,self.root,'推导：第二版',category='decision',source='chatgpt',
                                   source_ref='https://example.invalid/chat/2',
                                   topic_id='auth-policy',title='认证;策略')
        self.assertEqual(len(knowledge.list_topic(self.store,'auth-policy')),2)
        self.assertEqual({r['id'] for r in knowledge.list_topic(self.store,'auth-policy')},
                         {first['id'],second['id']})
        first_record=next(r for r in knowledge.list_topic(self.store,'auth-policy') if r['id']==first['id'])
        self.assertEqual(first_record['relations'],[
            {'type':'issue','reference':'75'},
            {'type':'document','reference':'docs/architecture/auth.md'}])
        self.assertEqual(knowledge.get(self.store,second['id'])['topic_id'],'auth-policy')
        header = (self.root/first['path']).read_text(encoding='utf-8').splitlines()[0]
        self.assertIn('source_ref=https://example.invalid/chat/1?x=a%3Bb',header)
        self.assertIn('title=%E8%AE%A4%E8%AF%81%3B%E7%AD%96%E7%95%A5',header)
        orphans=knowledge._capture_orphans(self.root,set())
        orphan=next(r for r in orphans if r['id']==first['id'])
        self.assertEqual(orphan['source_ref'],'https://example.invalid/chat/1?x=a;b')
        self.assertEqual(orphan['relations'],first['relations'])

    def test_published_topic_document_retains_portable_record_metadata(self):
        item=knowledge.capture(self.store,self.root,'# 决策\n正文',category='decision',source='chatgpt',
                               source_ref='https://example.invalid/session/42',topic_id='retry-policy',
                               title='重试策略',relations=[{'type':'issue','reference':'75'}])
        target='docs/decisions/retry-policy.md'
        knowledge.propose(self.store,item['id'],target)
        knowledge.approve(self.store,self.root,item['id'],'maintainer','https://example.invalid/approval/42')
        approved_head=(self.root/item['path']).read_text(encoding='utf-8').splitlines()[0]
        self.assertIn('state=APPROVED; actor=maintainer;',approved_head)
        published=knowledge.publish(self.store,self.root,item['id'])
        text=(self.root/target).read_text(encoding='utf-8')
        self.assertIn('MAEF: '+item['id']+'; version=2; category=decision; capture_state=CAPTURED; state=PUBLISHED;',text)
        self.assertIn('actor=maintainer; evidence=https://example.invalid/approval/42;',text)
        self.assertIn('topic_id=retry-policy; title=%E9%87%8D%E8%AF%95%E7%AD%96%E7%95%A5;',text)
        self.assertIn('source_ref=https://example.invalid/session/42;',text)
        self.assertIn('relations=%5B%7B%22reference%22:%2275%22%2C%22type%22:%22issue%22%7D%5D',text)
        self.assertEqual(published['state'],'PUBLISHED')
        reconciled=knowledge.reconcile(self.store,self.root)
        self.assertTrue(reconciled['ok'],reconciled['issues'])

    def test_topic_capture_requires_both_valid_id_and_title(self):
        with self.assertRaisesRegex(MAEFError,'必须同时提供'):
            knowledge.capture(self.store,self.root,'body',category='general',source='codex',
                              source_ref='run-1',topic_id='design')
        with self.assertRaisesRegex(MAEFError,'topic_id'):
            knowledge.capture(self.store,self.root,'body',category='general',source='codex',
                              source_ref='run-2',topic_id='../escape',title='Design')

    def test_relations_are_explicit_validated_and_can_link_prior_knowledge(self):
        prior=knowledge.capture(self.store,self.root,'旧方案',category='decision',source='chatgpt',
                                source_ref='chat-1',topic_id='cache-policy',title='缓存策略')
        revised=knowledge.capture(self.store,self.root,'重新提出的方案',category='decision',source='chatgpt',
                                  source_ref='chat-2',topic_id='cache-policy',title='缓存策略',
                                  relations=[{'type':'knowledge','reference':prior['id']}])
        self.assertEqual(knowledge.get(self.store,revised['id'])['relations'],
                         [{'type':'knowledge','reference':prior['id']}])
        for invalid in ([{'type': [], 'reference': 'x'}],
                        [{'type': 'issue', 'reference': '75', 'approved': True}],
                        [{'type': 'task', 'reference': 'T-1'}],
                        [{'type': 'issue', 'reference': '75'}, {'type': 'issue', 'reference': '75'}]):
            with self.subTest(invalid=invalid), self.assertRaises(MAEFError):
                knowledge.capture(self.store,self.root,'invalid relation',category='decision',source='chatgpt',
                                  source_ref='invalid-'+str(invalid),relations=invalid)

    def test_cli_capture_contract_is_explicit_and_topic_can_be_queried(self):
        parsed=make_parser().parse_args([
            'knowledge','capture','--project',str(self.root), '--category','decision','--source','chatgpt',
            '--source-ref','UNKNOWN','--topic-id','roadmap','--title','Roadmap',
            '--relation','issue=75','--text','body'])
        self.assertEqual(parsed.cmd,'capture')
        self.assertEqual(parsed.source_ref,'UNKNOWN')
        self.assertEqual(parsed.topic_id,'roadmap')
        captured=execute(parsed)
        self.assertEqual(captured['state'],'UNKNOWN')
        self.assertEqual(captured['relations'],[{'type':'issue','reference':'75'}])
        queried=make_parser().parse_args(['knowledge','topic','--project',str(self.root),'--topic-id','roadmap'])
        self.assertEqual(queried.cmd,'topic')
        self.assertEqual(execute(queried)[0]['source_ref'],'UNKNOWN')
        missing_title=make_parser().parse_args(['knowledge','capture','--project','.', '--category','decision',
                                                '--source','chatgpt','--source-ref','chat-1',
                                                '--topic-id','roadmap','--text','body'])
        with self.assertRaisesRegex(MAEFError,'必须同时提供'):
            knowledge.capture(self.store,self.root,missing_title.text,category=missing_title.category,
                              source=missing_title.source,source_ref=missing_title.source_ref,
                              topic_id=missing_title.topic_id,title=missing_title.title)

    def test_skill_workflow_requires_explicit_capture_and_separates_remote_sync(self):
        skill=Path(__file__).resolve().parents[1]/'skills/maef-native-development/references/knowledge-capture.md'
        text=skill.read_text(encoding='utf-8')
        self.assertIn('普通对话不自动持久化',text)
        self.assertIn('本地捕获',text)
        self.assertIn('GitHub 不可用',text)
        self.assertIn('Draft PR 只是待评审变更',text)

    def test_unknown_source_is_retained_but_cannot_be_proposed(self):
        item = knowledge.capture(self.store,self.root,'原始内容',category='research',source='chatgpt',
                                 source_ref='UNKNOWN',topic_id='unknown-origin',title='未定位来源')
        self.assertEqual(item['state'],'UNKNOWN')
        self.assertEqual(knowledge.get(self.store,item['id'])['source_ref'],'UNKNOWN')
        with self.assertRaisesRegex(MAEFError,'只有 CAPTURED'):
            knowledge.propose(self.store,item['id'],'docs/research/unknown.md')

    def test_rejection_is_audited_and_cannot_be_approved_or_published(self):
        item=knowledge.capture(self.store,self.root,'候选方案',category='decision',source='chatgpt',
                               source_ref='conversation-1',topic_id='retention',title='保留策略')
        knowledge.propose(self.store,item['id'],'docs/decisions/retention.md')
        rejected=knowledge.reject(self.store,item['id'],'maintainer','https://example.invalid/veto')
        self.assertEqual(rejected['state'],'REJECTED')
        event=self.store.con.execute('SELECT payload FROM events WHERE entity_id=? AND event_type=?',
                                     (item['id'],'knowledge.rejected')).fetchone()
        self.assertIn('https://example.invalid/veto',event['payload'])
        with self.assertRaises(MAEFError):
            knowledge.approve(self.store,self.root,item['id'],'maintainer','later')
        with self.assertRaises(MAEFError):
            knowledge.publish(self.store,self.root,item['id'])
        header=(self.root/item['path']).read_text(encoding='utf-8').splitlines()[0]
        match=knowledge._CAPTURE_HEADER.fullmatch(header)
        self.assertEqual(match.group('capture_state'),'CAPTURED')
        self.assertEqual(match.group('state'),'REJECTED')
        self.assertEqual(knowledge.unquote(match.group('evidence')),'https://example.invalid/veto')
        self.assertEqual(knowledge._portable_snapshot(self.store,self.root,
                                                      knowledge.get(self.store,item['id']))[0],'REJECTED')

    def test_conflict_marks_both_unapproved_topic_records_without_losing_sources(self):
        left=knowledge.capture(self.store,self.root,'方案 A',category='decision',source='chatgpt',
                               source_ref='conversation-a',topic_id='cache-policy',title='缓存策略')
        right=knowledge.capture(self.store,self.root,'方案 B',category='decision',source='codex',
                                source_ref='review-b',topic_id='cache-policy',title='缓存策略')
        result=knowledge.mark_conflict(self.store,left['id'],right['id'],'reviewer','两份提案互斥')
        self.assertEqual(result['state'],'CONFLICT')
        self.assertEqual([r['state'] for r in knowledge.list_topic(self.store,'cache-policy')],
                         ['CONFLICT','CONFLICT'])
        self.assertEqual({r['source_ref'] for r in knowledge.list_topic(self.store,'cache-policy')},
                         {'conversation-a','review-b'})
        left_head=(self.root/knowledge.get(self.store,left['id'])['rel_path']).read_text().splitlines()[0]
        right_head=(self.root/knowledge.get(self.store,right['id'])['rel_path']).read_text().splitlines()[0]
        self.assertIn('state=CONFLICT;',left_head)
        self.assertIn('state=CONFLICT;',right_head)
        self.assertIn('related_ids=%5B%22'+right['id']+'%22%5D',left_head)
        self.assertIn('related_ids=%5B%22'+left['id']+'%22%5D',right_head)
        with self.assertRaises(MAEFError):
            knowledge.approve(self.store,self.root,left['id'],'reviewer','resolve')
        with self.assertRaises(MAEFError):
            knowledge.mark_conflict(self.store,left['id'],right['id'],'reviewer','repeat')

    def test_legacy_knowledge_rows_survive_additive_topic_migration(self):
        path=Path(self.tmp.name)/'legacy-product'
        path.mkdir()
        (path/'.maef/runtime').mkdir(parents=True)
        (path/'.maef/project.json').write_text('{}',encoding='utf-8')
        db=path/'.maef/runtime/state.sqlite3'
        con=sqlite3.connect(db)
        con.execute('CREATE TABLE knowledge (id TEXT PRIMARY KEY, category TEXT NOT NULL, source TEXT NOT NULL, '
                    'source_ref TEXT NOT NULL, sha256 TEXT NOT NULL, rel_path TEXT NOT NULL, state TEXT NOT NULL, '
                    'proposed_target TEXT, created TEXT NOT NULL)')
        con.execute('INSERT INTO knowledge VALUES(?,?,?,?,?,?,?,?,?)',
                    ('KNOW-0123456789AB','research','codex','legacy-ref','abc','knowledge/inbox/KNOW-0123456789AB.md',
                     'CAPTURED',None,'2026-12-01T00:00:00+00:00'))
        con.commit(); con.close()
        migrated=Store(path)
        self.addCleanup(migrated.close)
        row=migrated.con.execute('SELECT * FROM knowledge WHERE id=?',('KNOW-0123456789AB',)).fetchone()
        self.assertEqual(row['source_ref'],'legacy-ref')
        self.assertIsNone(row['topic_id'])
        self.assertIsNone(row['title'])
        self.assertIsNone(row['relations_json'])

    def test_legacy_capture_header_remains_readable(self):
        ident='KNOW-ABCDEF123456'
        directory=self.root/'knowledge/inbox'
        directory.mkdir(parents=True,exist_ok=True)
        (directory/f'{ident}.md').write_text(
            f'<!-- MAEF: {ident}; category=research; source=codex; captured=2026-12-01T00:00:00+00:00 -->\n\nold body\n',
            encoding='utf-8')
        orphan=knowledge._capture_orphans(self.root,set())[0]
        self.assertEqual(orphan['id'],ident)
        self.assertEqual(orphan['source'],'codex')
        self.assertNotIn('source_ref',orphan)

    def test_reconcile_reports_portable_state_mismatch_without_changing_either_record(self):
        item=knowledge.capture(self.store,self.root,'body',category='decision',source='chatgpt',
                               source_ref='state-mismatch',topic_id='state-mismatch',title='状态差异')
        path=self.root/item['path']
        original=path.read_text(encoding='utf-8')
        tampered=original.replace(' state=CAPTURED;', ' state=PROPOSED;', 1)
        path.write_text(tampered,encoding='utf-8')
        report=knowledge.reconcile(self.store,self.root)
        self.assertFalse(report['ok'])
        self.assertTrue(any('可移植知识快照与本地状态/来源/依据/关联不一致' in issue
                            for issue in report['issues']))
        self.assertEqual(knowledge.get(self.store,item['id'])['state'],'CAPTURED')
        self.assertEqual(path.read_text(encoding='utf-8'),tampered)
        with self.assertRaisesRegex(MAEFError,'可移植知识快照'):
            knowledge.propose(self.store,item['id'],'docs/decisions/state-mismatch.md')
        self.assertEqual(knowledge.get(self.store,item['id'])['state'],'CAPTURED')

    def test_reconcile_checks_approval_evidence_and_target_before_publish_recovery(self):
        for index, (old, new) in enumerate((
                ('evidence=confirmed;', 'evidence=falsified;'),
                ('target=docs/decisions/approval-1.md;', 'target=docs/decisions/other.md;'))):
            item=knowledge.capture(self.store,self.root,'approval body '+str(index),category='decision',
                                   source='chatgpt',source_ref='approval-'+str(index),
                                   topic_id='approval-'+str(index),title='审批核对')
            target=f'docs/decisions/approval-{index}.md'
            knowledge.propose(self.store,item['id'],target)
            knowledge.approve(self.store,self.root,item['id'],'maintainer','confirmed')
            path=self.root/item['path']
            original=path.read_text(encoding='utf-8')
            self.assertIn(old,original)
            path.write_text(original.replace(old,new,1),encoding='utf-8')
            report=knowledge.reconcile(self.store,self.root)
            self.assertFalse(report['ok'])
            self.assertTrue(any('可移植知识快照无法核对' in issue for issue in report['issues']))
            self.assertEqual(knowledge.get(self.store,item['id'])['state'],'APPROVED')
            self.assertFalse((self.root/target).exists())

    def test_reconcile_detects_changed_rejection_and_conflict_bodies(self):
        rejected=knowledge.capture(self.store,self.root,'rejected original',category='decision',source='chatgpt',
                                   source_ref='rejected-body',topic_id='rejected-body',title='已否决')
        knowledge.propose(self.store,rejected['id'],'docs/decisions/rejected-body.md')
        knowledge.reject(self.store,rejected['id'],'maintainer','veto-evidence')
        rejected_path=self.root/rejected['path']
        rejected_path.write_text(rejected_path.read_text().replace('rejected original','changed rejected body'),
                                 encoding='utf-8')
        report=knowledge.reconcile(self.store,self.root)
        self.assertFalse(report['ok'])
        self.assertTrue(any('正文 SHA256 与记录不一致' in issue for issue in report['issues']))
        self.assertEqual(knowledge.get(self.store,rejected['id'])['state'],'REJECTED')

        left=knowledge.capture(self.store,self.root,'conflict left',category='decision',source='chatgpt',
                               source_ref='conflict-left-body',topic_id='conflict-body',title='冲突')
        right=knowledge.capture(self.store,self.root,'conflict right',category='decision',source='codex',
                                source_ref='conflict-right-body',topic_id='conflict-body',title='冲突')
        knowledge.mark_conflict(self.store,left['id'],right['id'],'reviewer','conflict-evidence')
        left_path=self.root/left['path']
        original_left=left_path.read_text(encoding='utf-8')
        tampered_relations=original_left.replace('related_ids=%5B%22'+right['id']+'%22%5D',
                                                  'related_ids=%5B%5D',1)
        left_path.write_text(tampered_relations,encoding='utf-8')
        report=knowledge.reconcile(self.store,self.root)
        self.assertFalse(report['ok'])
        self.assertTrue(any('可移植知识快照与本地状态/来源/依据/关联不一致' in issue
                            for issue in report['issues']))
        left_path.write_text(original_left.replace('conflict left','changed conflict left'),encoding='utf-8')
        report=knowledge.reconcile(self.store,self.root)
        self.assertFalse(report['ok'])
        self.assertTrue(any('正文 SHA256 与记录不一致' in issue for issue in report['issues']))
        self.assertEqual(knowledge.get(self.store,left['id'])['state'],'CONFLICT')

    def test_reconcile_reports_malformed_portable_json_without_crashing(self):
        item=knowledge.capture(self.store,self.root,'body',category='decision',source='chatgpt',
                               source_ref='malformed-relations',topic_id='malformed-relations',title='关系元数据')
        path=self.root/item['path']
        original=path.read_text(encoding='utf-8')
        self.assertIn('relations=%5B%5D;', original)
        path.write_text(original.replace('relations=%5B%5D;', 'relations=%5Bbroken;', 1),
                        encoding='utf-8')
        report=knowledge.reconcile(self.store,self.root)
        self.assertFalse(report['ok'])
        self.assertTrue(any('捕获文件关系元数据无效' in issue for issue in report['issues']))
        self.assertEqual(knowledge.get(self.store,item['id'])['state'],'CAPTURED')
        with self.assertRaisesRegex(MAEFError,'捕获文件关系元数据无效'):
            knowledge.propose(self.store,item['id'],'docs/decisions/malformed-relations.md')

    def test_reconcile_reports_malformed_decision_event_without_crashing(self):
        item=knowledge.capture(self.store,self.root,'body',category='decision',source='chatgpt',
                               source_ref='malformed-decision',topic_id='malformed-decision',title='事件元数据')
        knowledge.propose(self.store,item['id'],'docs/decisions/malformed-decision.md')
        knowledge.reject(self.store,item['id'],'maintainer','valid evidence')
        self.store.con.execute("UPDATE events SET payload='{' WHERE entity_id=? AND event_type='knowledge.rejected'",
                               (item['id'],))
        report=knowledge.reconcile(self.store,self.root)
        self.assertFalse(report['ok'])
        self.assertTrue(any('知识否决事件 JSON 无效' in issue for issue in report['issues']))
        self.assertEqual(knowledge.get(self.store,item['id'])['state'],'REJECTED')

    def test_reconcile_reports_malformed_decision_event_shape_without_crashing(self):
        item=knowledge.capture(self.store,self.root,'body',category='decision',source='chatgpt',
                               source_ref='malformed-decision-shape',topic_id='malformed-decision-shape',
                               title='事件结构')
        knowledge.propose(self.store,item['id'],'docs/decisions/malformed-decision-shape.md')
        knowledge.reject(self.store,item['id'],'maintainer','valid evidence')
        self.store.con.execute("UPDATE events SET payload='[]' WHERE entity_id=? AND event_type='knowledge.rejected'",
                               (item['id'],))
        report=knowledge.reconcile(self.store,self.root)
        self.assertFalse(report['ok'])
        self.assertTrue(any('知识否决事件结构无效' in issue for issue in report['issues']))
        self.assertEqual(knowledge.get(self.store,item['id'])['state'],'REJECTED')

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
        self.assertIn('来源引用已保存在文件头',first['issues'][0])
        with self.assertRaisesRegex(MAEFError,'未登记知识文件'):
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

    def test_knowledge_storage_schema_has_additive_topic_fields(self):
        columns = [row['name'] for row in self.store.con.execute('PRAGMA table_info(knowledge)')]
        self.assertEqual(columns,['id','category','source','source_ref','sha256','rel_path',
                                  'state','proposed_target','created','topic_id','title','relations_json'])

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
    def test_task_lifecycle_and_evidence(self):
        tasks.create(self.store,'T-01','测试任务','docs/requirements/REQ-01.md')
        with self.assertRaises(MAEFError): tasks.lease(self.store,'T-01','agent',60)
        t=tasks.transition(self.store,'T-01','READY',0,'任务定义已审核')
        self.assertEqual(t['revision'],1)
        token=tasks.lease(self.store,'T-01','agent',60)['fencing_token']
        tasks.start(self.store,'T-01',token)
        tasks.verify(self.store,'T-01',token)
        with self.assertRaises(MAEFError): tasks.finish(self.store,self.root,'T-01',token,'quality/not-real.md')
        evidence=self.root/'quality/reports/T-01.md'
        evidence.parent.mkdir(parents=True,exist_ok=True)
        evidence.write_text('test evidence: actual command output',encoding='utf-8')
        self.assertEqual(tasks.finish(self.store,self.root,'T-01',token,'quality/reports/T-01.md')['status'],'DONE')
        event_count=self.store.con.execute('SELECT COUNT(*) FROM outbox').fetchone()[0]
        self.assertGreaterEqual(event_count,6)

    def test_revision_conflict(self):
        tasks.create(self.store,'T-02','test')
        tasks.transition(self.store,'T-02','READY',0,'go')
        with self.assertRaises(MAEFError): tasks.transition(self.store,'T-02','BLOCKED',0,'stale')

    def test_fencing_and_recovery(self):
        tasks.create(self.store,'T-03','test')
        tasks.transition(self.store,'T-03','READY',0,'go')
        first=tasks.lease(self.store,'T-03','agent1',1)['fencing_token']
        # Simulate an expired lease, no sleeps in CI.
        self.store.con.execute('UPDATE leases SET expires_at=? WHERE task_id=?',(time.time()-5,'T-03'))
        tasks.recover(self.store,'T-03','agent stopped')
        tasks.transition(self.store,'T-03','READY',3,'retry')
        second=tasks.lease(self.store,'T-03','agent2',60)['fencing_token']
        self.assertGreater(second,first)
        with self.assertRaises(MAEFError): tasks.start(self.store,'T-03',first)
        tasks.start(self.store,'T-03',second)

    def test_expired_verifying_task_cross_process_recovery_and_revalidation(self):
        tasks.create(self.store, 'T-VERIFY-RECOVER', 'expired verification')
        tasks.transition(self.store, 'T-VERIFY-RECOVER', 'READY', 0, 'ready')
        first = tasks.lease(self.store, 'T-VERIFY-RECOVER', 'old-agent', 60)['fencing_token']
        tasks.start(self.store, 'T-VERIFY-RECOVER', first)
        tasks.verify(self.store, 'T-VERIFY-RECOVER', first)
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
                                   '--reason', 'verification lease expired').stdout)
        self.assertEqual((recovered['status'], recovered['revision']), ('BLOCKED', 5))
        cli('task', 'recover', '--project', str(self.root), '--id', 'T-VERIFY-RECOVER', '--reason', 'duplicate',
            expected=2)
        self.assertEqual(tasks.get(self.store, 'T-VERIFY-RECOVER')['status'], 'BLOCKED')

        evidence = self.root / 'quality/reports/T-VERIFY-RECOVER.md'
        evidence.parent.mkdir(parents=True, exist_ok=True)
        evidence.write_text('isolated task recovery evidence\n', encoding='utf-8')
        cli('task', 'finish', '--project', str(self.root), '--id', 'T-VERIFY-RECOVER', '--token', str(first),
            '--evidence', 'quality/reports/T-VERIFY-RECOVER.md', expected=2)
        cli('task', 'transition', '--project', str(self.root), '--id', 'T-VERIFY-RECOVER', '--to', 'READY',
            '--expected-revision', '5', '--reason', 'revalidation assigned')
        second = json.loads(cli('task', 'lease', '--project', str(self.root), '--id', 'T-VERIFY-RECOVER',
                                '--owner', 'new-agent', '--ttl', '60').stdout)['fencing_token']
        self.assertGreater(second, first)
        for command in ('start', 'verify'):
            cli('task', command, '--project', str(self.root), '--id', 'T-VERIFY-RECOVER', '--token', str(first),
                expected=2)
        cli('task', 'finish', '--project', str(self.root), '--id', 'T-VERIFY-RECOVER', '--token', str(first),
            '--evidence', 'quality/reports/T-VERIFY-RECOVER.md', expected=2)

        cli('task', 'start', '--project', str(self.root), '--id', 'T-VERIFY-RECOVER', '--token', str(second))
        cli('task', 'verify', '--project', str(self.root), '--id', 'T-VERIFY-RECOVER', '--token', str(second))
        finished = json.loads(cli('task', 'finish', '--project', str(self.root), '--id', 'T-VERIFY-RECOVER',
                                  '--token', str(second), '--evidence', 'quality/reports/T-VERIFY-RECOVER.md').stdout)
        self.assertEqual(finished['status'], 'DONE')

    def test_concurrent_expired_verification_recovery_has_one_winner(self):
        ident = 'T-VERIFY-RACE'
        tasks.create(self.store, ident, 'concurrent verifier recovery')
        tasks.transition(self.store, ident, 'READY', 0, 'ready')
        token = tasks.lease(self.store, ident, 'old-agent', 60)['fencing_token']
        tasks.start(self.store, ident, token)
        tasks.verify(self.store, ident, token)
        self.store.con.execute('UPDATE leases SET expires_at=? WHERE task_id=?',
                               (time.time() - 1, ident))
        barrier = threading.Barrier(2)
        source = Path(__file__).resolve().parents[1] / 'src'
        env = dict(os.environ, PYTHONPATH=str(source), PYTHONDONTWRITEBYTECODE='1')

        def recover_from_process(owner):
            barrier.wait(timeout=10)
            return subprocess.run(
                [sys.executable, '-m', 'maef', 'task', 'recover', '--project', str(self.root),
                 '--id', ident, '--reason', owner], env=env, text=True, capture_output=True, timeout=15,
            )

        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(recover_from_process, ('agent-a', 'agent-b')))
        self.assertEqual(sorted(result.returncode for result in results), [0, 2])
        self.assertEqual(tasks.get(self.store, ident)['status'], 'BLOCKED')
        count = self.store.con.execute(
            "SELECT COUNT(*) FROM events WHERE entity_id=? AND event_type='task.recovered'", (ident,)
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
