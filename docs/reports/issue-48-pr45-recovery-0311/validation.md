# MAEF 0.3.11 — IMU Analyzer PR #45 恢复验收报告

## 结论

**PARTIAL**。0.3.11 已通过实时远端查询识别 PR #45 已合并、最终 Head `a6e298811882a48d547c0c7f8d59b4a3dbc7b912`、Merge Commit `dd8483d0f2926d8de47dcf49c8ce3395a8c74648`，且 C4 仍为 `IN_PROGRESS`、正式验收为 `UNKNOWN_NOT_INFERRED`。但恢复结果没有发现 HANDOVER 的过期叙述，也没有将未填写 `pull_requests` 的 C4 与 PR #45 建立任务级关联或明确给出该缺失关联的诊断；因此不能判 PASS。

## 环境和安装

- MAEF 仓库基线：`zwdjoin/maef` main `acb0ab52582c2cd67c76a879df3e462d3e96a433`，`pyproject.toml` 与包版本均为 0.3.11。
- 为避免覆盖已有环境，使用独立 venv `/tmp/maef-0.3.11-validation-env` 和 detached worktree `/workspace/work/maef-0.3.11-validation` 安装源码 editable。
- `which maef` 指向该 venv；`maef --version` 为 `0.3.11`；`pip show maef-core` 为 0.3.11 且 editable project 指向该 worktree；`maef.__file__` 指向同一工作树的 `src/maef/__init__.py`，`maef.__version__` 为 0.3.11。未发现该隔离环境被旧 editable 安装污染。

## IMU Analyzer 只读基线

- 仓库：`zwdjoin/imu-analyzer`，分支 `main`，HEAD `dd8483d0f2926d8de47dcf49c8ce3395a8c74648`。
- 恢复前后工作树均干净；`.maef/progress.json` SHA256 前后均为 `b80ba6a77f283111ec3186b044acf484692603b13f6cc88d9bb23edcbba8c92c`，revision 87 未变。
- 当前 checkpoint 仍记录旧 Head `dd1906c12e4e1ddeb8252aee9521f3c1913eef5b`，并在 next_action 中写 PR #45 已打开、等待新 Head CI/复评及合并。
- HANDOVER 当前恢复入口同样保留“PR #45 已打开/等待门禁合并”的历史状态描述。
- C4 (`M4-EMBEDDED-COLLECTOR-C4`) 阶段为 `IN_PROGRESS`，实现提交 `f5ce773b0f139c79f72585f9de3ebbd9568af402`；任务定义没有 `pull_requests` 字段。

## 实际执行

执行命令：

```bash
maef progress recover --project . --remote --summary
```

退出码：`1`；结果状态：`NEEDS_REVALIDATION`；远端查询：`AVAILABLE`，实时 refs 与 PR 查询均可用。stderr 为空。

PR #45 远端记录为 `MERGED`，base 为 `main`，最终 Head 为 `a6e2988…`，Merge Commit 为当前 main `dd8483d…`；PR Head 上 Python 3.11 与 3.12 CI 均成功。历史 Head `dd1906c…` 与最终 Head 不同。恢复结果正确识别了 PR 状态和 SHA，没有把历史 Head 当作最终 Head。

## 关键行为对照

| 检查项 | 实际结果 |
|---|---|
| PR #45 合并事实、Final Head、Merge Commit | **识别正确**，实时远端数据显示 MERGED / `a6e2988…` / `dd8483d…`。|
| Git 集成关系 | PR merge SHA 就是当前 `origin/main`/HEAD；当前 mainline comparison 显示没有领先提交。 |
| HANDOVER 过期摘要 | **漏报**。`handover.consistency.status=NO_EXPLICIT_GIT_REFERENCES`，`stale_current_summaries=[]`，未指出当前文字与实时 PR 状态冲突。 |
| Revision 87 checkpoint 落后 | **未形成明确过期诊断**。输出仍展示旧 checkpoint 和当前 main，但 `mainline_advancements=[]`；也没有明确将 `dd1906c…` 与 `a6e2988…` 的变化作为 checkpoint stale 项指出。 |
| C4 与 PR #45 的任务关联 | **未建立/未明确报告缺失关联**。`task_pr_reconciliation` 为空；C4 没有 PR 引用，恢复输出没有将提交 `f5ce773…` 经 PR #45 commit list/集成证据连起来，也没有专门提示关联缺失为 UNKNOWN。 |
| C4 阶段及 TBOX 验收边界 | **正确保守**。C4 保持 `IN_PROGRESS`；正式验收为 `UNKNOWN_NOT_INFERRED`，没有自动标记 DONE。 |
| 测试证据 | 原测试记录保留为 `PASS`，但适用性/集成状态仍是 `UNKNOWN_NEEDS_REVIEW`；没有历史快照时未伪造 VERIFIED。失败测试数为 0，未知测试数 197。 |

## 判断

PR #91/#92 的恢复能力在此案例中完成了远端 PR 状态发现，并保留了测试证据未知状态和正式验收边界；但它们没有补足本案例所需的两种项目级诊断：自然语言 HANDOVER 摘要与 GitHub 事实冲突、以及未显式关联 PR 的任务通过提交历史可能建立/说明的关联。当前只能确认 MAEF 没有把 C4 错误标为完成；不能说它已正确报告 C4 对 PR 的未关联状态。

退出码 1 / `NEEDS_REVALIDATION` 是恢复判定，不是本案例测试失败；197 条未知及旧证据需要复核也不代表历史测试执行失败。报告没有修改项目账本、HANDOVER、代码或 Git 引用，也没有运行产品测试。

## 原始证据

- 完整 JSON stdout：`recovery-output.json` (本目录，完整 JSON stdout)，SHA256 `3cd6c75ee1731c1e22a70379ae2bd2dcee0a0a01ba3cacbfe9e50ac6606a97d3`。
- stderr：`recovery-stderr.txt` (本目录，空 stderr)，0 bytes（空 stderr）。
- 项目 progress 文件前后 SHA256：`b80ba6a77f283111ec3186b044acf484692603b13f6cc88d9bb23edcbba8c92c`。
- 仓库工作树恢复后保持干净，HEAD 未变化。

## 后续建议

按本任务授权，仅提交此验证报告；暂不修改 MAEF 或 IMU Analyzer。若要补齐漏报，应另行最小化修复 MAEF 通用的 HANDOVER 当前摘要对账，以及无显式 `pull_requests` 时对 PR/任务提交关系的可解释诊断；修复前由维护者决定是否启动实现任务。
