# MAEF Backlog 统一验证报告（2026-12）

## 1. 当前状态与方法

- 基线 MAEF：`0.3.1`；当前分支按每个含文件变更的 MAEF PR 补丁递增规则，将 PR 候选版本设为 `0.3.2`（仅元数据/分发版本变更，无运行时行为变化）。报告验证基线仍是 GitHub `main` 的 `3fbfdb5d886ff7e814f0c698c700e564f563e733` 为代码基线。GitHub API 对该 ref 的核对成功；原工作区只读，`git fetch` 因 `.git/FETCH_HEAD` 写入被系统拒绝（exit 255），没有尝试覆盖权限。
- 验证分支：`codex/backlog-validation-202612`，从上述基线在临时克隆中创建。原 MAEF 工作区保持 `main`、干净且未修改。
- 仓库原始命令行环境曾检查为 Python `3.9.6`；本轮实际验证解释器为 MAEF 隔离环境 Python `3.11.17`。源基线 CLI 为 `maef 0.3.1`；PR候选元数据为 `0.3.2`。
- IMU：用户指定本机目录停留在旧 `main` `f78dfccd5df9f410ac6946e021374a6e2fda25a6`；GitHub 当前 `main` 为 `12d473bea9c6ac7598e4fae0e3ec3e4900304522`。验证使用隔离临时克隆，不改指定目录及正式项目。
- 恢复入口：读取了 MAEF `AGENTS.md`、Native Development Skill、`PROJECT_STATUS.md`、`HANDOVER.md`、progress 参考规则、Issue #58/#59 的既有验证资料，以及 IMU 产品需求、交接、M4 验收与进度账本。相同的 main、PR 和测试事实在各 Issue 间共用，不重复采集。
- 远端事实由 GitHub API/PR/Actions 数据核实；本轮没有更改 Issue、标签、PR、IMU 正式账本或产品验收状态。 检查时 MAEF 原仓库登记 main `3fbfdb5...`、Issue #81 worktree `codex/issue-81-distribution-audit`/`01906d9...`、sidecar worktree `takeover/project-sidecar-20261129`/`792433b...`；后者 Git 标记为 prunable（gitdir 目标缺失）。均未清理或修改。

### 恢复命令与基线结果

在 MAEF 基线 `3fbfdb5`：

| 命令 | 退出码 | 实际结果 |
|---|---:|---|
| `.venv/bin/maef --version` | 0 | `maef 0.3.1` |
| `.venv/bin/python -m pytest tests/test_progress.py -q` | 0 | 85 passed，14 subtests passed，37.24 秒 |
| `maef progress check --project .` | 1 | `INVALID`：快照引用的一些历史 Git 提交对象在当前 MAEF 对象库不可用 |
| `maef progress recover --project . --remote --summary` | 1 | `NEEDS_REVALIDATION`；revision 11/schema 1；4 tasks UNKNOWN、3 tests stale、6 tests UNKNOWN；formal acceptance `UNKNOWN_NOT_INFERRED`；`ready_to_resume=false` |

恢复原始 JSON 在本机临时目录捕获；本报告保留对决策相关字段的摘要，避免提交完整历史账本诊断载荷。当前检查点的 `next_action` 仍要求推送/验证 PR #36；GitHub 实时状态显示 PR #36 已合并，说明摘要落后于实际集成状态。MAEF 账本 revision 11 未修改。 本次在候选提交 `b0f15ee69b1c8933b8874f0ebf6f5468763991f8` 上再次实际执行恢复器：输出 `current_head` 与该 SHA 一致；选择本批 HANDOVER 最新段（`EXPLICIT_CURRENT`），`stale_current_summaries=[]`；总体仍为 `NEEDS_REVALIDATION`/1，历史引用/远端对象差异保留。精简输出见 `quality/reports/MAEF_BACKLOG_VALIDATION_2026-12/recovery-selection.json`。该证据运行时 Git HEAD 为 `b0f15ee...`，工作树的 `HANDOVER.md`/`PROJECT_STATUS.md` 已是最终候选内容但尚未提交；其精确 SHA-256 随 JSON 归档。随后提交仅提交了这些状态文件及输出，需在提交后核对 Git blob SHA 与记录相同；恢复器最终还会在干净的最终 SHA 上由独立评审者复跑。

## 2. 统一验证计划与证据复用

| Issue | 需要回答的问题 | 复用实现/证据 | 本轮方法 |
|---|---|---|---|
| #74 | 可写范围是否被错误用作测试失效范围；未知是否被当作当前 | `src/maef/progress.py` 的 `_task_verification`、`_test_evidence`、`_local_task_recovery`；旧兼容测试 | 七个临时 Git 项目，直接调用当前 MAEF CLI，不碰 IMU 账本 |
| #58 | 批次授权是否跨会话安全继承，撤销/过期/扩范围是否停止 | Skill 中授权/状态规则；`docs/reports/issue-58-59/`（基线存在于历史，但当前 checkout 未找到该精确路径）及开放 Issue 评论 | 对照规则、实现边界和历史实测；不伪造运行时授权系统 |
| #59 | 需求、实现 PR、测试和验收是否在合理批次追溯 | IMU GitHub PR #32–#34 与后续 #35–#37、需求文件、progress/HANDOVER、Actions | 精确比对 PR head/merge SHA、需求变化、测试证据和实时恢复输出 |
| #71 | 是否减少重复提交、CI、评审及恢复开销且不降质量 | MAEF Issue #69/#71 的原记录、IMU PR #32–#36 的 GitHub 原生证据 | 复用 GitHub PR、评论、Actions、Git 时间戳；标注不适合严格因果比较的口径 |

共同事实：IMU main `12d473...`、revision 63、M4 合入 PR #32–#36、#37 仍开；一次只读 progress check/recover；MAEF 3fb 代码及 85 项回归。没有重跑 IMU 产品测试或 MAEF 全量测试。

## 3. Issue #74：验证影响范围与写入权限分离

### 实现与证据

当前实现将 `allowed_paths`（写入权限）与 `verification_inputs`（证据受哪些输入影响）分开；`verification_inputs` 在旧任务中可缺省，但缺省走 UNKNOWN/需复核，不等于 CURRENT。相关源码：`src/maef/progress.py`（校验约 329–340 行；任务判定 `_task_verification` 约 1599 行；测试证据 `_test_evidence` 约 1633 行；本地恢复 `_local_task_recovery` 约 1710 行）。已有回归位于 `tests/test_progress.py`，覆盖权限范围不推导验证适用性、旧记录未知、越界路径拒绝及依赖证据传播。

以下七项均在临时合成 Git 项目中执行 `maef progress recover --project <temp> --summary`；表中 SHA 是各项目修改前 HEAD。每个项目独立，实验修改不进入正式仓库。完整 stdout、stderr、命令参数、退出码和诊断 JSON 已归档到 `quality/reports/MAEF_BACKLOG_VALIDATION_2026-12/issue74-probes.jsonl`；运行信息和本轮补证说明见同目录 `README.md`。第一次执行未留存这些原始结果，且 scenario 2 实际也设置成了范围外；本轮按独立评审要求重跑七场景，并修正该场景配置。

| 场景 | 修改前 HEAD | 修改路径/设置 | 预期与实际 | 退出码 |
|---|---|---|---|---:|
| 1. 仅改允许范围内普通文档 | `ed4081d1abbd8815e0e21e103b2b7b8decd8437e` | `docs/notes.md`；允许范围 `docs/*`；不是验证输入 | `RECOVERED`；task/test CURRENT，ready true | 0 |
| 2. 改声明的验证输入，且输入在允许写入范围内 | `241176b08931bd1e213c3b8c278e795af33d867b` | `docs/requirements.md`；允许范围 `docs/*` | `NEEDS_REVALIDATION`；task STALE、test REQUIRED_STALE，ready false | 1 |
| 3. 改声明的验证输入，且输入在允许写入范围外 | `241176b08931bd1e213c3b8c278e795af33d867b` | `docs/requirements.md`；允许范围 `src/*` | 同上，正确失效 | 1 |
| 4. 改范围外且非验证输入 | `241176b08931bd1e213c3b8c278e795af33d867b` | `docs/unrelated.md`；允许范围 `config/*` | CURRENT、ready true；未错误扩大失效范围 | 0 |
| 5. 旧任务无 `verification_inputs` | `1fd75fffcabb6df93dec435e4404fbd441bfccd0` | 修改 `src/app.py` | UNKNOWN_NEEDS_REVIEW；task/test UNKNOWN、ready false | 1 |
| 6. 两任务各有独立输入 | `1fd75fffcabb6df93dec435e4404fbd441bfccd0` | 只修改 task1 输入 | task1 STALE；task2 CURRENT/LOCAL_EVIDENCE_CLEAR；总结果仍阻塞 | 1 |
| 7. 上游输入变化、下游依赖上游 | `6e2e24c3c02c419bfe993d4aa7062817bc195205` | 修改上游输入 | 上游 STALE；下游自身输入 CURRENT，但 `DEPENDENCY_EVIDENCE_UNRESOLVED:TASK-1` 阻塞 | 1 |

完整运行输出另存为上述 JSONL 证据；简化复现命令模板：

```sh
maef progress recover --project <isolated-fixture> --summary
```

### 结论与边界

- 写入权与验证输入作用分离：上述输入内/外场景均触发失效，普通文档或无关范围变化没有触发。
- UNKNOWN 没有被判为 CURRENT；依赖证据未解决会继续阻断下游。
- 兼容行为存在：缺 `verification_inputs` 的旧任务不会直接失败解析，但恢复状态需人工/项目规则补足。
- `CURRENT` 的含义仅是“声明的输入模式未发现变化”。MAEF 无法证明项目作者是否完整声明所有影响输入；模式覆盖完整性仍需任务设计与评审确认。
- #74 原 Issue 正文给出了问题复现和建议修复（区分授权路径与失效输入），但没有单独列出形式化验收清单或要求必须用真实消费项目验收。本轮回归覆盖其建议的无关文档不失效、相关输入失效，并扩展覆盖旧记录与依赖传播。就原始通用缺陷而言，证据支持提交关闭建议；`verification_inputs` 完整性仍是消费项目任务设计责任，不能据此宣称所有项目证据自动可信。Issue 仍 OPEN，未更改；本结论不是 MAEF/IMU 产品验收。

## 4. Issue #58：阶段授权继承与恢复

当前 MAEF Skill 规定：讨论、需求确认、需求批准、实施授权、代码实施和正式验收是不同事实；批次授权可以覆盖明确列出的范围，但不得由“需求已确认”推导“获准实施”。已完成授权批次中的一个需求后，可以继续同授权范围内、依赖满足的任务；恢复时须重查原授权范围及有效性。

本轮对照得到的限制：

- 没有发现独立运行时授权账本/授权引擎；授权主要由项目规则、Issue/PR 评论和任务记录提供证据，Agent 读取并解释。
- 已有资料可表达阶段范围与依赖，但未发现本轮可重放的机器判定测试覆盖撤销、过期、冲突或跨新宿主恢复。
- GitHub API 于 2026-12-06 本轮核对：#58 当前标签为 `status:verifying`；按评论列表顺序的最后一条 [评论 7433885085](https://github.com/zwdjoin/maef/issues/58#issuecomment-7433885085) 明确要求保持 OPEN、`status:blocked`，因为撤销/过期/冲突和独立新会话证据不足。连接器未返回该评论的创建时间，因此不推断其时间；正文仍标 PROPOSED。标签、正文与最新评论存在不一致，报告仅记录差异，不代替维护者裁定正式状态。本轮不修改 Issue。
- 负向场景（撤销授权后继续执行、授权过期、需求扩大、授权来源冲突/缺失）不能凭规则文字宣称通过；未执行正式项目授权状态变更，也未新建模拟授权服务。

| 场景 | 本轮结果 |
|---|---|
| 明确阶段授权包含多个需求、完成一个后继续同批 | 规则可表达；未找到本轮真实批次重放证据，部分验证 |
| 新会话恢复原授权边界 | 仅检查现有交接/规则；独立 ChatGPT/Codex 新会话实验本轮未做，UNKNOWN |
| 授权撤销后停止 | 规则层可要求重查，但未验证撤销传播，缺证据 |
| 授权过期后停止 | 未发现标准化过期字段/运行时检查证据，未验证 |
| 范围扩大不继承旧授权 | Skill 规则要求重新授权；未执行可重复负向测试，部分验证 |
| 授权记录缺失/冲突停止 | 规则要求核实；没有本轮机器测试证据，部分验证 |

结论：#58 的“减少重复授权请求”规则已存在，真正的安全边界依赖恢复时读取最新用户授权及范围。验收所要求的撤销/过期/冲突和独立会话证据仍不充分。建议保持 Issue OPEN；其标签当前为 verifying、正文为 PROPOSED、最后评论则要求 blocked，正式标签须由维护者核对。待补充可核验的授权范围、时间/撤销来源，并用隔离会话验证恢复行为，再判断是否满足验收；不新增审批系统。

## 5. Issue #59：需求与功能 PR 同批追溯

数据来源为 IMU GitHub 实时 PR、PR 文件清单、评论、merge SHA、Actions 和当前 `docs/PRODUCT_REQUIREMENTS.md`/progress/HANDOVER。测试结果只复用其原记录及 CI；本轮未重新运行 IMU 产品套件。

| PR | 需求/实际变更 | head → merge | CI | 独立评审 | 需求记录及限制 |
|---|---|---|---|---|---|
| #32 | M4 事件采集、TCP 连续采集、实时 GUI；需求文件随功能变更 | `9298b12fe3ecdb94ddd90945e3a9fbc38c59f708` → `74f43128287d8affdb9f71607fa830cc179d9422` | 7 次 PR workflow + 1 次 main push，8/8成功，16 jobs成功 | 1 条与最终 head 绑定的独立技术评论；GitHub formal review submission 为0 | REQ-024 实现证据；REQ-025–027 的实现/测试/集成证据已在产品 PR 同批写入，但状态当时仍 APPROVED |
| #33 | Linux IIO 只读采集；需求文件同批 | `f0813b7d669ebf3e706b6a8e6631b4795f05bdec` → `ed0e866ea72056fbcb35b587430e0953c32f1351` | 3 次 PR workflow + 1 次 main push，4/4成功，8 jobs成功 | 2 条评论（早期 finding 已修，最终 head `f0813...` 无阻断）；formal review 为0 | REQ-025–028 的 head/merge 集成证据同批更新；实际硬件/正式验收仍未完成 |
| #34 | 来源分类及构建追溯；REQ-024来源证据 | `edb43407ba64e89b117062e4a7ae243f648879f4` → `f90d52572b8e5e436b43eccae615a144921b1730` | 2 次 PR workflow + 1 次 main push，3/3成功，6 jobs成功 | 1 条最终 head 独立技术评论，无阻断；formal review 为0 | 有记录测试/构建追溯；硬件验证与独立来源审计未完成 |

补充交付：PR #35（`3828e29...` → `669fcc2...`）后来将 REQ-025–027 状态从 APPROVED 更新为 IMPLEMENTED，并补充恢复/验收差距材料；它不是纯状态 PR，包含交接、证据与验收缺口内容。故应区分：**证据与产品功能在 #32–34 同批追溯；需求状态标记滞后至 #35**。PR #36（`93123c...` → 当前 IMU main `12d473...`）实现 IIO sysfs 只读轮询，有独立评论指出并修复 NaN/Inf 处理问题；#37 `109a4e...` 仍 OPEN，标题为 Ubuntu 本地验证，不纳入已合并 M4 统计。

当前 IMU 需求状态：REQ-024 IMPLEMENTED；REQ-025/026/027 IMPLEMENTED；REQ-028 APPROVED。没有 M4 需求标记 VERIFIED；`progress check` 的 ledger `VALID` 不等于任务都完成，也不等于产品验收。真实 IIO 硬件、来源独立审计及正式 M4 验收条件仍未完成。没有变更其批准或验收状态。

### IMU 本轮恢复实证

IMU 临时副本在只含 main 对象时 `progress check` 为 `INVALID`，原因是账本引用的历史提交对象未取到；这不是账本数据损坏。仅在临时 clone 中按账本引用获取相关 PR refs（#12、#14–#22、#25、#30–#36）后，原始账本完全未改：SHA-256 `10c72ab280c4ece2af50c77f454e7ca38c13d8761b1b488a13c2e0adfe8da9d0`，大小 3,314,246 bytes，与当前 main blob 一致。

| 命令 | 退出码 | 结果 |
|---|---:|---|
| `maef progress check --project <IMU_TEMP_CLONE>` | 0 | `VALID`，schema v1/revision63，25 tasks、124 tests、4 changes；execution `INCOMPLETE`（M1-PLATFORM-ACCEPTANCE、M4-STREAM-RECORDER、M4-HW01-SYSFS-POLLING）；acceptance `NOT_ASSESSED` |
| `maef progress recover --project ... --remote --pr 32 --pr 33 --pr 34 --summary` | 1 | `NEEDS_REVALIDATION`；stale tasks 0、UNKNOWN tasks 23；stale tests 79、UNKNOWN tests 40；failed tests 0、unresolved tests 46；ready false；formal acceptance `UNKNOWN_NOT_INFERRED` |

细项：M4-PROVIDER-CORE 已标 DONE 但验证 UNKNOWN；M4-STREAM-RECORDER 仍 IN_PROGRESS、验证 UNKNOWN；M4-HW01-SYSFS-POLLING 为 VERIFYING、其自身证据 CURRENT 且三个所需测试 PASS 绑定 `5571ac...`，但仍因依赖 M4-PROVIDER-CORE 的证据未解决而 blocked。另有 M4 focused/ruff 记录 PASS 绑定 `81abd5...`，但因旧任务没有 `verification_inputs`，恢复器标 `UNKNOWN_NEEDS_REVIEW`。恢复摘要的 `next_action` 仍称 PR #36 待推送/修复，与实时 PR #36 merged 相冲突；最新 HANDOVER 也仍显示旧 main `669fcc...`、#36 pending。此为明确的工程恢复陈旧问题。

跨会话判断：现有入口能暴露大部分账本、GitHub 和验收边界，但陈旧信息可精确定位为 IMU 根目录 `HANDOVER.md` 的“当前恢复入口（M4）”段落第18–21行：它仍写 main `669fcc2...`、PR #36 待门禁；实时 main 是 `12d473...` 且 #36 已合并。CLI `recover --remote` 能发现实时 PR 差异，但仍输出 `NEEDS_REVALIDATION`，且账本 next_action 仍陈旧。本轮没有做一个独立 ChatGPT 新会话实验；因此 #59 所需的新会话恢复成功不宣称通过。

结论（验收前）：需求追溯样本已形成；当时独立恢复演练尚未归档，故先保持待验证。以下记录 2026-12-07 后续冷启动式恢复演练的 PASS WITH ISSUES 结论。

本轮同时核对到 GitHub #59 正文首行仍写 `PROPOSED/待实施授权`，而当前标签及最后评论 [7436063404](https://github.com/zwdjoin/maef/issues/59#issuecomment-7436063404) 记录为 `status:blocked`，原因是缺消费项目的真实 PR 与独立新会话恢复证据。#71 正文也保留 `PROPOSED`，其当前标签和最后评论 [7437722645](https://github.com/zwdjoin/maef/issues/71#issuecomment-7437722645) 则说明保持 `status:verifying`。这些摘要字段不一致已记为维护事项；本轮没有通过其它途径更新 Issue。

原因与最小防复发办法：PR #32–#34 已经在功能批次写入需求实现证据，但该阶段需求状态仍为 APPROVED；状态对账被留到 PR #35 的 M4 回顾/验收差距整理。这表现为“证据写了、阶段状态没同步”，不能推断当时 Agent 的主观原因。MAEF Skill 的需求权威规则见 `skills/maef-native-development/references/requirements.md`“需求记录与状态维护”；每项实质活动的记录责任见 `skills/maef-native-development/references/progress.md`“每项实质成果的持续记录”。因此框架规则已有防线，无充分证据支持再造工具。最小做法是 PR 前逐项核对需求状态与该PR实现范围；未能更新时将原因和依赖留在该 PR，而不是把状态补记推迟到下一份汇总 PR。PR/merge/CI 事实仍从 GitHub 实时读取，不预填将来 SHA，也不另开状态 PR。

恢复摘要分工：GitHub PR、Actions、review 和目标分支祖先关系属于实时事实；项目快照保留任务阶段、已完成/未完成范围、阻塞和下一步等 GitHub 不提供的内容。Skill 的 `references/progress.md` 第50–52行已明确这一区分，并要求下一次正常授权记录时校准 stale 摘要，不为复制实时状态制造 commit。独立新会话应读该摘要并执行 `progress recover --remote --pr ...`；若远端不可达则保留 UNKNOWN。当前恢复命令识别了 #36 已合并，但仍提示 NEEDS_REVALIDATION，因此要把账本的旧 next_action 在下一次正常状态写入机会更新，而不能把实时 GitHub 状态覆盖成“正式验收”。


### 2026-12-07 验收归档：PASS WITH ISSUES

依据 MAEF Issue #59 的只读 IMU Analyzer 恢复记录（[需求与 PR 追溯复核](https://github.com/zwdjoin/maef/issues/59#issuecomment-7476334318)、[main 状态重建](https://github.com/zwdjoin/maef/issues/59#issuecomment-7476385184)、[冷启动式恢复演练](https://github.com/zwdjoin/maef/issues/59#issuecomment-7476495434)），验收结果为 **PASS WITH ISSUES**：

- 新接手 Agent 仅依据当前项目权威文件、GitHub PR 和进度记录，恢复 IMU Analyzer 的已交付范围、未完成项和当前授权边界。
- 正确发现 C4 已由 PR #41 集成，但 Progress 任务仍为 `IN_PROGRESS`；不据此重复开发，也不把 PR 合并自动等同任务 DONE。
- 发现恢复 checkpoint 的 main SHA 落后于当前主线，需要明确提示并对账。
- 正确区分 Progress Check 的结构/引用有效与 Progress Recovery 的证据适用性/是否可继续；`VALID` 不等于 `RECOVERED` 或正式验收。
- 正确恢复真实硬件操作边界：不得写 sysfs/ODR/scale、访问 mirror raw、启停 buffer、停止 HAL、修改驱动或进行实车操作；Collector 网络只可在可信隔离 LAN 或受保护隧道使用。
- 下一步定位为 M4 真实硬件验证，而不是重复实现软件已集成的 C4。

演练边界：这是从当前仓库权威资料进行的冷启动式恢复，不是另一个真实 ChatGPT 会话的宿主级端到端实验；未在 IMU 仓库运行 MAEF 本地 CLI，也未执行真实硬件测试。故不宣称已验证这些宿主/硬件执行能力。IMU 的正式 M4 验收仍未完成，M5/M6 未授权。本归档不修改 IMU 仓库、账本、产品状态或硬件授权。

### 遗留问题登记（复用已有 Issue，不重复创建）

| 遗留项 | 关联 Issue | 跟踪内容 |
|---|---|---|
| A. 已合并 PR 与任务阶段不一致 | [#48](https://github.com/zwdjoin/maef/issues/48)（重新打开，`status:proposed`） | PR 合并后仍核对交付范围、测试证据和验收条件；不能仅凭合并把任务标为 DONE。 |
| B. 原始测试提交与最终集成提交关系 | [#57](https://github.com/zwdjoin/maef/issues/57)（重新打开，`status:proposed`） | 保留原始测试 SHA、执行环境、结果；核验测试提交是否属于最终集成提交祖先链，不伪称在 merge SHA 上重跑。 |
| C. 恢复 checkpoint 新鲜度 | [#48](https://github.com/zwdjoin/maef/issues/48)（与 A 同属集成/恢复状态对账，不另建重复 Issue） | 提示 checkpoint main SHA 落后；区分普通主线推进和影响恢复判断的变化，不强制每次提交人工重新验收。 |

上述两项既有问题均已加上本次 IMU 验收证据并重新打开为待规划状态；本轮没有修复代码。#59 以 PASS WITH ISSUES 归档并关闭，不代表 IMU 正式产品验收完成。
## 6. Issue #71：交付开销评估

### 可核对统计

| 样本 | PR / 独立评审 | CI 运行 / 检查 | 状态专用提交 | 时间口径 | Token |
|---|---:|---:|---:|---|---|
| MAEF #69（#71 原始基线评论） | 3 PR / 4 reviews | 18 workflow / 63 required checks | 有；至少一次为只补 CI/评审/合并状态而新提交 | 约65分钟证据跨度；不是主动工作时长 | UNKNOWN |
| MAEF #72（#71 第一优化样本评论） | 1 PR / 1 独立只读评审 | 14 checks：7 PR + 7 merge（一次主 PR 流程） | 0 | PR创建至 main CI 5分24秒；PR创建至合并4分29秒；不含前期开发 | UNKNOWN |
| IMU M4 PR #32–#36 | 5 PR / 5 条独立技术评审评论；formal reviews 0 | 20 workflow / 40 matrix jobs，均成功 | 共27提交中13个提交涉及 docs/checkpoint/evidence（分类按提交标题/改动，非严格“纯状态提交”口径） | 2026-12-05 13:03:22Z 至 16:46:51Z，墙钟跨度3:43:29；不是人工投入 | UNKNOWN |

IMU 计数来自 GitHub PR/Actions：#32 8 runs、#33 4、#34 3、#35 2、#36 3；每个 workflow 两个 Python 矩阵检查，合计40个成功 jobs。此批包含硬件抽象、IIO、GUI及真实缺陷修复，PR 数量、任务复杂度和依赖不同，不能与 #69/#72 做严格前后因果比较。#37 的8次成功 PR workflows 是未合并验证，排除在 M4 已合入统计外。

### 结论

- #72 样本显示通过不为状态补记单独造提交，可以减少一次额外提交和相伴的 CI/增量评审；证据为单个优化样本，不代表所有任务普遍下降。
- IMU M4 仍有多次 PR 更新及 20 次 workflow。多个提交对应真实功能、评审整改、硬件边界和恢复资料；不能把这些全部算作无效重复劳动。
- 所有 M4 PR 的必要检查均成功，独立技术评论曾实际发现问题且后续修复；没有证据支持通过跳过 CI 或评审降低质量。
- 当前进度恢复的 stale next_action 与 HANDOVER 说明，跨会话重复核对/补记仍可能发生；所以不能说 #71 全部原问题已解决。
- 用户要求不得从消息长度推算 Token，本报告均标 UNKNOWN。并行 Agent 的时间未加总。

### 指标的可测量性

| 指标 | 采集来源 | 可测量性与口径 |
|---|---|---|
| 状态专用提交 | Git commit 与变更内容 | 可直接计数；判定“纯状态”需人工分类提交内容 |
| 重复 CI | GitHub Actions run、head SHA、触发事件 | 可直接计数；区分新 head 必需验证与重复触发需要结合差异 |
| 独立评审 | GitHub formal review 和有明确范围的评审评论 | 可直接计数；评论与 formal review 分列，避免混算 |
| 重复测试 | 测试日志中的命令、输入及提交 SHA | 仅在保存了这些字段时可直接计数，否则估算或 UNKNOWN |
| 需求返工 | Issue/PR 讨论、提交变更和需求状态历史 | 可从真实记录人工归类；归因有判断成分 |
| 新会话恢复操作 | 实际恢复会话记录 | 可计数；本批仅 CLI 恢复，没有独立 ChatGPT 新会话实验 |
| 额外人工介入 | 明确记录的用户决策/催办 | 有日志可计数；沉默等待不能推断为零 |
| 完整交付时间 | 可核实任务开始、PR 和合并时间 | 只能测观察到的墙钟跨度，不能等同活跃工作时间 |
| Token 用量 | 当前无可靠遥测 | UNKNOWN；不估算 |

建议等下一批复杂度相近的真实任务再做严格对照；本轮不引入指标数据库或自动统计模块。

结论：存在一项明确有效的优化（不为状态补记创建 PR），但 IMU M4 不能证明端到端重复劳动已全面减少，且恢复陈旧仍会制造返工。#71 建议保持 `status:verifying`，用后续真实批次重测，同时保留七项必需检查和独立评审。

## 7. 跨 Issue 结论、风险与建议

| Issue | 本轮结论 | 建议（不改正式状态） |
|---|---|---|
| #74 | 分离逻辑在7个合成场景正确；旧记录缺声明时 fail-closed 为 UNKNOWN | 可提交关闭建议或仅留真实项目证据补充；确认 `verification_inputs` 声明完整仍是项目责任 |
| #58 | 范围授权规则存在；撤销、过期、冲突和独立新会话缺实际验证；Issue 标签/评论不一致 | 保持 blocked，澄清权威状态后补最小负向/恢复证据 |
| #59 | M4 需求与功能 PR 有较强同批追溯；状态到 #35 才更新；当前恢复摘要和 HANDOVER 陈旧 | 不关闭；先修复/更新消费项目自身恢复入口并在独立会话验证，未经授权不改 IMU |
| #71 | #72 一个样本无状态专用提交；M4 统计昂贵但复杂度不匹配，恢复陈旧仍在 | 保持 verifying；后续项目批次按同一口径复测，不减 CI/评审 |

综合来看，四项能力可互相补充：#74 判断某个 PASS 对当前实现是否仍适用；#58 决定是否有权继续做；#59 连接需求、代码、测试和集成；#71 观察闭环成本。但有效记录本身不代表任务完成，任务完成不代表产品正式验收。真实 IMU 证明 MAEF 可暴露历史对象不足、局部证据有效性、依赖阻塞和需求验收差异；也揭示了交接陈旧和 `verification_inputs` 缺失导致 UNKNOWN，故真实项目应用仍非“完整恢复通过”。

未解决/未知：

- IMU 最新 HANDOVER 与 progress `next_action` 需要项目维护者按真实状态更新；本轮授权禁止改其正式账本/状态，故保留原样。
- 不能由这次 CLI 试验代表独立 ChatGPT 新会话恢复。
- MAEF 的历史 Git 对象缺失导致本地 `progress check INVALID`；这与远端 main/ref 可访问是不同问题，不能通过改历史 SHA 掩盖。
- #58 的授权撤销/过期语义仍需真实权威来源和验证例子；未建新的审批/调度模块。
- #74 依赖输入声明的完整性，MAEF 无法单独证明任务作者没有漏列输入。

本轮范围符合：未修改消费项目文件/账本、未更改任何 Issue/标签/需求批准/验收、未实施新代码或迁移。

## 8. 证据索引与复现入口

- MAEF 源码/测试：`src/maef/progress.py`、`tests/test_progress.py`；恢复入口见 `skills/maef-native-development/SKILL.md` 与 `skills/maef-native-development/references/progress.md`。
- MAEF 恢复原始输出：`local temporary capture (summary)`、`local temporary capture (full)`。
- 七个 #74 合成验证：本机临时驱动，每场景临时 Git 仓库和基线 SHA 已列于本报告；完整命令输出已归档至 `quality/reports/MAEF_BACKLOG_VALIDATION_2026-12/`。
- IMU 只读临时副本，HEAD `12d473...`；账本 SHA `10c72ab...`，原始输出 `local temporary capture (IMU recovery)`。
- IMU PR/CI：GitHub `zwdjoin/imu-analyzer` PR #32–#37、对应评论及 Actions；完整 SHAs和 run 数见本报告。
- MAEF Issue 原始来源：`https://github.com/zwdjoin/maef/issues/58`、`/59`、`/71`、`/74`。本报告是核对结果，不替代这些权威记录。

上述临时目录是本次实际复现材料的位置；离开当前主机后未必保留。可持久复核的信息（命令、SHA、退出码、计数和状态）已经复制到本报告。未将额外含用户绝对路径的运行产物提交仓库。

## 9. 独立评审、整改及完成状态

非作者独立评审已在提交 `a8d507302800689b035e33b24efce3ef3d316901` 上完成，结论为“修订后复评”。评审 findings 和处置：

| Finding | 处置 |
|---|---|
| #74 逐场景原始结果未入仓，且输入内/外场景配置有误 | 评审后重新执行七个隔离场景；修正场景2；完整 JSON/stdout/stderr/退出码写入 `quality/reports/MAEF_BACKLOG_VALIDATION_2026-12/issue74-probes.jsonl` |
| HANDOVER 对推送状态及提交检查点描述不准确 | 改为记录审查基线和后续恢复线索，不把旧提交误写为尚未推送 |
| 两个状态文件残留多个 `maef:current` 标记 | 对照 `src/maef/progress.py::_record`：多标记可能返回 `AMBIGUOUS`；修订为每文件仅一个当前标记，放在本轮最新入口；在候选 `b0f15ee` 实际恢复并确认 `current_head` 一致、Handover 选择 `EXPLICIT_CURRENT` |
| #58 差异未归档评论链接且像在裁定状态 | 记录标签、正文与最新评论差异及评论 permalink；API 未提供评论时间，明确不推断，不代替维护者裁定正式状态 |
| #74 关闭建议过于确定 | 明确 Issue 正文无单独验收清单，将结论限定为建议修复已有合成证据支持，关闭建议留给维护者确认是否需要真实项目证据 |
| #59 HANDOVER 陈旧证据不够精确 | 增加根 `HANDOVER.md` 的“当前恢复入口（M4）”第18–21行及旧/实时 SHA |

独立复评在 `b0f15ee69b1c8933b8874f0ebf6f5468763991f8` 发现恢复输出绑定 SHA 过旧；已在该 SHA 的候选工作树内容上重新运行并保存输出及状态文件摘要。随后会在干净的最终提交上由评审者复跑。

### 评审整改后的本地验证

| 命令/检查 | 结果 |
|---|---|
| `PYTHONPATH="$PWD/src" python -m pytest tests/test_skill_sync.py tests/test_skill_plugin_package.py -q`（Python 3.11.17） | exit 0；28 passed、7 subtests passed，5.96秒 |
| `python scripts/verify_skill_sync.py` | PASS/0，framework 0.3.2 |
| `python -m pip wheel --no-deps --no-build-isolation . -w <TEMP_WHEEL_DIR>` | 成功；`maef_core-0.3.2-py3-none-any.whl`，SHA-256 `a96d8e0098e95c824efbcbc04daed49b9ccd2f422d3d895e569c770eb9fd8eee` |
| `python scripts/verify_skill_sync.py --wheel <wheel>` | PASS/0，wheel 资源摘要完整 |
| 在新临时 venv 安装 wheel 后执行 `python scripts/verify_environment.py` | PASS；CLI `maef --version` 输出 `maef 0.3.2`，`maef progress recover --help` exit 0 |
| 复用原工作区旧 venv 执行 `verify_environment.py` | exit 1，准确失败为安装元数据仍 `0.3.1`、源候选为 `0.3.2`；没有修改/升级该环境。改用隔离新 venv 后通过 |
| MAEF `_record` 对本分支 `PROJECT_STATUS.md`、`HANDOVER.md` 选择当前段 | 两者均 `EXPLICIT_CURRENT`，各仅一个显式标记 |
| `git diff --check` | PASS/0 |

本轮没有改 progress 运行时代码或账本 Schema；没有因文档证据修正而重跑 85 项 progress 测试。PR 最新 head 的必需 CI 将作为集成门禁执行。

### Issue 状态修正拦截

用户本轮要求纠正 #58 正文/标签与最新评论的差异。尝试将其维持 OPEN 并更新为 `status:blocked`、同步正文，GitHub 自动审查拒绝该持久化操作，理由为历史指令要求仅提供 Issue 状态建议、不得擅改标签或正文，且不能以历史助手消息扩大授权。未尝试其它接口规避；#58 当前标签/正文未更改。该限制同样意味着本轮未向 #74 Issue 发送关闭建议评论；关闭建议已在本报告中给出。最终交付应把 Issue 文本/标签维持原样列为未完成项，待显式批准 Issue 写入后再做。

- 独立评审：尚未完成；报告草稿需要非作者检查事实、统计口径与隐私边界。本轮没有声称通过独立评审。
- 自动化：MAEF `tests/test_progress.py` 在基线 `3fbfdb5...` 的结果 85 passed、14 subtests passed（37.24秒）；本轮只修正文档和证据归档，没有改产品代码，因此未重跑该套件或全量测试。最终报告入口选择验证、版本/Skill同步、wheel校验及 `git diff --check` 会在最终修订提交前执行。IMU 产品测试未在本轮重跑；使用现有 CI 与 PR 记录。
- 文档检查：报告完成后运行 `git diff --check` 并记录真实结果。
- Issue #58/#59/#74、IMU Issue/PR、CI 或仓库规则均未被本地文档更新改变。当前 PR/CI/merge 实时记录应从 GitHub 查询；本轮授权允许报告资料 PR 集成，但不代表四个产品/Backlog Issue 已验收或可关闭。

因此，本报告完成四项现状与关键场景核对，但按用户完成标准，独立评审尚未完成，#58/#59/#71 的完整验收仍未达到。不得将本报告表述为四个 Issue 全部验收通过。
