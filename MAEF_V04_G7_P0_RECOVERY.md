# G7-P0 任务恢复点

- 日期：2026-12-19
- worktree：`.worktrees/g7-p0-codex-data`
- 分支：`research/g7-p0-codex-data`
- 起始 HEAD：`3f6c925687261d42fc063b763089b8faad0a18fd`（检查时 `origin/main`）
- 本任务未修改 G7 产品代码、main、用户 Codex 配置、Skill/Plugin 或消费项目。
- 产物：`G7_CODEX_CAPABILITY_REPORT.md`、`G7_CODEX_FIELD_MATRIX.md`、`G7_CODEX_RECOMMENDATION.md`、`G7_CODEX_RAW_EVIDENCE/`。
- 隔离样例项目：`G7_CODEX_RAW_EVIDENCE/test-input.txt`。
- CLI：`codex-cli 0.179.0`。
- 实测：单轮 CLI、同一 Session 三轮且跨进程 resume、单次父 Agent 委派一子 Agent。原始 JSONL 与 stderr 在 evidence 目录。
- Desktop：`cua.getApp("com.openai.codex")` 被宿主以安全策略拒绝，未绕过；Desktop 用量 UNKNOWN。
- 主结论：CLI 以累计快照提供部分可靠 usage；同 Session 差分复算通过。无 Model ID、子 usage/包含关系或真实费用；Desktop UNKNOWN。
- 兼容性发现：MAEF 现有 rollout parser 读取的 `token_count` schema 与本机 CLI `--json` event schema 不同，需另行授权设计适配，不属于本任务修改范围。
- 复算：`python3 G7_CODEX_RAW_EVIDENCE/recalculate.py`，所有 B 样本累计字段“增量和=最后快照”。
- git 状态在报告写入后待最终检查；不要把 `release/0.4.0` 根工作区中的既有 untracked `.worktrees/` 误认为本任务的改动。
