# MAEF Issue #94 / #95 恢复缺口源码对账与最小修复设计

> **ANALYSIS_COMPLETE** — 完成源码级对账、真实 0.3.12 只读复验和 Issue 技术方案更新；本轮未实施功能修复。

## 1. 基线与状态

- MAEF 仓库：`zwdjoin/maef`；`origin/main` 与本地 detached 验证工作树均为 `b279b1fb4ae11f17ce8cfedbd6c91c37c22cb986`；版本 `0.3.12`。
- MAEF 工作树只读检查：HEAD 对应 main；源码分析期间没有修改代码或测试。
- IMU Analyzer：`main` / `dd8483d0f2926d8de47dcf49c8ce3395a8c74648`；Progress revision 87，文件 SHA256 `b80ba6a77f283111ec3186b044acf484692603b13f6cc88d9bb23edcbba8c92c`；工作树干净。
- PR #45 实时 GitHub 事实：MERGED；最终 Head `a6e298811882a48d547c0c7f8d59b4a3dbc7b912`；Merge Commit/current main `dd8483d0f2926d8de47dcf49c8ce3395a8c74648`。
- 相关状态：#48 OPEN / `status:verifying`；#94、#95 OPEN / `status:proposed`。本报告仅补充分析，不改变状态或授权。
- PR #93 归档：[真实验证报告](issue-48-pr45-recovery-0311/validation.md)，原 0.3.11 JSON 原始输出在同目录。

## 2. 实际复验（MAEF 0.3.12）

执行：

```bash
PYTHONPATH=/workspace/work/maef-main-post93/src python -m maef progress recover \
  --project /workspace/work/imu-analyzer-validation --remote --summary
```

退出码 1；状态 `NEEDS_REVALIDATION`；远程 refs 和 PR 查询 `AVAILABLE`。PR #45 MERGED、最终 Head 和 Merge Commit 均识别正确；但输出仍为 `handover.consistency.status=NO_EXPLICIT_GIT_REFERENCES`、`stale_current_summaries=[]`、`mainline_advancements=[]`、`task_pr_reconciliation={}`。C4 `M4-EMBEDDED-COLLECTOR-C4` 为 `IN_PROGRESS`；正式验收为 `UNKNOWN_NOT_INFERRED`。这是恢复需要复核，不是测试失败或正式验收结论。

本次 0.3.12 stdout 为 501,195 字节，SHA256 `3cd6c75ee1731c1e22a70379ae2bd2dcee0a0a01ba3cacbfe9e50ac6606a97d3`，与 PR #93 已归档的原始 JSON 完全一致；stderr 为 0 字节。恢复前后 IMU Progress SHA 未变化、revision 仍为 87，工作树未变化。真实 TBOX 验收仍未执行。

## 3. Issue #94：HANDOVER / checkpoint 过期诊断

### 实际调用链

```text
src/maef/cli.py:47-63      progress recover 参数（--remote / --summary）
src/maef/cli.py:139        调用 progress.recover(...)
src/maef/progress.py:1411  _pull_requests：获取当前仓库 PR 状态、Head、Merge SHA、checks
src/maef/progress.py:1675  _record：切分章节、识别 <!-- maef:current --> / 标题 / 日期
src/maef/progress.py:1737  _choose_record：选出当前 HANDOVER / STATUS 摘要
src/maef/progress.py:1754  _historical_pr_conflicts：识别有限词表中的显式 OPEN/MERGED 声明
src/maef/progress.py:1780  _active_summary_pr_status：用当前章节/文本提示匹配活动 PR
src/maef/progress.py:1839  _summary_predates_merged_prs：识别未提到的较新主线合并
src/maef/progress.py:2847  recover：组合以上 PR、记录、mainline 与 checkpoint 结果
src/maef/cli.py:236-351    --summary 投影 consistency、checkpoint、mainline 等字段
```

PR 元数据通过 `_pull_requests` 单次列表获取；如需指定/显式关联 PR 的提交历史，由 `_pr_history`（`progress.py:1462-1509`）按号调用 `GET /pulls/{number}/commits`。`recover` 在 `progress.py:2869-2873` 只将命令显式 `--pr` 和任务 `pull_requests` 中的 PR 号传入提交历史查询。

### 根因

1. **当前记录选取本身成功，但活动语句识别不足。** IMU 当前章节名为 `当前恢复入口（M4）`。`_ACTIVE_SUMMARY`（`progress.py:1780-1782`）只匹配 `当前状态/工作/任务/批次` 等，没有“当前恢复入口”。该段 PR 叙述用“PR #45 已打开并推送……按门禁合并”，未命中 `_historical_pr_conflicts` 的 `仍 open / 已合并` 词表（`1759-1760`），也未命中 `_active_summary_pr_status` 所需标题或同一行的“待评审/待合并/进行中”等表达（`1803-1809`）。因此该 helper 不产生 stale finding。
2. **通用“摘要早于合并”分支会跳过已提及 PR。** `_summary_predates_merged_prs` 在 `progress.py:1861` 看到摘要中已有 `PR #45` 就跳过，用于避免将别的合并错误归给该摘要；它没有进一步验证这个引用是否仍是过期的“进行中”状态。于是当前摘要虽然提到了目标 PR，却没有由前一个活动状态匹配器接住。
3. **`NO_EXPLICIT_GIT_REFERENCES` 语义较窄。** `_handover_consistency`（`2501-2590`）将 branch/SHA 作为其 references；它不会仅凭 `PR #45` 文本生成 Git 引用项。因此此状态表示该路径未找到它认识的显式 branch/SHA 引用，不代表远端没有 PR 数据。
4. **Progress checkpoint 没有独立新鲜度诊断。** checkpoint 字段在 ledger 校验时只验证结构与 `head_commit` 对应的 Git 对象（`progress.py:657-664`）。`recover()` 将 `snapshot['checkpoint']` 作为 `point` 用于 blocker 判断并原样返回（`2908-2910`, `3012`），但没有把 checkpoint 的 `head_commit` 传入 PR 状态或主线 freshness helper。`mainline_advancements`（`2924-2967`）只解析当前 HANDOVER/STATUS 文本中的完整 `origin/main SHA`，不比较 checkpoint `head_commit` 与当前 main/PR Head。因此 revision 87 的 `dd1906c…` 和当前 main `dd8483d…` 都可出现在输出中，但不会形成 checkpoint-stale 分类。
5. **远端不可用时保持未知。** 远程查询失败会由 `_pull_requests` 返回 `UNAVAILABLE`，recover 同时写入 remote query warning（`2993-2996`）；没有 live PR 项时不应生成 stale/merged 事实。当前不会误报“已合并”，但也未必为该条当前摘要生成专属 `UNKNOWN` finding；最小修复应显式保留此未知状态并新增回归，确保不把 UNKNOWN 改为 OPEN 或 MERGED。

### 可复用能力与测试覆盖

已存在：当前/历史记录区分、当前记录选择、显式 PR 状态冲突、活动摘要 stale 检测、未提及 PR 的摘要新鲜度检测、Git merge ancestry 验证、主线 SHA 影响分析、formal acceptance 不推断、只读恢复。

现有回归位于 `tests/test_progress.py`：

- `591-617 test_merged_pr_in_current_summary_is_reconciled_without_inventing_acceptance`
- `639-663 test_current_summary_older_than_unmentioned_mainline_merge_is_reported`
- `665-691 test_squash_merged_pr_number_in_pending_summary_is_reconciled`
- `693-708 test_pending_different_pr_is_not_attributed_to_merged_pr`
- `710-717 test_ambiguous_same_day_handover_requires_revalidation`

缺少真实中文标题“当前恢复入口”、状态措辞“已打开并推送”，以及 checkpoint.head_commit freshness 的端到端场景。

### 最小修复建议

复用现有 `handover.consistency.stale_current_summaries` 和 PR/mainline facts：

- 对当前选中 section 使用更稳健且范围有限的状态解析，或优先识别 PR 号附近的状态短语（包括 `已打开/等待 CI/复评/合并`）；避免把其他 PR 的同段落文字归给目标 PR。
- 对每个当前 checkpoint 增加只读的 freshness 诊断，输出 checkpoint 来源/revision、记录的 `head_commit`、当前 HEAD/main SHA、相关 PR 编号及 live state、集成证据、分类和原因。建议将此与 HANDOVER 文本 finding 分开，例如 `checkpoint_consistency`，不要伪装成文档章节。
- 只在唯一当前记录、PR 关联明确且 live 查询/对象完整时判 stale；历史段落仅保留为 historical conflict/信息，不回写文件。无远端、多个候选或 merge ancestry 不可验证时分类 `UNKNOWN`。
- 有效 merge SHA 应用现有 `merge-base --is-ancestor` 检查确认进入目标 main。普通 main 前进仍复用 `_mainline_impact`；不因无关提交强制重验。
- CLI `--summary` 只需暴露这些诊断的必要字段/位置；恢复仍只读，不改变 checkpoint、ledger、阶段、测试记录或验收。

### 建议回归与验收

1. 当前标题 `当前恢复入口`，文本写“PR #45 已打开并推送/待合并”，live PR MERGED 且 merge SHA 是 main 祖先：指出当前摘要 stale，报告路径/章节/行、PR、记录状态、observed state 和 merge SHA。
2. 旧历史段写等待合并、当前段写已合并或无待办：不把旧段标 stale-current。
3. PR 仍 OPEN：不误报 merged stale。
4. remote API 不可用、PR 编号无法唯一匹配、对象缺失：保持 UNKNOWN。
5. checkpoint 记录旧 PR Head、live PR Head 更新且合并入 main：checkpoint 诊断指出不一致；若变化无法唯一关联，UNKNOWN。
6. main 仅无关前进：按已有 `_mainline_impact` 规则分类，不误阻塞。
7. 恢复前后 ledger 字节、HANDOVER、Git refs、任务 stage 和 formal acceptance 均不变化。

## 4. Issue #95：未显式关联任务的 PR 候选发现

### 实际调用链

```text
src/maef/progress.py:1411-1458  _pull_requests：PR 元数据列表，不含每个 PR 的 commit list
src/maef/progress.py:1462-1509  _pr_history：只为指定 PR 读完整提交 SHA 列表，并核对 head 一致性
src/maef/progress.py:2869-2873  histories 仅从 --pr 与 task.pull_requests 构造
src/maef/progress.py:2137-2233  _task_pr_reconciliation：显式 pull_requests 逐项核对
src/maef/progress.py:2236-2348  _test_integration_relationship：缺少 task PR 引用时返回 TASK_HAS_NO_PR_REFERENCE / UNKNOWN_NEEDS_REVIEW
src/maef/cli.py:273-351           --summary 输出 task_pr_reconciliation 和 test_integration
```

Task schema 在 `progress.py:574-608` 将 `pull_requests` 设为可选，并验证显式关联格式。`_task_pr_reconciliation` 遇到字段缺失会在 `2143-2146` 直接 `continue`，所以不会出现该任务的结果条目；它只在已有 reference 时，用 PR commit history 匹配 `implementation_commit`（`2186-2197`），并通过 merge SHA 对目标分支 ancestry 检查（`2201-2219`）。测试集成逻辑对缺失引用显式返回 `TASK_HAS_NO_PR_REFERENCE`（`2284-2289`）。

`_pr_history` 的提交清单只存于本次 recover 的局部 `histories` 字典；没有跨运行的 PR/提交缓存，也没有当前实现调用 commit-to-PR reverse endpoint。

### 现场证据与根因

- IMU C4 implementation SHA：`f5ce773b0f139c79f72585f9de3ebbd9568af402`；任务缺少 `pull_requests`，阶段仍为 `IN_PROGRESS`。
- 通过 GitHub 实时 API，PR #45 的 commits 列表包含该 SHA；`GET /repos/zwdjoin/imu-analyzer/commits/f5ce773…/pulls` 也返回 PR #45、base `main`、head `a6e2988…`、merge SHA `dd8483d…`、merged_at `2026-12-07T10:15:13Z`。该 endpoint 的 API `state` 字段为 `closed`；应结合 `merged_at` 或已有 `gh pr list` 的 `MERGED` 状态解释，不能把 `closed` 直接当作未合并。
- 0.3.12 现有 recover 只获取 PR 列表元数据；由于 C4 没有 reference 且 CLI 未指定 `--pr 45`，`linked_pr_numbers` 不含 45，`_pr_history` 未读取 PR #45 commit list；`_task_pr_reconciliation` 因字段缺失跳过；测试关系仍 UNKNOWN。不是 Git 集成算法无法验证，而是该 PR/任务候选事实没有进入对账输入。

### 可复用能力与集成证据

现有能力可复用：PR 元数据列表、按 PR 号读取 commit SHA 清单、检查列表 head 与实时 PR head 一致、验证 repository/base、目标 main 远端引用、PR merge SHA ancestry，以及 test-to-integration 分类。

- 普通 merge：已有逻辑通过 `merge-base --is-ancestor` 确认 merge/测试提交关系。
- Squash merge：已有测试集成逻辑在原测试 SHA 不属于 merge 祖先时只认可测试提交 tree 与 merge tree 相同；不相同或对象缺失返回 `UNKNOWN_NEEDS_REVIEW`。PR commit-list 成员关系本身不足以证明 squash 后测试内容仍完整存在。
- 该分类能力目前只沿显式 task PR 引用运行，不负责发现未关联任务的候选。

### 最小修复建议

- `pull_requests` 显式引用继续为权威关联，保持旧行为最高优先级。
- 对未声明引用且 implementation SHA 有效的任务，仅当用户显式请求 `--remote` 且 GitHub origin 可查询时，按每个**唯一 implementation SHA** 调用一次 GitHub commit-to-pulls endpoint。不要为全量 100 个 PR 拉取所有 commits。
- 将返回关系与当前 PR list metadata 交叉核对 repository、PR number、base、head；遇到截断/变化时使用现有 `_pr_history` 对一个候选 PR 做 head-consistent 精确 commit list 校验。复用本次 recover 的 histories，按 PR number 去重，不建持久缓存。
- 新增只读候选诊断（建议 `task_pr_candidates`，按 task id 列出 candidate PR、SHA、repo/base、PR state、mainline integration、证据来源和分类）。不要把 inferred candidate 写入 ledger 或混成显式 `task_pr_reconciliation`。
- 候选唯一且 exact implementation SHA membership 可信，只能说明“候选关联”；另外单独分类合并关系。多任务/多 PR 歧义、query unavailable、SHA 不在提交清单、base/repo mismatch、对象缺失或历史不完整均 UNKNOWN/AMBIGUOUS/MISMATCH，并给原因。
- 对 Squash：不把测试 SHA 假称为 merge 祖先；复用现有 exact-tree integration test。树不等价时保持 UNKNOWN，不使用时间近似、文件名/标题相似或 patch 相似冒充集成证明。
- 不让候选自动晋级正式任务 PR 关联、DONE、测试通过或正式验收。没有显式关系的 test evidence 仍可保持 `UNKNOWN_NEEDS_REVIEW`，候选诊断作为单独线索供维护者确认。

### 建议回归与验收

1. 唯一 PR 精确包含 implementation SHA：生成候选，不写 ledger。
2. PR OPEN：只报告候选/未合并，不报 integration verified。
3. MERGED 普通 merge：提交清单匹配且 ancestry 已验，分类为 ancestor verified。
4. Squash：不冒充祖先；tree 完全相同可按既有规则报告 content integration，否则 UNKNOWN。
5. 同一 SHA 在多个 PR、同一任务多个 PR、多个任务共享 SHA：显式报告歧义，不交叉归属。
6. SHA 不在 commit list、base/repo 不匹配、GitHub 不可用、对象缺失、超过 API 列表限制或 PR head 在查询间变化：UNKNOWN/MISMATCH。
7. 显式 `pull_requests` 行为和旧 ledger compatibility 不退化。
8. 合并后任务阶段不变；正式验收、历史 PASS/FAIL 与证据 SHA 不变。
9. 对当前真实 PR #45 案例，输出 f5ce773 的 PR #45 candidate 及证据来源，但 C4 仍 IN_PROGRESS，正式验收仍 UNKNOWN。

## 5. 联合影响与实施顺序

| 项目 | #94 | #95 |
|---|---|---|
| 可复用事实 | 一次 `_pull_requests` 元数据查询、live refs、临时 Git 对象视图 | 相同；再按唯一 implementation SHA 查询反向 PR 关系或候选 PR 提交清单 |
| 当前缓存 | 不需要新增 | `recover()` 内已有 ephemeral `histories` 字典；无持久缓存。新增查询结果应在本次调用内去重并复用 |
| API 增量 | 无 | 每个唯一实现 SHA 至多一次 reverse lookup；只对命中候选必要时再查该 PR commit list，不遍历所有 PR commits |
| 是否独立 | 是，处理当前记录/checkpoint freshness | 是，处理 task→PR candidate discovery |
| 推荐顺序 | 先做 #94，减少“已合并但当前交接仍待合并”的误导 | 后做 #95，单独验证候选歧义与 squash/祖先证据 |

两项共享 `recover()` 已有的 live data 与临时对象上下文，不需要数据库、状态机、scheduler 或恢复器重构。#95 可以复用 #94 完成后的同一调用上下文，但没有硬依赖；可分别开发、测试和集成。

## 6. 风险与未确定事项

- 交接文本为自然语言；继续堆叠正则可能有误报。应严格限定当前 section、同一 PR 相关句、可核验远端状态，并对歧义报告 UNKNOWN。
- checkpoint `head_commit` 的语义是保存时项目工作树 HEAD；它落后于 main 本身不必然代表陈旧，需要结合 base/PR 和当前任务状态给出“记录较旧”而非自动判失效。
- commit-to-pulls 反向端点在本次 zwdjoin/imu-analyzer 真实 SHA 上可用；不同 GitHub host、权限、API 限额和关联 PR 数量仍需错误/限流回归。
- squash tree 完全相等是较保守既有契约。扩大到 patch/content 等价会是不同的证据策略，需另行评估，不应在本次分析中默认接受。
- 本轮没有修改代码/测试；没有执行测试套件。0.3.12 只读真实恢复运行一次，源文件及 IMU 项目数据保持未修改。

## 7. Issue 更新与状态

- #94 已补充源码级调用链、根因、现有复用能力、最小方案与回归/验收建议；仍 OPEN / `status:proposed`。
- #95 已补充显式引用边界、反向 GitHub API 现场证据、现有合并分类与候选设计、回归/验收建议；仍 OPEN / `status:proposed`。
- #48 未在本轮修改，仍为真实消费项目验证的 OPEN / `status:verifying`，C4 `IN_PROGRESS`、TBOX 验收未完成。

## 8. 工作区与交付

本报告仅记录源码分析与设计。MAEF 工作树产品代码和测试没有改动；IMU Analyzer ledger/HANDOVER/Git refs 未修改。报告文件将在 `docs/reports/issue-94-95-recovery-gap-analysis.md` 提交到独立文档分支。当前只完成分析与 Issue 对账，不包含 #94/#95 功能实施或实施授权。
