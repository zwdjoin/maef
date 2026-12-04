from __future__ import annotations
import json
import os
from pathlib import Path
import subprocess
import tempfile
import time
import unittest
from unittest.mock import patch

from maef.common import MAEFError, under
from maef.storage import Store
from maef import projects, knowledge, tasks, feedback, context, requirements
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
