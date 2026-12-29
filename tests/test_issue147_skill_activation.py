"""Contract regression tests for MAEF Issue #147 Skill activation boundaries."""
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]
AGENTS = (ROOT / "AGENTS.md").read_text(encoding="utf-8")
TEMPLATE = (ROOT / "src/maef/deployment_templates/AGENTS.md").read_text(encoding="utf-8")
SKILL = (ROOT / "skills/maef-native-development/SKILL.md").read_text(encoding="utf-8")
RULE_SOURCES = (ROOT / "skills/maef-native-development/references/00-rule-sources.md").read_text(encoding="utf-8")
CONTRACT = (ROOT / "skills/maef-native-development/references/01-skill-activation.md").read_text(encoding="utf-8")


class SkillActivationContractTests(unittest.TestCase):
    def test_project_entrypoints_require_rules_but_make_activation_host_dependent(self):
        for source in (AGENTS, TEMPLATE):
            with self.subTest(source="AGENTS entrypoint"):
                self.assertIn("必须读取并遵守", source)
                self.assertIn("取决于宿主能力", source)
                self.assertIn("UNKNOWN", source)
                self.assertIn("无依赖且已授权的工作可继续", source)
                self.assertNotIn("必须显式激活已安装的 `$maef-native-development`", source)
                self.assertNotIn("只继续用户明确允许的只读检查", source)

    def test_skill_routes_unknown_or_unsupported_activation_to_authoritative_rules(self):
        self.assertIn("不支持或状态不可观测", SKILL)
        self.assertIn("读取项目 `AGENTS.md`", SKILL)
        self.assertIn("UNKNOWN", SKILL)
        self.assertIn("不得把读取规则说成已激活或已加载", SKILL)
        self.assertIn("references/01-skill-activation.md", SKILL)
        self.assertIn("Skill 激活与规则读取契约", RULE_SOURCES)

    def test_contract_keeps_evidence_dimensions_separate(self):
        for state in ("SUPPORTED", "UNSUPPORTED", "UNKNOWN", "AVAILABLE", "MISSING", "MISMATCH",
                      "INSTALLED", "NOT_INSTALLED",
                      "DISCOVERED", "ACTIVATED", "READ", "LOADED"):
            with self.subTest(state=state):
                self.assertIn(f"`{state}`", CONTRACT)
        self.assertIn("`READ` 不表示 `ACTIVATED`", CONTRACT)
        self.assertIn("Skill 激活、读取或加载均不构成实施授权", CONTRACT)
        self.assertIn("文件存在、仓库 checkout 或已被打包只证明可用性，不证明已安装", CONTRACT)

    def test_rule_source_matrix_covers_native_cloud_consumers_and_distribution(self):
        matrix = CONTRACT.split("## 规则来源矩阵", 1)[1].split("### 兼容与回滚", 1)[0]
        for source in ("MAEF 根 `AGENTS.md`", "deployment_templates/AGENTS.md", "Native Skill",
                       "references/00-rule-sources.md", "Cloud environment Skill", "PR #142",
                       "消费项目根 `AGENTS.md`", "sync.json", "verify_skill_sync.py",
                       "Wheel", "Native Skill/Plugin ZIP", "MAEF CLI/Runtime"):
            with self.subTest(source=source):
                self.assertIn(source, matrix)
        self.assertIn("Cloud setup/toolchain 的安装、激活和验证脚本", matrix)
        self.assertIn("不证明语义、安装、宿主发现或激活", matrix)
        self.assertIn("仍有效", matrix)
        self.assertIn("不得由 MAEF 批量改写", CONTRACT)
        self.assertIn("回滚本契约", CONTRACT)

    def test_repeatable_scenarios_cover_fallback_blocking_and_authorization(self):
        for scenario in "ABCDEFG":
            with self.subTest(scenario=scenario):
                self.assertRegex(CONTRACT, rf"(?m)^\| {scenario}：")
        self.assertIn("宿主不支持激活", CONTRACT)
        self.assertIn("激活状态未知", CONTRACT)
        self.assertIn("阻断依赖该 Skill 内容的操作", CONTRACT)
        self.assertIn("只阻断第一项，继续第二项", CONTRACT)
        self.assertIn("不得执行产品写入", CONTRACT)

    def test_existing_consumer_agents_are_not_implicitly_rewritten(self):
        self.assertIn("已有消费项目的 `AGENTS.md` 不因 MAEF 更新而自动改写", CONTRACT)
        self.assertIn("不自动编辑消费项目", CONTRACT)


if __name__ == "__main__":
    unittest.main()
