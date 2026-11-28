import unittest
from unittest.mock import patch
from scripts.policy_gate import check

GOOD_TASK = {"id":"TASK-001", "status":"approved","category":"implementation", "risk":"low", "allowed_paths":["src/**","tests/**"], "acceptance_criteria":["验证现有功能"]}

class PolicyTests(unittest.TestCase):
    @patch("scripts.policy_gate.changed_files",return_value=["src/example.py"])
    @patch("scripts.policy_gate.load_trusted_task",return_value=GOOD_TASK)
    def test_allows_scoped_file(self, *_):
        self.assertEqual(check("Task-ID: TASK-001", "base")["status"], "PASS")

    @patch("scripts.policy_gate.changed_files",return_value=["src/example.py","docs/architecture.md"])
    @patch("scripts.policy_gate.load_trusted_task",return_value=GOOD_TASK)
    def test_blocks_unapproved_file(self, *_):
        result=check("Task-ID: TASK-001", "base")
        self.assertEqual(result["status"],"BLOCK")
        self.assertIn("docs/architecture.md",result["out_of_scope"])

    @patch("scripts.policy_gate.changed_files",return_value=[".codex/config.toml"])
    @patch("scripts.policy_gate.load_trusted_task",return_value={**GOOD_TASK, "allowed_paths":["**"]})
    def test_blocks_protected_in_regular_task(self,*_):
        self.assertEqual(check("Task-ID: TASK-001", "base")["status"],"BLOCK")

    def test_rejects_unidentified_task(self):
        with self.assertRaises(ValueError):
            check("No task reference", "base")

if __name__=="__main__":
    unittest.main()
