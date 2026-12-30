"""Regression checks for the MAEF Issue #137 agent behavior contract."""
from pathlib import Path
import re
import unittest


ROOT = Path(__file__).resolve().parents[1]
CONTRACT = (ROOT / "skills/maef-native-development/references/08-agent-contract.md").read_text()
QUALITY = (ROOT / "skills/maef-native-development/references/04-git-and-quality.md").read_text()


class Issue137GateTests(unittest.TestCase):
    def test_dispatch_checks_authority_scope_dependencies_and_contract(self):
        for phrase in (
            "实施委派前门禁", "授权主体", "当前有效且未撤销/过期", "允许写入路径",
            "依赖任务状态", "测试要求与执行入口", "FAIL 或 UNKNOWN", "只读调查",
            "首次写入前复核", "不写入", "子任务合同", "停止条件",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, CONTRACT)
        for required in ("权威需求/任务来源", "实施授权原件引用", "验收标准",
                         "预期交付物", "禁止修改路径"):
            self.assertIn(required, CONTRACT)

    def test_agent_behavior_gate_is_not_runtime_enforcement(self):
        self.assertIn("不代表宿主工具会拦截", CONTRACT)
        self.assertIn("不是宿主工具权限拦截", CONTRACT)
        self.assertIn("Runtime 技术强制验证分开记录", QUALITY)

    def test_completion_gate_rejects_done_and_test_only_delivery(self):
        for phrase in ("不得仅凭子 Agent 汇报 `DONE`", "实际 Git diff", "修改路径",
                       "实现提交 SHA", "测试源码及版本", "输入", "环境", "执行命令",
                       "原始输出/报告", "退出码", "失败和未完成事项", "超出授权写集",
                       "测试代码单独提交不能证明"):
            self.assertIn(phrase, CONTRACT)
        self.assertIn("测试通过不自动等于需求验收通过", CONTRACT)

    def test_sha_evidence_and_progress_free_e01_e10(self):
        for phrase in ("精确实现 SHA", "REQUIRED_CURRENT", "相同 implementation SHA",
                       "E01", "E10"):
            self.assertIn(phrase, QUALITY)
        for item in range(1, 11):
            self.assertRegex(QUALITY, rf"\| E{item:02d} ")
        for varied in ("测试源码", "测试输入", "环境变量", "依赖版本", "STALE", "UNKNOWN"):
            self.assertIn(varied, QUALITY)

    def test_risk_scale_has_single_detailed_source_and_highest_level(self):
        self.assertEqual(QUALITY.count("## R0–R3 风险分级与回归范围"), 1)
        self.assertIn("最高适用等级优先", QUALITY)
        for risk in ("R0", "R1", "R2", "R3"):
            self.assertRegex(QUALITY, rf"\| {risk} \|")
        self.assertIn("R0 不豁免强制 CI", QUALITY)
        self.assertIn("唯一详细来源", CONTRACT)
        self.assertNotRegex(CONTRACT, r"(?m)^\| R[0-3] \|")
        self.assertIn("不按文件数量、代码行数、扩展名或作者自报等级缩小范围", QUALITY)

    def test_r0_forces_ci_sync_and_version_gates(self):
        section = QUALITY.split("## R0–R3 风险分级与回归范围", 1)[1].split("## ", 1)[0]
        for phrase in ("强制 CI", "版本同步", "Skill 同步"):
            self.assertIn(phrase, section)

    def test_completion_requires_separate_review_ci_and_acceptance(self):
        for phrase in ("独立 Review", "PR Head CI", "集成状态", "正式验收"):
            self.assertIn(phrase, CONTRACT)
        self.assertRegex(CONTRACT, re.compile(r"Progress 项目.*无 Progress 项目", re.S))

    def test_requested_negative_cases_and_r3_rules_are_explicit(self):
        for phrase in ("过期", "撤销", "范围不符", "FAIL 或 UNKNOWN", "缺项时先补齐",
                       "STALE", "NOT_RUN", "精确 SHA 不匹配", "R3"):
            self.assertIn(phrase, CONTRACT + QUALITY)
        for phrase in ("R3", "授权", "委派准入", "首次写入", "高后果交付",
                       "环境变量", "依赖版本", "测试源码", "测试输入"):
            self.assertIn(phrase, QUALITY)


if __name__ == "__main__":
    unittest.main()
