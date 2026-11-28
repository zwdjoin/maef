import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

SPEC=importlib.util.spec_from_file_location("engine",Path(__file__).parents[1]/"scripts"/"engine.py")
engine=importlib.util.module_from_spec(SPEC); SPEC.loader.exec_module(engine)

class EngineTest(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.repo=Path(self.tmp.name)/"repo"; engine.init(self.repo)
        engine.create_task(self.repo,"TASK-1","test",["src/a.py"],[])
        self.d=engine.task_dir(self.repo,"TASK-1")
    def tearDown(self): self.tmp.cleanup()
    def fill(self,name,body="# x\n\ncomplete\n"):(self.d/name).write_text(body)
    def test_open_high_assumption_blocks(self):
        self.fill("minimal-change.md"); self.fill("api-evidence.md")
        self.assertEqual(engine.gate_check(self.repo,"TASK-1"),1)
    def test_complete_evidence_passes(self):
        self.fill("requirements.md","# Requirements\n\n## ASSUMPTION\n- impact=high; status=validated; ok\n")
        self.fill("minimal-change.md"); self.fill("api-evidence.md")
        self.assertEqual(engine.gate_check(self.repo,"TASK-1"),0)
    def test_two_failures_require_rca(self):
        self.fill("requirements.md","# Requirements\n\nvalidated\n"); self.fill("minimal-change.md"); self.fill("api-evidence.md")
        engine.attempt(self.repo,"TASK-1","failed",""); engine.attempt(self.repo,"TASK-1","failed","")
        self.assertEqual(engine.gate_check(self.repo,"TASK-1"),1)
        self.fill("rca.md"); self.assertEqual(engine.gate_check(self.repo,"TASK-1"),0)
    def test_risk_needs_approval(self):
        engine.create_task(self.repo,"TASK-2","risk",["security/a"],["permission-model"]); d=engine.task_dir(self.repo,"TASK-2")
        for n in ("requirements.md","minimal-change.md","api-evidence.md"):(d/n).write_text("# x\n\nok\n")
        self.assertEqual(engine.gate_check(self.repo,"TASK-2"),1)
        (d/"approval.md").write_text("# Approval\n\napproved\n")
        self.assertEqual(engine.gate_check(self.repo,"TASK-2"),0)
    def test_changes_need_regression(self):
        self.fill("requirements.md","# Requirements\n\nvalidated\n"); self.fill("minimal-change.md"); self.fill("api-evidence.md")
        engine.add_change(self.repo,"TASK-1",["src/a.py"],[])
        self.assertEqual(engine.gate_check(self.repo,"TASK-1"),1)
        engine.add_change(self.repo,"TASK-1",["src/a.py"],["python -m unittest"])
        self.assertEqual(engine.gate_check(self.repo,"TASK-1"),0)
