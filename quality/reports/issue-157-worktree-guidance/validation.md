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

## 规则精简

在保留现有主题与门禁的前提下，压缩 `04-git-and-quality.md` 并去掉与 `08-agent-contract.md` 重复的 Reviewer 生命周期说明；04 保留 GitHub 合并约束，Reviewer 触发、身份和记录统一引用 08。Worktree 规则仍由 04 唯一维护，恢复规则只链接到其 Worktree 小节。

| 指标 | 原版（head `1f904b9`） | 精简后 |
|---|---:|---:|
| 行数 | 102 | 69 |
| 词数（`wc -w`） | 483 | 279 |
| 字节数 | 17,784 | 8,309 |

字节减少 53.3%；这是文件大小变化，不折算或声称 Token 节省比例。

## 验证记录

以下是本 PR 收敛后规则与分发体系的本地验证；最终提交 SHA 由 PR #169 和对应 GitHub CI 记录。旧独立 Skill 方案的测试结果不用于证明本版本通过。

| 检查 | 结果 |
|---|---|
| `python scripts/verify_skill_sync.py` | PASS，Native/Cloud 两份既有 Skill manifest 一致 |
| `python scripts/verify_skill_sync.py --check-version-transition --base-ref d2e4666 --head-ref HEAD` | PASS，0.5.20 → 0.5.21，patch +1 |
| `pytest -q tests/test_skill_sync.py tests/test_issue137_gates.py tests/test_issue148_independent_reviewer.py` | 55 passed，46 subtests passed |
| `pytest -q` | 544 passed，228 subtests passed |
| `python scripts/package_skill_plugin.py --output-dir /tmp/maef-issue157-compact-plugin` | PASS；生成 Plugin、Native Skill 和 Cloud Skill 包，来源 SHA 为实现提交 |
| wheel 构建及 `python scripts/verify_skill_sync.py --wheel /tmp/maef-issue157-compact-wheel/maef_core-0.5.21-py3-none-any.whl` | PASS；wheel SHA-256 `05c18bd6766403ea0f631304d002dc651a2b4ccc72e3d3e6bf36af24ccc0828a` |
| `git diff --check` | PASS |

PR #169 当前 head 的 GitHub CI 及独立评审需按精确 head 单独核验；旧 head 的状态不继承到新 head。


## 2026-12-30 补充修订与最终验证

在原 PR 分支继续补充 Worktree 角色与生命周期约束，未新增 Skill 或运行时能力：

- 当前工作区默认承担集成工作区；只有并行写入、隔离验证或宿主路径约束确有需要时才单独创建 Integration Worktree。
- 独立集成 Worktree 由主 Agent 独占写入；子 Agent 只写入各自 Worktree。
- 明确 Worktree 与分支生命周期独立，分别检查和清理。
- 清理前核对 `git worktree list --porcelain`、脏状态、未提交/未推送提交、PR、使用者和后续依赖。
- 禁止 `--force` 或文件系统递归删除绕过 Git 脏状态保护；`git worktree prune` 仅用于已确认目录不存在的失效登记。

新增 3 项回归测试，分别验证角色/生命周期隔离、Git 安全清理和创建/恢复前置检查。

实现提交：`f8081777794c570fe60b4ca0b3b5cab19d80be26`。最终 PR Head（包含本验证报告）：`78e1c5b7d3446e081ad2e523400c9a4f04f3ccb0`。

| 检查 | 实现提交验证结果 |
|---|---|
| 完整测试套件（Python 3.11） | 547 passed，228 subtests passed |
| 完整测试套件（Python 3.12） | 547 passed，228 subtests passed |
| 完整测试套件（Python 3.13） | 547 passed，228 subtests passed |
| Base 安装矩阵（Python 3.11/3.12/3.13） | 全部 PASS |
| Native / Cloud Skill 同步及版本迁移检查 | PASS |
| 环境验证、历史资料验证 | PASS |
| Wheel 资源及 checkout 外功能验证 | PASS |
| MAEF Docs CI（实现提交） | PASS，Run 52706018915 |
| MAEF Python CI（实现提交） | PASS，Run 52706018920 |

首次回归运行发现一处测试断言与恢复规则原文措辞不一致；修正断言后，在实现提交上三个 Python 版本的完整测试均通过。失败的旧 Head 结果不作为最终验证依据。

PR 最终 Head `78e1c5b7d3446e081ad2e523400c9a4f04f3ccb0` 的后续 CI：MAEF Docs Run `52706342790`（document-contract PASS）；MAEF Python Run `52706342839`（Python 3.11/3.12/3.13 的 base 与 contracts 六个 jobs 全部 PASS）。contracts jobs 分别报告 547 passed、228 subtests passed；base jobs 中安装、46 项回归、handover、多 Agent 示例、Skill 同步、版本递增、环境验证及历史资料验证均 PASS；contracts jobs 中历史资料副本及 Wheel checkout 外资源验证均 PASS。
