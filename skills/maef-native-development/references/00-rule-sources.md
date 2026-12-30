# MAEF 规则分类、唯一来源与宿主加载边界

本页是规则索引，不重复维护具体规则。用途类别用于找到与当前任务相关的权威规则；约束等级说明执行强度。用途类别本身不决定规则强度，也不要求每项任务加载所有类别。

同一目录内编号表示查找优先级，按任务选读。00–02 用于定位规则、核实来源与文件归属，03–05 覆盖需求、质量与恢复，06–12 提供执行与专项流程，13–17 供沟通、经验、维护、提示词和文档治理选用。编号不改变规则效力。旧项目沿用原版本 Skill 入口；升级时按主题映射硬编码路径，先核实项目自有改动，禁止混用两版分发文件。

## 按用途查找

| 用途类别 | 规则主题及唯一权威来源 | 加载边界 |
| --- | --- | --- |
| 核心研发原则 | 本 Skill 的[基本边界](../SKILL.md#基本边界)与[不可省略的底线](../SKILL.md#不可省略的底线)；MAEF 仓库专属边界仅由根目录 `AGENTS.md` 维护 | 入口保持精简；MAEF 专属授权不传递给消费项目 |
| 项目组织 | [文件归属](02-project-organization.md) | 新建、移动或归档路径时查阅；[提示词](16-task-prompts.md)仅供选用 |
| 文档治理与知识归档 | [文档治理](17-document-governance.md)；路径、代码和目录归属仍由[项目组织](02-project-organization.md)维护 | 合并、拆分、归档、重命名、精简文档或整理知识库时加载；普通编码任务不加载 |
| 需求与授权 | [需求规则](03-product-requirements.md)；MAEF 仓库专属审批约束仅由 `.agents/policies/00-approval-boundaries.md` 维护 | 按需求状态、授权或审批问题加载；消费项目不继承 MAEF 专属审批策略 |
| 技术设计原则 | `09-design-principles.md`维护通用设计建议；项目契约、ADR 和技术约束仍由消费项目维护 | 仅复杂/高风险设计、架构、公共接口或数据模型变更及设计评审时加载 |
| 开发工作流 | Bug 短路径：`06-task-routing.md`；任务分析与复杂度：`07-development-startup.md`（`.agents/workflows/00-simple-standard-strict.md`仅作入口）；新产品启动：`10-project-bootstrap.md`；Git/PR/CI：`04-git-and-quality.md`；MAEF CLI：`12-maef-tools.md` | 按当前工作流步骤选择所需文件；不默认读取全部流程或工具细节 |
| Cloud 环境操作 | `skills/develop-cloud-environment/SKILL.md`及其 references 只维护 Cloud 工具链、网络和持久化；通用项目授权仍由项目入口和 Native 规则说明 | 仅创建、诊断或维护 Cloud 环境时加载；已有安装不能证明宿主发现/加载 Native Skill |
| Skill 激活与规则可用性 | [Skill 激活与规则读取契约](01-skill-activation.md) | 适用项目规则必须遵守；显式激活动作按宿主能力判断，规则读取、安装、发现、激活和会话加载分别记录 |
| Agent 协作与评审 | `08-agent-contract.md`维护委派和 Reviewer 通用规则；`.agents/roles/*.md`仅维护角色专属职责 | 发生委派或需要独立评审时加载相应规则 |
| 模型选择与动态委派 | `11-model-selection.md`维护通用模型选择、推理级别、动态升级/降级、预算观察和宿主能力边界；项目可提供自己的可选模型偏好配置 | 发生模型选择、子 Agent 创建、复杂度变化或跨模型交接时，与`08-agent-contract.md`一起按需加载；不要求项目使用特定模型，也不保证宿主支持模型覆盖 |
| 测试与验收 | 测试/CI/质量门禁：`04-git-and-quality.md`；正式需求验收：`03-product-requirements.md`；测试记录与证据适用性：`05-progress-recovery.md` | 按问题涉及的测试门禁、产品验收或证据判定选择相关规则；三者状态不能互相推导 |
| 进度记录与恢复 | `05-progress-recovery.md` | 跨会话、记录、测试证据或恢复任务时加载；普通小改动不强制建立完整记录 |
| Git Worktree | [MAEF Worktree Skill](https://github.com/zwdjoin/maef/blob/main/skills/maef-worktree/SKILL.md)；本 Skill 维护一般协作、Git/质量规则 | 需要创建、选择、恢复、集成或清理 Worktree 时加载；Cloud/Desktop 宿主差异按需读取，不把 Skill 当作互斥或权限强制机制 |
| 用户沟通 | `13-user-communication.md` | 需要汇报时加载，不在入口复制全文 |
| 经验知识与框架维护 | 实际问题提炼：`14-project-learning.md`；规则/框架维护：`15-framework-maintenance.md` | 有真实经验沉淀或框架维护任务时按需加载；候选经验不自动成为全局强制规则 |

项目状态与交接以消费项目已有的 `PROJECT_STATUS.md`、`HANDOVER.md` 和权威任务记录为准；PR、CI、评审及合并的实时状态以 GitHub 为准。这些是项目数据来源，不是 MAEF 通用规则的副本。

## 规则优先级

遵循 Skill 入口的[规则优先级](../SKILL.md#规则优先级)。此处等级说明约束强度，不改变冲突顺序。平台权限和沙箱决定能执行什么，授权决定允许做什么；规则文件不得推导额外权限。项目强制门禁适用于本项目，任务专项文件只补充其范围内的做法。建议与经验不能提升为审批或阻断条件。

## 按约束等级理解

- **MUST**：适用范围内必须执行，Agent 不得自行降低。包括适用的宿主/项目约束、安全与授权边界，以及项目明确的强制质量门禁。
- **SHOULD**：默认建议，可根据实际任务、证据和成本调整；不得把建议擅自变成额外审批或质量门槛。
- **APPROVAL**：相关动作须先由适用的项目授权规则确认有效决策及其范围；本标签本身不授予权限。授权不替代宿主权限、沙箱限制、项目正式执行凭据或其他适用质量门禁。

约束等级独立于用途类别；一个用途类别可包含不同等级。无需给每段文字机械加标签。未出现大写标签不代表规则自动降为 SHOULD，应按原文语义、权威来源及项目适用范围执行；不得借分类调整已批准规则的等级。

## 版本与宿主状态

`pyproject.toml`的项目版本是 MAEF 发布版本的源；`src/maef/__init__.py`与 Skill `sync.json`中的版本/文件摘要是受现有校验器检查的同步数据；发行包的`MAEF_VERSION.json`由打包工具生成。不要手工维护第二个版本权威。

仓库`skills/maef-native-development/`是可审查的源副本。用户级目录、项目级目录和插件缓存是分发副本，不是规则作者入口。`verify_skill_sync.py`可读取明确给定的目录并比较整个 Skill 文件树；它不会证明宿主实际使用了哪份内容。

必须分别有宿主证据才能报告 Built、Installed、Registered、Enabled、Discovered 或 Loaded。文件/缓存存在只证明扫描到副本；版本元数据只声明来源；显式读取文件不证明宿主选中它。无法观察的状态标为 UNKNOWN。发现多个同名副本时报告重复入口及差异，但除非观测到宿主同时选择或混合规则，不称为已证实的运行时加载冲突。

本仓库规则无法删除、禁用或覆盖宿主管理的旧缓存。遇到副本冲突时，报告已扫描路径、摘要差异、状态证据和未知项；安装/清理必须使用宿主正式管理流程并按独立授权进行。
