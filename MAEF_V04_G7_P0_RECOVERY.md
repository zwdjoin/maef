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

## 多环境采集续作恢复点（2026-12-19）

- PR #124 仍在 `docs/g7-p0-codex-capability-report`，未改 main、0.4.0 发布资产、全局 Codex 配置或消费项目。
- 新增本机 0.179.0 rollout 脱敏 allowlist 投影，引用三个已知测试 Session；原始 rollout 留本机，不上传。三份 SHA 和字段计数见 `G7_CODEX_RAW_EVIDENCE/codex-rollout-evidence-manifest.json`。
- adapter 原型支持精确 Session ID 发现、response usage/schema、Model/Turn/parent thread 来源，忽略重叠 token_count 视图，并在父子计量关系未知时使组合总量 UNKNOWN。
- Python 3.11.17：usage + Codex adapter + benchmark 88 passed；3.12/3.13 与 Docs CI 待 PR 最终 Head 推送后由 GitHub 执行。
- Cloud：CLI 按 thread resume 成功但 usage 全零，无 local rollout；真实 Token `UNKNOWN`。Desktop UI 访问仍被宿主拒绝；ChatGPT Usage 自动读取无当前账号权限。
- 独立复算：`python3 G7_CODEX_RAW_EVIDENCE/recalculate_native_rollout.py`；结果 `native-rollout-independent-recalculation.json`。父/子总量 UNKNOWN。
- PR 保持 Open；下一步评审和本轮最终 CI，无 main merge/release。
- 解析器代码/测试 commit：`c75d998b5078e31aaf7a9e7bf83d66a83fb6b7ef`（包含 `0ac73f6` 主实现）；独立 Reviewer 对父子未知、累计失配和 symlink traversal 处理复评无阻断。精确最终 PR Head 的 CI 尚待完成。
- GitHub 首轮 PR merge-ref `553ce0a323018a34d1ffe3093e05c2bac39d3dd9` 的 Docs CI 通过；Python 3.11 有 466 passed、77 subtests passed 和 1 个插件包测试失败，原因是 runtime digest manifest 未刷新，3.12/3.13 jobs 后续取消。提交 `a458910ed7fee8493b6700a637cf54ec90e1990c` 刷新 `sync.json` 后，verify_skill_sync PASS、skill sync/plugin/usage 118 passed、全量 pytest 467 passed/77 subtests passed。待推送最新 Head 后重跑 GitHub CI。
