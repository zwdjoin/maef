# MAEF Backlog 统一验证报告（2026-12）

## 1. 当前状态与方法

- MAEF：`0.3.1`；本报告以 GitHub `main` 的 `3fbfdb5d886ff7e814f0c698c700e564f563e733` 为代码基线。GitHub API 对该 ref 的核对成功；原工作区只读，`git fetch` 因 `.git/FETCH_HEAD` 写入被系统拒绝（exit 255），没有尝试覆盖权限。
- 验证分支：`codex/backlog-validation-202612`，临时克隆 `/private/tmp/maef-backlog-validation-202612`，从上述基线创建。原 MAEF `/Users/zwd/work/project/maef` 保持 `main`、干净且未修改。
- Python：`3.9.6`。本机 MAEF CLI：`maef 0.3.1`。
- IMU：用户指定本机目录停留在旧 `main` `f78dfccd5df9f410ac6946e021374a6e2fda25a6`；GitHub 当前 `main` 为 `12d473bea9c6ac7598e4fae0e3ec3e4900304522`。验证使用临时克隆 `/private/tmp/imu-analyzer-backlog-audit`，不改指定目录及正式项目。
- 恢复入口：读取了 MAEF `AGENTS.md`、Native Development Skill、`PROJECT_STATUS.md`、`HANDOVER.md`、progress 参考规则、Issue #58/#59 的既有验证资料，以及 IMU 产品需求、交接、M4 验收与进度账本。相同的 main、PR 和测试事实在各 Issue 间共用，不重复采集。
- 远端事实由 GitHub API/PR/Actions 数据核实；本轮没有更改 Issue、标签、PR、IMU 正式账本或产品验收状态。

### 恢复命令与基线结果

在 MAEF 基线 `3fbfdb5`：

| 命令 | 退出码 | 实际结果 |
|---|---:|---|
| `.venv/bin/maef --version` | 0 | `maef 0.3.1` |
| `.venv/bin/python -m pytest tests/test_progress.py -q` | 0 | 85 passed，14 subtests passed，37.24 秒 |
| `maef progress check --project .` | 1 | `INVALID`：快照引用的一些历史 Git 提交对象在当前 MAEF 对象库不可用 |
| `maef progress recover --project . --remote --summary` | 1 | `NEEDS_REVALIDATION`；revision 11/schema 1；4 tasks UNKNOWN、3 tests stale、6 tests UNKNOWN；formal acceptance `UNKNOWN_NOT_INFERRED`；`ready_to_resume=false` |

恢复原始 JSON 留存于 `/private/tmp/maef-backlog-recover-summary.json` 和 `/private/tmp/maef-backlog-recover-full.json`。当前检查点的 `next_action` 仍要求推送/验证 PR #36；GitHub 实时状态显示 PR #36 已合并，说明摘要落后于实际集成状态。MAEF 账本 revision 11 未修改。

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

以下七项均在临时合成 Git 项目中执行 `maef progress recover --project <temp> --summary`；表中 SHA 是各项目修改前 HEAD。每个项目独立，实验修改不进入正式仓库。

| 场景 | 修改前 HEAD | 修改路径/设置 | 预期与实际 | 退出码 |
|---|---|---|---|---:|
| 1. 仅改允许范围内普通文档 | `5fd17dd2188f2b386f369e2a78ca761db7e3f8d5` | `docs/notes.md`；不是验证输入 | `RECOVERED`；task/test CURRENT，ready true | 0 |
| 2. 改声明的验证输入，且输入在允许写入范围内 | `7e36cfe106ab96e1b4f9db22527aa4d3e48a7199` | `docs/requirements.md`；允许范围 `docs/*` | `NEEDS_REVALIDATION`；task STALE、test REQUIRED_STALE，ready false | 1 |
| 3. 改声明的验证输入，且输入在允许范围外 | `0a7abef6da45ae3ee474c1f648a270fc6795d12b` | `docs/requirements.md`；允许范围 `src/*` | 同上，正确失效 | 1 |
| 4. 改范围外且非验证输入 | `485e799fb414e521282ec56dc3ecf39a3d6cc8dd` | `docs/unrelated.md` | CURRENT、ready true；未错误扩大失效范围 | 0 |
| 5. 旧任务无 `verification_inputs` | `485e799fb414e521282ec56dc3ecf39a3d6cc8dd` | 修改 `src/app.py` | UNKNOWN_NEEDS_REVIEW；task/test UNKNOWN、ready false | 1 |
| 6. 两任务各有独立输入 | `ca3af0ee02b745349e5389edd8fa46d789aa145f` | 只修改 task1 输入 | task1 STALE；task2 CURRENT/LOCAL_EVIDENCE_CLEAR；总结果仍阻塞 | 1 |
| 7. 上游输入变化、下游依赖上游 | `08d74e56c9e997a324faeefa23f0ca0302d574d3` | 修改上游输入 | 上游 STALE；下游自身输入 CURRENT，但 `DEPENDENCY_EVIDENCE_UNRESOLVED:TASK-1` 阻塞 | 1 |

实际输出的机器 JSON、CLI 子进程结果保存在执行环境 `/private/tmp/maef_issue74_probe.py` 的运行结果中；本报告记录了每个 case 的原始判定与退出码。复现命令模板：

```sh
maef progress recover --project <isolated-fixture> --summary
```

### 结论与边界

- 写入权与验证输入作用分离：上述输入内/外场景均触发失效，普通文档或无关范围变化没有触发。
- UNKNOWN 没有被判为 CURRENT；依赖证据未解决会继续阻断下游。
- 兼容行为存在：缺 `verification_inputs` 的旧任务不会直接失败解析，但恢复状态需人工/项目规则补足。
- `CURRENT` 的含义仅是“声明的输入模式未发现变化”。MAEF 无法证明项目作者是否完整声明所有影响输入；模式覆盖完整性仍需任务设计与评审确认。
- #74 建议：就通用失效逻辑可建议关闭或转为待真实项目验证；不要把本轮合成场景当作 IMU 正式任务验收。当前 Issue 保持 OPEN，未更改。

## 4. Issue #58：阶段授权继承与恢复

当前 MAEF Skill 规定：讨论、需求确认、需求批准、实施授权、代码实施和正式验收是不同事实；批次授权可以覆盖明确列出的范围，但不得由“需求已确认”推导“获准实施”。已完成授权批次中的一个需求后，可以继续同授权范围内、依赖满足的任务；恢复时须重查原授权范围及有效性。

本轮对照得到的限制：

- 没有发现独立运行时授权账本/授权引擎；授权主要由项目规则、Issue/PR 评论和任务记录提供证据，Agent 读取并解释。
- 已有资料可表达阶段范围与依赖，但未发现本轮可重放的机器判定测试覆盖撤销、过期、冲突或跨新宿主恢复。
- 当前公开 Issue #58 标签是 `status:verifying`，最新解释性评论却要求因撤销/过期/冲突及独立新会话证据不足保持 OPEN、`status:blocked`。正文/标签与最新评论不一致；本轮不修改 Issue，以最新明确评论作为审计线索并将正式状态记为需要维护者核对。
- 负向场景（撤销授权后继续执行、授权过期、需求扩大、授权来源冲突/缺失）不能凭规则文字宣称通过；未执行正式项目授权状态变更，也未新建模拟授权服务。

| 场景 | 本轮结果 |
|---|---|
| 明确阶段授权包含多个需求、完成一个后继续同批 | 规则可表达；未找到本轮真实批次重放证据，部分验证 |
| 新会话恢复原授权边界 | 仅检查现有交接/规则；独立 ChatGPT/Codex 新会话实验本轮未做，UNKNOWN |
| 授权撤销后停止 | 规则层可要求重查，但未验证撤销传播，缺证据 |
| 授权过期后停止 | 未发现标准化过期字段/运行时检查证据，未验证 |
| 范围扩大不继承旧授权 | Skill 规则要求重新授权；未执行可重复负向测试，部分验证 |
| 授权记录缺失/冲突停止 | 规则要求核实；没有本轮机器测试证据，部分验证 |

结论：#58 的“减少重复授权请求”规则已存在，真正的安全边界依赖恢复时读取最新用户授权及范围。验收所要求的撤销/过期/冲突和独立会话证据仍不充分。建议保持 OPEN/blocked（与最新评论一致），先用真实会话/授权记录补证，再决定是否需要最小规则修订；不新增审批系统。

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
| `maef progress check --project /private/tmp/imu-analyzer-backlog-audit` | 0 | `VALID`，schema v1/revision63，25 tasks、124 tests、4 changes；execution `INCOMPLETE`（M1-PLATFORM-ACCEPTANCE、M4-STREAM-RECORDER、M4-HW01-SYSFS-POLLING）；acceptance `NOT_ASSESSED` |
| `maef progress recover --project ... --remote --pr 32 --pr 33 --pr 34 --summary` | 1 | `NEEDS_REVALIDATION`；stale tasks 0、UNKNOWN tasks 23；stale tests 79、UNKNOWN tests 40；failed tests 0、unresolved tests 46；ready false；formal acceptance `UNKNOWN_NOT_INFERRED` |

细项：M4-PROVIDER-CORE 已标 DONE 但验证 UNKNOWN；M4-STREAM-RECORDER 仍 IN_PROGRESS、验证 UNKNOWN；M4-HW01-SYSFS-POLLING 为 VERIFYING、其自身证据 CURRENT 且三个所需测试 PASS 绑定 `5571ac...`，但仍因依赖 M4-PROVIDER-CORE 的证据未解决而 blocked。另有 M4 focused/ruff 记录 PASS 绑定 `81abd5...`，但因旧任务没有 `verification_inputs`，恢复器标 `UNKNOWN_NEEDS_REVIEW`。恢复摘要的 `next_action` 仍称 PR #36 待推送/修复，与实时 PR #36 merged 相冲突；最新 HANDOVER 也仍显示旧 main `669fcc...`、#36 pending。此为明确的工程恢复陈旧问题。

跨会话判断：现有入口能暴露大部分账本、GitHub 和验收边界，但上述 stale next_action/HANDOVER 说明恢复信息并不总是新鲜。本轮没有做一个独立 ChatGPT 新会话实验；因此 #59 所需的新会话恢复成功不宣称通过。

结论：追溯已有实际价值，需求、具体功能 PR、测试、head/merge 和 CI 可定位；需求状态更新滞后一次，恢复入口目前过期，且正式验收清楚地保持未完成。#59 不满足完整验收，建议继续验证恢复入口与同批状态回写，不关闭 Issue。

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
- MAEF 恢复原始输出：`/private/tmp/maef-backlog-recover-summary.json`、`/private/tmp/maef-backlog-recover-full.json`。
- 七个 #74 合成验证：临时驱动 `/private/tmp/maef_issue74_probe.py`，每场景临时 Git 仓库和基线 SHA 已列于本报告；项目路径只存在于本机临时目录。
- IMU 只读副本：`/private/tmp/imu-analyzer-backlog-audit`，HEAD `12d473...`；账本 SHA `10c72ab...`，原始输出 `/private/tmp/imu-analyzer-m4-recover-after-history.json`。
- IMU PR/CI：GitHub `zwdjoin/imu-analyzer` PR #32–#37、对应评论及 Actions；完整 SHAs和 run 数见本报告。
- MAEF Issue 原始来源：`https://github.com/zwdjoin/maef/issues/58`、`/59`、`/71`、`/74`。本报告是核对结果，不替代这些权威记录。

上述临时目录是本次实际复现材料的位置；离开当前主机后未必保留。可持久复核的信息（命令、SHA、退出码、计数和状态）已经复制到本报告。未将额外含用户绝对路径的运行产物提交仓库。

## 9. 评审与完成状态

- 独立评审：尚未完成；报告草稿需要非作者检查事实、统计口径与隐私边界。本轮没有声称通过独立评审。
- 自动化：MAEF `tests/test_progress.py` 在基线 `3fbfdb5...` 通过；本轮未改产品代码，因此未重跑全量 CI/测试。IMU 产品测试未在本轮重跑；使用现有 CI 与 PR 记录。
- 文档检查：报告完成后运行 `git diff --check` 并记录真实结果。
- GitHub Issue、PR、CI 或仓库规则均未被本地文档更新改变。本轮没有 PR 合并授权，也没有合并操作。

因此，本报告完成四项现状与关键场景核对，但按用户完成标准，独立评审尚未完成，#58/#59/#71 的完整验收仍未达到。不得将本报告表述为四个 Issue 全部验收通过。
