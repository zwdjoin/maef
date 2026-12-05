# 会话内主动 PR 评审触发验证

## 范围与授权

沿用 `management/tasks/DEVLOOP-001-实施与验收计划.md` 中的 REQ-DL-01 局部授权，仅调整 MAEF 原生协作 Skill，复用独立 Reviewer、现有 GitHub PR/CI、分支规则与交接记录。没有新增 Python 模块、外部评审服务、调度器、数据库或审批机制。

PR #45 是本轮真实验证对象。该PR最初为草稿，内容只有主动评审范围和验收标准；接管时发现其无审查结论。Codex 主 Agent 未等用户再次提醒，先核对授权/PR head与已有评审，再继续本任务并安排在实现后触发独立 Reviewer。PR branch `docs/automatic-review-trigger` 先合并当时最新 main `f3ff834e53daf96231b74301c00a12806f81a180`，保留 #43/#44 主线成果；对齐提交 `3ef42260151175dc443bbe2da462a7d973b14ae5`。

## 现有能力与本轮改动

现有 Skill 已要求风险评审、独立 Reviewer、评审结果绑定精确 head、PR/CI/仓库门禁核对和评审记录留在 GitHub。实际缺口是：没有明确规定主 Agent 在接管已有授权 PR 时主动触发评审；没有规定跨会话检查当前 PR head 并复用同 SHA 有效结论；阻断整改后重新评审的触发条件不够直接。

本轮在现有 Skill 的 Git/持续集成规则中补入：授权 PR 创建/更新/会话恢复时主动检查当前 head、范围、状态与已有评审；同 SHA、同范围且无新阻断时复用已记录结论；新 head/范围变化/新阻断时对最新 head 重评；阻断意见在授权内修复并运行必要测试后回到原 PR 复评；没有独立 Reviewer 或证据时不放行；评审若未被分支保护的必需检查强制，评审完成前不启用可能提前合并的 Auto-merge。跨会话仅在会话恢复时继续，不承诺后台触发。

## 当前本地验证

- `python3.11 scripts/verify_skill_sync.py --refresh --review-note 'PR #45：加入会话内主动PR评审、跨会话接管及阻断整改复评规则；复用现有Reviewer与GitHub流程。'`：退出码 0，显式刷新同步摘要。
- `python3.11 scripts/verify_skill_sync.py`：退出码 0，`PASS`。
- `python3.11 -m unittest discover -s tests -p test_skill_sync.py -v`：退出码 0，11 项通过。
- `PYTHONPATH=src /private/tmp/maef-pr40-venv/bin/python -m pytest -q tests`：退出码 0，229 项通过、38 个 subtests 通过（39.76s）。
- `git diff --check`：退出码 0。

以上验证同步工具行为，不单独证明自然语言触发规则。固定实现提交 `1fc47716d662cd55d1930c90a1511c55c4ec1bc0` 已通过 `python3.11 scripts/package_skill_plugin.py --commit 1fc47716d662cd55d1930c90a1511c55c4ec1bc0 --output-dir /private/tmp/maef-pr45-plugin-build`，退出码0。产物为临时目录的 Plugin/Skill ZIP；报告显示 sync.json SHA-256 `46787ca30f8977656e7c60aa2866c020c27af6559a80b736ac4100bfde582395`，Plugin版本 `0.1.0+g1fc47716d662cd55d1930c90a1511c55c4ec1bc0.s46787ca30f8977656e7c60aa2866c020c27af6559a80b736ac4100bfde582395`。随后仅在PR分支补写本报告和状态入口，Skill字节未变。PR分支更新后的完整CI、真实独立评审触发、跨会话恢复接管、同SHA评审复用和最终复评尚待执行；此处不提前标记通过。
