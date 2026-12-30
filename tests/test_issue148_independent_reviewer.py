"""Contract regression tests for MAEF Issue #148 independent PR review."""
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]
CONTRACT = (ROOT / "skills/maef-native-development/references/08-agent-contract.md").read_text(encoding="utf-8")
QUALITY = (ROOT / "skills/maef-native-development/references/04-git-and-quality.md").read_text(encoding="utf-8")


class IndependentReviewerWorkflowTests(unittest.TestCase):
    def test_reviewer_retrieves_primary_evidence_independently(self):
        for phrase in ("从仓库/GitHub 重新读取当前 PR diff", "原始 Issue/验收条件",
                       "直接核验当前 CI", "开发者摘要不能作为唯一依据"):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, CONTRACT)

    def test_review_evidence_binds_identity_scope_base_head_and_time(self):
        for field in ("repository:", "pull_request:", "base_sha:", "head_sha:", "review_contract:",
                      "scope:", "developer_instance:", "reviewer_instance:", "reviewer_github_login:",
                      "instance_separation_evidence:", "independence_status:",
                      "reviewed_at_utc:", "evidence:", "technical_result:", "github_review:",
                      "github_review_login:", "formal_approval_gate:"):
            with self.subTest(field=field):
                self.assertIn(field, CONTRACT)
        for result in ("PASS", "PASS_WITH_CHANGES", "FAIL", "INCOMPLETE", "STALE"):
            self.assertIn(result, CONTRACT)

    def test_technical_review_is_separate_from_github_approval(self):
        self.assertIn("技术评审状态与 GitHub Review 状态分开记录", CONTRACT)
        self.assertIn("技术 `PASS` 或 `COMMENT` 都不等于正式 `APPROVE`", CONTRACT)
        self.assertIn("更换会话/Agent 不会变成非作者审批身份", CONTRACT)
        self.assertIn("formal_approval_gate: NOT_REQUIRED | PENDING | SATISFIED | UNKNOWN", CONTRACT)
        self.assertIn("必须由满足规则的真实非作者账号完成", CONTRACT)

    def test_new_head_invalidates_old_review_and_preserves_history(self):
        self.assertIn("旧结论默认 `STALE`", CONTRACT)
        self.assertIn("保留历史评审，不覆写旧 SHA 记录", CONTRACT)
        self.assertIn("针对新 Head 重评", CONTRACT)
        self.assertIn("修复和最新 Head 复评", CONTRACT)

    def test_unverifiable_or_same_execution_instance_fails_closed(self):
        self.assertIn("执行实例相同", CONTRACT)
        self.assertIn("记录 `FAIL`，不得计作独立评审", CONTRACT)
        self.assertIn("无法核验", CONTRACT)
        self.assertIn("记录 `INCOMPLETE`", CONTRACT)
        self.assertIn("不得给出技术 `PASS` 或 `PASS_WITH_CHANGES`", CONTRACT)
        self.assertIn("不得满足依赖独立评审的合并门禁", CONTRACT)
        self.assertIn("只有 `independence_status: VERIFIED`", CONTRACT)
        self.assertIn("UNKNOWN` 必须记 `INCOMPLETE`", CONTRACT)

    def test_no_reviewer_or_unknown_gate_blocks_only_protected_merge(self):
        self.assertIn("无法实际委派 Reviewer", CONTRACT)
        self.assertIn("在门禁满足前不得合并", CONTRACT)
        self.assertIn("不改变保护规则", CONTRACT)
        self.assertIn("若仓库要求正式审批", QUALITY)
        self.assertIn("评论不能代替 GitHub 正式账户审批", QUALITY)

    def test_reviewer_lifecycle_is_session_scoped_not_background_scheduling(self):
        self.assertIn("主 Agent 对开放 PR", CONTRACT)
        self.assertIn("宿主停止后不承诺后台自动触发", QUALITY)
        self.assertIn("CI、技术评审、正式审批和可合并状态是不同门禁", CONTRACT)


if __name__ == "__main__":
    unittest.main()
