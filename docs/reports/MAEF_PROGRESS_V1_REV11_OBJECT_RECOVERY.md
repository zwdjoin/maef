# MAEF Progress v1 revision 11 — Git 对象恢复与最终验证

审计日期：2026-12-07（Asia/Shanghai）

## 最终结论

- **Git 对象恢复：成功。** 从 GitHub `refs/pull/22/head` 获取后，三个指定 SHA 均解析为 `commit`；SHA、作者、提交信息、父链均与账本及 PR #22 Head 对应，三个对象均是 PR 原始 Head `7c3181a4cb6a9111a496e4063b052aa322340bd1` 的祖先。
- **Progress check：通过。** 返回 `VALID`、revision 11、退出码 0、`issues=[]`。三个 SHA 不再报告为 unavailable。
- **Progress recover：不能直接安全恢复。** 仍返回 `NEEDS_REVALIDATION`、退出码 1、`ready_to_resume=false`。原因是历史 Test Record 没有执行快照，适用性仍为 `UNKNOWN_NEEDS_REVIEW`；recover 还保留了一条原始 FAIL 测试。没有补造或改写测试证据。
- **账本完整性：保持不变。** Progress SHA-256 和 revision 在对象恢复及 CLI 校验前后相同。main 仍为原始 SHA，工作区干净。对象恢复使用禁写 FETCH_HEAD 的 fetch，没有增改本地分支/远端跟踪 refs；GitHub main 与 PR refs 未更改。

## 隔离及基线

在 `/tmp/maef-progress-v1-recovery.Bd4c1N/repo` 新建独立 clone；未使用已有 MAEF 工作区。

- 仓库：`https://github.com/zwdjoin/maef`
- PR #22 Head：`7c3181a4cb6a9111a496e4063b052aa322340bd1`
- PR 专用 ref：`refs/pull/22/head`；只读 `git ls-remote` 返回该 ref 正指向上述 SHA。
- clone 初始 HEAD / main：`6c2dfaf2e690a67771d367125181197f89a6e5c8`
- Progress 文件：`.maef/progress.json`
- 恢复前 SHA-256：`3ee8eecc4c47ee89215b9b8485ede6024559220d37d46385433eb5764f2de322`
- 恢复前 revision：11
- 恢复前对象状态：三个指定对象均不能由 `git cat-file -e SHA^{commit}` 解析；无现有分支指向 PR #22 Head。
- clone 初始工作区干净，main 与 `origin/main` 一致。

## 对象恢复操作

执行的只读获取命令：

```sh
git fetch --no-tags --no-write-fetch-head origin refs/pull/22/head
```

该命令相对用户示例多了 `--no-write-fetch-head`：只取 PR 对象，避免写 `FETCH_HEAD`，也不建立分支或远端跟踪 ref。获取后 `FETCH_HEAD` 不存在，fetch 前后 `git show-ref` 结果一致。没有执行 merge、cherry-pick、reset、rebase，也没有执行 `git gc` 或 prune。

| 对象 SHA | 恢复后类型 | 父提交 | 作者 / 时间（Asia/Shanghai） | 提交主题 | 祖先检查至 PR Head |
|---|---|---|---|---|---|
| `928af9e0d602a676e9144b2241a1127ca0ca9d57` | commit | `3e404f7613907db9b980e35a84310825c25609f6` | join zwd，2026-12-02 10:44:36 +08:00 | 完善项目任务选择与自主协作规则 | PASS，退出 0 |
| `ccd649d02f7fe59fbffa3f28f26d9aadb04c14ff` | commit | `928af9e0d602a676e9144b2241a1127ca0ca9d57` | join zwd，2026-12-02 10:46:35 +08:00 | 修复项目入口中立性并记录兼容核对 | PASS，退出 0 |
| `865e79a51522a69b976938bd199e9157a1c3b56b` | commit | `ccd649d02f7fe59fbffa3f28f26d9aadb04c14ff` | join zwd，2026-12-02 10:53:34 +08:00 | 记录第一阶段任务结果与只读兼容核对 | PASS，退出 0 |

三项 ancestry 验证均使用：

```sh
git merge-base --is-ancestor <SHA> 7c3181a4cb6a9111a496e4063b052aa322340bd1
```

全部返回 0。PR Head 的父提交是 `865e79a51522a69b976938bd199e9157a1c3b56b`，与链条连续。

## Progress CLI 验证

运行环境：fresh clone 根目录；`PYTHONPATH=src`，使用仓库 CLI。命令均只读，stdout/stderr 与退出码保存在临时审计目录。

### check

命令：`PYTHONPATH=src python -m maef progress check --project .`

- 退出码：0
- 状态：`VALID`
- schema：1；revision：11
- tasks：4；tests：9；changes：3
- issues：空数组
- 账本中的三个 SHA 不再被报告为 unavailable
- acceptance：`NOT_ASSESSED`。check 只验证记录一致性，不表示产品验收。

### recover

命令：`PYTHONPATH=src python -m maef progress recover --project . --summary`

- 退出码：1
- 状态：`NEEDS_REVALIDATION`
- `revalidation_required=true`；`ready_to_resume=false`
- issues：空数组；对象缺失不再是阻塞项
- stale tasks/tests：均为空
- unknown tasks：`TASK-CONSUMER-COMPAT-READONLY`、`TASK-MAEF-PHASE1`、`TASK-PROGRESS-001`、`TASK-REFERENCE-001`
- unknown tests：9 条全部为 `UNKNOWN_NEEDS_REVIEW`，原因均为旧 Test Record 缺少执行快照
- failed tests：保留 `TEST-MAEF-PHASE1-CONSUMER-NEUTRALITY` 原始 `FAIL`
- unresolved tests：`TEST-CONSUMER-COMPAT-READONLY`、`TEST-MAEF-PHASE1`、`TEST-MAEF-PHASE1-CONSUMER-NEUTRALITY`
- 正式验收：`UNKNOWN_NOT_INFERRED`
- 警告：未查询 PR 实时状态；其他设备分支/worktree 无法发现；正式验收需由项目自身依据决定

这是符合预期的分层结果：对象引用已恢复，`check` 通过；历史测试适用性仍未知且存在原始失败记录，因此 `recover` 不允许直接恢复。未把历史 PASS 转为当前 PASS，也未把原 FAIL 改写。

## 完整性核对

| 核验项 | 恢复前 | 恢复/验证后 | 结果 |
|---|---|---|---|
| `.maef/progress.json` SHA-256 | `3ee8eecc4c47ee89215b9b8485ede6024559220d37d46385433eb5764f2de322` | 同一 SHA-256 | 未变 |
| Progress revision | 11 | 11 | 未变 |
| main / HEAD | `6c2dfaf2e690a67771d367125181197f89a6e5c8` | 同一 SHA | 未变 |
| 工作区 | clean | clean（创建审计报告/文档分支前） | 未改已有文件 |
| 本地分支及远端跟踪 refs | 记录的初始 ref 集 | fetch 后一致 | 未增改引用 |
| FETCH_HEAD | 不存在 | 不存在 | 未写入 |
| 远端 main / PR #22 ref | 只读读取 | 未执行远端写操作 | 未改 |

恢复阶段只向临时 clone 的 Git 对象库增加对象。后续为满足 GitHub 记录要求，另在该 clone 从最新 main 创建独立文档分支并提交本报告；该步骤只创建新的文档分支，不改 main 或 PR #22 ref。原有 MAEF 工作区及账本均未改。

## 来源说明更正

此前的只读调查报告曾把远端 `review/autonomous-development-loop` 描述成可到达这三个提交的来源。本次 fresh clone 的实际祖先检查显示：该分支**不是**三个目标提交的祖先。真实、已验证的恢复来源是 PR #22 的 `refs/pull/22/head`，其 SHA 为上列 Head。按照本任务要求，之前的审计报告没有修改；此处记录核验更正，避免把不同分支误作对象来源。

## 最终判断

1. **Git 对象恢复成功**，三个对象都是原始真实 commit，无替代 SHA。
2. **Progress check 通过**，`VALID`，退出码 0。
3. **Progress recover 暂不允许直接安全续作**，仍为 `NEEDS_REVALIDATION`，退出码 1。
4. **历史测试证据仍需复核**：旧执行快照缺失；一条历史测试仍保持 FAIL。该问题不表示对象恢复失败。
5. **本轮未改账本、源码、main 历史或 PR；未补造证据、迁移数据或更改验收状态。**
