# MAEF 项目上下文

愿景：通过可持久、可追溯的工程知识和受控执行状态，支持人类、ChatGPT 与 Codex 跨会话持续开发软件，并可复用于多个项目。

- 工程：`/Users/zwd/work/project/maef`；远程：`git@github.com:zwdjoin/maef.git`；主分支 main。
- 原始交付 Core v0.1.0：基础可运行原型，非生产批准；原始提交 `09c9c8f0e6d973214b873b6fb6feea8b519e6bad` 与附注标签 v0.1.0 不移动。
- UIM 为首个验证项目，使用独立仓库；业务规范、代码、数据库及验收状态不迁入 MAEF。本次仅只读核对历史报告和适配资产，未改动 UIM。
- ChatGPT 负责需求、架构、技术决策和评审；Codex 负责开发、测试、问题分析与工程交付。批准须有真实来源，不因提交或接管而授予生产基线批准。
- 讨论先归档为候选，需求/架构变更经评审批准；禁止依赖聊天记忆恢复正式状态。
- 历史 P2.5 和原生 Skill 已找到，但尚未迁入当前仓库；先复用评估，再决定迁移方案。版本号不代表已证明的演进关系。

权威入口：README.md、AGENTS.md、PROJECT_STATUS.md、HANDOVER.md、docs/architecture/ARCHITECTURE.md、docs/contracts/CONTRACTS.md、management/README.md。

当前最高优先级：HIST-002，先以attach六包恢复代码/契约/配置/测试/文档的完整来源，不以Core v0.1.0缺失推断历史没有实现。v3.2/v3.3、policy starter与P2.5/Native并列对账，先原件恢复与基线，再复用/适配/修复；EVID-04与P0新增实现后置。见docs/research/HIST-002-历史成果补全对账.md。
