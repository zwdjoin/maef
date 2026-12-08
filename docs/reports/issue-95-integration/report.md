# MAEF Issue #95 集成与消费项目复验

日期：2026-12-08  
MAEF 仓库：`zwdjoin/maef`  
消费项目只读工作树：`/workspace/work/imu-analyzer-validation`

## 结论

- **REVIEW_PASSED**：非作者独立技术评审绑定 PR #98 最终 head，无阻断。GitHub 正式 Review submissions 为空；这不是账户审批。
- **PR_CI_PASSED**：PR 最终 head 的 7 项必需检查全部成功。
- **MERGED**：PR #98 已用 Merge Commit 合入。
- **INTEGRATION_VERIFIED**：主线、双父关系、原始 PR head 祖先关系、合并后 CI 和 Skill 同步均通过。
- **CONSUMER_VERIFIED**：MAEF 0.3.15 对 IMU PR #45 的候选发现与 PR 主线集成事实通过只读复验；任务中间提交的 squash 内容关系仍未知。
- **BLOCKED**：消费项目 C4 的真实 TBOX 验收未执行；恢复状态仍需要历史证据复核。该状态不影响 #95 候选发现功能的验收。

## PR #98 审查与集成

| 项目 | 实际结果 |
| --- | --- |
| PR | [#98](https://github.com/zwdjoin/maef/pull/98)，目标 `main` |
| 最终 head | `5dcadcdfd65eff967dea69fdbaec7d720b39d645` |
| Merge Commit / 集成后 main | `2a91e0b2bcbcaec904f2f83bd87b2900dc1c954d` |
| Merge Commit parents | base `502ccafe7878024b45e8c15b06845423e841d128`；PR head `5dcadcdfd65eff967dea69fdbaec7d720b39d645` |
| PR head 为 main 祖先 | 是，`git merge-base --is-ancestor` 返回 0 |
| 正式 GitHub Review | submissions 为空；没有伪造审批 |
| 独立技术评审 | 通过，绑定最终 head；[PR 评审记录](https://github.com/zwdjoin/maef/pull/98#issuecomment-7487830149) |
| 合并方式 | Merge Commit；未绕过规则 |

PR 最终 head 的必需检查均为成功：`document-contract`、`base (3.11/3.12/3.13)`、`contracts (3.11/3.12/3.13)`。此前绑定实现提交的专项测试为 125 项通过，完整测试为 344 项通过、40 个子测试通过；Ruff 无新增诊断，`git diff --check` 与 Skill 同步检查通过。PR 最终仅有报告状态行更新，未改变已评审的产品实现。

合并后 `MAEF Python CI` 和 `MAEF Docs` 均在 merge SHA `2a91e0b…` 上以 `success` 完成。主线 `pyproject.toml`、运行时 `maef.__version__` 和 Skill `framework_version` 均为 `0.3.15`。在 post-merge worktree 运行 `PYTHONPATH=src python scripts/verify_skill_sync.py` 返回 `PASS`、退出码 0、无问题。没有创建 Tag 或 Release。

## IMU Analyzer 只读复验

### 执行与只读性

使用合并后的 MAEF 源码执行：

```sh
PYTHONPATH=<MAEF 0.3.15 post-merge src> python -m maef progress recover \
  --project /workspace/work/imu-analyzer-validation --remote --summary
```

退出码为 **1**，标准错误为空，摘要 JSON 状态为 `NEEDS_REVALIDATION`，revision 为 87。该退出码反映账本中既有验证证据需复核，不能解释为候选发现失败，也不能把历史 stale/unknown 测试转换成当前测试失败。MAEF 输出包含大量远程分支与任务恢复细节；本报告仅摘录与 #95 验收直接相关的字段。

运行前后对比均一致：

| 核对项 | 前后结果 |
| --- | --- |
| IMU HEAD / branch | `dd8483d0f2926d8de47dcf49c8ce3395a8c74648` / `main` |
| Git refs SHA-256 | `caf2bff9a25705ae39429cc495bf879341916b6b9922a91e7cede413c6ab8ee6` |
| 工作区 | 干净 |
| `.maef/progress.json` SHA-256 | `b80ba6a77f283111ec3186b044acf484692603b13f6cc88d9bb23edcbba8c92c` |
| `HANDOVER.md` SHA-256 | `41cbc5342c82af890028ad5965bb641d4b3d027992748bf3bd43d96b1ca6530e` |

只读性检查结果为通过；本轮没有修改 IMU 文件、Git 引用、任务、授权或验收状态，也没有执行硬件操作。

### C4 与 PR #45

| 事实 | MAEF 0.3.15 输出 |
| --- | --- |
| 任务 / implementation commit | `M4-EMBEDDED-COLLECTOR-C4` / `f5ce773b0f139c79f72585f9de3ebbd9568af402` |
| 候选关联 | `CANDIDATE_LINK_VERIFIED`，唯一候选 PR #45；commit membership `VERIFIED` |
| 仓库 / base / 状态 | `zwdjoin/imu-analyzer` / `main` / `MERGED` |
| PR 最终 head | `a6e298811882a48d547c0c7f8d59b4a3dbc7b912` |
| Merge Commit | `dd8483d0f2926d8de47dcf49c8ce3395a8c74648` |
| PR 进入当前 main | `VERIFIED_IN_MAINLINE` |
| 中间提交内容集成关系 | `UNKNOWN_NEEDS_REVIEW`，原因 `SQUASH_OR_REWRITE_CONTENT_RELATION_UNPROVEN` |
| C4 任务阶段 | `IN_PROGRESS`，未被自动完成 |
| 正式验收 | `UNKNOWN_NOT_INFERRED`；TBOX 未验收 |

因此，PR 候选发现和 PR 已进入主线的事实得到验证；这并没有证明 squash 前的中间提交 `f5ce773…` 内容被最终合并内容完整保留。MAEF 正确保留这一不确定性。

恢复器还报告 Progress revision 87 checkpoint 的旧 head `dd1906c12e4e1ddeb8252aee9521f3c1913eef5b` 已过期，并发现当前 HANDOVER 摘要仍记录等待合并，而实时 PR 与主线表明已合并。旧记录保持原样，MAEF 仅作诊断；这属于 Issue #94 的过期记录诊断，不由本次修改消费项目记录。

本次 PR 只读复验的候选发现统计：30 个任务、29 个候选查询资格、24 个唯一 implementation SHA、24 个 commit-to-PR 响应、21 次 PR commit-history 查询、21 个候选 PR、8 个未知/歧义关联、0 个查询失败。未知关联保留为未知，不推导任务关联。

## Issue 状态与后续

- [Issue #95](https://github.com/zwdjoin/maef/issues/95)：已记录 PR、CI、合并和消费复验事实后关闭。关闭评论：[issuecomment-7500471355](https://github.com/zwdjoin/maef/issues/95#issuecomment-7500471355)。8 个其他任务的 unknown/歧义关联及 C4 的 squash 内容关系继续保持未知，不属于自动完成的项目任务或验收。
- [Issue #48](https://github.com/zwdjoin/maef/issues/48)：仍为 OPEN / `status:verifying`。本次结果只补充 #95 候选发现的验证证据，不关闭整个真实消费项目恢复验收。
- Issue #94：维持已关闭，不重复实施。
- 不修改 IMU Analyzer，不更新 C4 的 `pull_requests`、Progress、HANDOVER、任务阶段、TBOX 验收或硬件配置；不启动其他 Issue。

## 可复核来源

- PR #98 评审、检查及合并记录：<https://github.com/zwdjoin/maef/pull/98>
- 独立评审记录：<https://github.com/zwdjoin/maef/pull/98#issuecomment-7487830149>
- Issue #95 关闭记录：<https://github.com/zwdjoin/maef/issues/95#issuecomment-7500471355>
- 合并后 Actions：
  - [MAEF Docs](https://github.com/zwdjoin/maef/actions/runs/47951469345)
  - [MAEF Python CI](https://github.com/zwdjoin/maef/actions/runs/47951469461)
