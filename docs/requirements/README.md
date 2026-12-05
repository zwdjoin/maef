# 需求记录约定

新增需求使用 REQ-编号，记录来源会话/反馈、目标、范围、状态（PROPOSED/APPROVED/IMPLEMENTED/VERIFIED）、验收标准、关联 ADR/任务/代码/测试和审批证据。没有明确批准时保持 PROPOSED。

## 通用需求记录规则（MAEF维护）

- 需求权威属于各项目自己的仓库和现有目录；MAEF只提供可复用记录约定及只读校验辅助，不集中存放消费项目需求。
- 优先复用项目已有编号、字段及状态体系。采用默认状态时：PROPOSED为候选；APPROVED表示需求基线获确认，不等于实施授权；IMPLEMENTED表示有可定位的实现交付；VERIFIED表示需求级验收证据已核对。可用项目状态映射到这些阶段，不能强行改写其正式任务状态。
- 可采用Markdown标题`## REQ-...`作为需求条目；记录来源、目标、范围、状态、验收标准、需求批准依据、独立实施授权、设计/ADR、任务、提交、测试与验收证据。字段随项目已有习惯，不要求额外目录或完整Schema。
- 新增前在项目范围内查编号和语义重复；有相同需求时更新原条目并保留变更历史，不因状态/措辞不同重复编号。项目既有ID规则优先于通用正则。
- 每次状态变化记录来源和可检查证据。状态校验只验证记录完整性，不认证签名/身份，不自动批准、授权、实施或验收。任务DONE、测试通过、PR合并或账本VALID均不能单独晋级需求状态。
- Codex在获授权的实际交付后维护实现/集成/测试证据；只有项目验收主体确认需求全部适用标准并留下证据后才可记录VERIFIED。证据过期、范围变化或需求修改时重新核对。
- ChatGPT可提出、编号、查重并按明确授权写入候选需求或PR；自动保存不会批准需求或授权开发。写入前核对仓库/分支最新版本，遇并发修改停止并协调，不覆盖。
- 新会话先读项目入口、需求索引、目标需求和最新状态/交接，再按关联提交和证据核验；只有记录缺失、冲突、过期或需技术评审时才扩大源码扫描。

### 只读辅助检查

`maef requirement check --registry PROJECT_REQUIREMENTS_FILE`可检查Markdown需求标题重复、状态字段，以及升级状态所需的批准/实现/验收引用是否存在。它不创建或修改文件、不要求项目初始化、不建立数据库，也不解释项目特有状态的业务含义。若项目已有注册表格式，可继续由Skill按同一原则手工维护；无需迁移到本格式。

该命令只接受包含`## REQ-...`标题的注册表；普通产品需求文档或其他项目格式若不符合此结构，会返回INVALID。它不会自动编号、改写或转换项目权威文件，使用前应由项目按自身规则选择或维护注册表入口。

此文件仅维护 MAEF 自身需求。消费项目在其自己的仓库维护需求；历史消费项目示例不作为 MAEF 需求权威。本约定不等于完整需求生命周期引擎。


## REQ-001 跨 Agent 产品知识持续管理（草案）

- 需求状态：PROPOSED。用户已明确产品方向并授权草案写入；正式需求批准及完整需求实施授权仍独立处理。
- 本次授权：用户明确授权实现通用需求状态管理，并维护 MAEF 自身需求状态；该授权不覆盖 REQ-001 其余所有功能。
- 来源：2026-12-04 MAEF 产品规划会话。用户要求 ChatGPT 通过 GitHub 读取 MAEF 规则并保存产品愿景、需求和架构；Codex 主 Agent 后续拆任务；MAEF 自身也须持久化，避免每次重新阅读代码分析实现进度。用户明确授权独立分支及 PR 持续维护 MAEF 产品知识草案，不直接修改 main，不修改产品代码。
- 目标：以项目仓库为产品知识权威，减少跨会话需求遗漏、重复分析和重复开发。

### 功能范围

1. ChatGPT 按项目入口识别仓库及适用 MAEF 规则版本，读取已有愿景、需求、架构和状态；优先复用现有文件、编号和知识捕获机制。
2. ChatGPT 持续保存有效讨论成果，查重、稳定编号、更新原需求，区分用户确认内容、派生需求、技术建议及待决事项，保留来源和变更历史。
3. ChatGPT 负责产品规划及总体架构；Codex 主 Agent 根据正式确认且获实施授权的需求拆解任务、详细设计、实现、测试及集成。
4. Codex 维护需求与任务、代码提交、测试、集成及正式验收的关联；分别记录实现、集成、测试和真实使用验证，不以账本一致性替代验收。
5. 新会话优先读取产品知识、能力状态及最新交接，按相关提交核对；仅在记录缺失、陈旧、冲突或具体技术评审需要时深入代码。
6. MAEF 自身采用相同原则；消费项目知识留在各自仓库。GitHub 草案写入遵循项目授权、短期分支复用及 PR 规则，不覆盖并发修改。

### 候选设计与复用

- 复用 [产品愿景](../vision/VISION.md)、[总体架构](../architecture/ARCHITECTURE.md)、[产品路线](../roadmap/RELEASE_PLAN.md)、项目状态和交接入口。
- 优先复用 Knowledge Manager、原生 Skill 的 project-bootstrap/startup/progress 指引、版本记录及进度账本。
- 历史能力矩阵 H2-C02 涉及需求修订与基线，不能直接视为本需求已实现；历史示例编号不属于 MAEF 自身需求。
- 暂不新增数据库、MCP、调度器、独立 Skill 或完整需求 CRUD 系统。具体实现及能力状态映射由后续对账决定。
- REQ-001 为当前正式需求目录首个新增条目的候选编号；历史未索引需求如有冲突须对账，不覆盖原记录。

### 当前实现与验证证据

- 基线：5932470082fd395af48663df60e404d5f34b0bf4。
- 已观察：ChatGPT 通过 GitHub 读取 MAEF 和试点项目文件、从试点项目验证记录定位固定 MAEF 提交并读取对应 Skill；当前会话读取 MAEF 愿景、需求约定、架构、路线、历史能力矩阵及交接入口。
- 部分具备：项目知识保存规则、需求编号约定、进度及恢复机制。历史能力矩阵和交接存在陈旧状态，不能直接作为当前完整能力清单。
- 已验证：草案 PR #32 实际写入与回读。独立新会话产品规划恢复有用户报告的子范围证据，见下方验证记录及[报告摘要](../../quality/reports/requirement-management-20261204/new-session-product-context-recovery.md)；该报告只覆盖产品知识恢复，不覆盖工程执行恢复、验收决策恢复、消费项目验收或 REQ-001 整体验收。Codex消费需求及反馈实现证据待验证。
- 关联 ADR/任务/代码/测试：尚未分配本需求实施任务或批准新 ADR；后续由 Codex 按项目规则关联，不在产品规划阶段预拆任务。

### 验收标准

- 从 GitHub 真实读取目标项目及适用规则，恢复已有需求与架构。
- 新增或细化真实需求时按项目规则查重编号，保存至独立分支/PR，回读核对内容及变更范围。
- 后续讨论更新同一需求，不产生重复编号；未经批准不晋级正式需求或启动实施。
- 独立新会话仅依赖仓库记录恢复该需求及未决问题，并可定位实际提交与验证证据。
- Codex 在独立实施授权后消费该需求，反馈可核验的任务、实现、测试及验收状态。
- MAEF 自身可通过已有产品知识和证据关联恢复当前能力与下一步，不要求每次全量源码审计。


### REQ-001 补充：通用需求状态管理（2026-12-04）

用户明确要求实现需求管理并写入 MAEF 自身当前需求状态，且框架与实际项目需求必须分离。该子范围已获实施授权；REQ-001 整体仍保留 PROPOSED，不能将局部授权扩展至全部功能。

- 通用框架仅提供需求记录、查重、状态转换、变更、追溯和恢复方法；项目自行选择编号、文件位置及状态映射。MAEF 自身需求仅属于 MAEF 项目，不进入通用 Skill、默认模板或其他项目。
- 默认复用 PROPOSED / APPROVED / IMPLEMENTED / VERIFIED 约定；项目已有状态体系优先。批准须有来源，实施须有代码或实际交付证据，验证须满足需求级验收；任务 DONE、PR 合并或测试通过均不能单独替代需求验收。
- 独立记录实施授权、部分实现、集成、验证及阻塞；需求变更影响验收时重新核对证据，保留历史，不自动继承旧验收。
- 优先以现有 Skill 和项目文件实现，复用 knowledge/progress 与追溯工具；仅实际需要时增加确定性校验，不新增数据库或独立状态引擎。
- 验收：两个不同项目可独立使用规则且不互相泄漏需求；MAEF 自身需求可查询、更新、追溯；缺少批准或证据不得虚假晋级；新会话能恢复状态。通用 Skill 修改须同步包摘要并执行现有测试。

## MAEF 自身需求状态对账（当前快照）

基线 main 5932470082fd395af48663df60e404d5f34b0bf4；来源为 .maef/progress.json revision 11、PROJECT_STATUS.md、HANDOVER.md 和本次真实 GitHub 操作。以下保留既有 CHG 标识作为来源关联，不将其冒充正式 REQ 编号；未完成历史需求对账，不声称全量覆盖。任务完成与历史测试证据不等于当前主线需求正式验收。

| 需求或既有变更来源 | 需求状态/批准依据 | 实现与验证状态 | 证据 |
| --- | --- | --- | --- |
| REQ-001 跨 Agent 产品知识持续管理 | PROPOSED；通用需求状态管理子范围已获用户实施授权 | 部分具备；需求记录和只读状态检查已实现并集成；独立新会话产品规划恢复通过报告评审；Codex 消费闭环待验证 | PR #32、PR #33；main 集成提交 `8fcb34fb72188f9d6ddb229f477a28c48f46ac6b` |
| MAEF 通用项目协作与隔离 | 愿景/架构方向已记录；独立正式需求编号及需求批准未知 | 项目隔离和模板/Skill边界已实现；跨宿主多项目的独立验收未知 | `docs/vision/VISION.md`、`docs/architecture/ARCHITECTURE.md`、`src/maef/projects.py`；当前任务证据需逐项核验 |
| MAEF 知识捕获与审批发布 | 独立需求批准未知；代码中“approve”字段不是身份认证证据 | capture/propose/approve/publish及摘要复核有实现；可信身份认证及外部审批链未验证 | `src/maef/knowledge.py`、`tests/test_maef.py`；语义需限于本地记录 |
| MAEF 任务状态、租约及恢复 | 独立需求批准未知 | 基础状态/lease/fencing已实现；过期VERIFYING恢复及续租目前在本分支改进，尚待完整验收 | `src/maef/tasks.py`、`.maef/progress.json`、`docs/contracts/CONTRACTS.md` |
| MAEF 项目进度与跨会话恢复 | 独立需求批准未知；历史CHG-PROGRESS-001保留来源 | progress账本/只读recover存在；VALID仅表示记录一致，宿主敏感worktree发现仍有基线失败 | `src/maef/progress.py`、`docs/contracts/PROJECT_PROGRESS.md`、历史维护记录 |
| MAEF 项目引用复核 | 独立需求批准未知；历史CHG-REFERENCE-001保留来源 | 只读引用复核及CLI存在；项目引用变化的真实消费项目端到端试用未知 | `src/maef/reference_review.py`、`docs/contracts/PROJECT_REFERENCE_REVIEW.md` |
| MAEF 契约校验、路径范围与文件部署 | 独立需求批准未知 | 参考Schema校验、scope-audit和项目部署工具已实现；仅覆盖各自契约边界，不代表生产部署验收 | `src/maef/contract_validation.py`、`src/maef/scope_audit.py`、`src/maef/deployment.py`及对应contracts/tests |
| MAEF 产品知识跨Agent协作 | REQ-001 PROPOSED | 规则、需求文档、进度和交接能力部分具备；产品规划上下文恢复有用户报告的独立会话试验证据；工程执行/验收决策恢复及Codex消费闭环未验证 | REQ-001；PR #32/#33 已集成至 `8fcb34f`；[独立会话证据](../../quality/reports/requirement-management-20261204/new-session-product-context-recovery.md) |
| CHG-PROGRESS-001 需求任务测试提交关联及恢复 | 既有变更 AUTHORIZED；对应正式需求及用户验收未知 | 历史记录称任务DONE；当前实现追溯工具存在，原任务提交不是最新代码状态证明 | `.maef/progress.json` revision 11；`src/maef/progress.py`；需按准确实现提交复核 |
| CHG-REFERENCE-001 项目引用复核及恢复 | 既有变更 AUTHORIZED；对应正式需求及用户验收未知 | 历史记录称任务DONE；引用复核实现存在，当前端到端消费项目状态未验证 | `.maef/progress.json` revision 11；`src/maef/reference_review.py`；旧提交证据待重核 |
| CHG-MAEF-PHASE1 项目接入、授权内持续推进及恢复 | 既有变更 AUTHORIZED；不等同当前所有项目验收 | Skill规则与进度工具存在；消费项目真实端到端交付属项目级验证，当前需求映射未知 | `.maef/progress.json` revision 11；`skills/maef-native-development/`；PR #19 / 历史条目待对照当前主线 |

本表不是全部历史需求的完整枚举。除REQ-001外，不凭旧账本任务或历史实现自行推导正式需求ID、批准或验证状态；待有原始批准需求来源后再增补编号。

### REQ-001 本批实施状态

- 需求状态仍为 PROPOSED；用户仅批准“通用需求状态管理及MAEF自身需求维护”子范围。
- 本批实现：需求记录约定、只读`maef requirement check`，以及进度检查将账本有效性、任务完成度、产品验收状态分开报告。
- 实现证据：`src/maef/requirements.py`、`src/maef/cli.py`、`src/maef/progress.py`；验收用例见`tests/test_maef.py`与`tests/test_progress.py`。PR #33 已于 2026-12-04 以 merge commit `8fcb34fb72188f9d6ddb229f477a28c48f46ac6b` 集成到 main；PR #32 原始提交 `fb15621b8e1725e8794e5c22233b08b9795068af` 是其祖先，其有效产品知识已进入 main。GitHub 已将 PR #32 标记为 MERGED。
- 阶段区分：通用功能实现完成、主线集成完成；REQ-001整体仍为PROPOSED。产品规划上下文恢复由用户报告的独立会话试验通过；工程执行恢复、验收决策恢复、Codex消费闭环及消费项目验收仍未完成。

后续由 Codex 对账正式需求、现有实现和当前主线证据，补齐其余能力，不重复创建任务或改写历史。通用需求管理已集成；本快照不代表 REQ-001 整体验收。

### REQ-001 独立新会话恢复验证记录（2026-12-04）

- 来源：用户提供的独立 ChatGPT 新会话实验报告；基线 `9a206b50cb9fb9a5d27dddc57a9d092b59c77494`。原始会话工具日志未提供，本会话未冒充独立复跑。
- 子范围结果：报告称通过 GitHub 读取规则、愿景、架构、需求、状态、交接、PR、CI与验证记录，恢复产品规划所需上下文，无需全量源码审计。仅“产品知识恢复”子范围通过报告核对，详细记录见[证据摘要](../../quality/reports/requirement-management-20261204/new-session-product-context-recovery.md)。
- 工程执行恢复、验收决策恢复、消费项目验收及 REQ-001 整体验收未由该实验验证；需求整体维持 PROPOSED。工程恢复继续复用 `docs/contracts/PROJECT_PROGRESS.md` 和既有 FA-T06，不新增恢复系统或任务编号。

### REQ-001 补充：研发成果持续持久化（2026-12-04）

- 来源：用户明确要求 MAEF 在自动持续研发过程中每完成一项任务均主动记录，不依赖用户提醒，包括需求添加、需求验证、需求实现、测试等；随后确认上述持续记录方案。当前会话曾遗漏独立恢复报告登记，作为真实流程缺陷。
- 产品要求：ChatGPT、主 Agent、子 Agent 按职责在每项有实际成果的活动完成时更新项目权威记录，覆盖需求新增/变更/批准、设计决策、任务、实现、测试（含失败）、验收、缺陷、集成、阻塞与中断检查点。记录必要的来源、状态、证据引用、剩余工作及下一步；无权限或写入失败时明确未持久化，不虚报交付。
- 完成条件：验证成果并保存、回读核对必要记录后才宣称完整交付；按授权及时提交/推送，区分本地保存、远程同步及主线集成。普通记录更新不等待用户提醒或逐次批准；不扩大既有权限。长任务阶段结束、任务切换和可预见中断前保存检查点；不能保证突发断线前最后一次写入。
- 设计：复用项目已有需求、任务、证据、状态和交接入口；按产品知识、工程执行、验收决策三类恢复职责按需读取，不建三套系统。引用 Git/CI 原始证据，避免重复文档、逐工具调用日志、每活动单独 PR；同批复用分支。通用规则与项目数据隔离。
- 本批实现并集成：PR #37 将活动范围、ChatGPT/主Agent/子Agent职责、单点回写、失败/冲突/中断处理及交付条件写入现有Skill主说明、startup与progress reference；MAEF自身需求仍只保存在本文件，不进入默认模板。PR head `33876cc1f269b646d74c4a048fbf76d451fe1863` 以 merge commit `5331f8101f3a7b09a28dc6e58432e8f177110b9f` 集成到 main。无新增Python模块、Schema、数据库或状态机。
- 验证：Skill同步与相关回归结果、源码外Skill/Plugin打包、进度记录写入失败/并发/失败测试留存/跨进程恢复场景，以及PR CI和合并后CI均记录在 `quality/reports/requirement-management-20261204/continuous-recording-validation.md`。规则已在本轮持续记录流程中实际使用；这不是自动写入系统，也未证明任意宿主都会加载Skill；消费项目隔离的真实试用仍待项目授权后进行。
- 验收：需要在实际研发活动完成后无需提醒即可定位记录及证据；独立新会话恢复完成事项、失败、阻塞、授权及下一步；记录失败不误报完成；数据留在项目自身仓库。整体需求状态不晋级。

### REQ-001 真实研发闭环试点授权

用户已明确批准既有 FA-T06 的最小 Worktree 测试路径规范化修复及直接回归、持续记录与集成验证。具体授权和验收见 [FA-T06](../../management/tasks/DEVLOOP-001-实施与验收计划.md)。PR #39 head `605613e91e22c3f7ebda489f2f4c7cc2fd3040fc` 已合入 main，merge commit `9689fc60bc71778252fecabd9a401ef37e66ae43`；PR必需检查、合并后CI及独立技术复核均通过。最终实现的定向和全量本地测试通过。验证证据见[报告](../../quality/reports/requirement-management-20261205/fa-t06-closure.md)与GitHub快照。独立新ChatGPT会话恢复核验仍待执行；REQ-001整体保持PROPOSED，不扩展至运行时重构或消费项目。

### REQ-001 独立Codex工程恢复核验（2026-12-05）

本轮仅按GitHub仓库完成最新工程状态、FA-T06授权及失败/修复/评审/集成证据恢复，未重跑产品测试。FA-T06最小子范围已闭环；上文“worktree仍有基线失败/Codex闭环待验证”等历史快照由此局部更新，不扩大到完整需求。独立ChatGPT宿主最新工程核验、验收决策及跨宿主真实应用仍未证明；REQ-001整体仍PROPOSED。报告：[独立恢复核验](../../quality/reports/requirement-management-20261205/independent-recovery.md)。本次仅记录验证事实，不新增需求、任务或批准。

### REQ-001 工程闭环及验收决策补充恢复（2026-12-05）

本轮仅通过GitHub连接器，以main `acacf2a116080f38267d52a9ff43f9bb2ad44878`恢复FA-T06的批准记录、最小实施授权、最终实现/测试、技术评审记录及主线集成；当前main七项必需检查成功。未重跑产品测试，未发现需求整体正式验收收据，REQ-001保持PROPOSED。本次独立执行宿主为Codex Desktop，不能冒称完成独立ChatGPT产品宿主实验。完整读取清单、分层决策、旧快照冲突和未知见[既有恢复报告补充](../../quality/reports/requirement-management-20261205/independent-recovery.md)。本条仅记录验证事实，不批准需求、候选任务或扩大实施范围；本轮PR尚待审查集成。


### REQ-001 独立 ChatGPT 宿主工程及验收依据恢复（2026-12-05）

独立 ChatGPT 普通会话通过 GitHub 连接器读取 MAEF 工程与验收依据的报告由 PR #44 归档，实验基线为当时已合入 #42 的 main `acacf2a116080f38267d52a9ff43f9bb2ad44878`。独立 Codex Desktop 恢复证据由 PR #43 保存并先行集成；#44 对齐该主线后保留两个宿主的独立报告章节及原始实验基线。详见[独立恢复报告](../../quality/reports/requirement-management-20261205/independent-recovery.md)。

此子范围只证明相应宿主会话读取/恢复 GitHub 工程状态和验收依据的报告事实；不证明本机/其他设备未推送状态、Skill 自动加载、消费项目端到端应用或 REQ-001 整体验收。没有重跑产品测试。REQ-001 整体继续 `PROPOSED`，不因此批准新需求或实施范围。PR #43/#44 的当前集成事实见各自 GitHub 页面。

## 待实现需求 Backlog：GitHub Issues 优先（2026-12-05）

用户确认：MAEF 自身优先使用 [GitHub Issues](https://github.com/zwdjoin/maef/issues) 作为待实现事项的唯一实时列表；本文保留正式需求及管理入口，不重复维护 Issue 的动态状态、优先级和完整方案。PR #47 的候选方案已迁移，历史内容保留于 Git 历史。

迁移索引（仅来源关联，当前状态及优先级以 Issue 为准）：

- [#46 VERIFYING 租约过期恢复](https://github.com/zwdjoin/maef/issues/46)：复用已有缺陷反馈。
- [#48 集成状态一致性与研发记录闭环](https://github.com/zwdjoin/maef/issues/48)：关联 REQ-001。
- [#49 简化提交、评审与 CI 流程](https://github.com/zwdjoin/maef/issues/49)：关联既有 REQ-DL-01。

新会话先读项目规则及本入口，再查询开放 Issue，按优先级、依赖、实施授权和实际影响选择任务。当前以标题 P0/P1 等表示优先级，复用已有 bug/enhancement 标签；有必要时再采用优先级标签。Issue 开放、标签、分配或关闭不等于批准实施或正式需求验收。候选项未获实施授权不得进入 READY。问题、复现、候选方案和进展优先记录在 Issue，关联实现 PR 和验证证据；正式需求状态及验收结论仍更新本文或项目既有权威文件。单纯新增 Issue 或调整优先级无需文档 PR。

产品知识使用 GitHub 仓库版本化文档：愿景见 [VISION](../vision/VISION.md)，总体架构见 [ARCHITECTURE](../architecture/ARCHITECTURE.md)，正式需求见本文，详细设计及重要决策沿用项目已有设计/契约和 [ADR](../decisions/README.md)，产品规划见 [RELEASE_PLAN](../roadmap/RELEASE_PLAN.md)。不以 Issue 评论或聊天记忆替代正式设计。消费项目自主选择 GitHub Issues 或已有文件/平台管理方式，MAEF 不强制迁移、不集中保存消费项目数据，不新增适配器、数据库或看板。

本次只迁移管理入口及候选事项，不批准或实施任何候选功能。
