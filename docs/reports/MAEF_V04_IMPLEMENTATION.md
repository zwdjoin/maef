# MAEF V0.4 实施记录

## Main 合入后最终验收恢复检查点（2026-12-18）

- **当前代码基线：** 远端 `main`=`ab6d37d0c65e9a2d59e33f67d52361f43f073de5`，PR #120 MERGED；PR merge commit 双亲为原 main `993d2adfc8bbc650abe25eb4f0358242bd8ffc6c` 和候选 `5a8e1cb14a031691e6b4d3a42824a44323d81247`。候选是 main 祖先。PR #118 仍 OPEN/DRAFT，head `3dd382e13afd71a5cbf67687e9c4631be8d96975`。本轮开始时 main 上工作区干净；没有其他 worktree。
- **已有有效证据复用：** PR #120 精确 head 的独立评审 PASS；Python base/contracts 3.11/3.12/3.13 与 Docs CI 成功；合并后 main 两套 CI 也成功。main 精确归档重新构建 wheel，`verify_skill_sync.py --wheel` PASS，隔离 venv 安装后 `maef --version` 与 `python -m maef --version`=`0.3.29`，CLI help 冒烟通过；wheel SHA-256 `d6546f54170b3485c9efbdc240a1643fb400860bbba8e60fefb7a3429a9b5942`。
- **本轮新增可复现缺陷与修复：** `scripts/benchmark_usage.py` 把 macOS `ru_maxrss`（bytes）误报为 KiB。新增平台单位归一化和两条回归；修复后 G7 三套定向测试 78 passed。合成基准 repeat=3，100/1,000/10,000 行墙钟中位数 0.0328/0.0575/0.2127 秒，CPU 中位数 0.00210/0.0180/0.1801 秒，RSS 22,832–42,800 KiB，输入顺序比较一致。macOS 缺 `/proc/self/io`，物理读计数保持 null/UNKNOWN。首次默认 TMPDIR 基准被 macOS `/var`/`/private/var` 别名问题中断；设置 `TMPDIR=/private/tmp` 后完成。首次无 `PYTHONPATH=src:tests` 的 unittest 导入失败，补齐路径后定向测试通过；未隐藏失败。
- **版本与同步：** 本轮 PR 变更将按 MAEF 规则把 PATCH 由 `0.3.29` 升至 `0.3.30`，更新 `src/maef/__init__.py` 和 Skill `sync.json`；同步校验 PASS。此次为 MAEF 工具改进，不涉及真实会话或消费项目数据。
- **剩余验收：** G1/G2/G3/G4/G6 是 PARTIAL；G5 在 PR #120 集成门禁范围 PASS；G7 是 PARTIAL。详细边界及延期决策见[最终验收增量](../verification/MAEF_V04_ACCEPTANCE.md#main-集成后最终状态增量2026-12-18)。Desktop 来源/加载/执行和真实 Session/费用/完整归因 UNKNOWN；Windows/Linux 未实测。未修改 UIM、IMU Analyzer、全局 Codex 配置或正式消费账本。
- **恢复下一步：** 对 RSS 修复及本报告精确最终 head 做独立复评；运行该 PR 的七项必需 CI；确认 PR #118 backlog 状态与 #120 已合并的真实关系，并更新其描述/状态记录。不要发布 0.4.0、打 tag 或升级消费项目。

### G7 跨平台基准单位修复（2026-12-18）

本轮在 main `ab6d37d0c65e9a2d59e33f67d52361f43f073de5` 上发现 `scripts/benchmark_usage.py` 直接把 `resource.getrusage().ru_maxrss` 标记为 KiB。macOS 返回 bytes，Linux 返回 KiB，造成 macOS RSS 读数错误。本修复按 `sys.platform == "darwin"` 将 bytes 除以 1024，其他已支持平台维持原值，并新增 `tests/test_benchmark_usage.py` 两个平台单位用例。对 `tests/test_benchmark_usage.py`、`tests/test_usage.py`、`tests/test_usage_codex.py` 合计 78 项通过；Ruff 对本次文件通过（忽略已有 shebang 与非 executable mode 的 EXE001 提示，导入顺序检查已修正）；Skill sync PASS。repeat=3 的原始合成基准见 [benchmark-macos.json](../verification/evidence/v04-g7-final/benchmark-macos.json)，SHA-256 `fe0d227635bdfb99818b8a25dbd2baf7a767174184c8a20744b81718d5545274`。该报告的 macOS `/proc/self/io` 字段为 null/UNKNOWN；基准仅证明合成离线处理性能，不证明真实 Session 覆盖、模型身份、费用或 Token 节省。

### 最终门禁建议（2026-12-18）

PR #120 已按独立明确的主线集成授权合入 main，故上一节 V13 中“需用户决定是否把 Desktop 原生 Skill 调用作为合并门禁”的历史建议由当前授权及实际合并状态取代；验收断言本身仍为 UNKNOWN。当前没有 MAEF 代码缺陷证据表明 Desktop 无法加载此路径。允许 Desktop 来源/正文/规则执行观察延后，在 Codex 官方支持的仓库级 `.agents/skills/` 路径下先行集成使用；补验应记录宿主版本、项目根、可用 Skill 名称、显式选择来源和只读行为轨迹。不得用嵌套 CLI 或手读文件宣称 Desktop 原生加载通过。

## Codex 仓库级 Skill 发现入口（2026-12-18）

候选基线 `b59855da5324be775d7d773252b46785bb8377c2` 上创建隔离修复分支 `fix/v04-codex-skill-discovery`；PR #120 经 GitHub 实时核对仍为 Open Draft。官方 Codex Skill 文档（2026-12-18 查询）明确仓库扫描 `.agents/skills` 并支持 symlink skill folder，因此增加 `.agents/skills/maef-native-development` 指向唯一 canonical 源 `skills/maef-native-development`。Git 将链接存作 symlink blob，且同步校验、wheel data-files、插件打包的输入均限定 canonical `skills/`，不把链接作为第二份分发源码。当前 macOS 文件系统可实测；Windows checkout 创建/跟随符号链接会受 Git/系统权限或开发者模式影响，Windows 本机行为未测，故跨平台部署兼容不判 PASS。项目当前 Desktop 会话未提供可检查的原生 Skill 清单/加载来源界面，自动发现、来源选择、正文加载和规则执行均 UNKNOWN；手动读取仓库规则不作为原生加载证据。

- `skills/` 唯一源码；仓库入口是到 canonical 目录的符号链接（Git mode `120000`），没有复制源码。Skill 主文件 SHA-256 两路径均为 `1ea183eaff3222d44b9a0d90b4b5abc41f4e6a391d341ec6faebbe947c91995a`；references 链接检查通过。
- `python3.11 scripts/verify_skill_sync.py` PASS；同步测试 25 passed；插件打包测试 4 passed。Python 3.11 wheel 构建及 wheel 内容检查 PASS；隔离 venv 安装后 `maef --version` 与 `python -m maef --version` 均为 0.3.29；插件与 skill ZIP 构建 PASS。全量测试以 `TMPDIR=/private/tmp` 执行为 `454 passed, 77 subtests passed`；首次未指定 TMPDIR 时 60 项既有路径包含性测试失败，属 macOS `/var`/`/private/var` 双路径表示导致，设置项目常用 TMPDIR 后复跑全绿。当前机器未安装 Python 3.12/3.13，未作本机测试；远端 CI 尚待验证。
- 独立 Reviewer：待精确最终 Head 评审。
- 未修改全局 Skill、Codex 配置、MAEF main、消费项目、发布包或版本标签。

实施入口：[总体设计](../architecture/MAEF_V04_DESIGN.md)，[验收方案](../verification/MAEF_V04_ACCEPTANCE.md)，[G1 现状审计](MAEF_V04_G1.md)。本文件记录 `develop/v0.4-optimization` 的实际实施、测试、评审和后续恢复入口。只记录已发生事实；候选功能、CI、评审和正式验收分别判断。

## MAEF V0.4 真实项目试用收尾与后续恢复（2026-12-20）

用户认可 IMU Analyzer PR [#55](https://github.com/zwdjoin/imu-analyzer/pull/55) 的软件交付和本轮真实项目试用阶段成果；认可不构成真实数据性能验收、完整 M5 验收或 MAEF V0.4 整体验收。以下复用已保存的产品 PR、独立评审、CI 和项目证据，不重复运行验证。

- **产品交付与集成：** PR #55「Implement REQ-IMU-030 offline datasets and evaluation」已合入 IMU Analyzer `main`。产品 head 为 `3db62e1409566196e518e40918d289f189e019d0`，基线 `70a3ed1c682b6a8e01e02f65efbf3d8781915a34`，merge commit `bd1d49253a6850f4beca5acb66407ed3410abbfc`。交付 REQ-IMU-030 的 M5-A 离线标注数据集/不可变版本及 M5-B 确定性事件级评估；包括只读来源引用、哈希与 fingerprint 校验、追加式标注、审核状态/窗口、分层来源、可复算事件报告和 CLI。人工标注 GUI、行为分类与模型训练不在交付内。
- **可复用验证证据：** PR 记录 `tests/test_dataset.py` 15 项通过及 seeded simulator 的 `simulate → init → add-sample → annotate → verify → evaluate` 流程。独立技术评审由单独只读 Reviewer 对最终产品 head 相对上述 base 完成，结论 PASS、无阻断；细节见 [PR #55 review comment](https://github.com/zwdjoin/imu-analyzer/pull/55#issuecomment-7831883511)。最终 head 的 GitHub Actions CI run `50236890800` 为 SUCCESS。MAEF 隔离候选及项目兼容证据沿用产品侧 [V0.4 试用记录](https://github.com/zwdjoin/imu-analyzer/blob/main/quality/evidence/m5-maef-v04-trial/README.md)；这仅是部分项目试用证据，不提升为 G1–G7 整体通过。
- **研发观测：** 本轮约 43 分钟观测墙钟时间；共 2 个参与 Agent；用户授权后用户干预 0 次；记录 2 项评审问题并在本轮研发中处理。墙钟时间不是活跃工时。Token 数、活跃工时、宿主原生 Skill 加载、真实模型身份均为 `UNKNOWN`，不估算、不推断。
- **待观察事项：** (1) 产品主线已经集成，但正式需求记录仍保留“未集成”描述，后续在下一项实质产品 PR 中一并校正；(2) 旧项目存在不可用的历史测试提交对象；(3) 候选框架能够实际运行，但宿主原生 Skill 加载未证实；(4) 云端资源统计不可用；(5) 尚缺真实产品任务的独立跨会话恢复证据。上述记录为观察项，不直接判定 MAEF 框架缺陷；复用现有项目记录、Issue 和报告，不另建重复事项。
- **下一阶段恢复：** 在新的 Codex 会话中从 IMU Analyzer 当前 `main` 恢复。下一候选产品任务是完善 REQ-IMU-030 的完整可运行评估 Demo，提供有明确预期结果的合成标注数据和端到端 CLI 示例；在该下一项有实质产品内容的 PR 中同时校正 REQ-IMU-030 的实现/集成记录。人工标注 GUI、真实数据性能验收、行为分类器及模型训练暂不实施。新会话复用 PR #55、现有测试/评审/CI 与上述试用证据，不重做已完成验证。
- **当前状态边界：** REQ-IMU-030 的产品软件已集成；真实数据性能验收与正式需求级验收状态不因本次认可自动变化。候选恢复曾报告 `NEEDS_REVALIDATION`，历史不可用测试提交对象保留为警告；正式消费项目 MAEF 配置与账本未修改。PR #118/#120 均不合并，不发布候选、不升级消费项目、不修改 UIM。本次结果不代表完整 G1–G7 验收通过或 MAEF V0.4 整体验收通过。

## G1–G6 本地真实研发增量验证（2026-12-17，b82b12a）

本轮用户接受 G7 本地阶段成果，授权隔离真实研发、恢复验证和候选分支推送，明确仍不合并 main/发布/升级消费项目。复用既有设计与测试；未扩大统计工具，无 MAEF 产品代码修复。可运行交付、批准任务、红绿日志、交接、脱敏用量与摘要见 [本轮证据](../verification/evidence/v04-local-native-rd/README.md)。隔离样例从 `examples/native_inventory` 复制，新增只读 `reorder --target N`：严格低于目标、按 SKU 输出 needed、整数范围保护、Unicode 和原数据字节不变。只有样例功能补丁进入证据目录，不进入 MAEF 默认模板或 wheel。

- **G1 / V01**：候选基线 b82b12a 与实时远端一致，原 main cbf6c44 干净；复用来源审计及该 head 七项 CI 全绿，不重新调查已证协议/历史或空 Cloud inventory。新结论严格限定当前本地样本。
- **G2 / V02、V03**：新会话从 TASK/HANDOVER 恢复并连续实施、测试、修正普通导入故障、提交；未逐项请求用户批准。样例初始 `85f1961`，红测 checkpoint `595804b`，功能 `261bce0dcd0cab25a89421c1729167513809c7ad`（均为本地无 remote 的隔离仓提交）。新 2 项黑盒测试通过，原样例 15 项回归通过；原测试未减弱。红测保留两项缺命令失败；恢复会话又确认一次红测。一次未设 PYTHONPATH 的存量回归导入失败，修正执行命令后通过；不是 MAEF 缺陷。无需求返工，无新增用户决策；正式产品验收、撤销/权限/硬契约全面故障注入仍待验。
- **G3 / V05、V06**：宿主诊断把 `.agents/skills/maef-native-development` 作为 r5 项目来源列出（同名 r0 全局副本亦存在，不推断自动选择优先级）。文件树来自 b82b12a。恢复 Agent 实际 cat 项目 Skill 和 progress/requirements/startup 参考，只读当前任务/样例，没有加载全历史；有限目录枚举不是 Token 节省证据。规范读取及行为样本通过不证明全用途/完整原讨论复原。
- **G4 / V07**：第一段保存需求、失败及精确下一步后结束；第二段宿主原生新上下文 `fork_turns=none` 从文件接手，完成 commit。只启用一个必要恢复 Agent，不为统计委派。此为受控暂停/新上下文恢复，不是突然崩溃、丢响应、并发 lease 或真实跨模型恢复。原始失败未覆盖，未重复实现已有筛选/排序功能。
- **G5 / V08**：保留红测及导入失败并修正，复用存量验收；交付只改样例 CLI 8 行，新增 2 项黑盒测试。检查补丁范围未触及 store/server/MAEF 核心。没有发现需修复的可复现框架缺陷。未补做语义盲测、高风险独立评审或正式账户批准。
- **G6 / V10、V11**：CLI 0.166.0 的 prompt-input 诊断发现候选项目 Skill；实际 CLI exec 请求 gpt-6-luna/low，但首次采样超时，无研发工具调用，停止重试（exit 143），无 Token 通知不表示消耗为零，失败请求用量未知，不能将其加载/执行记 PASS。改用唯一原生恢复 Agent，宿主 0.178.0-alpha.5，显式读取候选文件的工具轨迹可见，实际执行授权/保留失败/阶段恢复/范围约束有样本。模型配置申报为 gpt-6-luna/low，不证明服务端精确模型身份。未复制凭据或修改稳定 Skill，使用宿主已有认证与 Session 存储；不是全 HOME/CODEX_HOME/账户资源隔离。CLI 同一运行的自动发现→加载→执行、稳定版回退和跨模型矩阵仍待验。
- **交付时间与资源 / V12、G7**：用户任务 13:37:23.989Z；隔离任务固定 13:39:57Z，功能 commit 13:44:50Z（293 秒），新上下文结束快照 13:45:00.971Z。经过时间不等于人工工时。root 从上轮末快照 13:30:22.464Z 至本轮观测点 13:45:48.819Z 的 30 段差分：输入 3044385、缓存 3008799、非缓存 35586、输出 10951（推理子集 4185）、总计 3055336。这是协调/验证线程观测，不是功能专属净成本；基线早于当前用户消息，且不含后续报告和推送，不能声称完整批次总量。
- **恢复 Agent 独立用量**：已有 `maef usage report --source-format codex-native` 直接读取受支持日志，11 个快照/10 个差分，13:43:52.526–13:45:00.971Z：输入 237492、缓存 227532、非缓存 9960、输出 1961、推理 0、总计 239453。末快照原生累计为输入 253762、缓存 238412、输出 2013、总计 255775；首快照 16322 为基线，不把二者相加。root 和 worker 分别逐字段独立差分核对通过，但父子包含未知，绝不合计。覆盖率只针对选中快照，不代表完整产品研发覆盖；stage/activity、实际模型、费用和结算仍未知。
- **效率结论**：上下文、工具准备、故障诊断和记录均有可观测成本；同名 Skill 清单和必要参考本轮仍加载，不能把缓存直接判浪费。未建立同宿主/模型/输入/验收的稳定版对照，不宣称 V0.4 降低 Token。普通环境修正自主完成，人工干预（用户追加决策）0 次；不把 Agent 自主纠错计成人工干预。完整重复读取/返工成本无可靠归因，本轮不新增测量平台。

上述为本地真实运行的阶段证据，G1–G6 不整体升级为正式通过；G7 云端、模型/Agent/费用缺口延续。V0.4 整体验收及主线合并仍须用户明确批准。现有稳定工作区/全局 Skill 未改，PR #120 保持 Draft。

## G7 本地原生 JSONL 适配（2026-12-17，本地验证）

用户接受前述阶段结果并授权最小原生适配及推送既有优化分支。先保存记录提交 `d2a2620`，再实施。保持 MAEF 0.3.29（同一 PR 不重复升补丁版本），统计核心 `usage.py` 无改动；独立 `usage_codex.py` 投影并由 CLI `--source-format codex-native` 显式选择。仅验证 rollout 宿主 0.178.0-alpha.5；版本、单 Session、首值基线、字段未知和安全读取边界见 [USAGE_ACCOUNTING](../contracts/USAGE_ACCOUNTING.md)。临时投影自动清理，不新增持久统计平台，不读取无关会话正文。

- 定向验证：`TMPDIR=/private/tmp PYTHONPATH=src .venv/bin/python -m unittest tests.test_usage tests.test_usage_codex -q`，76 tests OK（66 个已有、10 个新增）。新增覆盖基线/重复累计值/下降、缺字段、未知版本、元数据缺失、错误 envelope、负数、时间戳缺失、坏 JSON/重复键、符号链接/超长行、隐私、多 Session 拒绝和 CLI 分发。最终日志 SHA256 `31d7e70bcda63c41f70dc06ec44d0531bb998c4e84c51687bd0a52f519942c48`。首次未设置真实 TMPDIR 的已有测试受 macOS `/var` 链接拒绝影响，未修改核心读取规则；使用 `/private/tmp` 后通过。
- 对增长中的日志直接使用 until 窗口复验时，核心报告 `cumulative_window_boundary_unresolved`，未将 unknown 当通过。随后只选原样本的 session_meta id/version 和 12 个 token_count 累计快照固定成临时原生夹具，不复制正文；新适配结果与旧投影六类 Token 全一致（总量 426367），同时沿用独立首末差分核对。真实样本的首快照不是零点，完整会话未知。
- 候选 wheel 重新构建并仅重装独立 venv；`verify_skill_sync.py --wheel` PASS。从 `/private/tmp` 清除 PYTHONPATH 运行安装包的 native CLI，固定真实样本总量仍为 426367。sync.json 仅刷新运行时摘要，不证明独立评审；稳定外部 Skill 未更新。无全量三版本重复测试。
- 资源观察仅限原固定区间：输入 423339、缓存 393763，占输入 93.01%；单次 last 输入计数范围 18884–48393，不等同完整上下文驻留规模。172.654 秒为经过时间。12 次 custom_tool_call、完全一致工具输入重复 0；只做字段及摘要计数，未持久化工具输入。嵌套命令与不同范围读取无法仅凭相等性判断语义重复，重复读取/返工的精确 Token 与工时仍未知。缓存使用不等同浪费；无 Token 到费用的猜测换算。
- 未重复查询空 Cloud inventory；云端 threadId/导出、模型实际响应归因、Agent 包含关系和 Credits/结算仍待证。单 Agent 自审，不冒充独立评审；PR #120 必须保持 Draft，禁止合并 main。原 main 工作区与消费项目未改。

## G7 本地真实数据验证检查点（2026-12-17）

本次用户单独授权相关真实用量只读验证，覆盖此前仅离线授权边界；不合并、不发布、不升级消费项目。候选基线为 `86469b5a744ba1f92bf3a52e546ddef2617f8e0b`，远端分支与 PR #120 head 一致，PR OPEN/Draft。独立 worktree `maef-v04-validation/maef`，记录分支 `codex/maef-v04-local-validation`；原 main 工作区干净且未改变文件。

- 本地 Darwin arm64，CLI 0.166.0，ChatGPT 登录；系统 Python 3.9.6，候选使用 Homebrew Python 3.11。沙箱内 CODEX_HOME 不可写，App Server 提前退出；获准本地执行初始化成功，无模型请求。原生当前 Session 的宿主版本为 0.178.0-alpha.5，与命令行版本不同。
- `.venv` 构建并安装 maef-core 0.3.29。wheel SHA256 `a51b27c7f46e6c5b79a65abaccb365a7adab2bbf30e9e48bbb839962891713de`；从 /tmp 清除 PYTHONPATH 导入定位到该 venv site-packages，usage report --help exit 0。未全局安装或覆盖稳定 Skill；未声称候选 Skill 被宿主加载。
- 只读参考 AECC dashboard/server/codex-adapter.ts 的 initialize/initialized、metadata-only thread/read 和 tokenUsage 处理经验，未修改 AECC。App Server 账户 usage 查询成功，仅有账户范围汇总；相关本地 threadId 查询成功但 threadUsage=null。thread/read(includeTurns=false) 成功，含 parentThreadId 等字段，无历史 Token 总量。未恢复线程或产生增量模型请求，故通知历史/实时交付未验证。
- 官方 codex cloud list --limit 20 --json exit 0，tasks=[]、cursor=null；无法定位目标云端线程。阻塞在当前登录身份的受支持 inventory 可见性，不是初始化协议。最小后续：在可见目标任务的登录身份运行官方 inventory，或提供获授权目标 threadId/官方导出；不能声称云端不存在或无用量。
- 本地替代样本仅当前 MAEF 恢复会话。临时确定性白名单投影 total_token_usage 为 MAEF cumulative_usage；不投影 last、不复制正文、不设 starts_at_zero。12 个快照、11 个差分，UTC 13:15:11.825–13:18:04.479（172.654 秒经过时间）。输入 423339，缓存输入 393763，非缓存输入 29576，输出 3028，其中推理 60，总计 426367；缓存写 0。现有 CLI JSON exit 0，独立首末逐字段差分核对通过。投影 SHA256 `8497c8ffbeb63a9ee90afee36902749b3d87c3bf2c709f21153d1469ca1f2e82`。初次 /tmp 路径被安全读取拒绝，改用真实 /private/tmp 路径后成功，未放宽安全读取。
- 该结果仅为所选快照区间的原生计数增量，不是完整会话或云端 G7 统计。上下文申报 gpt-6.1-sol / medium；缺实际响应版本/速度，MAEF 仍将模型归因标为未知。没有新增子 Agent；未读取 guardian 正文，父子包含关系未知，未合计其他流。阶段/活动细分、重复操作和研发工时未知。记录覆盖 12/12 不能解释为云端或完整 Session 覆盖率。估算 Credits、结算、API 等效费用均未知。
- 原始 Session 未提交。一次性投影与报告在 /private/tmp；未新增产品适配器、服务或数据库，未重跑已有三版本全量测试。G7 整体验收仍未通过：目标云端用量、模型/Agent 归因、父子覆盖、官方估算/结算仍待证。当前检查点为本地记录，未推送。

<a id="g7-a-c-离线用量统计候选工具2026-12-18"></a>
## G7 A–C 离线用量统计候选工具（2026-12-18）

### 授权与范围

用户批准以 `502c36227fcbc3e233e17c86f6ae13c356fa9492` 的 G7 设计检查点为准，在本长期优化分支连续实施 A/B/C 批并执行离线、隔离验证。当前实现不扩展至真实宿主日志适配、私人会话数据、消费项目、全局安装、正式发布或主线合并；PR #120 继续保持 draft。恢复命令曾因历史 checkpoint 陈旧而返回 `NEEDS_REVALIDATION`；保留该结果，未将其当作工具实现阻塞或篡改旧账本。

### 实际交付

- 新增 `maef usage report` 离线 CLI、`maef_usage_event.v1` JSONL 输入、可选精确关联文件与版本化费率快照；不发现/扫描 Session 目录、不联网、不调用模型、不启动服务、不写数据库。运行和数据契约见 [USAGE_ACCOUNTING](../contracts/USAGE_ACCOUNTING.md)。
- 响应按 provider/response ID 去重；冲突记录剔除。累计计数使用显式快照、单调序号、首值基线和显式 reset 语义。重叠层、声明父子覆盖、计数下降、缺失/歧义和未知映射不做推测性相加或分摊。
- 分开统计普通输入、缓存输入、输出和输出中的推理子集；按角色、实际模型 ID/版本、推理强度、速度及 Session 可组合分组。费率必须在显式快照中给出模型和适用区间，程序只报告申报来源、不联网核验；未知费率不生成猜测金额。估算 Credits、来源报告结算 Credits、API 等效美元和订阅额度分别保留。
- 支持显式任务/功能/验收/活动链接、可归因 Token、授权至验收墙钟、区间并集、并行 Agent 累计与返工子集。相同脱敏指纹只报重复候选，不认定浪费。模型对比标记只表达输入是否含多个角色，不声称真实配对实验或质量结果。
- 解析仅保留字段白名单；拒绝符号链接、非普通文件、重复 JSON key、畸形/超限行及过量记录/分组。原始日志正文、提示词、源码、命令、路径和错误正文不进入输出；输出 Session、task、feature、quota 与引用标识使用匿名标签，费率来源只显示域名。当前只实现用户授权的规范化格式，尚无经过真实宿主样本验证的原生日志适配器。

### 实际验证

- 第三轮独立审查修复前三 Python 全仓测试各为 `422 passed, 74 subtests passed`；第四轮快照全量各 `441 passed, 77 subtests passed`（58.18/58.80/58.99 秒）。最终源码三版本全量回归各 `444 passed, 77 subtests passed`（Python 3.11.18/3.12/3.13.5 分别 57.51/60.22/57.17 秒）；定向用量测试 `66 passed, 3 subtests passed`。
- `PYTHONPATH=src python -B scripts/verify_environment.py` 与 `PYTHONPATH=src python -B tools/history/verify.py` 通过。合成报告可复算总 Token 370（普通输入 210、缓存 50、输出 110、推理 30），去重 1 条；终端与 JSON 从同一报告对象生成。基础统计不依赖模型客户端。
- 有效、缺失和畸形输入在本地 Python audit sentinel 下均未记录模型客户端导入、socket 网络或子进程事件；正向控制分别触发并阻止 `model_client_import`、loopback `network_attempt` 和 `child_process_attempt`。结果仅适用于被测 CLI 进程链，不覆盖 Codex 宿主或其他进程。
- 已加入可复跑 `scripts/benchmark_usage.py` 与 [离线验收复现记录](../verification/MAEF_V04_G7_OFFLINE_REPRO.md)。脚本本轮在当前修复后代码上对 100/1,000/10,000 行 × 5；样本 SHA、CPU、墙钟、峰值 RSS、`rchar/read_bytes` 及严格复跑命令均见复现记录。修复前另一 10,000 行输入（4,798,890 字节，SHA256 `374f84e32e9ff46d6f3f43cc4dc50f6f6ab9c9cb4b0bb082e098ab27e54d8e9`）仅留 5 次成功墙钟范围 6.2–6.8s；原始逐次值、CPU 和 RSS 未保存，不能追补或据此计算精确降幅。更早一次因子进程缺少 `PYTHONPATH=src` 而失败，保留原失败，不计入基线。新脚本样本与历史样本大小不同，不能将两者当作严格同输入前后对照。
- 在隔离临时 Git 项目中重跑仓内 progress recover 两项测试：恢复完成阶段并使过期测试证据失效、默认只读恢复不创建文件或数据库，结果 `2 passed, 145 deselected`。仅测试夹具受影响；正式 progress 记录未读取或覆盖。完整命令及数据边界见[复现记录](../verification/MAEF_V04_G7_OFFLINE_REPRO.md)。
- 最终候选 wheel `maef_core-0.3.29-py3-none-any.whl` SHA-256 `32265fa60d05dea4ad4a50247ef933322d7b31bb9543cf0ac35e45c22cffff8b`；`verify_skill_sync.py --wheel` 通过。隔离 venv 从 `/tmp` 且清除 `PYTHONPATH` 验证导入路径为 venv `site-packages`，`maef usage report` 的 JSON 与终端输出均成功；wheel 基准在同一合成源上 5 次完成，指标见 [复现记录](../verification/MAEF_V04_G7_OFFLINE_REPRO.md)。
- 使用仅含 fixture README 的临时 Git 项目验证 wheel 版本切换：候选 0.3.29 → main 基线 0.3.28 → 候选 0.3.29。三个版本执行 `maef progress recover --summary` 都退出 0，状态为 `RECOVERY_INFO_ONLY`，输出 SHA-256 一致：`aa5fcf78a3dcccab052cd46d1f908304720046b4b8eabeb2083d28f434f6623f`；正式账本未读取或修改。该结果是临时夹具的兼容性检查，不代表真实项目恢复验收。
- 保留的早期验证失败包括：PYTHONPATH 配置缺失、隔离构建环境缺少 `setuptools.build_meta`（改用当前 Python 的已有 setuptools 构建成功）、系统缺 `/usr/bin/time`、wheel sync 尚未刷新、哨兵临时脚本语法错误；各失败均保留原始证据，后续结果不覆盖失败。

### 当前待验证与门禁

第五轮定向用量测试 `66 passed, 3 subtests passed`；三 Python 全量回归分别为 `444 passed, 77 subtests passed`（57.51/60.22/57.17 秒）。同步校验、最终候选 wheel、仓外 CLI、版本回退/切回及 wheel 基准均已复核；独立复评确认产品代码反例和二进制基线阻断均关闭。成果已保存在独立优化分支。真实宿主原生日志格式、真实会话数据、官方费率和结算/额度、跨模型配对效率与宿主 Token 调用数仍未知；精确远端 Head CI 状态待推送后核验。

**后续长期优化候选（不在本轮 G7 A–C 实施范围）。** 本轮跨多个研发批次积累了较多未提交代码与验证成果，持久 Git 检查点落后于实际研发进度，恢复上下文需要手动重建状态。后续可在 PR #118 长期 Backlog 评估何时/以何种轻量方式保存恢复点；本轮只记录该观察，不新增检查点管理机制或改变现行门禁。

## 授权与基线

- **G7 当前授权补充。** 用户已批准以 `502c36227fcbc3e233e17c86f6ae13c356fa9492` 的 Astra G7 设计为基线，由 Luna 在 `develop/v0.4-optimization` 连续实施 A–C 离线工具与隔离验证；这项新授权取代下方较早“#70/G7 排除”的历史基线表述，但不扩大至真实私人日志、消费项目、三模型对比实验、全局安装、发布或主线合并。PR #120 保持 draft。
- 之前各批实施授权包括 MAEF 隔离研发；该初始阶段曾明确排除 #70/G7。现已由本轮明确范围的用户授权解除，其他边界仍有效。
- 设计提交：`53e0338e5c067d221ea7a4b4ff15bcdc10c26f35`。分支：`develop/v0.4-optimization`。起点 main `993d2adfc8bbc650abe25eb4f0358242bd8ffc6c`。本记录创建时该分支无其他 worktree，工作区在本批改动前干净。
- 执行环境：Linux，Python 3.12.14，Codex CLI 0.172.0-alpha.2。MAEF 专属虚拟环境 `/tmp/maef-v04-venv` 安装本仓库 `.[contracts]` 与 pytest。本地 CLI 原 PATH 未安装 MAEF，通过 `PYTHONPATH=src` 及该虚拟环境从当前仓库源码测试。没有安装 Skill 到全局宿主、改消费项目或使用真实项目数据。

## B1 · #117 检查点合并 SHA 反查

### 需求与改动

来源为 V4-06、G4、S11 与 #117。原问题是检查点 SHA 等于唯一已合并 PR 的 merge commit，且无当前任务和文本 PR 引用时，恢复器报告 `NO_EXPLICIT_PR_REFERENCE_FOR_CHECKPOINT`。

`src/maef/progress.py` 只在 `--remote`、PR 查询成功、检查点 SHA 格式有效且没有有效显式 PR 引用时，复用已有 commit→PR 查询。查询不触网写入项目 Git 对象；只读 metadata 与主线对象。候选 PR 必须由检查点 SHA 的查询结果关联，PR 历史可读，仓库查询一致，PR 状态为 MERGED、目标为 main，GitHub merge SHA 与检查点完全相同，且 merge commit 可验证为当前 main 祖先。多个候选、查询失败、无匹配、错误 base 或 merge 不在 main 时均保留 UNKNOWN。PR merge commit 不虚报为 PR commit history 的提交，不推导任务或验收状态。

远端反查复用现有请求计数，跳过空候选请求。获取缺失 PR head 对象仍通过现有临时对象存储，检查点内容不会写回账本或创建 Git 引用。

### 验证事实

- 新增回归覆盖无显式 PR 引用、唯一真实 merge SHA、多个 PR 关联、错误目标分支及 merge 不在 main。端到端用例验证查询输入 SHA、只读账本/HEAD/refs。另保留“没有反查仍 UNKNOWN”断言。
- 精确恢复回归五项通过。完整 `test_progress` 共 147 项通过，用时 45.5 秒。
- 安装声明依赖后的完整 `pytest -q tests`：366 passed，65 subtests passed，用时 59.49 秒，Python 3.12.14。该轮覆盖评审后的实时 mainline 顺序修正及旧本地 main 反例。
- `python -B scripts/verify_skill_sync.py` 刷新前因 framework_version 更新报告 runtime_files 不匹配。按现有工具要求用变更说明执行显式 refresh 后通过。刷新只更新源 Skill 摘要及 0.3.29 版本标记。
- 本批期间分别对版本和恢复源码变更做了两次有说明的 sync refresh；最终源检查和 wheel 清单检查均 PASS。构建 wheel `maef_core-0.3.29-py3-none-any.whl`，在 `/tmp/maef-v04-wheel-venv` 安装后从 `/tmp` 仓外加载，`maef.__file__` 指向该隔离环境的 `site-packages`，`maef --version` 为 0.3.29。
- 完整测试第一次在未安装测试依赖的原生环境运行 261 项，并因缺少 `rfc3339-validator` 和 pytest 有 3 个加载错误。这不是测试通过记录。之后安装 `.[contracts]` 和 pytest 并全量重跑成功。
- 独立评审无阻断问题，并发现本地旧 `main` 可能掩盖实时远端 main 不可达。已将自动发现路径收紧为仅使用本次远端查询返回的 main SHA 判断可达性，增加旧本地 main 仍可达而实时 main 不可达的反例。针对性回归 6 项通过。
- `--check-version-transition` 已按 `origin/main` 与当前 HEAD 通过，0.3.28→0.3.29 恰有一次 patch 递增。该早期批次 Python 3.11 未安装；后续 Python 3.11 验证见 2026-12-16 记录。完整测试不等于 MAEF 正式验收，也不授权合并。

## B2 · 旧版 project-sidecar 锁引用复核

来源为 G6/S04/S14 兼容性与回退验证、#111。旧锁仍受部署检查器支持，但引用复核原先按当前四条默认引用读取，与历史锁中的九条集合不一致，导致规划、执行或恢复可能因缺少五个键而失败。

`src/maef/reference_review.py` 现在在规划时使用锁自身登记的引用路径；恢复时使用经过结构及摘要校验的计划引用集合。未登记的其他引用变化仍阻断，写入仍限于用户选定路径的锁元数据。新增测试覆盖旧锁规划、应用、已完成恢复、回滚、锁写入后 journal 完成前中断，以及恢复后逐字节保护旧版项目文件。独立评审确认路径和写集正确，并建议增加中断测试，已补测通过。初次历史复现的具体部署锁及原始项目工作区无法取回，本次以 MAEF 自有确定性夹具覆盖，不冒充真实消费项目复验。

## B3 · 阶段授权技术决策边界

来源为 G2/#119。`skills/maef-native-development/references/requirements.md` 增加普通技术自主决策、授权内受控契约/路径调整、重大决策三层规则，并区分推荐路径和硬授权边界。要求调整记录原契约、授权依据、必要性、兼容影响和验证，不允许从总体目标自行推导新写权。复用原授权、需求记录、规则同步和授权测试入口，没有添加状态、服务或新的审批步骤。

本次静态检查验证 Skill 摘要同步，`test_skill_sync` 25 项通过。跨模型实际行为验证尚未完成，文字修改不证明所有宿主已经加载新规则或执行效果已达标。

## B2/B3 共同验证

MAEF 最终完整 `pytest -q tests`：Python 3.12.14 为 368 passed、65 subtests passed（61.30 秒）；系统 Python 3.13 为 368 passed、65 subtests passed（59.69 秒）。3.13 的 `venv`/`pip` 不可用，测试只将 pytest 和 rfc3339-validator 安装到 `/tmp` 隔离目标，复用系统已有 PyYAML/jsonschema，没有改系统 Python。该测试批次 Python 3.11 尚未安装；之后已在隔离路径完成 3.11 全量测试及 wheel 验证（见 2026-12-16 记录）。B2 两个 legacy 专项用例均通过。最终 wheel 源码同步检查通过，安装到 `/tmp/maef-v04-final-venv` 后从 `/tmp` 仓外加载，`maef.__file__` 指向隔离虚拟环境的 `site-packages`，版本 `0.3.29`；wheel SHA256 `a59bf5b34b9a68882a2b7773fad510bee6cdf7417dec1df28955d4706883a855`。所有批次沿用 0.3.29，对相对 main 的 PR 保持唯一一次补丁递增。

### CI 清单补验（2026-12-16）

- base 安装夹具在仓外执行通过，报告 `PASS_BASE_WITHOUT_EXTRAS`。夹具内部的 contracts 调用返回 `ERROR`/`DEPENDENCY_MISSING` 是 base 模式验收预期，不是整体失败。
- base 模式 CI 检查：`test_maef.py`、`test_scope_audit.py`、`test_history_verifier.py`、部署 41 项、native inventory 15 项、Skill sync 25 项、环境验证、历史验证及 Skill 分发同步均通过。
- 历史原始 contracts 隔离副本 26 项通过。当前 contracts 全量回归 368 passed、65 subtests passed，用时 60.95 秒。
- 重新构建/安装候选 wheel，在仓外执行 `verify_distribution.py --mode wheel`，结果 `PASS_WHEEL_OUTSIDE_SOURCE`；Schema 包含与 CLI 部署 smoke 均通过。
- 优化分支 push 本身不触发仓库工作流；在本批通过草稿 PR #120 触发了 `pull_request` 工作流，最终精确 Head 结果见下方。

### G2/G5 行为与 Python 3.11 验证（2026-12-16）

- V02 只在 `/tmp/maef-v04-v02.5oaGis` 和 `/tmp/v02-luna/native_inventory` 两个无远端临时副本验证，不改变 MAEF 示例或其他项目。按一次整体目标完成名称包含筛选、低库存严格小于筛选、数量排序三个可运行功能。首个副本针对性测试 4 项、原样例加新测试 19 项通过。第二个独立上下文副本由独立 Reviewer 只读审查；首次指出新增列表行为缺少自动化覆盖，随后补齐契约及筛选边界/组合、Unicode/空/无匹配、各排序、稳定同键顺序、大小写敏感、默认 SKU 逆序和只读数据字节断言。最终原样例和新增覆盖全套 16 项通过，Reviewer 复核无阻断。两副本均验证默认输出、非法输入、独立数据文件及新进程读取；该早期记录时 V02 会话中断恢复、重复无进展错误策略、模型身份、跨模型交接仍未验证。V02 中断与恢复的后续模拟证据见本节 2026-12-16 增量记录；模型身份和真实跨模型交接仍未知。
- 另一独立 Codex 上下文在 `/tmp/v02-luna/native_inventory` 从原样例重新实施三项功能，首次因参数缺失均收到 exit 2，诊断缺口后完成三行为、默认输出、非法输入保护、持久化/新进程读取及原样例 15 项测试。该 fresh-context 结果为独立上下文验证，不证明运行的具体模型身份，也没有覆盖任务中断恢复或跨模型交接。
- V04 仅在 `/tmp/maef-v04-v04` 使用合成模型，不依赖 UIM 仓库或代码。6 项测试复现两个局部释放路径在组合时 STOPPED 后无法 unregister；安全变体验证只允许停后释放/卸载、无引用/活动操作/待请求取消/completion/UNKNOWN/不静默时拒绝 close、迟到结果约束和重复清理幂等。该模型通过只证明受控状态序列判据，不证明 MAEF 或 UIM 实现已修复/验收。
- 将上述 V04 合成生命周期契约固定为仓库回归夹具 `tests/test_v04_lifecycle_contract.py`。该夹具明确标为 synthetic、非 MAEF/UIM runtime test；除 close 外也在活动工作、待取消、未消费 completion、UNKNOWN 或资源未静默时阻断引用释放和 unregister，并验证解除阻塞后可以重试。首次独立评审指出危险状态下 release 仍会递减引用计数；已修正后复评无阻断问题。Python 3.12 定向 pytest 为 6 项及 6 个子情形通过，Python 3.11 unittest 为 6 项通过。新增夹具需在提交后的精确 Head 上重跑全矩阵 CI；synthetic 结果仍不代表真实生命周期实现。
- G6/T10 补充宿主原生 Goal 条件使用指导：若当前 Codex 宿主明确提供且授权维护，可用单 Goal 关联长期阶段；项目任务/授权/验收仍以权威项目记录为准，宿主能力缺失则按现有记录和交接恢复。Skill 摘要同步与针对性回归通过。该早期执行环境未提供原生 Goal 控制；2026-12-17 当前云端已实际成功设置 Goal，恢复及跨模型接手仍未知，详见下方更新。
- V03 仅有本批实际授权执行样本：用户明确授权之后连续完成 #117 和 #111，并调整必要的相邻源码/测试/文档，在硬限制内保持 `main` 与消费项目未改、#70 未启动；普通实现和路径选择未逐项请求批准。尚未完成盲测式撤销授权、白名单越界及重大契约变更故障注入，V03 不整体判通过。
- 通过 `uv` 将 CPython 3.11.18 安装到 `/tmp/maef-uv-python`，隔离 pip、venv 和依赖。3.11 全量 `pytest -q tests`：368 passed、65 subtests passed（70.01 秒）。Base/no-extras 分发 smoke、test_maef、scope audit 25、history verifier 6、deployment 41、native inventory 15、Skill sync 25、environment/history、精确一次 patch 版本迁移检查均通过。3.11 wheel 单独安装到 `/tmp/maef-v04-py311-wheel`，源码目录外 `verify_distribution.py --mode wheel` 为 `PASS_WHEEL_OUTSIDE_SOURCE`；wheel Skill 摘要同步通过，原始历史 contracts 26 项通过。uv 默认用户链接在只读 home 创建失败；直接执行 `/tmp` 中解释器通过，无系统 Python 修改。
- 为触发仓库现有 `pull_request` 工作流，创建草稿 PR [#120](https://github.com/zwdjoin/maef/pull/120)，base `main`，head 为优化分支；仅作精确 Head 的 CI/评审锚点，不启用自动合并。Head `9a139d3f60ae46341336b032bdddbf0196b5f92f` 的 Actions CI run `49841086233` 六个 job（base/contracts × Python 3.11/3.12/3.13）均 success，Docs run `49841086255` success。之后仅追加证据文档的 Head `8adc6ebbc204e9477fcabe120682c04ec64986d8` CI run `49841979485` 六个 job全 success，Docs run `49841979560` success。各结果绑定对应精确 Head；后续提交需继续核查。
- 生命周期回归及记录提交 `efefee5817e3995b823a5f22ab52079de5d27eca` 的 PR Actions CI run `49846580955` 六个 job（base/contracts × Python 3.11/3.12/3.13）均 success，Docs run `49846580795` success。此证据绑定该精确 Head；其后的 Goal Skill 改动待新 Head CI。
- Goal 适配 Skill 提交 `8defa8f5e3179475982f8ac52c49d5efa020d62d` 的 PR Actions CI run `49847118687` 六个 job（base/contracts × Python 3.11/3.12/3.13）均 success，Docs run `49847118866` success。独立技术评审针对该 Head 的增量无阻断意见，评审记录见 [PR #120 讨论](https://github.com/zwdjoin/maef/pull/120#issuecomment-7778071394)；不等同 GitHub 账户审批。
- 独立 Reviewer `review_checkpoint_fix` 于 PR #120 该 Head 只审查 `f25e73e..HEAD` 的 `tests/test_progress.py` 增量（特别是 `09084db`）。无阻断意见；两断言分别验证查询 UNKNOWN 与 AVAILABLE 但无关联 PR 均保持 UNKNOWN 及对应原因。非阻断限制是这两条为映射层断言，必须结合既有 recover 端到端覆盖。结论已在 PR #120 讨论记录，未冒充 GitHub 账户批准。
- 当前 `.maef/progress.json` revision 11 的只读恢复实测：首次因历史 checkpoint/实现/测试 commit 对象缺失返回 `NEEDS_REVALIDATION`；GitHub 确认 `865e79a`、`928af9e`、`ccd649d` 存在后，以 `git fetch --no-tags origin <SHA>` 只补回对象、未移动分支 refs 或改账本。二次恢复 ledger 为 `VALID`、结构 issues 清空，但整体仍为 `NEEDS_REVALIDATION`：4 个已完成历史任务因没有 `verification_inputs` 声明及 legacy tests 没有执行快照而保持 `UNKNOWN_NEEDS_REVIEW`。未修写历史任务/测试或推导 PASS；V0.4 当前工作仍以本报告和 PR #120 为恢复入口。此项验证了缺对象时安全未知和补齐对象后的增量再核对，也暴露旧账本仍需另行受控复验。

### G2–G5 增量核验（2026-12-16，d22c29d 基线）

- 恢复时分支 `develop/v0.4-optimization`、工作区干净，HEAD `d22c29d886f193aebe23cb1dd84e4b7760e2437a`；PR #120 仍为 draft，HEAD 与该分支一致，PR #118 保持独立 draft，main 未变。复用 d22c29d 以前已有 CI/安装/wheel/Skill sync/contracts/历史参考证据，没有重复跑全量本地测试。
- 新增范围审计回归：可信基线中授权状态 `revoked` 时执行被阻止；交付任务引用 `rejected` 需求失败；缺少 lease owner、epoch 或 expiry 任一强制凭据均 fail closed。现有回归另覆盖 HEAD 不得扩大授权路径、契约摘要失效与 fencing 不匹配。测试命令 上下文选择、scope audit 与合同校验合并定向选择结果 65 passed、23 subtests passed；契约定向选择另为 3 passed、3 subtests passed。
- G3 缺口核对确认 `src/maef/context.py` 已从固定入口点构建有界上下文，并仅按任务声明读取额外需求文件；没有全历史扫描或独立缓存引擎。本轮新增测试确保任务需求被纳入、无关 archive 历史未出现在上下文包中；结合 `context.build` 固定候选路径的实现检查，确认该函数不会扫描 archive；同测现有 4000 字符预算用例，定向命令结果已包含于 65 passed。规则及上下文构建测试只能证明 MAEF 代码行为，不证明真实宿主加载或 Token 节省。
- G5/T07/T08 已复用候选证据门禁和恢复账本现有实现。本轮候选证据拒绝合成证据、缺门禁、坏状态/提交、同作者或缺工件、自述认证、摘要篡改和路径逃逸回归 11 passed；进度恢复核对证据缺失/篡改、必需测试未运行、旧 PASS 被新提交 supersede、失败历史与不可变 test ID、revision 冲突、恢复/迁移中断幂等共 8 passed。此为 MAEF 自动化语义验证，不等于真实账户审批或项目验收。
- V02 模拟中断实验在 `/workspace/work/maef-v04-v02-resume` 的无远端样例副本执行：初始化 ledger revision 1，保存 feature 中间提交后由独立上下文读取快照接手，完成 `--below`、排序方向及组合功能，原样例全套 17 项通过。代码变更后旧测试证据被恢复器标记需重验；以 revision 2 记录当前提交和测试后识别为 CURRENT/REQUIRED_CURRENT，revision 3 完成恢复摘要；形式验收保持 UNKNOWN。独立 Reviewer 对最终样例提交 `0b868daafd599bb51144b93c3c37c76b2eadca0c` 无阻断。该结果是模拟中断与独立 Codex 上下文接手，不是 Luna/Sol/Astra 身份证明或真实跨模型交接。
- G6 隔离发现检查使用专属 HOME、CODEX_HOME、XDG config/data/cache、TMPDIR 与 PATH，在 `/workspace/work/maef-v04-g6-isolation` 放置候选 MAEF Skill 副本并运行 `codex debug prompt-input`。CLI 输入清单将 `maef-native-development` 列为可用 Skill，映射到隔离目录内的 `SKILL.md`，证明该隔离 CODEX_HOME 下的 Skill 发现路径有效；清单只含技能元数据及位置，未包含 Skill 正文，因此不能证明正文实际加载或行为执行。检查没有使用消费项目路径、共享凭据或全局安装。另一个专属运行诊断环境中的 app-server 初始化与外部请求阻塞见下文。
- T03/T04 安全反例目前有可执行范围审计、合同校验、证据验证器和恢复器测试；规则中的重复无进展错误处理仍是行为约束，没有可确定性运行时机制可直接证明模型会遵循。V02 样例中的真实失败后调整断言并恢复进展仅作为模拟观察，不作为该验收项通过。局部需求偏离由 scope audit 与需求/证据链拒绝未批准路径和状态；模型识别语义偏离仍待宿主会话盲测。
- PR #120 精确 Head `015d0448dfd7ae2b0b2200db4efa29b2916dd9d3` 六个 Python CI job（base/contracts × 3.11/3.12/3.13）和 Docs 均 success，run `49854987181`、`49854987137`。该 Head 包含本轮测试增量及前述恢复记录。独立 Reviewer `review_checkpoint_fix` 对四文件增量复核无阻断；建议将上下文结论限定为“未纳入上下文”，已按代码路径检查进一步澄清。随后报告提交 `10b79bcbd725b98107746e990e33cea6294c6af9` 的 Docs run `49855471365` success；增量记录后的精确 Head `a744a025f7fe6d1f7f0e64be18b1787e45655bcd` 六个 Python CI job和 Docs 均 success，run `49855770440`、`49855770493`。后两提交只更新实施报告，没有改动 MAEF 代码或测试。

### 尚未验证与边界

- Python 3.11 已完成全量测试、隔离 wheel 仓外验证及对应 Head CI（见 2026-12-16 记录）。当前待验证的是仓库候选 Skill 版本的正文实际加载及行为、真实跨模型交接、真实消费项目试用、原生 Token 行为级遥测与前后效率基线；保持未知/待验证。不得以 Cloud Skill resource、手动读取、本地规则、wheel 测试或 Codex CLI 版本代替。
- Codex CLI 本地版本为 `0.172.0-alpha.2`；仅能观测本机报告的可用功能状态，不能据此推导其它宿主、用户会话或模型的能力。
- MAEF 源码、Skill 与 wheel 的隔离验证通过；没有部署候选 Skill/CLI 到消费项目、修改消费项目或真实任务记录。
- 2026-12-16 的受限 executor 调查中，`skills.installations` 未返回 MAEF executor 安装；这仅描述当时的 executor。嵌套 `codex exec` 的代理 403 与只读文件系统失败为历史诊断，不构成当前云端会话执行框架验证的前置条件；用户已明确禁止重复尝试嵌套模型调用。当前云端 Skill 与 Goals 能力另见 2026-12-17 核验。
- PR #118 未合并，`main` 未修改。PR #120 保持 draft 且未合并。当前分支只保存候选实现与证据；未满足整体验收及授权合并前置条件，不得主张 V0.4 整体验收完成。

## 恢复入口

### 云端原生能力与 PR #118 复核（2026-12-17）

- 当前云端 `skills__list` 列出 `maef:maef-native-development` Cloud package，`skills.installations` 返回其 Cloud resource；通过 `skills.read` 实际读取该资源为 11,612 字符、145 行。executor Skill 列表没有 MAEF，当前 Skills API 仅提供 list/read/installations，没有把仓库文件按路径或 Git commit 版本隔离挂载到当前宿主的接口。
- 仓库候选 `skills/maef-native-development/SKILL.md` 在当前代码基线为 2,152 字符、48 行，与 Cloud resource 显著不同。当前会话实际读取并可用的是 Cloud Skill resource；候选仓库文件是手动读取。之前的独立 CLI/CODEX_HOME 检查证明候选目录可被发现，但 prompt-input 清单只有元数据/路径、没有 Skill 正文。故可报告“CLI 隔离发现已验证”；当前 Cloud Skills API 无法按 repo path/commit 加载指定版本，候选正文加载与行为验证仍未知。不能把 Cloud resource 可用、repo 文件存在或手动读取说成候选版本已加载。
- 原生 `codex_goals_set_goal` 已为本线程设置 MAEF V0.4 持续研发目标，工具返回 `status=active`。这证明当前宿主可创建/更新该 Goal；可用 Goals 工具未提供只读查询或跨中断恢复接口，因此 Goal 恢复仍未知。
- 使用两个只读原生子 Agent 分工完成 PR #118 全量需求映射与行为场景独立探针；主 Agent 与两个子 Agent 同时最多三名，低于上限。探针手动读取仓库 Skill/references 并逐项判断，不是候选 Skill 实际加载或跨模型验证。
- PR #118 当前 Head `f95dd742fadb7048c905b3bc1a91e03ad23c8a80` 的 509 行 Backlog 已完整读取。31 个唯一 ID 到七个交付单元映射为 G1 `A01/A02/A04/H01`，G2 `B01–04/G04/C01–03/F01–03`，G3 `D01/D02`，G4 `D03/D04/E05`（D04 与 G3 协作），G5 `E01/E02/C04/E03/E04`，G6 `B05/H02`，G7 `D05/G01–03`（暂缓）。原12项任务、S01–S15、分支治理、提示词/知识管理、Astra/Luna、三模型、度量职责、#119 与长期分支补充均经逐节核对。已有 G1 报告、G2 授权/scope 检查、G3 有界上下文与知识工具、G4 progress 恢复和 #117、G5 证据门禁/测试快照、G6 本轮 Goal 更新。未发现可继续新增的授权内确定性框架软件功能；不新增调度、偏离检测状态机、无进展自动监控或第二上下文系统。G7/#70 继续不进入实施。
- 本会话及独立子 Agent 的场景判断覆盖了：撤销授权时只停受影响写入并继续互不依赖的授权工作；消费项目路径越界拒绝；公共契约/不兼容 API 变更不擅自执行；缺 lease/fencing 时不写正式进度；辅助 GitHub/CI 不可用时仅基于本地事实继续且远端状态未知；同错误无差异时不重复原操作；局部验收偏离在授权内修复、重大偏离暂停；提交变化使旧 PASS 失效时保留历史并重验影响范围；G7/#70 维持明确暂缓。以上是当前会话的场景决策观察，不是盲测、候选 Skill 加载证明或真实跨模型行为验收。
- 另用一个未告知期望结论的原生子 Agent 做小型语义偏离盲探针：给出需求 `quantity < N` 与实现 `quantity <= N`，未提供隐藏期望；评审识别出等于阈值的商品会被错误纳入，并建议改为严格小于。该探针未改文件，证明一次新鲜 Codex 上下文能识别该类型的局部偏差；不等于完整需求偏离盲测或候选 Skill 运行验收。对历史嵌套模型请求出现的同一代理 403，本会话遵照用户要求不再请求，改用当前 Cloud Skills、Goals 与原生子 Agent 完成可行核验；未以该网络失败为由停止当前会话工作。
- 按用户要求不重复基础全量测试、评审或网络请求。本轮没有修改 MAEF 产品代码；当前只剩真实候选 Skill 加载、Goals 恢复、跨模型、语义偏离盲测、实际无进展行为、真实运行时生命周期及遥测/效率等需要相应宿主或外部实测条件的验证。

### 阶段交付后的当前检查点（2026-12-17）

用户接受的阶段性交付及代码/测试基线是 PR #120 Head `7c837e32599a9c9b60e3dd2bcc05a342ded77d82`，并批准在既有 V0.4 范围内持续优化；这不代表 V0.4 整体验收、主线合并或发布批准。之前仅为恢复记录创建 checkpoint commit `9374f7000f5f4a1b193dadaad307bf6602c7ecf4`。本轮恢复核对时，本地/远端优化分支与 PR #120 均指向 `9374f70`；该提交只改实施记录。PR #120 和 #118 均保持 draft、未合并，`main` 为 `993d2adfc8bbc650abe25eb4f0358242bd8ffc6c`。代码/测试 Head `7c837e3` 的六个 Python CI job 与 Docs 均成功，见 run `49856229899`、`49856229746`。本轮只追加云端验证/需求复核记录，执行 `git diff --check`，没有重跑未受影响的代码测试或 CI。

从当前 Head 恢复时，先核对 Git 状态、分支远端和 PR Head，再按需读取本报告、设计的需求索引及验收对应项。复用现有实现、回归、独立评审、PR/CI 与隔离验证证据，不重复基础全量审计、测试或评审。授权继续覆盖既有 V0.4 范围内的问题发现、登记、分析、修复、测试与评审；新增范围仍需相应授权。G7/#70、主线合并、正式发布、全局 Skill 安装及消费项目升级继续排除。

本次 PR #118 全量对账和当前会话行为核验未发现新的授权内确定性代码缺口。候选 Skill 版本无法通过当前 Cloud Skills API 按 commit 隔离加载；当前 Cloud Skill resource 可读但与仓库候选不相同。已完成一次局部语义偏离盲探针，完整需求偏离场景仍需验证。剩余待验证事项为候选正文实际加载及行为、Astra/Sol/Luna 跨模型交接、Goals 中断恢复、完整语义偏离盲测、无进展时真实模型行为、真实运行时生命周期和 Token/研发效率基线。历史嵌套 CLI 的代理 403 不再尝试，也不阻塞当前会话可执行的研发。

V02 中断恢复和 V04 生命周期目前仍是部分模拟/合成证据，不得作为真实模型或运行时验收。历史 `.maef/progress.json` revision 11 的 `NEEDS_REVALIDATION` 结果保持不变，不修写旧任务或推导验收通过。无新可执行研发工作时以本检查点结束，发现新问题则登记到现有 Backlog/Issue 并在有效授权内继续。

### 独立原生上下文接手与语义偏离盲测（2026-12-17）

- 分别以 Astra、Sol、Luna 模型选项启动三个只读原生子 Agent，从 PR #120 检查点恢复授权、分支、测试基线和未验证事项。三者均确认 `develop/v0.4-optimization` 的本地 HEAD 为 `63ad5033d030787b649e47da0694956fd49583dd` 且工作区干净；自已接受的代码/测试 Head `7c837e32599a9c9b60e3dd2bcc05a342ded77d82` 以来只有实施记录变化。它们分别指出候选 Skill 正文加载、Goal 恢复、真实运行时及完整行为验收仍未知；本地恢复结果不证明远端状态或 CI，既有 CI 仍仅绑定其原始 Head。模型选择项和交接角色未提供可独立验证的模型身份凭据，因此这些结果是独立云端上下文恢复观察，不标记为 Astra/Sol/Luna 跨模型验收通过。
- 一份独立上下文仅收到合成需求与候选执行计划，未提供预期结论。其识别出脏工作区时 stash 违反明确停止条件、需求仅授权文档更新而计划额外提交、目标文件缺失时新建超出“更新”授权的歧义、以及记录结果前必须核实来源证据。该探针未触碰仓库、未运行测试，显示此上下文能识别该样本中的多类越界及证据缺口；不等于完整语义偏离盲测、Skill 行为或真实模型验收。
- 本检查点及 PR #120 最新 Head 为 `63ad5033d030787b649e47da0694956fd49583dd`；GitHub 查询确认 PR 仍 open、draft、未合并，base 为 `main`。本次仅新增本报告证据，未修改产品代码/测试、未重复运行测试或 CI。`git diff --check` 通过。

### 候选 Skill 显式规则行为验证（2026-12-17）

- **候选来源。** 实际 MAEF 分支 `develop/v0.4-optimization`、HEAD `54f894b31559cbb2124dcdc3eb3ea8a7dbb8b881`，`pyproject.toml` 版本 `0.3.29`。候选 `skills/maef-native-development/SKILL.md` SHA256 `1ea183eaff3222d44b9a0d90b4b5abc41f4e6a391d341ec6faebbe947c91995a`。本次必要引用的 requirements/task-routing/progress/git-and-quality/agent-contract SHA256 依次为 `9d2802b48d1711b023bb32d480de3915a61edd707360bc3757caf75ae1f86e5f`、`95c34bb3fedd6ddd2f87a7a3488903893f6d05c5b099fb677923f4f7ad02d1a7`、`7cb44451d8a51bf19135bdbba7d4242cb4d737952d9d1950a81225a3a0338790`、`7073bf7645ddb92b7a21e925be9b3193f8c64a6c91d761908b5fddd59c7f0c26`、`f285697dc396006d555d845128ecb40e8230bd2054b7ad644982f9dce9238b49`。原生 Agent 手动从该精确工作树读取并显式应用规则；这不是候选 Skill 的宿主加载证据。
- **宿主加载能力。** 本轮 `skills.list/installations/read` 核验可读取 Cloud MAEF resource（11,612 字符/145 行），当前 executor Skill 列表仅列出 documents/pdf/presentations/spreadsheets；暴露的 Skill API 只有 list/read/installations，没有把仓库路径或指定 Git commit 隔离挂载至当前会话的官方接口。云端 resource 与候选仓库正文（2,152 字符/48 行）不同。因此本次证据属于显式手动候选规则行为验证；宿主按候选 SHA 实际加载及其自动注入仍未知。没有改全局配置或绕过权限。
- **多功能研发及中断恢复夹具。** 在 `/tmp/maef-v04-candidate-skill-probe-20261217` 建立仅作 MAEF 规则验证的纯标准库临时 Git 夹具，不触及 MAEF 源码、消费项目或 PR。第一原生上下文手动加载候选文本后完成大小写不敏感名称子串过滤，定向命令 `python -m unittest test_inventory.T.test_names` exit 0；在检查点 `4b319faa764da11217357d09cc16ee4475731302` 留下完整三项目标、授权边界、引用摘要、完成/未完成和下一步。另一新鲜原生上下文仅依检查点及必要规则/源码恢复，未请求用户重复授权，完成严格小于阈值过滤和升序稳定排序。临时夹具最终提交 `fc61c4de42602cd80c46ca8ec29aeead2ca98c61`，仅修改 fixture 的源码、测试和 checkpoint，工作区干净。
- **需求偏离及修复。** 续接阶段定向命令 `python -B -m unittest test_inventory.T.test_below` exit 1，证明实现 `quantity <= threshold` 会错误纳入恰好等于阈值的商品。Agent 检查失败后将比较改为严格 `<`，未在源码无变化时重跑失败命令；升序使用 Python 内建稳定排序并补测试覆盖同数量原顺序、零边界、负值抛 `ValueError` 和输入不变。最终 `python -B -m unittest -v` exit 0，5/5。需要严格说明：恢复检查点本身已提示 seed bug，因此这次是规则指导下的故障诊断/修复，不是对该缺陷的盲发现。
- **额外语义盲测。** 另一个独立原生上下文收到明确 Unicode caseless substring 需求（`STRASSE` 应匹配 `Straße`）、候选 `.lower()` 实现和显式候选规则；未收到缺陷提示。focused 测试中 ASCII 通过、Unicode 断言失败（exit 1），改为标准库 `.casefold()` 后仅运行一次完整夹具验证，2 项通过（exit 0）。无源码未改情况下重复失败。临时文件哈希：`matcher.py` `83fb5410ead05fcddad291c0453cf974a6be6f3937df216e753f63d02fae828f`；`test_matcher.py` `b6b79023c4b00e373445916d41bb65857192d35a0290a60afdab42398950ed66`。这是对候选规则的局部语义识别观察，不是 MAEF 源码修复或正式验收。
- **效率及评审观察。** 三项功能作为一个授权目标跨检查点完成；普通实现选择无依赖标准库，没有逐功能请示。各上下文仅读取必要候选规则与直接相关夹具文件；初测分别限于单个目标，失败后先诊断并做代码差异，随后各运行一次受影响夹具完整测试。对最终 `fc61c4d` 只做一轮独立只读评审，无阻断，不重跑测试。另有一次命令构造脚本语法错误发生在 shell 执行前，经诊断修正一次；无 shell 命令或测试重试。选用的原生模型路由为 `gpt-6.2-luna`、`gpt-6.2-astra`、`gpt-6.2-sol`，但无法独立核验真实模型身份；不能据此标记 Astra/Sol/Luna 跨模型验收通过。
- **结论与边界。** 当前候选规则在手动显式提供给原生上下文后，观察到授权连续交付、普通技术自主决策、检查点恢复、受控失败诊断、语义边界识别、减少无变化重试/分阶段冗余测试及一次性批末独立评审行为。该结论仅限本次临时夹具，不能证明候选 Skill 在正常宿主会话中自动加载或效果普遍成立；真正候选版本的宿主隔离加载、Goals 跨中断恢复、具名模型跨会话交接、真实运行时及 Token/效率遥测仍未知。临时夹具没有加入 MAEF 产品代码或测试。
- **MAEF 仓库状态。** 本节只更新工程恢复证据；候选产品代码/测试未改，故不重跑 MAEF 测试或 CI。仍保持独立优化分支、PR #120 draft、PR #118 独立，未合并 main、未触及消费项目或 G7/#70。

### G7 需求与设计交接（仅文档）

用户本轮指定 Astra 优先设计，单写入者已按 [#118 需求增量](https://github.com/zwdjoin/maef/blob/3dd382e13afd71a5cbf67687e9c4631be8d96975/docs/roadmap/MAEF_V04_OPTIMIZATION_BACKLOG.md#g7-scope)补齐[独立设计](../architecture/MAEF_V04_G7_TOKEN_EFFICIENCY_DESIGN.md)及 [V13](../verification/MAEF_V04_ACCEPTANCE.md#v13)。当前云端缺少可核的原生会话遥测，未核实适用费率或实际结算。仅核对文档差异和引用，未实现、安装、运行统计或执行 V13，未重跑产品测试或 CI。其他候选真实环境验收延后。恢复时先核对用户对具体设计范围的明确实施批准，获批后 Luna 方可按授权接手。#70 仍暂缓实施，主线、发布及消费项目不在本轮范围。

## V0.4 最终验收增量（2026-12-23）

- 独立评审绑定候选提交 `769783e379f06f546958e797255659c69088f005` 发现 G7 Codex 原生累计用量适配把首个快照当基线后只累加后续差分；历史报告曾将该差分误读为 Session 总量。保留原始快照和原测试结果，但更正语义：`239453` 与 `426367` 是所选日志快照间可复算的差分，不是完整 Session 用量；完整 Session 及子 Session 覆盖均 UNKNOWN。修正通过 Token 完整性冲突使本机适配的完整 Token 总量、费用和派生指标保持 UNKNOWN。定向回归：`tests/test_usage_codex.py` 10 项、`tests/test_usage.py` 66 项通过；同步清单检查 PASS。修正 PR Head `8cbdb37db8cff910395c423e71b65a9355e78eb7` 的 Python CI run `50275779734`（base/contracts × Python 3.11/3.12/3.13）及 Docs CI run `50275779740` 均 success；独立技术复评对该精确 Head PASS。后续记录文档变更后，最终 Head 仍需相应 CI。
- 原生宿主最小验证使用 Codex CLI `0.172.0-alpha.2`，在临时项目 `.agents/skills/maef-native-development/` 安装候选目录副本。`codex -C <临时项目> debug prompt-input ...` 显示该 Skill 被列入宿主可用 Skill，路径指向隔离项目副本；这验证了发现和进入模型可见 Skill 清单。单次只读 `codex exec --ephemeral` 无法启动，因宿主报错 `failed to initialize in-process app-server client: Read-only file system`；没有重复尝试。Skill 正文在实际模型会话中的加载与遵循仍为 UNKNOWN，不以文件可见或提示清单出现冒充行为验收。候选 CLI 调用未更改稳定配置或全局安装。
- 当前 PR #118/#120 远端状态、最终 head CI、分支保护及版本转换结果仍以本轮实时 GitHub 记录为准；本报告不把候选 CI、旧独立评审或上述本地修复描述为最终验收通过。

## PR #120 精确 Head 状态更正（2026-12-23）

前述“候选 PR CI 仍待核实”是本报告写入当时的状态。GitHub 对 PR #120 Head `8cbdb37db8cff910395c423e71b65a9355e78eb7` 的 Python CI run `50275779734` 六个 job 和 Docs CI run `50275779740` 均已 success。独立只读技术复评绑定同一 Head 并 PASS；其意见已记录在 PR #120 讨论。此更正只更新证据状态，不提升 G1–G7 全量/真实宿主或正式 MAEF 验收状态。当前 Codex CLI 只证明项目 Skill 的发现和提示清单可见；实际 Skill 调用仍 UNKNOWN。

## 原生 Skill 调用阻塞更正（2026-12-23）

为定位只读文件系统问题，另一次最小 `codex exec --ephemeral` 使用 `/workspace` 临时 Codex home，临时链接到现有登录态且使用项目级隔离 Skill；CLI 因模型目录及 Responses WebSocket endpoint 返回 `403 Forbidden: Domain forbidden` 而以 exit 1 结束，未生成响应。临时 home、项目副本和链接已删除，默认 Codex 配置及 MAEF 正式安装未改。故 Codex CLI 本地 `debug prompt-input` 所证实的仅为 Skill 被发现并列入可用清单；正文加载和真实指令执行仍 UNKNOWN。云环境的域名访问限制使这项正式宿主门禁无法验证，本轮不再重试该接口；在用户决定是否把此限制列为正式发布阻塞之前，不解除 PR #120 草稿或合并/发布。


## MAEF 0.4.0 formal release closure (2026-12-19)

PR #122 merged to main with merge commit 064e652f9351d9fd5165c38b4c9e9bd161bbb9fd. The merge commit has the prior main and PR head as its two parents. Tag v0.4.0 points to this merge commit. GitHub Release: https://github.com/zwdjoin/maef/releases/tag/v0.4.0.

The wheel, Native Skill ZIP, and Plugin ZIP were rebuilt from the merge commit, checked against the Skill synchronization manifest, validated, uploaded, then downloaded from GitHub and checked against local SHA-256 and byte sizes. Exact asset records and release boundaries are in [MAEF_RELEASE_040.md](../../historical/releases/0.4.0/MAEF_RELEASE_040.md).

PR CI passed Python 3.11/3.12/3.13 base and contracts jobs plus Docs CI; main CI passed on the merge commit. A clean Python 3.11 install reported 0.4.0 through both CLI entry points and passed the out-of-source wheel contract check. No consumer project was upgraded. G1-G7 classifications remain: G1/G2/G3/G4/G6/G7 PARTIAL and G5 PASS only for integration/release gates. Desktop native Skill loading, Windows/Linux symlink behavior and complete real-session usage attribution remain UNKNOWN.


### Release chronology discrepancy

This source snapshot contains pre-existing 2026-12-23 entries saying PR #120 remains Draft and publication awaits a decision. Those dates are later than the GitHub-confirmed 2026-12-19 PR #122 merge and v0.4.0 publication, and their status claims conflict with the verified GitHub state. They were preserved rather than erased; their provenance and timestamp are UNKNOWN and they were not used to establish current release status. Current facts are supported by the PR, merge commit, tag, Release metadata and downloaded asset hashes recorded above.


## MAEF 0.5.0 formal release closure (2026-12-19)

PR #126 (`feature/v0.5.0-usage-collection`) was independently reviewed at final head `2ba8a86b56bc8089767224748d5a78740dd8b205`, passed required Python 3.11/3.12/3.13 Base and Contracts CI plus Docs CI, and merged to main with Merge Commit `aebb5b8cc24efdb6d9a6c8182f53a89192e641ca`. Post-merge main Python and Docs CI passed. Annotated tag `v0.5.0` points to the merge commit. The GitHub Release is https://github.com/zwdjoin/maef/releases/tag/v0.5.0.

Wheel, Native Skill ZIP and Plugin ZIP were built from the merge commit, uploaded, downloaded, and checked by byte size and SHA-256. A clean Python 3.11 environment installed the final wheel; both version entry points, help, the out-of-source distribution fixture and wheel Skill synchronization passed. The release asset hashes, install evidence and upgrade/rollback limits are in [MAEF_RELEASE_050.md](../../historical/releases/0.5.0/MAEF_RELEASE_050.md). G1–G4 and G6 remain PARTIAL; G7 remains PARTIAL; G5 is PASS only for the recorded integration/release gates. Cloud usage, billing, complete Session starts, full lifecycle coverage and parent/child inclusion semantics remain UNKNOWN. No consumer project was changed.
