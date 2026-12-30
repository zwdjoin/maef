# MAEF Issue #157：Skill-first Worktree 验证

## 范围与基线

- Backlog：[#157 Skill-first Codex Worktree 使用指导](https://github.com/zwdjoin/maef/issues/157)。当前实施按用户明确指令进行。
- 仓库：`zwdjoin/maef`；基线 main `d2e466608b170eb77f1bc82c5a02f6a1e991783a`；代码实现提交 `ba081bdcd041c1ceb068497c1f1e557705e667f0`。
- 分支：`feat/issue-157-worktree-skill`；实现 Worktree：`/workspace/maef-issue157`。
- 环境：持久化 Codex Cloud Environment，状态 observed running/connected；Task/Session 独立标识不可观察，记 `UNKNOWN`。
- 版本：`0.5.20` → `0.5.21`。没有发布 MAEF 版本。

## 实际检查结果

| 检查 | 结果 | 证据/边界 |
|---|---|---|
| 当前仓库、分支、Worktree 及工作区检查 | PASS | 从 main 基线新建独立工作区/功能分支；其他已存在 Worktree 未改动；新 Worktree 中 Git 状态干净。 |
| `python scripts/verify_skill_sync.py` | PASS | 三份 Skill 清单均匹配框架版本及源文件摘要。 |
| 目标测试 `pytest -q tests/test_skill_sync.py tests/test_package_skill_plugin.py tests/test_skill_plugin_package.py` | 47 passed，16 subtests passed | 覆盖 Worktree 规则路由、manifest、wheel、ZIP 输入及包输出。 |
| 全量 `/workspace/scratch/rules-audit-venv/bin/pytest -q` | 545 passed，231 subtests passed | 68.31 秒；运行时 MAEF import 核验为当前 Worktree 的 `src/maef`。 |
| 版本迁移检查 | PASS | `origin/main` SHA `d2e4666…` / 0.5.20 到实现 SHA `ba081bd…` / 0.5.21，恰好 patch +1。 |
| wheel 构建和 `verify_skill_sync.py --wheel` | PASS | `maef_core-0.5.21-py3-none-any.whl`，SHA-256 `3645d0f13091f07720438c470a10d5150ac919bbf7d994a5f487eaa596efcd52`；三份 Skill 文件逐项匹配。 |
| Skill/Plugin ZIP 构建与只读分发审计 | PASS | `maef-plugin.zip`、`maef-skill.zip`、`develop-cloud-environment-skill.zip`、`maef-worktree-skill.zip` 均 `BUILT` 且 `SOURCE_COMMIT_VERIFIED`；Worktree Skill 文件完整性/版本均 `MATCH`。 |
| `git diff --check` | PASS | 实现提交前通过。 |

首轮全量测试曾从共享虚拟环境导入旧 PR #164 Worktree 的 editable MAEF（0.5.19），导致 3 个进度测试失败。未修改进度实现；将该隔离虚拟环境重新指向本分支源码后，确认 `maef.__version__ == 0.5.21` 且 import 路径为本 Worktree，再运行全量测试通过。该首轮失败是环境来源错配，不作为忽略失败的理由。

## 宿主验收边界

- **Codex Cloud 单 Task Git Worktree 操作：**本 Task 实际使用独立 Git Worktree，并检查 `git worktree list`、分支、HEAD 和 Git 状态；因此仅证明当前可见环境中 Git Worktree 命令可用。
- **Cloud 跨 Task 文件/Worktree 持久化：**未启动另一个 Cloud Task 验证；`UNKNOWN`。不能由同一 Task 可见推出跨 Task 共享。
- **Codex Desktop Managed Worktree 与权限不足流程：**没有 Desktop 实测证据；`UNKNOWN`。规则仅声明核验/授权边界，没有声称系统强制执行。
- **并行两个 Agent：**没有以两个并发写入 Agent 执行真实压力验收；`UNKNOWN`。规则明确单 Worktree 单写入者，但不声称 Skill/Git 提供互斥。
- **Skill 宿主发现/Loaded：**仓库 `.agents/skills/maef-worktree` 链接和包文件只证明存在分发入口；实际宿主发现、启用和 Loaded 均 `UNKNOWN`。
- **Runtime/Gate：**未增加 Worktree Manager、Registry、Lease/Fencing、强制写入代理或专用 CLI/Gate；没有声明这些行为已由 MAEF 技术拦截。

这份记录是实现与可观察验证结果，不代表所有建议的 Desktop/跨 Task 宿主验收完成。后续若取得相应宿主条件，可更新本记录并追加证据；不需要为 UNKNOWN 推导新的基础设施需求。
