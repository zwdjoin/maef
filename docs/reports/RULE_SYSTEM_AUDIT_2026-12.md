# MAEF 文档、知识与规则体系复审（2026-12）

## 基线和范围

首轮规则审计以 main `efc66f677290b195128a069ec2fef04888cbbf3b`（PR #162 merge）为基线。之后 PR #163 head `1988023e63c65addeb0c454e09ab3a55ffc0c5b1` 通过 CI，并于 `eaf1a54e61e974daee9f03f11d9e6afab2a37be5` 以 Merge Commit 合入。当前 `origin/main` 已精确指向该提交；#163 head 是其第二父提交且为祖先。#163 CI run `52515914336`（Python 3.11/3.12/3.13 base 与 contracts）和 `52515914498`（Docs）均成功；patch 版本门禁从 0.5.17→0.5.18 通过。正式 GitHub Review 列表为空；main branch-protection API 对当前集成返回 403，不能据此断言其保护配置。PR #164 已重基至 eaf1a54，以下评估以合并后的实际树为基线，不再把 #163 当作待合并内容。

复审覆盖根入口、docs 全部主题目录、requirements/REQ-001、docs 与 quality 报告/证据、历史资料、Native/Cloud Skill 全部入口和 references、agents/sync manifests、部署 AGENTS 模板、`.agents` policy/roles/workflow、CLI/打包/同步脚本、测试及 Actions。项目 `.agents/skills/maef-native-development` symlink、文档、清单和打包资产证明仓库有分发路径，不证明本执行会话宿主发现或 Loaded；该状态仍为 UNKNOWN。Cloud Skill 可独立打包，不依赖 Native Skill 的仓内相对路径。环境发布和跨 Task 持久化也只按实际平台证据判断。

## 资产清单

等级：M 强制，C 条件强制，A 建议/信息。加载方式：E 项目规则入口，S Skill 主入口，R 按需 reference，G 角色/工作流，仅在该角色或决策出现时，B 按宿主功能。

| 路径 | 主题 | 适用范围 | 等级 | 加载 | 重复/冲突关系 | 有效性 |
|---|---|---|---|---|---|---|
| `AGENTS.md` | MAEF 边界、仓库授权、Git、规则入口 | MAEF 仓库 | M/C | E | 与默认部署模板共用简短边界；含仅适用 MAEF 的持续合并授权 | 当前，仓库专属 |
| `src/maef/deployment_templates/AGENTS.md` | 新项目共用入口 | 新部署项目 | M/C | CLI 写入后由项目读取 | 与根 AGENTS 共享通用入口语句；不授予 MAEF 仓库合并权限 | 当前模板，目标项目是否采用需观测 |
| Native `SKILL.md` | 启动原则与任务路由 | MAEF Skill 用户 | M/C | S，宿主可见性依环境 | 不应复制完整流程；只做入口 | 当前源码，宿主 Loaded UNKNOWN |
| Native `00-rule-sources.md` | 权威来源、等级、适用范围和路由 | Native 任务 | M/C/A | 路由/冲突时 R | 引用唯一详细来源；优先级由 Skill 主入口定义 | 当前 |
| Native `01-skill-activation.md` | 文件、安装、发现、激活、读取、加载状态 | Skill/宿主核验 | M/C | R | 与 README 安装文案部分重复，但证据定义较详细 | 当前 |
| Native `02-project-organization.md` | 文件归属、建档和历史保护 | 创建/迁移资料 | M/C/A | R | 与 progress、requirements、templates 有交叉边界 | 当前 |
| Native `03-product-requirements.md` | 需求、状态、授权 | 需求/产品行为 | M/C | R | 与 progress 任务关联有显式分工 | 当前 |
| Native `04-git-and-quality.md` | 风险、Git、评审、CI、验收门禁 | 验证/集成 | M/C | 任务或 PR 时 R | 与 AGENTS 重复简述 Git，但细节来源清楚 | 当前 |
| Native `05-progress-recovery.md` | 测试、账本、任务记录、上下文压缩与恢复 | 记录/跨会话 | M/C | R | 与项目状态/交接分工；恢复前重核授权、写集和 Git | 当前 |
| Native `06-task-routing.md` | 分类和 Bug 短路径 | 所有任务 | M/C | S 指向，按类型 R | 与 Skill 路由及 startup 有少量启动核对重复 | 当前 |
| Native `07-development-startup.md` | 复杂度与开发前判断 | 新功能/复杂改动 | M/C/A | R | 与 task-routing 的分类交界需清晰 | 当前 |
| Native `08-agent-contract.md` | 委派、共享写集、单写入者、Review | 多 Agent/Review | M/C | 发生时 R | 与 `.agents/roles` 角色职责互补；共享索引由主 Agent 集成 | 当前 |
| Native `09-design-principles.md` | 技术设计建议 | 架构/复杂技术改动 | A/C | R | 和项目 ADR 是通用建议与项目决定关系 | 当前 |
| Native `10-project-bootstrap.md` | 新项目愿景与知识演化 | 新项目 | C/A | R | 和 `03` 有阶段重叠 | 当前 |
| Native `11-model-selection.md` | 模型/effort/预算 | 委派/模型选择 | A/C | R | 宿主能力依赖已说明 | 当前 |
| Native `12-maef-tools.md` | CLI 能力及边界 | 使用 MAEF 工具 | C | R | 描述性入口，不能替代命令契约 | 当前 |
| Native `13-user-communication.md` | 面向用户沟通 | 汇报 | A/C | R | 模板另有短句 | 当前 |
| Native `14-project-learning.md` | 经验提炼 | 有复用经验时 | A/C | R | 与 maintenance 通过引用衔接 | 当前 |
| Native `15-framework-maintenance.md` | MAEF 工具/规则维护 | 框架维护 | C/A | R | 工具专属规则指向 12 | 当前 |
| Native `16-task-prompts.md` | 短提示词 | 用户启动任务 | A | 按需 | 只作模板，不复制 AGENTS/Skill 全文 | 当前 |
| Native `17-document-governance.md` | 文档唯一来源、查重、改写、保留、迁移与加载 | 文档/项目知识工作 | M/C | 文档任务按需 R | 与 `02` 分工：本文件管信息职责/保存，`02` 管文件与目录归属 | 当前，含 #163 规则并经本 PR 对账 |
| Cloud `SKILL.md` | Cloud 工具链、网络、持久化 | Cloud 环境任务 | M/C | S | 独立规则包；依项目入口与授权，不维护 Native 通用研发规则 | 当前源文件，宿主部署未知 |
| Cloud `00–02` references | 环境架构、准备/持久化、排错 | Cloud 任务对应专项 | C | R | 互相引用，Cloud 内职责分开 | 当前 |
| 两个 Skill `agents/openai.yaml` | display_name/default_prompt | 支持该 manifest 的宿主 | A/B | B | 文案重复入口的任务路由摘要 | 当前配置，目标宿主读取未观测 |
| 两个 `sync.json` | Skill 文件/摘要/版本 | 构建和校验 | M（构建门禁） | CI/package | 只验证字节与清单；不证明宿主加载 | 当前，校验器读取 |
| `.agents/policies/00-approval-boundaries.md` | MAEF 不替项目批准 | MAEF/框架边界 | M/C | 特定授权审查 R | 与 requirements 授权流程互补 | 当前 |
| `.agents/roles/00–02-*.md` | coordinator/reviewer/knowledge-manager 角色说明 | 对应委派 | C/A | G | 与 Native 合同不应复制职责正文 | 当前 |
| `.agents/workflows/00-simple-standard-strict.md` | 复杂度入口 | 复杂度决策 | A/C | G | 明确指向 startup，未见独立门禁 | 当前 |
| `README.md` | 安装、使用、宿主边界 | 首次采用 | A/C | 用户/Agent 导航 | Skill 激活说明有重复 | 当前；宿主表述必须依环境核实 |
| `pyproject.toml`、`scripts/verify_skill_sync.py`、package 脚本、CI | 分发、版本和规则摘要 | 构建/交付 | M/C | CI/package | manifest 为内容权威快照，不定义语义优先级 | 当前自动检查 |
| `docs/README.md` | 文档导航、职责与按任务入口 | MAEF 文档 | 导航 | 需要文档时 | 链接权威内容，不复制正文；历史目录仍含不同基线的记录 | 当前导航 |
| `docs/requirements/README.md`、`REQ-001.md` | MAEF 自身正式需求及其历史增量 | MAEF 产品 | 项目权威 | 需求相关才读 | 通用需求规则唯一在 Native `03`；REQ-001 明确 PROPOSED 和历史状态边界 | 当前索引；需求状态需按最新证据核对 |
| `docs/architecture/`、`decisions/`、`contracts/` | 产品边界、架构、ADR、接口契约 | MAEF 产品/工程 | 项目权威 | 任务相关才读 | `ARCHITECTURE.md` 为愿景/维护原则当前来源；候选 ADR 不等于批准 | 当前与历史按文件标记区分 |
| `docs/vision/`、`docs/roadmap/RELEASE_PLAN.md` | 兼容入口 | MAEF 产品 | 兼容/历史 | 追溯时 | 短迁移说明链接新权威源，不再各自维护副本 | 兼容入口 |
| `docs/research/`、`restoration/`、`historical/` | 研究、旧版本来源与证据 | 历史/候选/取证 | 条件加载 | 对应调查时 | 不能把旧状态、候选方案当当前授权 | 保留原件 |
| `docs/reports/`、`docs/verification/`、`quality/reports/` | 专题结论、验收与原始验证证据 | MAEF 工程 | 报告/证据 | 对应工作时 | 文件内部基线优先；旧 G7 evidence 子目录按原哈希位置保留 | 历史与当前混合，逐件标时点 |
| `docs/templates/` | 空白提示词/聊天/档案模板 | MAEF 用户模板 | 选用 | 按目的读取 | 不是项目状态或运行时规则 | 当前模板 |
| `PROJECT_STATUS.md`、`HANDOVER.md`、`.maef/progress.json` | 当前状态、交接、工具账本 | MAEF 执行 | M/C | 项目恢复时 | 三者证据维度不同，不能复制成第二套任务源 | 状态随 HEAD/账本校验 |
| `tests/*`、`.github/workflows/*` | 规则/分发回归门禁 | PR/构建 | CI 强制 | CI 或定向 | CI 可证明代码检查，不能证明宿主真实采用 | 当前自动化门禁 |
| `historical/`、旧 reports/evidence | 历史规则与证据 | 取证 | 历史 | 问题相关时 | 不可作为现行规范 | 历史，仅作追溯 |

## 文档、知识和目录复审

| 范围 | 当前权威/入口 | 复审结论与处理 |
|---|---|---|
| 仓库根入口 | `README.md`、`AGENTS.md`、`CONTEXT.md`、`PROJECT_STATUS.md`、`HANDOVER.md` | README 介绍/导航；AGENTS 只写 MAEF 项目强制约束和规则入口；CONTEXT 保持稳定背景；STATUS/HANDOVER 首节分别保留当前状态与恢复摘要。PR164 会把当前两份摘要切换到 merge 后基线，历史副本仍保留。 |
| docs 导航与产品方向 | `docs/README.md`、`docs/architecture/ARCHITECTURE.md` | 导航按权威资料、历史研究、任务读取分组；愿景和问题驱动维护原则集中在架构文档。`docs/vision/VISION.md` 与 `docs/roadmap/RELEASE_PLAN.md` 作为短兼容入口保留，避免外部引用断裂。 |
| 需求 | `docs/requirements/README.md` → `REQ-001.md`；通用规则 `03-product-requirements.md` | 索引不复制通用规则；REQ-001 保存完整草案、来源和历史增量，明确 PROPOSED/旧授权不自动现行。任务/Issue/PR 动态状态不复制进通用规则。 |
| 决策和接口 | `docs/decisions/README.md`、ADR 文件、`docs/contracts/` | ADR 状态与审批来源留在决策文件；技术契约按接口/状态能力组织。候选决策不被架构文档或需求记录升格为已批准。 |
| 研究、恢复、报告、验收 | `docs/research/`、`docs/restoration/`、`docs/reports/`、`docs/verification/` | 内容对应历史基线或专项结论，按问题加载，不作为当前状态入口。验证证据由相应 evidence 目录保存；G7 `cloud-evidence` 保留原相对布局和 SHA 清单。 |
| 模板和归档 | `docs/templates/`、`historical/` | 模板是可选空白结构，不代表项目状态；历史源码、原始输出和旧授权按原件保留，不纳入启动必读集合。 |
| 代码/工程目录 | `src/`、`tests/`、`scripts/`、`.agents/`、`skills/`、`management/`、`quality/`、`.maef/` | 延续现有职责和打包/测试路径。本次没有为分类而增加一级目录或删除历史证据。审计报告由 requirements 移到既有 `docs/reports/`，并更新状态入口。 |

目录结论：PR #163 的文档导航和兼容路径结构合理，无需再复制一份总体知识目录或按扩展名批量搬迁。文档历史密度高，但其证据/审计/回滚价值可定位；对仍有活跃引用、外部兼容性或来源不确定的文件，采取保留并按需加载。

## 重复、冲突和缺口结论

- **规则优先级已归一。** Native Skill 主入口定义平台/工具权限、用户授权、项目强制规则、通用 MUST、专项步骤、建议的顺序；`00-rule-sources.md` 解释来源/约束等级，`17-document-governance.md` 和其他 references 维护专项规则。较高层只在适用范围内约束，不会使 Skill 成为授权来源。
- **文档治理和项目组织分工已对齐。** `17` 管信息类型、权威来源、文档价值、内容保留和知识生命周期；`02` 管文件/目录归属与布局。两者互链，重复概念只保留任务入口，不重复完整正文。ROOT AGENTS 与模板只保留短入口和各自适用边界。
- **Native/Cloud 边界清楚。** Native 持有宿主无关的研发原则与任务路由；Cloud 独立包只写 Cloud 环境、网络、准备和跨 Task 持久化。Cloud 包不依赖 Native 文件路径，项目 AGENTS/授权仍由宿主及项目入口提供。
- **并行边界可执行。** Agent contract 明确文件写集互斥、共享索引/摘要/状态由主 Agent 集成。仍需由宿主/仓库证据核验实际 worktree 和执行隔离；Skill 本身不构造运行时 lease 或跨 Task 调度。
- **压缩恢复有明确最小状态。** 目标、授权、精确基线/分支、写集、完成/未完成、阻塞和下一动作写回项目已有记录；恢复时先读当前摘要和 Git，再只读冲突/证据相关原记录，不全库重载，不假设 Skill 永驻模型上下文。
- **需求与任务不混用。** MAEF 自身 REQ-001 保留为 PROPOSED，历史授权/实现逐条有日期和证据边界；通用需求状态规则在 Native `03`，项目 Issues/PR 是动态任务/执行来源。不得由任务 DONE、CI 或 PR 合并推断需求验收。
- **目录审查未发现可安全删除的历史件。** 兼容路径、历史研究、原始证据和报表目录有可追溯或兼容用途；未因“旧、重复或未被当前 README 列出”而删除。G7 报告下的 `cloud-evidence` 子树留在原位置，因其 SHA 清单和相对路径构成证据包，不做未经验证的迁移。
- **链接验证找到并修复 6 个存量锚点。** 226 条本地 Markdown 链接逐项检查后，给 V13 与 G7 离线用量章节添加兼容 HTML anchor；历史正文不改。回归测试现在覆盖全仓 Markdown 本地路径及锚点。
- **宿主发现仍是 UNKNOWN。** `.agents/skills/maef-native-development` symlink、manifest、源码和 ZIP 只能证明文件/分发，不证明当前 Codex 宿主自动发现或 Loaded。用户级/项目级/插件缓存状态要靠宿主可观测证据，不应由 MAEF 规则推断。
- **版本门禁问题已闭环。** #163 的 Python 3.12 patch 检查曾失败；将包版本从 0.5.17 更新至 0.5.18 后，最新 head CI 的六个 Python job 与 Docs 均通过。#164 在 #163 合并后的新基线上需继续递增一次 patch。

## 优先级与加载模型

已采用的优先级为：平台/系统安全及执行权限；本次用户任务授权与明确写边界；项目强制规则、批准基线及必需质量门禁；MAEF 通用强制规则；当前任务专项步骤；建议和经验。按适用范围解释，较高层只覆盖实际冲突部分。用户可在本任务给出允许范围，但不授予平台本身未开放的能力；Skill 不形成权限。无法调和时指出冲突，仅阻塞依赖操作。

| 任务 | 启动集合 | 补充读取 |
|---|---|---|
| 普通 Bug | 项目 AGENTS/身份、任务/issue、Git 状态与 HEAD | `06-task-routing`；变更 PR 时 `04-git-and-quality`；恢复需要才 `05-progress-recovery` |
| 新需求/功能 | 上述项目入口与授权 | `03-product-requirements`、`07-development-startup`；直接依赖契约/ADR；按差异读 `09`、`04` |
| 架构设计 | 项目授权和对应模块入口 | `09-design-principles`、直接契约和 ADR |
| 多 Agent | 已批准目标/验收、精确基线、写集 | `08-agent-contract`；模型选择时 `11`；角色文件仅按对应职责读 |
| 文档整理 | 项目入口、源文档与引用目标 | `17-document-governance`；按变更加载 `02` 和实际权威来源 |
| 恢复/压缩后继续 | 项目入口、当前状态/交接、实际 Git | `05-progress-recovery`；状态冲突才读原记录；不要全量重载 |
| 发布与验收 | 已批准需求/任务、产品证据入口 | `04-git-and-quality`、`03-product-requirements`、`12-maef-tools` 及具体发行契约 |
| Cloud 环境 | 项目入口/授权及 Cloud task 版本 | Cloud Skill 独立说明环境操作；Native/项目入口提供通用边界，Cloud `00–02` 按任务读取 |

稳定任务简述、项目入口与授权应保存在项目既有任务/交接系统，且指向适用规则文件与版本。压缩后恢复目标、授权、分支/HEAD、写集、完成/未完成、阻塞、下一动作；重读项目规则与当前任务直接依赖的 references。不会假定 Skill 已自动保留在会话，也不要求加载所有参考。不得引入 session 管理器或调度器。

## 可验证的加载模拟

| 场景 | 必要路径 |
|---|---|
| 简单 Bug | 项目 AGENTS、任务与工作树；06；直接代码和测试，PR 再读 04 |
| 新增产品需求 | 项目 AGENTS、原需求、授权与验收；03、07；相关模块契约 |
| 架构设计 | 授权与目标模块/ADR；09；04 仅在涉及接口验证或 PR |
| 多 Agent 并行 | 任务/验收/写集；08；11 和角色参考按实际需要 |
| 文档整理 | 项目导航/源文档；17；02 仅在文件布局或归档变化 |
| 上下文压缩恢复 | 项目入口、原任务授权、当前摘要/Git；05、06；缺口对应的参考文件 |
| 发布验收 | 正式需求、发布清单/证据；04、03、12 与实际发行清单 |

每个集合按 main `eaf1a54` 的 18 Native references 验证：索引可指出唯一源文件，引用路径有效；本表不是新一套逐任务规则。入口文件数不随全仓规则数增长：普通 Bug 的规则集合是项目入口、Native Skill 入口及 `06`（有 PR 再加 `04`）；需求/设计/协作/文档任务再追加对应专题文件，恢复时读取已有状态入口而不是重载全部 references。

## Token 与文件量的实际基线

以下按 Git blob 字节统计，不将 bytes 换算成 Token。main `eaf1a54` Native 主入口 3,094 B、18 个 Native references 共 132,301 B；Cloud 主入口 7,024 B、3 个 Cloud references 共 5,671 B；根 AGENTS 3,010 B。Native 与 Cloud 两套 Skill 的入口及 references 合计 148,090 B。

PR #164 当前复审工作树 Native 主入口 3,711 B、18 个 references 共 135,913 B；Cloud 主入口 7,338 B、3 个 references 共 5,671 B；根 AGENTS 3,010 B。合计 152,633 B，较 merge 后 main 增加 4,543 B；增加来自规则顺序/职责澄清、上下文恢复、文档治理补充和独立 Cloud 边界。全量规则体量增加，不代表每项任务加载量同幅增加。实际入口集合字节如下：

| 任务规则集合 | main `eaf1a54` 文件数/字节 | PR #164 复审工作树文件数/字节 | 差异 |
|---|---:|---:|---:|
| Native 启动：root AGENTS + Native Skill | 2 / 6,104 B | 2 / 6,721 B | +617 B |
| Native 简单 Bug：启动集合 + `06-task-routing` | 3 / 9,158 B | 3 / 10,159 B | +1,001 B |
| 文档整理：启动集合 + `17-document-governance` | 3 / 12,938 B | 3 / 15,290 B | +2,352 B |
| Cloud 初始化：root AGENTS + Cloud Skill + Cloud `00` | 3 / 11,913 B | 3 / 12,227 B | +314 B |

需求任务在 Native 启动集合上按需追加 `03`、任务判断需要的 `07` 与直接契约；架构加 `09` 和直接 ADR/契约；多 Agent 加 `08`，只有模型选择时再读 `11`；恢复加 `05`。路径重组类文档任务再加 `02`（4,085 B，基线/候选相同）。未为任务模拟读取全部 18 个 references。bytes 不等于 Token，宿主实际注入和缓存未观测。

PR #163 已把 `17-document-governance.md`、导航和需求索引合入 main；本 PR 对其路径与条款做语义复核并合并重复版本，不另建第二权威文档。原报告从 `docs/requirements/` 移到现有 `docs/reports/`，与报告职责一致，项目状态入口同步更新。没有 Token 遥测与同任务模型输入对照，不宣称节省比例。

## 后续动作

1. PR #163 已按 CI 门禁合并；main 基线和 PR head 祖先关系已核实。
2. PR #164 合并规则内容时按条款保留唯一来源，并为 main 的 0.5.18 增加一次 patch 版本升级。
3. 对两个 Skill 运行 Markdown 链接、规则索引、sync、wheel、Plugin/ZIP 一致性校验；全仓 Markdown 本地链接/锚点测试和七类任务加载路径回归。
4. 独立 Reviewer 已对 PR #164 最终 head 给出技术 PASS；GitHub formal review 尚未提交，正式审批门禁状态 UNKNOWN。PR #164 保持 Draft/Open；不自动合并。

## 最终验证快照

- PR #164 base 为 `eaf1a54e61e974daee9f03f11d9e6afab2a37be5`；PR 页面和其 commit history 保留精确 head、与 #163 merge commit 的祖先关系和动态 CI 结果。
- 本地 `pytest -q tests`：539 passed、228 subtests passed。`NativeRoutingTests` 6/6 passed；包括全仓本地 Markdown 链接和锚点、状态归档边界、Native/Cloud 路由、Skill sync。
- Skill sync、环境检查、版本转换 0.5.18→0.5.19、`git diff --check` 均通过。Plugin、Native Skill ZIP、Cloud Skill ZIP 均可读取；Cloud ZIP 独立本地引用校验通过。
- 最新 pushed head 的 GitHub Python CI 与 Docs CI 全部成功；Python 3.11–3.13 的 base 与 contracts 六项加 document-contract 共七项通过。动态结果以 [PR #164 checks](https://github.com/zwdjoin/maef/pull/164) 为准。
- 独立 Reviewer `/root/review161` 对 PR 当前精确 head 完成只读审查，技术 PASS；先前四项发现已关闭，无新增阻断。该结论不是 GitHub 正式账户 Review，不能代替平台审批。
- 当前 Codex Native Skill 自动发现/Loaded 和正式 merge gate 仍是 UNKNOWN；不影响本 PR 按用户要求保持 Draft/Open，也不能由打包成功推断。
