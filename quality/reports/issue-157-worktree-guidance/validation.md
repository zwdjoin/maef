# MAEF Issue #157：Worktree 规则整合与验证

## 范围与决定

Issue #157 提出了独立 Worktree Skill。按用户后续明确的维护偏好，本次将其收敛到 MAEF 现有规则：Native Skill 的 Git/质量规则是仓库内 Worktree 选择、写入边界、接续、集成与清理的唯一详细来源；恢复规则链接回该来源；Cloud Skill 只维护 Cloud Task 隔离与持久化边界。未新增 Skill、CLI、运行时、注册表或调度能力。

原 Issue 与 PR 中关于“独立 Skill”的表述不能视为已采纳的最终设计；这是为减少重复发现、同步和分发维护成本而作的范围调整。PR #169 保持 Draft/OPEN，不合并。

## 规则覆盖

- 先检查现有工作区、分支占用、脏状态、同批次 Worktree 和路径，再决定是否创建。
- 无并行写入、隔离实验或恢复需要时复用当前工作区；只读任务不创建 Worktree。
- 一个 Worktree 同时只允许一个写入执行者；并行写入分开分支和 Worktree。
- 接续时核对路径、分支、HEAD、脏状态、未推送提交及关联任务/PR。
- 集成前检查基线、重复提交、工作区状态、冲突和验证证据；默认 cherry-pick，必要时按项目规则 merge。
- 集成与清理前检查成果、验证、使用者、PR 和未交付状态；未合并或仍有价值的成果不得删除。
- 宿主权限不足时遵循宿主允许范围，不通过符号链接绕过边界。
- Cloud Task 之间的持久性保持 UNKNOWN，除非取得独立实测证据。

## 验证记录

以下是本 PR 收敛后规则与分发体系的本地验证；最终提交 SHA 由 PR #169 和对应 GitHub CI 记录。旧独立 Skill 方案的测试结果不用于证明本版本通过。

| 检查 | 结果 |
|---|---|
| `python scripts/verify_skill_sync.py` | PASS，Native/Cloud 两份既有 Skill manifest 一致 |
| `python scripts/verify_skill_sync.py --check-version-transition --base-ref d2e4666 --head-ref HEAD` | PASS，0.5.20 → 0.5.21，patch +1 |
| `pytest -q tests/test_skill_sync.py tests/test_package_skill_plugin.py tests/test_skill_plugin_package.py` | 46 passed，13 subtests passed |
| `pytest -q` | 544 passed，228 subtests passed |
| `python scripts/package_skill_plugin.py --output-dir /tmp/maef-issue157-revised-plugin` | PASS；生成 Plugin、Native Skill 和 Cloud Skill 包，来源 SHA 为实现提交 |
| wheel 构建及 `python scripts/verify_skill_sync.py --wheel /tmp/maef-issue157-revised-wheel/maef_core-0.5.21-py3-none-any.whl` | PASS；wheel SHA-256 `6ab4b3e86fd04ffa75af7e665e58a52cbf43a8436b5c5aed640e88d0978f05e5` |
| `git diff --check` | PASS |

PR #169 当前 head 的 GitHub CI 及独立评审需按精确 head 单独核验；旧 head 的状态不继承到新 head。
