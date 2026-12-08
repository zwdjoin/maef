# MAEF Issue #48 最终框架验收

日期：2026-12-08（Asia/Shanghai）
仓库：[`zwdjoin/maef`](https://github.com/zwdjoin/maef)
验收范围：PR #100 集成、MAEF 0.3.17 主线核验、IMU Analyzer 与 UIM 的只读恢复复验。未修改消费项目。

## 结论

**框架验收：PARTIAL；Issue #48 保持 OPEN / `status:verifying`。**

MAEF 0.3.17 能对 IMU 的过期 HANDOVER/checkpoint、UIM HANDOVER 的过期 PR 状态进行诊断，并保留产品任务状态、正式验收和未知证据。UIM `PROJECT_STATUS.md` 的当前首段仍写 PR #31 OPEN，实际已 MERGED；恢复器把该冲突列入历史差异，没有报告为当前摘要过期。该差异是一个尚未满足的框架诊断验收点。因此本报告不关闭 #48，也不启动修复或 Issue #75。

`NEEDS_REVALIDATION` 是两次恢复命令按项目历史证据给出的状态，不代表本次 MAEF 代码/CI 测试失败；未知状态继续保留为未知。

## 1. PR #100 评审及集成

- PR：[#100](https://github.com/zwdjoin/maef/pull/100)，目标 `main`。
- 最终 Head：`9927771f28fde8cb01828c2ae35a5af09350c223`；Base：`41a4bf64cf10c9b5ec57c8ce7808bcdafa1154b6`。
- 独立只读技术评审：**PASS，无阻断**，绑定最终 Head。评审记录：[PR 评论](https://github.com/zwdjoin/maef/pull/100#issuecomment-7503887808)。记录说明了初审对“未合并”语义的发现及修复复核。
- GitHub 正式 Review submissions：空，`reviewDecision` 未设置。技术评审记录不是账户审批。合并时 GitHub 接受普通 Merge Commit，未使用绕过参数；保护配置详情 API 对当前集成身份返回 403，不能据此描述未读取的具体设置。
- PR 必需检查全部成功：`document-contract`、`base (3.11/3.12/3.13)`、`contracts (3.11/3.12/3.13)`。
- 合并结果：PR 已 MERGED，Merge Commit `0a55933d22194e496468733562597d73db305f84`。该提交有两个父提交：Base `41a4bf64cf10c9b5ec57c8ce7808bcdafa1154b6` 和 PR Head `9927771f28fde8cb01828c2ae35a5af09350c223`；PR Head 是主线祖先。
- 合并后 CI：MAEF Python CI run `47975104581` 成功；Docs CI run `47975104609` 成功，均绑定 Merge Commit `0a55933d22194e496468733562597d73db305f84`。
- MAEF `main` 的 `pyproject.toml`、运行时 `__version__`、Skill manifest 均为 `0.3.17`。PR #100 的实现和本地验证沿用其原始记录：Python 3.12 `352 passed, 58 subtests`；Python 3.13 恢复器 `133 passed`；PR 矩阵覆盖 Python 3.11/3.12/3.13。Skill 同步与版本门禁在 PR CI 通过。

## 2. IMU Analyzer 只读复验

执行环境为独立副本 `/workspace/work/issue48-remed-20261208/imu`，HEAD 与 `origin/main` 均为 `dd8483d0f2926d8de47dcf49c8ce3395a8c74648`。实际调用使用合并后 MAEF main 源码：

```text
PYTHONPATH=/workspace/work/issue48-remed-20261208/maef-main/src \
python -m maef progress recover --project . --remote --summary
```

- 进程退出码：1；输出状态：`NEEDS_REVALIDATION`；Progress revision：87。
- PR #45：实时 `MERGED`；Head `a6e298811882a48d547c0c7f8d59b4a3dbc7b912`；Merge Commit 与当前 main 均为 `dd8483d0f2926d8de47dcf49c8ce3395a8c74648`。
- `HANDOVER.md` 当前段落中的 PR #45 `OPEN` 被识别为 `CURRENT_SUMMARY_PR_ALREADY_MERGED`；历史段落的 PR 状态差异单独保留为历史，不与当前状态混淆。
- revision 87 checkpoint 被识别为 `CHECKPOINT_STALE_AFTER_MERGE`：checkpoint 指向旧提交 `dd1906c12e4e1ddeb8252aee9521f3c1913eef5b`，记录 `WAITING_FOR_MERGE`；实时 PR merge 与 mainline 集成均验证通过。
- 任务 C4 保持 `IN_PROGRESS`。候选发现精确匹配实现提交 `f5ce773b0f139c79f72585f9de3ebbd9568af402` 与 PR #45 提交列表；PR 集成已验证。该中间提交与 squash merge 的内容集成关系仍是 `UNKNOWN_NEEDS_REVIEW`（`SQUASH_OR_REWRITE_CONTENT_RELATION_UNPROVEN`），没有冒充祖先或内容集成证据。
- 正式验收：`UNKNOWN_NOT_INFERRED`；TBOX 操作未执行。

## 3. UIM 只读复验

执行环境为独立副本 `/workspace/work/issue48-remed-20261208/uim`，HEAD 与 `origin/main` 均为 `ad464d1be500d92afe95cc4b1bbbf2075ff5d3d5`。执行相同的合并后 MAEF CLI 命令。

- 进程退出码：1；输出状态：`NEEDS_REVALIDATION`；Progress revision：2。
- PR #31：实时 `MERGED`，Head `7ad49bfb0076ce5e593a64042d3702ac378e3e64`，Merge Commit `835d89e52097f89652c1e0182c53e277a49f33a4`。
- PR #32：实时 `MERGED`，Head `facb0ba0c5b880e01696bf585b05269afd34c2ee`，Merge/main `ad464d1be500d92afe95cc4b1bbbf2075ff5d3d5`。
- `HANDOVER.md` 的当前 M1 交接中 PR #31 `OPEN` 被报告为当前摘要过期；对 PR #32 也报告摘要早于已验证的 merge。历史记录中的 PR #18/#19/#21 状态差异被单独标记为历史。当前记录里 PR #30 有冲突说法、PR #29 无明确生命周期，继续列为 `UNKNOWN`，未推断状态。
- `.maef/progress.json` revision 2 没有 checkpoint PR 引用，诊断为 `CHECKPOINT_FRESHNESS_UNKNOWN` / `NO_EXPLICIT_PR_REFERENCE_FOR_CHECKPOINT`。恢复器没有把缺失关联解释为无关联事实或任务完成。
- **剩余缺口：** `PROJECT_STATUS.md` 顶部 `当前阶段检查点（2026-12-03）` 仍声称 PR #31 `OPEN、未合并`。该段明确作为项目状态入口；当前恢复 JSON 把它放入 `historical_conflicts`（`HANDOVER_PR_STATE_DIFFERS`），而没有列入 `stale_current_summaries`。因此 UIM 的 HANDOVER 过期诊断通过，但 PROJECT_STATUS 当前摘要过期诊断未通过。没有修改 UIM 文档；建议其维护者在下一次正常状态更新中核对并修订这一过期摘要，MAEF 后续仅针对真实缺口做最小改进。
- UIM M0 仍为 `NOT_RUN`；正式验收仍为 `UNKNOWN_NOT_INFERRED`。任务权威仍在 `engineering/tasks/`；本次未推断任务批准或验收。

## 4. 只读性证据

两个恢复命令前后都通过同一脚本对 HEAD、`git status --porcelain`、本地 refs 清单摘要和指定权威文件 SHA-256 做快照。所有值相同：

| 仓库 | HEAD | refs 清单 SHA-256 | 工作区 | 关键文件 SHA-256 |
|---|---|---|---|---|
| IMU | `dd8483d0f2926d8de47dcf49c8ce3395a8c74648` | `9615657599c0a05d658fdb2e58a36307843437125323e259a9a29c1542c52bc8` | 干净 | `HANDOVER.md` `41cbc5342c82af890028ad5965bb641d4b3d027992748bf3bd43d96b1ca6530e`; `.maef/progress.json` `b80ba6a77f283111ec3186b044acf484692603b13f6cc88d9bb23edcbba8c92c` |
| UIM | `ad464d1be500d92afe95cc4b1bbbf2075ff5d3d5` | `e88e90461f283a504b9ff1281a3d506856cec42514f3fffea1fc7106e9512f7d` | 干净 | `HANDOVER.md` `7d2f788309475621d2cc9687b96fb04033c9b6c06010c0ab93457c64444799ba`; `PROJECT_STATUS.md` `7f3e14744a6dbe4d601a77adad914f0ea64244638af992915ff8343b369970d7`; `.maef/progress.json` `a8348e87f65ec3124b3417a7838f2d62b66e4355e5a1ced7e498efa558a96143`; `engineering/milestones/M0.yaml` `cb15b37ef3c01db809b709fcc9f05acf167ae25c6058136c1cf09ba85a92ec64` |

命令、stdout/stderr、exit code 和摘要 JSON 均由本次运行记录；stderr 为空。完整 stdout/stderr 在执行时捕获，stderr 为空。为避免把消费项目的完整任务账本复制进 MAEF 仓库，归档仅保留本次验收所需的结构化字段、命令、退出码、项目哈希和状态结论；执行环境中的原始 stdout 临时文件不作为长期证据链接。UIM 的远端信息获取成功；未知项是数据/关联不完整而非网络查询失败。

## 5. Issue #48 验收矩阵

| 验收项 | 结论 | 证据/边界 |
|---|---|---|
| PR #100 最新 Head 的独立技术评审和必需 CI | 通过 | 精确 Head `9927771…`; 7 项 CI 成功；合并后两项 CI 成功 |
| 主线集成与版本 0.3.17 | 通过 | 双父 Merge Commit `0a55933…`; PR Head 是 main 祖先；三处版本一致 |
| HANDOVER 当前过期摘要诊断 | 通过 | IMU PR45、UIM PR31/32 均诊断；历史段落分开 |
| Progress checkpoint 新鲜度 | 通过（含正确未知） | IMU revision87 stale；UIM 无 PR 引用而保留 UNKNOWN |
| 未显式 PR 任务候选发现 | 通过且保留未知 | IMU C4 精确提交成员匹配 PR45；squash 内容关系未知；UIM 无 progress 任务，不能重复验证该场景 |
| 中文/英文状态表达及任务/验收分离 | 通过 | PR #100 精确 Head 独立评审和回归 CI；C4/M0、正式验收未被提升 |
| 远端数据/冲突未知状态保护 | 通过 | UIM PR29/30 与 checkpoint 关联保持 UNKNOWN；IMU squash 中间提交关系保持 UNKNOWN |
| 消费项目只读性 | 通过 | 两仓 HEAD、refs、工作区和关键文件 hash 前后不变 |
| UIM PROJECT_STATUS 当前摘要过期诊断 | **未通过** | PR31 的 `OPEN` 旧摘要仅落入历史差异，未作为当前摘要过期报告；唯一未满足的框架诊断点 |

产品验收边界单列：IMU C4 不是 DONE、TBOX 未验收；UIM M0 是 NOT_RUN、正式验收未知。这些产品未验收事实不等于 MAEF 框架失败，框架必须且本次确实保留了这些事实。

## 6. Issue 状态与后续

- Issue [#48](https://github.com/zwdjoin/maef/issues/48) 继续 OPEN / `status:verifying`。不关闭，因为 PROJECT_STATUS 当前摘要未被恢复器识别为当前过期。
- Issue #94、#95 当前均为 CLOSED；#95 的候选关联能力已在 IMU C4 案例中发现精确 PR 候选，但 squash 中间提交内容关系仍需人工/可靠证据复核。
- Issue #75 独立新会话恢复试验**未启动**。后续须在真实新 Codex 会话中只给出项目入口指令，检验独立恢复并选择获授权的下一项工作；本轮不启动，不以同会话模拟替代。
- 建议的下一项是对 `PROJECT_STATUS.md` 被明确标记为当前入口的语义识别做最小缺口确认，然后添加该真实用例的回归并按 MAEF 正常 PR 门禁集成。此报告没有实施该修复，不修改任何消费项目或验收状态。

## 7. 本次 MAEF 文档记录 PR

- PR #100 合并后 main 基线：`0a55933d22194e496468733562597d73db305f84`，0.3.17。
- 本报告、当前状态和交接更新通过 PR [#101](https://github.com/zwdjoin/maef/pull/101) 提交；依据 MAEF 每个变更 PR 一次补丁版本的门禁，版本元数据同步到 0.3.18，不改变运行逻辑，不创建 Tag/Release。
- PR #101 的首次 CI 检查发现通用 `PROJECT_STATUS.md`/`HANDOVER.md` 摘要包含消费项目专名，触发既有消费项目隔离回归。已将具体案例留在本报告、把通用状态入口改为项目无关表述；修订后 `test_maef.py` 41 项通过。最终 PR Head 的完整 CI 结果以 GitHub 检查为准。
- 当前 MAEF `.maef/progress.json` 的 revision 11 是历史账本；本次不改写其历史记录或状态。
- 本报告记录的消费项目验证绑定于 MAEF 0.3.17 的合并后 main 源码，不把文档版本 0.3.18 描述为恢复器新功能版本。

## 8. 后续补充：PROJECT_STATUS 当前检查点过期诊断

本节追加 Issue #48 唯一未通过的框架验收项的修复与复验；上文原始 `PARTIAL` 结论保留为历史记录。

### 根因与实现

- MAEF `main` 基线为 `173eba339189e5dd00415e53268ddb8642bbb3ae`，版本 `0.3.18`。UIM `PROJECT_STATUS.md` 顶部的“当前阶段检查点”没有匹配恢复器已有当前入口标题规则；其内容因而没有进入活动摘要 PR 状态对账，PR #31 的 OPEN/MERGED 差异只出现在历史差异中。
- 复用 `src/maef/progress.py` 已有的记录选择、活动摘要 PR 对账和历史冲突分类。新增对“当前阶段检查点 / Current phase checkpoint / Current stage checkpoint”的识别，并让标题中标记为 `历史`、`historical` 或 `archive` 的段落排除在当前及最新日期选择之外。没有新增解析器、状态引擎或消费项目特例。
- 改动文件：`src/maef/progress.py`、`tests/test_progress.py`、`pyproject.toml`、`src/maef/__init__.py`、`skills/maef-native-development/sync.json`。版本从 `0.3.18` 升至 `0.3.19`；Skill manifest 同步通过。
- 新增 7 个测试方法和 4 个历史标题子场景，覆盖中英文当前入口、PR 状态冲突、实时状态一致、远端不可用、同日摘要歧义，以及历史标记在标题开头、日期后和括号后的情况。历史/歧义仍不会被提升为当前过期摘要。

### 测试、评审及集成

- 专项测试：`PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src python -m pytest -q tests/test_progress.py -k project_status`，7 passed、4 subtests passed。
- 完整 MAEF 测试：`PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src python -m pytest -q tests`，359 passed、62 subtests passed（Python 3.12）。
- `scripts/verify_skill_sync.py` 与版本迁移检查通过；`git diff --check` 通过。Ruff 对两个完整文件报告 315 条既有告警，新增/修改行没有告警；未将全文件旧告警说成通过。
- 独立只读技术评审 PASS，绑定最终 PR Head `771355ef2ba87c263231faa8adae25e623ff1107`。初审发现历史标题可能误判为当前；整改后复评通过。评审记录：[PR 评论](https://github.com/zwdjoin/maef/pull/102#issuecomment-7505212012)。这是技术评审记录，不是 GitHub 账户审批。
- PR [#102](https://github.com/zwdjoin/maef/pull/102) 以 Merge Commit `d387b7af433ae8f79940a1783a8993af3bb98a44` 合入。该提交的父提交为 main 基线 `173eba339189e5dd00415e53268ddb8642bbb3ae` 和最终 PR Head `771355ef2ba87c263231faa8adae25e623ff1107`；最终 PR Head 是合并后 main 的祖先。
- PR Head 必需检查全部通过：`document-contract`，以及 Python 3.11/3.12/3.13 的 `base` 和 `contracts`。合并后 MAEF Python CI run `47982055404` 与 Docs CI run `47982055432` 均在 Merge Commit `d387b7af433ae8f79940a1783a8993af3bb98a44` 上成功。

### UIM 与 IMU 0.3.19 只读复验

使用 PR Head 源码（与合并提交的文件树一致），在两个消费项目中运行：

```text
PYTHONPATH=<MAEF source>/src python -m maef progress recover --project . --remote --summary
```

完整 stdout、stderr、命令和退出码保存在本目录的 `project-status-0.3.19/`。两个恢复命令都以 exit 1 返回 `NEEDS_REVALIDATION`，表示消费项目仍有待复核的历史证据，不代表 MAEF 测试失败；stderr 均为空。stdout SHA-256：UIM `8e4c67198c4c2b89d32368f3a6b40e2e003d2f6a125e4b97e92c7f4f1256b4d4`（203,106 bytes）；IMU `af8bc80d7813a53837406d271ddf704b2e03ded29689b0039c073ae28acf0029`（533,719 bytes）。

| 检查 | UIM | IMU Analyzer |
|---|---|---|
| 当前项目主线 | `ad464d1be500d92afe95cc4b1bbbf2075ff5d3d5` | `dd8483d0f2926d8de47dcf49c8ce3395a8c74648` |
| 恢复诊断 | PROJECT_STATUS 与 HANDOVER 的 PR #31 `OPEN` 均识别为当前摘要已过期；PR #32 作为摘要早于已合并 PR 的事实报告 | HANDOVER 中 PR #45 `OPEN` 识别为当前摘要已过期；revision 87 识别为合并后的旧 checkpoint |
| 任务及验收边界 | M0 仍 `NOT_RUN`；正式验收 `UNKNOWN_NOT_INFERRED`；PR #29/#30 的关联/状态继续保留未知或冲突 | C4 仍 `IN_PROGRESS`；正式验收 `UNKNOWN_NOT_INFERRED`；squash 中间提交关系仍 `UNKNOWN_NEEDS_REVIEW`；未执行 TBOX 操作 |
| 只读性 | HEAD、refs、工作区及状态文件快照前后无差异 | HEAD、refs、工作区及状态文件快照前后无差异 |

UIM 的 PR #31 实时为 MERGED，Head `7ad49bfb0076ce5e593a64042d3702ac378e3e64`，merge `835d89e52097f89652c1e0182c53e277a49f33a4`；PR #32 实时为 MERGED，Head `facb0ba0c5b880e01696bf585b05269afd34c2ee`，merge/main `ad464d1be500d92afe95cc4b1bbbf2075ff5d3d5`。M0 未被提升。

IMU 的 PR #45 实时为 MERGED，Head `a6e298811882a48d547c0c7f8d59b4a3dbc7b912`，merge/main `dd8483d0f2926d8de47dcf49c8ce3395a8c74648`。C4 与正式验收边界未变化。

只读快照所核验的 UIM 文件 SHA-256：`PROJECT_STATUS.md` `7f3e14744a6dbe4d601a77adad914f0ea64244638af992915ff8343b369970d7`；`HANDOVER.md` `7d2f788309475621d2cc9687b96fb04033c9b6c06010c0ab93457c64444799ba`；`.maef/progress.json` `a8348e87f65ec3124b3417a7838f2d62b66e4355e5a1ced7e498efa558a96143`；`engineering/milestones/M0.yaml` `cb15b37ef3c01db809b709fcc9f05acf167ae25c6058136c1cf09ba85a92ec64`。IMU 文件 SHA-256：`HANDOVER.md` `41cbc5342c82af890028ad5965bb641d4b3d027992748bf3bd43d96b1ca6530e`；`.maef/progress.json` `b80ba6a77f283111ec3186b044acf484692603b13f6cc88d9bb23edcbba8c92c`。refs 清单 SHA-256：UIM `e88e90461f283a504b9ff1281a3d506856cec42514f3fffea1fc7106e9512f7d`，IMU `9615657599c0a05d658fdb2e58a36307843437125323e259a9a29c1542c52bc8`；两仓 HEAD、refs、`git status` 和列明文件的前后快照完全一致。

### Issue #48 结论

本轮修复使 PROJECT_STATUS 当前入口诊断及历史隔离通过；HANDOVER、checkpoint 新鲜度、PR/任务分离、UNKNOWN 保守处理及 IMU/UIM 只读复验均符合框架验收边界。Issue #48 的框架验收现可标记为 **ISSUE_48_ACCEPTED**，建议维护者关闭该 Issue。Issue #48 的状态仍由 GitHub 实时状态决定；本轮没有更改 UIM M0、IMU C4、TBOX 或任何消费项目授权/验收事实。真实产品验收不是 MAEF 框架关闭的前置条件，Issue #75 未启动。

本归档 PR 按仓库版本规则将文档包的 metadata 版本从 `0.3.19` 升至 `0.3.20`；恢复器行为交付版本仍为 `0.3.19`。不创建 Tag 或 Release。
