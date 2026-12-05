# Issue #46 / #48 联合修复验证记录

## 范围与基线

- 授权来源：MAEF GitHub Issue [#46](https://github.com/zwdjoin/maef/issues/46) 与 [#48](https://github.com/zwdjoin/maef/issues/48)，用户授权在同一开发分支、一个 PR 内完成。
- MAEF 实施基线：`main` `5abd39e04d87739d3448189e8b72b8b802c9d4be`。实现分支：`codex/p0-issue-46-48-recovery-reconciliation`。
- Issue #46 缺陷基线 `878b50508e4057c94fd759988dff6cb2ab64e2e0`；Issue #48 实际消费项目快照：IMU Analyzer `fbaa8e57cfacd80c95123af35f5ae1937eb7ae96`；复核其最新远端主线 `2501ef93a96d8b1584c1930f7c90398372558edb`。
- IMU 只在 `/private/tmp/imu-analyzer-p0-regression` 和 `/private/tmp/imu-analyzer-p0-fbaa` 隔离克隆/工作树上检查，原正式工作区未修改。
- 执行环境：macOS arm64，Python 3.11.17；完整测试使用 `/private/tmp/maef-p0-venv`，MAEF 以 editable 模式安装并带 `contracts` extras。远程检查通过已认证 GitHub CLI 连接进行。

## 变更摘要

- `maef task recover` 现在允许已过期的 `VERIFYING` 任务进入与 `LEASED`/`RUNNING` 相同的安全恢复流程：原 fencing token 失效、revision 前进、任务先进入 `BLOCKED`，之后必须显式转为 `READY` 并由新执行者领取。该操作不自动重跑任务或批准测试/产品验收。
- `maef progress recover --remote` 分开呈现所选本地检查点、实时 GitHub PR/CI、目标 main 集成、进度/测试证据和正式验收。过期摘要引用已合入 PR，或已提交摘要早于未提及的已验证主线合并时，报告 `STALE_CURRENT_SUMMARY_RECONCILED` 及 merge SHA；不推导正式验收，也不要求仅为记合并再开 PR。无法访问远端时保持未知。
- 更新现有任务和进度 Skill 说明及 `docs/contracts/CONTRACTS.md`。没有新增数据库、任务引擎或后台服务。

## 复现与修复验证

### Issue #46

在 MAEF 缺陷基线 `878b505...` 的隔离临时 Git 项目中，实际 CLI 顺序 `task create → transition READY → lease → start → verify → 等待过期 → finish → recover → transition READY` 中，过期后 `finish`、`recover`、`transition` 均被拒，任务停在 `VERIFYING`、revision 4。退出码：创建/状态流转/领取/开始/验证为 0；过期 finish、旧 recover、直接转 READY 均非 0。原始命令 JSON 摘要在本轮执行环境临时文件 `/private/tmp/maef-issue46-baseline.json`；第一次探针的两次 fixture 初始化错误（缺目录、未初始化 Git）属于测试夹具设置问题，修正后完成复现，没有作为产品失败统计。

本轮定向自动化覆盖：跨进程过期接管、重复恢复拒绝、revision 绑定的显式重新就绪、新 token 大于旧 token、旧执行者的 start/verify/finish 均拒绝、新执行者正常完成，以及两个并发恢复请求只有一个成功并只产生一个恢复事件。`tests.test_maef.TaskTests` 共 5 项通过。完整回归另见下文。

### Issue #48 与 IMU 实际案例

- 修复前 MAEF `main` `5abd39e...` 的只读恢复输出选中了旧 `maef:current` 标记（PR #43 前状态），而当前顶部摘要已描述 PR #45；因此没有正确恢复当下进度。
- 修复后对 MAEF 远端恢复（`maef progress recover --project /private/tmp/maef-p0-46-48 --remote --pr 45`）退出码 1，整体状态 `NEEDS_REVALIDATION`（本地已有 progress ledger 为 INVALID，保留此事实）；交接一致性为 `STALE_CURRENT_SUMMARY_RECONCILED`。报告 PR #45 merge SHA `878b505...` 已在 main，并识别摘要未提及的 PR #47 (`31e565cc...`) 与 PR #50 (`5abd39e...`) 已集成。正式产品验收为 `UNKNOWN_NOT_INFERRED`。该结果说明状态恢复能够指出已完成集成和过期摘要，但不会掩盖账本问题或宣称整体可直接继续。
- 对 IMU 历史快照 `fbaa8e57...` 执行同一只读恢复（远端 PR #1，`.maef/progress.json`），退出码 1，状态 `NEEDS_REVALIDATION`；识别 HANDOVER 顶部摘要列出的 PR #3 已合入，集成 SHA `ab5e55a...` 在主线，摘要状态标记 `STALE_CURRENT_SUMMARY_RECONCILED`；正式验收仍 `UNKNOWN_NOT_INFERRED`。历史 progress revision 12 为 INVALID，因为所引用的若干历史 Git 对象无法在该隔离快照中取得；不据此抬高或改写任务状态。`M1-SIGNAL-CORE` 仍为 `VERIFYING`，MAEF 0.1.0 上游未修复前的事实保留。
- 对 IMU 当前远端 main `2501ef93...` 再做只读恢复，仍返回 `NEEDS_REVALIDATION` 与 ledger `INVALID`，验收未知；没有写入任务账本或产品文件。该路径验证了消费项目问题和 MAEF 工具修复状态分离。
- 远端不可用及缓存不能冒充实时结论由现有 `test_remote_unavailable_keeps_local_recovery_and_marks_pr_unknown` 覆盖；畸形/缺少对象导致的 ledger INVALID 仍明确标记，不转成验收成功。

完整 CLI 输出体量较大且含仓库路径与大量远端元数据，本报告保存关键结构字段与命令/退出码；执行期间原始 JSON 保存在隔离环境临时文件，路径见上述命令记录。远端 SHA/PR 状态可由上述固定 SHA 和 GitHub 链接复核。

## 命令及结果

| 命令 | 退出码 | 结果 |
|---|---:|---|
| `git diff --check` | 0 | 无空白错误 |
| `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src python3.11 -m pytest -q`（未装测试 extras 的首次收集尝试） | 2 | 收集失败：环境缺 `yaml`；未进入测试。已按 `pyproject.toml` 安装 contracts extras 后重跑 |
| `/private/tmp/maef-p0-venv/bin/python -m pytest -q tests` | 0 | 235 passed，38 subtests passed，41.66s |
| `python3.11 scripts/verify_skill_sync.py --refresh --review-note 'Issue #46/#48：补充VERIFYING过期任务安全恢复与合并PR状态对账规则。'` | 0 | 显式刷新同步摘要 |
| `python3.11 scripts/verify_skill_sync.py` | 0 | PASS，issues=[] |
| `/private/tmp/maef-p0-venv/bin/python -m unittest discover -s tests -p test_skill_sync.py -v` | 0 | 11 tests passed |
| `maef progress recover ...`（IMU 历史快照） | 1 | NEEDS_REVALIDATION；过期摘要识别成功，验收未知；ledger INVALID 保留 |
| `maef progress recover ...`（IMU 最新 main） | 1 | NEEDS_REVALIDATION；不修改项目；验收未知 |
| `maef progress recover ...`（MAEF） | 1 | stale merge 对账成功；仍报告既有 ledger INVALID、验收未知 |

首次完整测试未安装 extras 时的失败不是被忽略：依工程声明安装依赖后，全量测试通过。未删除测试、未降低门禁。

## 判定、限制与验收边界

- Issue #46 的受支持恢复路径和 fencing 安全有自动化、并发及跨进程覆盖；没有测试真实 Codex 进程被操作系统强制终止，但恢复操作本身通过多个独立 CLI 进程验证。
- Issue #48 的陈旧检查点、实时 PR/mainline 合并和验收未知可独立表达。当前 CLI 仍可能因项目 ledger 自身无效而整体返回 `NEEDS_REVALIDATION`；这不抹掉已恢复的 live GitHub 状态，也不代表工具已经修复消费项目账本。
- IMU 的正式目录、正式任务账本、业务代码和验收规则未改；MAEF 修复不改变 IMU M0/M1验收，也不执行 M2。
- CI 及独立评审绑定最终 PR head，待 PR 创建后核对；在此之前不能宣称集成完成。

## 独立评审及附加检查

- 独立只读评审结论：通过，无阻断问题；确认覆盖 stale summary、PR/mainline 对账、正式验收未知及跨进程/并发任务恢复；未发现范围外改动。评审发生于提交前，对当时完整工作区差异进行检查。最终 PR head 创建后仍须核对远端独立评审/会话意见是否仍对应最新 head。
- `tools/history/verify.py`：退出码 0，`PASS_ORIGINALS_AND_BOUNDARIES`；389 source members、248 physical files、141 bridge aliases；历史运行时未激活。
- `scripts/verify_environment.py`：退出码 0；TOML、通用项目集成记录、会话捕获、SQLite integrity、feedback import 检查通过；其输出指出 Core v0.1.0 没有正式 JSON Schema validator，亦未验证消费项目或真实 Runner。
- `git diff --check`：退出码 0。


## 合并后发现与修复（Issue #48 follow-up）

PR #51 已按 squash 合并至 main，merge SHA `f6cd840daf8bffe5ee5ac6ab3139c657c740e262`，Issue #46/#48 随 PR 自动关闭。合并后立即以 `maef progress recover --project /private/tmp/maef-p0-46-48 --remote --pr 51` 执行只读探针，退出码1，`mainline_integration` 已确认 PR #51 的 merge SHA 在 main，但选定 HANDOVER/PROJECT_STATUS 的当前一致性仍为 `REFERENCES_MATCH_OR_RESOLVE`，`stale_current_summaries=[]`；这暴露了 squash 合并时文件最新修改 SHA 恰等于 merge SHA 的漏检。该探针未推导正式验收（仍 `UNKNOWN_NOT_INFERRED`）。

因此已重新打开 Issue #48。复核指出，推断未编号的“本PR”有误报风险；不增加这种模糊推断。采用最小流程修复：PR创建后、评审/合并前，在现有交接摘要写明准确PR编号和待评审状态。现有 `_active_summary_pr_status` 逐条将摘要中的具体PR编号与实时GitHub状态及mainline merge SHA匹配。新增真实Git squash回归：同一merge commit修改交接文件，正文明确`PR #51: 待评审与合并`，远端状态为MERGED时，输出`CURRENT_SUMMARY_PR_ALREADY_MERGED`及已核实merge SHA，正式验收仍为未知；不依赖提交祖先是否保留，也不会把“PR #50已合并；本PR待评审”混为同一PR。

同时在现有进度Skill中加入PR编号前置记录规则，在HANDOVER/PROJECT_STATUS记录PR #51实际合入及Issue #48 follow-up状态。没有改变核心对账算法；依靠明确编号将当前摘要绑定到准确PR，避免“本PR”歧义。这样是本轮必要工作流补缺与真实回归，不是为合并结果另开记录PR。

已知本分支针对性命令：`PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src /private/tmp/maef-p0-venv/bin/python -m unittest tests.test_progress.ProgressTests.test_squash_merged_pr_number_in_pending_summary_is_reconciled tests.test_progress.ProgressTests.test_current_summary_older_than_unmentioned_mainline_merge_is_reported tests.test_progress.ProgressTests.test_merged_pr_in_current_summary_is_reconciled_without_inventing_acceptance -v`，退出码0，5项通过；后续完整回归退出码0：`237 passed, 38 subtests passed in 48.62s`；Skill同步检查PASS、同步套件11项通过，历史完整性检查PASS。最终PR/评审/CI仍待执行。


## PR #52 合并后恢复检查与当前交接修正

- PR #52 `c79c3e6287b705046ec1beb9edf222b0ec1a7f3e` 于 2026-12-05 squash 合入 `main`，merge SHA `ae4cd0f5afe4db94ce282c9a4ba5da1926621917`；7项必需检查均成功，独立评审通过。主线 `MAEF Python CI` run `47481640820` 与 `MAEF Docs` run `47481640879` 均成功。Issue #48 自动关闭后，立即运行：`maef progress recover --project /private/tmp/maef-p0-maef52-check --remote --pr 52`；退出码1，整体 `NEEDS_REVALIDATION`。其原因之一是 `handover.latest=null`、consistency `CURRENT_RECORD_UNKNOWN`：文件有多个当前标题；project status能选到摘要，并确认PR #51/#52的merge SHA在main，正式验收仍`UNKNOWN_NOT_INFERRED`。工作树只读未改。
- 该结果意味着 PR #52 虽满足其自身的 squash编号匹配及CI验收，仍未满足新会话恢复所需的唯一当前交接入口。Issue #48 已重新打开。本 follow-up 仅整理已有文档：新增唯一当前状态摘要，旧的重复当前标题保留原文并重命名为历史快照，保留所有历史事实；不新增代码或状态机制。
- 完整回归仍为 `237 passed, 38 subtests passed`；Skill同步与历史完整性检查通过。目标分支 `codex/p0-issue-48-recovery-checkpoint` 基于 PR #52 merge SHA。当前 PR #53 待创建；最终CI与独立评审尚未完成。


### 唯一当前交接入口复验

将HANDOVER历史中的重复“当前状态/当前工作”标题重命名为历史快照，原章节正文保留；PROJECT_STATUS/HANDOVER各只保留一个当前摘要。隔离工作树只读复验命令：`PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/private/tmp/maef-p0-46-48/src /private/tmp/maef-p0-venv/bin/python -m maef progress recover --project /private/tmp/maef-p0-46-48 --remote --pr 52`，退出码1（既有MAEF progress ledger仍INVALID，故总体 NEEDS_REVALIDATION）；`progress_ledger` 为 `INVALID`（revision 11），具体问题是历史任务/测试/checkpoint引用提交对象不可得；`next_action`来自该旧快照，不能覆盖当前交接。`handover.latest` 已唯一选中 `HANDOVER.md` 顶部 `当前状态（2026-12-05：Issue #46/#48 修复与恢复检查）`；consistency `REFERENCES_MATCH_OR_RESOLVE`，无 stale summary、无冲突；正式验收仍`UNKNOWN_NOT_INFERRED`。复验未写入目标文件。该检查是在隔离克隆的工作区修改文件后执行，dirty paths 保持显式；PR #53 最终clean head及合入后会再执行真实复核。

PR #52 两个触发工作流各7项检查全部成功；合并后main的Python CI run `47481640820` 与Docs CI run `47481640879` 均成功。该项是合并后发现的交接资料冲突修复，不是为合并状态重复开记录PR。
