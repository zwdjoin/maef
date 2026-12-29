# MAEF 规则资产清单与审计（2026-12）

## 基线和范围

以 main `efc66f677290b195128a069ec2fef04888cbbf3b`（PR #162 合并提交）盘点。独立分支 `audit/rule-system-2026-12`。PR #163 仍 OPEN/DRAFT，未合并；head `338fcd3bf83b4b813efbfe7db8b83e2c1618f9f8`。其 Docs CI 成功、contracts Python 3.11–3.13 成功、base Python 3.12 的版本递增检查失败、base 3.11/3.13 被取消；CI 原始日志在本环境返回 403，失败命令被辨认为 patch version check。无正式 Review 记录。故本审计以 main 为准，PR #163 变化不算有效基线。

盘点覆盖根 AGENTS、README、两个 Skill 的全部主入口/References/agents/sync manifests，部署 AGENTS 模板、`.agents` policy/roles/workflow、CLI/打包/同步脚本、pytest 和 Actions 文档门禁。仓库内容只能证明已检查文件和接入配置。项目 Skill symlink 存在；本执行会话没有 MAEF Native Skill 的独立宿主发现/Loaded 证据，不能判作已自动生效。Cloud Skill 文件也不能证明跨 Task 持久化或宿主加载。

## 资产清单

等级：M 强制，C 条件强制，A 建议/信息。加载方式：E 项目规则入口，S Skill 主入口，R 按需 reference，G 角色/工作流，仅在该角色或决策出现时，B 按宿主功能。

| 路径 | 主题 | 适用范围 | 等级 | 加载 | 重复/冲突关系 | 有效性 |
|---|---|---|---|---|---|---|
| `AGENTS.md` | MAEF 边界、仓库授权、Git、规则入口 | MAEF 仓库 | M/C | E | 与默认部署模板共用简短边界；含仅适用 MAEF 的持续合并授权 | 当前，仓库专属 |
| `src/maef/deployment_templates/AGENTS.md` | 新项目共用入口 | 新部署项目 | M/C | CLI 写入后由项目读取 | 与根 AGENTS 共享通用入口语句；不授予 MAEF 仓库合并权限 | 当前模板，目标项目是否采用需观测 |
| Native `SKILL.md` | 启动原则与任务路由 | MAEF Skill 用户 | M/C | S，宿主可见性依环境 | 不应复制完整流程；只做入口 | 当前源码，宿主 Loaded UNKNOWN |
| Native `00-rule-sources.md` | 权威来源、等级和路由 | 所有 Native 任务 | M/C/A | 首次需要路由或有冲突时 R | 目前没有全局优先级模型 | 当前 |
| Native `01-skill-activation.md` | 文件、安装、发现、激活、读取、加载状态 | Skill/宿主核验 | M/C | R | 与 README 安装文案部分重复，但证据定义较详细 | 当前 |
| Native `02-project-organization.md` | 文件归属、建档和历史保护 | 创建/迁移资料 | M/C/A | R | 与 progress、requirements、templates 有交叉边界 | 当前 |
| Native `03-product-requirements.md` | 需求、状态、授权 | 需求/产品行为 | M/C | R | 与 progress 任务关联有显式分工 | 当前 |
| Native `04-git-and-quality.md` | 风险、Git、评审、CI、验收门禁 | 验证/集成 | M/C | 任务或 PR 时 R | 与 AGENTS 重复简述 Git，但细节来源清楚 | 当前 |
| Native `05-progress-recovery.md` | 测试、账本、任务记录、恢复 | 记录/跨会话 | M/C | R | 与 AGENTS HANDOVER 当前摘要分工尚可；未明确 compression 恢复细节 | 当前 |
| Native `06-task-routing.md` | 分类和 Bug 短路径 | 所有任务 | M/C | S 指向，按类型 R | 与 Skill 路由及 startup 有少量启动核对重复 | 当前 |
| Native `07-development-startup.md` | 复杂度与开发前判断 | 新功能/复杂改动 | M/C/A | R | 与 task-routing 的分类交界需清晰 | 当前 |
| Native `08-agent-contract.md` | 委派、共享写集、Review | 多 Agent/Review | M/C | 发生时 R | 与 `.agents/roles` 角色职责互补；并行边界未要求绝对互斥或单写入者 | 当前 |
| Native `09-design-principles.md` | 技术设计建议 | 架构/复杂技术改动 | A/C | R | 和项目 ADR 是通用建议与项目决定关系 | 当前 |
| Native `10-project-bootstrap.md` | 新项目愿景与知识演化 | 新项目 | C/A | R | 和 `03` 有阶段重叠 | 当前 |
| Native `11-model-selection.md` | 模型/effort/预算 | 委派/模型选择 | A/C | R | 宿主能力依赖已说明 | 当前 |
| Native `12-maef-tools.md` | CLI 能力及边界 | 使用 MAEF 工具 | C | R | 描述性入口，不能替代命令契约 | 当前 |
| Native `13-user-communication.md` | 面向用户沟通 | 汇报 | A/C | R | 模板另有短句 | 当前 |
| Native `14-project-learning.md` | 经验提炼 | 有复用经验时 | A/C | R | 与 maintenance 通过引用衔接 | 当前 |
| Native `15-framework-maintenance.md` | MAEF 工具/规则维护 | 框架维护 | C/A | R | 工具专属规则指向 12 | 当前 |
| Native `16-task-prompts.md` | 短提示词 | 用户启动任务 | A | 按需 | 与 README/template 目标有轻微重叠 | 当前 |
| Cloud `SKILL.md` | Cloud 工具链、网络、持久化 | Cloud 环境任务 | M/C | S | 与 Native 共用安全/授权框架未明确指向；环境“激活”和 Skill 激活术语不同 | 当前源文件，部署状态未知 |
| Cloud `00–02` references | 环境架构、准备/持久化、排错 | Cloud 任务对应专项 | C | R | 互相引用，Cloud 内职责分开 | 当前 |
| 两个 Skill `agents/openai.yaml` | display_name/default_prompt | 支持该 manifest 的宿主 | A/B | B | 文案重复入口的任务路由摘要 | 当前配置，目标宿主读取未观测 |
| 两个 `sync.json` | Skill 文件/摘要/版本 | 构建和校验 | M（构建门禁） | CI/package | 只验证字节与清单；不证明宿主加载 | 当前，校验器读取 |
| `.agents/policies/00-approval-boundaries.md` | MAEF 不替项目批准 | MAEF/框架边界 | M/C | 特定授权审查 R | 与 requirements 授权流程互补 | 当前 |
| `.agents/roles/00–02-*.md` | coordinator/reviewer/knowledge-manager 角色说明 | 对应委派 | C/A | G | 与 Native 合同不应复制职责正文 | 当前 |
| `.agents/workflows/00-simple-standard-strict.md` | 复杂度入口 | 复杂度决策 | A/C | G | 明确指向 startup，未见独立门禁 | 当前 |
| `README.md` | 安装、使用、宿主边界 | 首次采用 | A/C | 用户/Agent 导航 | Skill 激活说明有重复 | 当前；宿主表述必须依环境核实 |
| `pyproject.toml`、`scripts/verify_skill_sync.py`、package 脚本、CI | 分发、版本和规则摘要 | 构建/交付 | M/C | CI/package | manifest 为内容权威快照，不定义语义优先级 | 当前自动检查 |
| `docs/requirements/README.md`、`REQ-*.md` | MAEF 自身需求 | MAEF 产品需求 | 项目定义 | 按需 | 与 Skill 通用方法分离 | 以状态字段/决策记录为准 |
| `docs/vision`、`architecture`、`decisions`、`contracts`、`roadmap` | 项目知识、ADR、公共契约和目标 | MAEF 产品 | 项目权威 | 任务相关才读 | 不属于 Agent 通用规则 | 当前项目文档 |
| `PROJECT_STATUS.md`、`HANDOVER.md`、`.maef/progress.json` | 当前状态、交接、工具账本 | MAEF 执行 | M/C | 项目恢复时 | 三者证据维度不同，不能复制成第二套任务源 | 状态随 HEAD/账本校验 |
| `tests/*`、`.github/workflows/*` | 规则/分发回归门禁 | PR/构建 | CI 强制 | CI 或定向 | CI 可证明代码检查，不能证明宿主真实采用 | 当前自动化门禁 |
| `historical/`、旧 reports/evidence | 历史规则与证据 | 取证 | 历史 | 问题相关时 | 不可作为现行规范 | 历史，仅作追溯 |

## 重复、冲突和缺口结论

- **授权优先级散落。** Native Skill 说遵循更高优先级但未定义顺序；rule-sources 只有 MUST/SHOULD/APPROVAL 强度，非优先级；activation 说项目入口优先，approval 说平台执行权限与工程审批独立。缺少“冲突按范围和优先顺序解析”的单一短规则。用户任务授权不能凌驾平台；项目的额外约束可收窄通用流程，MAEF 通用规则不能扩大权限。
- **Native/Cloud 共用规则有漂移风险。** Cloud skill 专注环境、Native 专注研发，但 Cloud 入口未链接 Native 通用规则或写清不重复维护的边界。Skill 自身的 `activate` 指环境工具激活，Native Skill activate 是宿主动作，虽已有澄清，入口需清楚分工。
- **AGENTS 与模板存在有意的有限重复。** 都有保护工作、只读/规则路由和恢复启动短句。根 AGENTS 有 MAEF 独有合并授权，不能复制进 consumer template。只保留最短引导是合理的，验收两者引用相同的单一详细来源。
- **并行文件边界不够可执行。** 规则要求“不重叠写路径”，但没明确共享目录/文件的唯一写入者和主 Agent 何时集成索引、状态、HANDOVER。可补强原条款，不新增协作系统。
- **上下文压缩没有专门契约。** 现有 progress 恢复、Skill 按需加载和不读取历史原则覆盖大部分需求，未明确压缩/会话切换时不假定正文留在上下文、必须恢复授权/目标/写集/阻塞，并只重读相关文件。补一段到现有 recovery/routing 即足够，不建新机制。
- **规则索引漏掉各专项唯一来源提示词/文档治理交叉。** README 和短提示词属于导航/用户模板，不应成为并行规则源。产品问题追踪目录、报告和证据仍由项目治理决定。
- **多 Agent 独立评审依赖宿主证据。** `agent-contract` 要求不同执行实例及可核验 separation；仓库不能自行证明 session id。应保留 UNKNOWN 和门禁，不降级。
- **真实宿主发现未知。** 根 `.agents/skills/maef-native-development` 是相对符号链接 `../../skills/maef-native-development`，README 说明 CLI 用户/项目路径和 Plugin 安装方式。当前 Cloud task 未提供宿主插件目录扫描/API，本次无法证明 Codex 自动发现/Loaded。Native Skill、ZIP 和 manifest 只证明源码/构建一致。
- **CI 证据边界。** PR #163 base 3.12 的失败步骤精确为 “Changed PR increments patch version”，不是测试代码。日志下载受 403 阻挡。patch version 是本 PR 用户自述的文档 PR 范围决定；若只文档、非规则，可按项目策略讨论，但规则变更已有 R3 要求，不应借此忽略版本检查。不得将失败描述成纯测试故障。

## 优先级与加载模型

建议明确为：平台/系统安全及执行权限；本次用户任务授权与明确写边界；项目强制规则、批准基线及必需质量门禁；MAEF 通用强制规则；当前任务专项步骤；建议和经验。按适用范围解释，较高层只覆盖实际冲突部分。用户可在本任务给出允许范围，但不授予平台本身未开放的能力；Skill 不形成权限。无法调和时指出冲突，仅阻塞依赖操作。

| 任务 | 启动集合 | 补充读取 |
|---|---|---|
| 普通 Bug | 项目 AGENTS/身份、任务/issue、Git 状态与 HEAD | `06-task-routing`；变更 PR 时 `04-git-and-quality`；恢复需要才 `05-progress-recovery` |
| 新需求/功能 | 上述项目入口与授权 | `03-product-requirements`、`07-development-startup`；直接依赖契约/ADR；按差异读 `09`、`04` |
| 架构设计 | 项目授权和对应模块入口 | `09-design-principles`、直接契约和 ADR |
| 多 Agent | 已批准目标/验收、精确基线、写集 | `08-agent-contract`；模型选择时 `11`；角色文件仅按对应职责读 |
| 文档整理 | 项目入口、源文档与引用目标 | `17-document-governance`；按变更加载 `02` 和实际权威来源 |
| 恢复/压缩后继续 | 项目入口、当前状态/交接、实际 Git | `05-progress-recovery`；状态冲突才读原记录；不要全量重载 |
| 发布与验收 | 已批准需求/任务、产品证据入口 | `04-git-and-quality`、`03-product-requirements`、`12-maef-tools` 及具体发行契约 |
| Cloud 环境 | 项目入口/授权及 Cloud task 版本 | Native 通用规则加 Cloud Skill；仅按子任务读 `00–02` |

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

每个集合按当前准确 `main` 的 17 Native refs 验证：索引应能指出唯一源文件，内部本地链接可解析；本表不是新一套逐任务规则。

## Token 与文件量的实际基线

按 UTF-8 字节和仓库文件数量计算，不将 bytes 换算成 Token。main `efc66f6` Native Skill 入口 2,890 B；Native 17 refs 合计 130,835 B；Cloud Skill 入口 7,024 B，Cloud 3 refs 的字节数由当前文件统计，非启动必须加载集合。Native/Cloud/Codex 默认规则入口合计 20,467 B（Native+Cloud 主文件与根 AGENTS）；Skill 入口 + refs 共 140,749 B。MAEF 简单任务的 Skill 合同建议只取 Native Skill 入口，再取 06 和按需 04/05，不加载全量 refs；这只是文件字节量级，不代表 Agent 实际读入/宿主 prompt cache。

当前索引标记每个主题唯一来源，`17-document-governance.md` 在 main 的 PR #163 未合并，因此本表描述的文档规则候选不属于 current main。Native 19 个待同步文件（入口、manifest 和 17 references）共 130,835 B；Cloud 5 个文件共 14,223 B。合计 145,058 B。主入口 Native 2,890 B、Cloud 7,024 B、根 AGENTS 2,873 B。常见 Bug 最小候选集合是 Native 主入口 + AGENTS + task-routing（3,178 B），PR/质量场景额外读 git-and-quality；不等于宿主实际 token 输入。没有 Token 遥测与同任务对照，不能宣称减少了某百分比。

## 后续动作

1. PR #163 需要修复/澄清 patch version failure 并获得通过的最新 head CI，完成 Review 后再合并。未合并前不从该 PR 搬内容。
2. 本 PR 增加规则优先级、上下文压缩恢复、Native/Cloud 责任链接、共享写入边界和明确的自动加载未知状态描述。
3. 对两个 Skill 的全部入口和路径运行 Markdown 链接、规则索引、sync、wheel、plugin/zip 一致性校验。验证七类加载模拟只靠仓库引用解析。
4. 独立评审本 PR。最终版本以当前 head CI 和实际 PR 状态报告。
