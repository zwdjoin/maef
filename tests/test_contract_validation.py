"""Required contracts-extra suite. Missing dependencies are errors, never skips."""
import hashlib
import io
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

from maef import cli
from maef import contract_validation as cv

FIXTURES = Path(__file__).parent/'fixtures/contract_validation'


class ContractValidationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.yaml = cv._dependencies()[0]  # deliberate failure if contracts extra is absent

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix='maef contract test ')
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)/'project with spaces'
        shutil.copytree(FIXTURES/'demo-project', self.root)

    def audit(self, **kwargs):
        return cv.validate_project(str(self.root), '1.1', **kwargs)

    def amend(self, path, change):
        p=self.root/path
        obj=self.yaml.safe_load(p.read_text())
        change(obj)
        p.write_text(self.yaml.safe_dump(obj,allow_unicode=True,sort_keys=False))

    def assert_code(self, result, code, status=None):
        if status:self.assertEqual(result['status'],status,result)
        self.assertNotEqual(result['status'],'PASS',result)
        self.assertIn(code,[d['code'] for d in result['diagnostics']],result)

    def test_valid_fixture_and_provenance(self):
        r=self.audit()
        self.assertEqual((r['status'],r['exit_code']),('PASS',0),r)
        self.assertTrue(r['scan_complete'])
        self.assertEqual(r['checks'],dict(structural='PASS',semantic='PASS'))
        self.assertEqual(len(r['schema_sha256']),22)
        self.assertEqual(len(r['sources']),22)
        self.assertEqual(r,self.audit())
        for src in r['sources']:
            self.assertEqual(src['sha256'],hashlib.sha256((self.root/src['path']).read_bytes()).hexdigest())

    def test_all_schemas_identical_to_history(self):
        root=Path(__file__).resolve().parents[1]
        mapping=json.loads((root/'docs/restoration/H2-C01-source-map.json').read_text())
        self.assertEqual(len(mapping['schemas']),22)
        for rec in mapping['schemas']:
            self.assertEqual((root/rec['source']).read_bytes(),(root/rec['maintained']).read_bytes())
            self.assertEqual(hashlib.sha256((root/rec['maintained']).read_bytes()).hexdigest(),rec['sha256'])

    def test_digest_algorithm_frozen(self):
        obj={'中文':'值','b':1,'a':[True,None]}
        expected='sha256:4025836848e53754f6a964b0c95f6d2690b39b373c145389304b373558e022ea'
        self.assertEqual(cv.canonical_digest(obj),expected)
        with self.assertRaises(ValueError):cv.canonical_digest({'a':float('nan')})

    def test_digest_tampering(self):
        self.amend('requirements/revisions/REQ-003/r2.yaml',lambda x:x['content'].update(title='tampered'))
        r=self.audit();self.assert_code(r,'SEMANTIC_VIOLATION','FAIL')
        self.assertTrue(any('content_digest mismatch' in d['message'] for d in r['diagnostics']))

    def test_declared_date_time_format_cannot_silently_skip(self):
        self.amend('.multiagent/agent-contract.example.yaml',lambda x:x.update(issued_at='2026-99-99T00:00:00Z'))
        self.assert_code(self.audit(),'SCHEMA_VIOLATION','FAIL')

    def test_missing_reference(self):
        (self.root/'requirements/revisions/REQ-003/r2.yaml').unlink()
        self.assert_code(self.audit(),'SEMANTIC_VIOLATION','FAIL')

    def test_duplicate_identity(self):
        src=self.root/'work-items/tasks/TASK-014.yaml'
        shutil.copyfile(src,src.with_name('duplicate.yaml'))
        r=self.audit();self.assert_code(r,'DUPLICATE_IDENTITY','FAIL')
        self.assertEqual(r['checks']['semantic'],'SKIPPED')

    def test_dependency_cycle(self):
        for task,dep in (('TASK-014','TASK-015'),('TASK-015','TASK-014')):
            def change(x,dep=dep):
                x['definition']['depends_on']=[dep]
                x['definition_digest']=cv.canonical_digest(x['definition'])
            self.amend(f'work-items/tasks/{task}.yaml',change)
        r=self.audit();self.assert_code(r,'SEMANTIC_VIOLATION','FAIL')
        self.assertTrue(any('dependency cycle' in d['message'] for d in r['diagnostics']))

    def test_historical_baseline_not_replaced_by_active_framework(self):
        self.amend('.multiagent/framework.lock.yaml',lambda x:x['framework'].update(commit='1'*40))
        (self.root/'.multiagent/agent-contract.example.yaml').unlink()
        (self.root/'.multiagent/agent-result.example.yaml').unlink()
        self.assertEqual(self.audit()['status'],'PASS')

    def test_stale_contract_and_fencing(self):
        self.amend('.multiagent/agent-contract.example.yaml',lambda x:x.update(task_definition_digest='sha256:'+'0'*64))
        self.amend('.multiagent/agent-result.example.yaml',lambda x:x.update(lease_epoch=2))
        r=self.audit();self.assert_code(r,'SEMANTIC_VIOLATION','FAIL')
        messages=' '.join(x['message'] for x in r['diagnostics'])
        self.assertIn('stale task definition',messages)
        self.assertIn('attempt fencing mismatch',messages)

    def test_revoked_requirement_is_not_usable_by_delivery_task(self):
        self.amend('requirements/revisions/REQ-003/r2.yaml',
                   lambda x:x.update(governance_status='rejected'))
        r=self.audit();self.assert_code(r,'SEMANTIC_VIOLATION','FAIL')
        self.assertTrue(any('requires approved historical requirement' in d['message']
                            for d in r['diagnostics']))

    def test_missing_lease_credentials_fail_closed(self):
        for field in ('lease_owner','lease_epoch','lease_expires_at'):
            with self.subTest(field=field), tempfile.TemporaryDirectory() as temp:
                project=Path(temp)/'project'
                shutil.copytree(FIXTURES/'demo-project',project)
                path=project/'.multiagent/runtime-attempt.example.yaml'
                record=self.yaml.safe_load(path.read_text())
                del record[field]
                path.write_text(self.yaml.safe_dump(record,allow_unicode=True,sort_keys=False))
                result=cv.validate_project(str(project),'1.1')
                self.assert_code(result,'SCHEMA_VIOLATION','FAIL')

    def test_invalid_nested_structure_skips_associated_semantics(self):
        self.amend('requirements/modules.yaml',lambda x:x.update(modules='invalid'))
        r=self.audit();self.assert_code(r,'SCHEMA_VIOLATION','FAIL')
        self.assertEqual(r['checks']['semantic'],'SKIPPED')
        self.assertTrue(r['skipped_checks'])
        self.assertTrue(r['scan_complete'])

    def test_duplicate_keys_all_levels_and_equal_values(self):
        cases=('key: same\nkey: same\n','key: one\nkey: two\n',
               'outer:\n  key: same\n  key: same\n', 'outer:\n  key: one\n  key: two\n')
        for text in cases:
            with self.subTest(text=text):
                (self.root/'.multiagent/project.yaml').write_text(text)
                self.assert_code(self.audit(),'YAML_DUPLICATE_KEY','FAIL')

    def test_non_string_yaml_keys_are_diagnostics_not_serialization_failures(self):
        for text in ('1: value\n','2026-01-01: value\n','true: value\n'):
            (self.root/'.multiagent/project.yaml').write_text(text)
            r=self.audit()
            self.assert_code(r,'YAML_INVALID_KEY','FAIL')
            json.dumps(r)

    def test_merge_keys_explicitly_forbidden(self):
        for text in ('item:\n  <<: {a: 1}\n', '"<<": {a: 1}\n'):
            (self.root/'.multiagent/project.yaml').write_text(text)
            self.assert_code(self.audit(),'YAML_MERGE_FORBIDDEN','FAIL')

    def test_aliases_recursive_aliases_and_expansion_rejected(self):
        for text in ('one: &x [1]\ntwo: *x\n', 'one: &x [*x]\n', 'one: &x [1,2]\ntwo: [*x,*x,*x]\n'):
            (self.root/'.multiagent/project.yaml').write_text(text)
            self.assert_code(self.audit(),'YAML_BUDGET_EXCEEDED','ERROR')

    def test_depth_budget(self):
        (self.root/'.multiagent/project.yaml').write_text('a: '+'['*70+'0'+']'*70)
        self.assert_code(self.audit(),'YAML_BUDGET_EXCEEDED','ERROR')

    def test_event_budget(self):
        r=self.audit(limits=replace(cv.Limits(),yaml_events=5))
        self.assert_code(r,'YAML_BUDGET_EXCEEDED','ERROR')

    def test_large_file_budget(self):
        (self.root/'.multiagent/project.yaml').write_text('x'*(cv.Limits().document_bytes+1))
        self.assert_code(self.audit(),'FILE_BUDGET_EXCEEDED','ERROR')

    def test_document_total_bytes_scan_and_diagnostic_budgets(self):
        for field,value,code in (('documents',2,'DOCUMENT_BUDGET_EXCEEDED'),
                                  ('total_bytes',100,'TOTAL_BUDGET_EXCEEDED'),
                                  ('directory_entries',0,'SCAN_BUDGET_EXCEEDED'),
                                  ('diagnostics',0,'DIAGNOSTIC_BUDGET_EXCEEDED')):
            with self.subTest(field=field):
                if field=='diagnostics':(self.root/'.multiagent/project.yaml').write_text('invalid: true')
                r=self.audit(limits=replace(cv.Limits(),**{field:value}))
                self.assert_code(r,code,'ERROR')

    def test_leaf_external_and_internal_links_rejected_without_content_leak(self):
        p=self.root/'.multiagent/project.yaml'
        raw=p.read_bytes();p.unlink()
        outside=Path(self.tmp.name)/'SECRET_EXTERNAL_CONTENT'
        outside.write_text('EXT_SECRET_NEVER_READ')
        p.symlink_to(outside)
        with patch('builtins.open',side_effect=AssertionError('no arbitrary open')):
            r=self.audit()
        self.assert_code(r,'UNSAFE_LINK','ERROR')
        self.assertNotIn('EXT_SECRET_NEVER_READ',json.dumps(r))
        p.unlink();inside=self.root/'inside.yaml';inside.write_bytes(raw);p.symlink_to(inside)
        self.assert_code(self.audit(),'UNSAFE_LINK','ERROR')

    def test_parent_directory_symlink(self):
        src=self.root/'requirements'
        outside=Path(self.tmp.name)/'outside-requirements'
        src.rename(outside);src.symlink_to(outside,target_is_directory=True)
        self.assert_code(self.audit(),'UNSAFE_LINK','ERROR')

    def test_cyclic_link(self):
        p=self.root/'.multiagent/project.yaml';p.unlink();p.symlink_to(p.name)
        self.assert_code(self.audit(),'UNSAFE_LINK','ERROR')

    def test_special_file_rejected(self):
        p=self.root/'.multiagent/project.yaml';p.unlink();os.mkfifo(p)
        self.assert_code(self.audit(),'UNSUPPORTED_FILE','ERROR')

    def test_io_and_incomplete_scan_never_pass(self):
        real_scandir=cv.os.scandir
        def deny_project_fd(path):
            if isinstance(path,int):raise PermissionError('external secret')
            return real_scandir(path)
        with patch.object(cv.os,'scandir',side_effect=deny_project_fd):
            r=self.audit()
        self.assert_code(r,'IO_ERROR','ERROR')
        self.assertFalse(r['scan_complete'])
        self.assertNotIn('external secret',json.dumps(r))

    def test_offline_registry_denies_unknown_https_and_file_refs(self):
        from referencing.exceptions import Unresolvable
        with patch.object(socket,'socket',side_effect=AssertionError('network forbidden')):
            docs,reg,_=cv.schema_registry()
            self.assertEqual(len(docs),22)
            for ref in ('https://invalid.example/schema','file:///etc/passwd','unknown.schema.json'):
                with self.assertRaises(Unresolvable):reg.resolver().lookup(ref)
            self.assertEqual(self.audit()['status'],'PASS')

    def test_input_ref_is_not_executed_as_schema(self):
        (self.root/'.multiagent/project.yaml').write_text('$ref: file:///SECRET_EXTERNAL\n')
        with patch.object(socket,'socket',side_effect=AssertionError('network forbidden')):
            self.assert_code(self.audit(),'SCHEMA_VIOLATION','FAIL')

    def test_missing_or_modified_schema_resources(self):
        real=cv.resources.files('maef')
        fake=Path(self.tmp.name)/'fakepackage'
        shutil.copytree(real/'contract_schemas',fake/'contract_schemas')
        resource=next((fake/'contract_schemas/v1_1').glob('*.json'))
        for mode in ('tampered','missing'):
            if mode=='tampered':resource.write_text('{}')
            else:resource.unlink()
            with patch.object(cv.resources,'files',return_value=fake):
                self.assert_code(self.audit(),'SCHEMA_RESOURCE_INVALID','ERROR')

    def test_unknown_ref_inside_resource_is_fail_closed(self):
        fake=Path(self.tmp.name)/'reference-package'
        shutil.copytree(cv.resources.files('maef')/'contract_schemas',fake/'contract_schemas')
        p=fake/'contract_schemas/v1_1/project.schema.json'
        obj=json.loads(p.read_text());obj['$ref']='file:///SECRET_EXTERNAL'
        p.write_text(json.dumps(obj))
        hashes=dict(cv.SCHEMA_SHA256,**{p.name:hashlib.sha256(p.read_bytes()).hexdigest()})
        with patch.object(cv.resources,'files',return_value=fake), \
             patch.object(cv,'SCHEMA_SHA256',hashes), \
             patch.object(socket,'socket',side_effect=AssertionError('network forbidden')):
            self.assert_code(self.audit(),'SCHEMA_RESOURCE_INVALID','ERROR')

    def test_unexpected_semantic_failure_is_incomplete(self):
        with patch.object(cv,'_semantic_checks',side_effect=TypeError('SECRET')):
            r=self.audit()
        self.assert_code(r,'VALIDATION_INCOMPLETE','ERROR')
        self.assertTrue(r['skipped_checks'])
        self.assertNotIn('SECRET',json.dumps(r))

    def test_missing_dependencies_structured_and_lazy(self):
        real=__import__
        def deny(name,*args,**kwargs):
            if name=='yaml':raise ModuleNotFoundError(name)
            return real(name,*args,**kwargs)
        with patch('builtins.__import__',side_effect=deny):
            r=self.audit()
        self.assert_code(r,'DEPENDENCY_MISSING','ERROR')
        self.assertIn('[contracts]',r['installation_hint'])

    def test_unsupported_version_and_missing_inputs(self):
        self.assert_code(cv.validate_project(str(self.root),'2.0'),'UNSUPPORTED_SCHEMA_VERSION','ERROR')
        self.assert_code(cv.validate_project(None,'1.1'),'INPUT_REQUIRED','ERROR')
        self.assert_code(cv.validate_project(str(self.root/'missing'),'1.1'),'IO_ERROR','ERROR')

    def test_invalid_yaml_and_multiple_documents(self):
        for text in ('a: [\n','a: 1\n---\nb: 2\n','!!python/object/apply:os.system [echo forbidden]','[]'):
            (self.root/'.multiagent/project.yaml').write_text(text)
            self.assertEqual(self.audit()['status'],'FAIL')

    def test_empty_project_missing_descriptors(self):
        empty=Path(self.tmp.name)/'empty';empty.mkdir()
        self.assert_code(cv.validate_project(str(empty),'1.1'),'SEMANTIC_VIOLATION','FAIL')

    def test_readonly_files_directories_git_and_no_project_commands(self):
        subprocess.run(['git','init','-q',str(self.root)],check=True)
        (self.root/'dirty.txt').write_text('untracked')
        hooks=self.root/'.git/hooks'
        (hooks/'pre-commit').write_text('#!/bin/sh\ntouch FORBIDDEN\n')
        (hooks/'pre-commit').chmod(0o755)
        def snapshot():
            paths=[self.root,*self.root.rglob('*')]
            return {str(p.relative_to(self.root)):(p.read_bytes() if p.is_file() else None,p.stat().st_mode,p.stat().st_mtime_ns) for p in paths}
        before=snapshot()
        with patch.object(subprocess,'run',side_effect=AssertionError('no commands')), \
             patch.object(socket,'socket',side_effect=AssertionError('no network')), \
             patch('maef.storage.Store',side_effect=AssertionError('no database')):
            r=self.audit()
        self.assertEqual(r['status'],'PASS',r)
        self.assertEqual(snapshot(),before)
        self.assertFalse((self.root/'.maef').exists())
        self.assertFalse((self.root/'FORBIDDEN').exists())

    def test_cli_json_exit_codes(self):
        def invoke(version='1.1'):
            args=['maef','contract','validate','--path',str(self.root),'--schema-version',version]
            with patch.object(sys,'argv',args),redirect_stdout(io.StringIO()) as out:
                rc=cli.main()
            return rc,json.loads(out.getvalue())
        self.assertEqual(invoke()[0],0)
        (self.root/'.multiagent/project.yaml').write_text('bad: input')
        rc,r=invoke();self.assertEqual((rc,r['status']),(1,'FAIL'))
        rc,r=invoke('unknown');self.assertEqual((rc,r['status']),(2,'ERROR'))


if __name__=='__main__':unittest.main()
