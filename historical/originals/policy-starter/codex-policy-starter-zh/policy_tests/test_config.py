"""对中文版配置包的 TOML 与任务 JSON 进行基本结构校验。"""
from pathlib import Path
import json
import tomllib
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]

class ConfigTests(unittest.TestCase):
    def test_agents_exist_with_chinese_guidance(self):
        roles = {"coordinator", "requirements", "designer", "developer", "tester", "reviewer"}
        self.assertEqual({p.stem for p in (ROOT / ".codex" / "agents").glob("*.toml")}, roles)
        for role in roles:
            data = tomllib.loads((ROOT / ".codex" / "agents" / f"{role}.toml").read_text(encoding="utf-8"))
            self.assertEqual(data["name"], role)
            self.assertTrue(data["description"])
            self.assertRegex(data["developer_instructions"], r"[\u4e00-\u9fff]")

    def test_project_config(self):
        data = tomllib.loads((ROOT / ".codex" / "config.toml").read_text(encoding="utf-8"))
        self.assertEqual(data["sandbox_mode"], "workspace-write")
        self.assertTrue(data["agents"]["enabled"])

    def test_sample_task_is_not_approved(self):
        sample = json.loads((ROOT / "tasks" / "approved" / "TASK-001.json").read_text(encoding="utf-8"))
        self.assertEqual(sample["status"], "draft")
        self.assertEqual(sample["id"], "TASK-001")

if __name__ == "__main__":
    unittest.main()
