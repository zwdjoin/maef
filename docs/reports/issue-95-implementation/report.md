# Issue #95 实施记录

## 基线与范围

- MAEF 基线：`origin/main` `502ccafe7878024b45e8c15b06845423e841d128`，版本 0.3.14。
- 本分支版本：0.3.15。
- 范围：在 `maef progress recover --remote` 中，只读发现没有声明 `pull_requests` 的任务与 PR 的候选关系；不修改任务记录、C4 状态或正式验收。
- PR 按授权保持 OPEN；本记录不代表已合并或完成消费项目验收。

## 根因与实现

现有 `src/maef/progress.py::_task_pr_reconciliation` 只读取任务显式的 `pull_requests`。虽然恢复流程已取得 PR 列表和 PR commit list，但没有按 `implementation_commit` 反查 PR。

实现新增：

- `_commit_pull_requests`：对唯一的完整实现 SHA 调用 GitHub `commits/{sha}/pulls`，保留 API 失败为 UNKNOWN；相同 SHA 在一次恢复中去重。
- `_task_pr_candidates`：仅处理未声明 `pull_requests` 字段的任务；显式列表（包括空列表）仍由原有规则支配。按仓库、目标 mainline、实时 PR 元数据、当前 PR Head 与精确 commit list 校验候选。
- `_candidate_pr_objects`：只有 PR 集成判断缺少对象时，才把 PR head 拉到临时对象库；不改项目 refs 或对象库。
- `src/maef/cli.py`：summary 输出候选诊断和请求计数。

候选关联与 Git 集成分别报告。PR 已合入目标 mainline 可以验证 PR 集成，但如果 implementation commit 不在 merge 祖先链且 tree 不完全相同，单个 commit 的内容关系仍为 `UNKNOWN_NEEDS_REVIEW`。多 PR 或多个任务共享 SHA 时标为 `AMBIGUOUS`。没有候选与查询失败分别表示 `NO_CANDIDATE_FOUND` 与 UNKNOWN。

## IMU Analyzer PR #45 只读复验

使用 MAEF 源码版本 0.3.15 执行：

```text
PYTHONPATH=src python -m maef progress recover --project /workspace/work/imu-analyzer-validation --remote --summary
```

CLI 实际恢复为 `NEEDS_REVALIDATION`，退出码 1；这是项目既有历史测试和 checkpoint 状态，并非本次候选查询失败。

任务 `M4-EMBEDDED-COLLECTOR-C4` 的 `implementation_commit` 为 `f5ce773b0f139c79f72585f9de3ebbd9568af402`。结果：

- 候选 PR：#45；commit membership：`VERIFIED`。
- 实时 PR：`MERGED`，base `main`，最终 Head `a6e298811882a48d547c0c7f8d59b4a3dbc7b912`，Merge Commit `dd8483d0f2926d8de47dcf49c8ce3395a8c74648`。
- PR merge 已由 Git ancestry 验证进入 IMU `main`：`pr_integration_relation=VERIFIED_IN_MAINLINE`。
- `f5ce773…` 是 squash PR 中间提交；它既非 merge commit 祖先，提交 tree 也不等于最终 merge tree。因此该具体实现提交的 Git 内容关系保留为 `UNKNOWN_NEEDS_REVIEW`，没有将 PR 集成扩张成该提交内容完整集成的断言。
- C4 仍为 `IN_PROGRESS`；正式验收仍为 `UNKNOWN_NOT_INFERRED`。未修改 IMU 文件或状态。
- Issue #94 的既有诊断仍发现 revision 87 checkpoint 过期及当前 HANDOVER 对 PR #45 的 stale 描述。
- 本次恢复前后，IMU `HEAD`、refs、Progress SHA256、HANDOVER SHA256 与工作区状态完全一致；恢复只读性通过。

本次远程查询度量：30 个任务、29 个任务没有 `pull_requests` 且具备实现 SHA、24 个唯一 SHA、24 个 commit-to-PR HTTP 响应、1 次 PR 列表命令、21 次 PR commit-history 命令、21 个唯一候选 PR、8 个任务关联仍需核对、0 个 commit-to-PR 查询失败。HTTP 响应数仅覆盖 commit-to-PR 查询；PR 列表/history 以 gh 命令次数记录，不把命令次数冒称为 HTTP 页数。

## 验证

- `PYTHONPATH=src python -m unittest discover -s tests -p 'test_progress.py' -q`：125 项通过。
- `/tmp/maef-issue95-venv/bin/python -m pytest -q tests`：344 项通过，40 个子测试通过。
- `scripts/verify_skill_sync.py`：PASS，版本 0.3.15。
- Ruff 与 `origin/main` 对账：被触及的三个文件合计基线与当前均为 297 条诊断，类别计数相同；本次改动没有新增诊断。仓库 Ruff 严格检查仍被这些既有诊断阻止。
- `git diff --check`：通过。
- 自动化只读测试比较账本字节、HEAD 与 refs；真实消费项目复验未改动 IMU 工作树。
- PR #98 实现 Head `e41993241a89af31da1dce60ef029a2f9dfecba6` 的必需 CI：base Python 3.11/3.12/3.13、contracts Python 3.11/3.12/3.13、document-contract 全部通过。
- 独立 Reviewer `issue95_independent_review` 针对实现 Head `e41993241a89af31da1dce60ef029a2f9dfecba6` 完成只读审查并通过，专项测试 125 项通过。未发现阻断；建议未来若继续扩展再考虑提取与 `_test_integration_relationship` 的共享判断逻辑，此项不影响当前实现。
- Reviewer 为独立技术审查者，不是 GitHub 账户审批人；PR 未合并。

## 状态

- IMPLEMENTED：候选发现及单独诊断已实现。
- CONSUMER_VERIFIED：PR #45 被发现；PR 集成事实确认，单个中间提交的 squash 内容关系保留 UNKNOWN。
- REVIEWED：实现 Head `e41993241a89af31da1dce60ef029a2f9dfecba6` 已通过独立评审与所需 CI。
- PR_READY：是，PR #98 当前 OPEN；记录结果的后续文档提交若产生新 head，需对该 head 复核门禁。
- MERGED：否；本授权禁止合并。
- Issue #48 保持 OPEN / VERIFYING；#94 不变。

## 变更范围

实现涉及 `src/maef/progress.py`、`src/maef/cli.py`、`tests/test_progress.py`、版本文件及 Skill 同步清单。本报告将随该功能 PR 提交。没有修改 IMU Analyzer、历史 Progress、HANDOVER、任务状态或验收记录。
