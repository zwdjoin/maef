# MAEF 仓库约束

本文件只维护 MAEF 仓库专属边界、授权与集成约定。通用协作流程以 [MAEF Native Development Skill](skills/maef-native-development/SKILL.md) 为入口，详细规则按 [规则来源索引](skills/maef-native-development/references/00-rule-sources.md) 按需读取；不要在本文件复制通用工作流。

- MAEF 是独立通用框架；核心和默认模板不得包含消费项目的业务需求、路径、状态、审批或验收。消费项目自行维护这些项目数据，MAEF 只提炼经验证的通用解法。
- 保护现有修改与其他 Agent 成果；本仓库 `main` 是集成主线，使用短期功能分支，不强推、不覆盖历史、不擅删未合并成果。
- MAEF 工具和测试通过不代表任何消费项目的产品验收、发布或授权。

## 文件与协作

- 先查[管理索引](management/README.md)与同用途文件，代码和测试沿用现有模块。按[文件治理](skills/maef-native-development/references/02-project-organization.md)局部更新；文档创建、合并、拆分和归档还须遵守[文档治理](skills/maef-native-development/references/17-document-governance.md)。保留来源、决策与证据，不随意增设一级目录。
- 产品行为归原需求，执行归原任务。并行写集互斥，共享索引和摘要由主 Agent 集成。恢复先读 [当前阶段](PROJECT_STATUS.md) 与 [当前交接](HANDOVER.md) 的首节。

## MAEF 项目持续合并授权（2026-12-04）

- 对 MAEF 自身仓库，已获实施授权且没有扩大需求或架构范围的普通研发 PR，在最新 head 的必需 CI 通过、适用的独立技术评审无阻断、会话意见已解决且仓库保护允许时，可由 Codex 自主合并。
- 此授权不允许扩大范围、降低门禁、豁免新增回归、伪造评审/证据或修改保护规则；新的需求/架构批准、高风险权限变更、发布和数据库迁移仍需单独授权。
- 此授权只适用于 MAEF 仓库，不写入通用 Skill 或消费项目授权；以每次操作时的最新 PR head、CI、评审、仓库规则及用户撤销为准。

## MAEF 仓库 Git 合并约定（2026-12-05）

- MAEF 自身所有 PR 使用 GitHub `Merge Commit`，不使用 Squash 或 Rebase；消费项目不继承此约定。
- 合并前核对 PR 当前 head、目标 `main`、必需 CI、独立评审及仓库保护。合并后核对合并提交有两个父提交，并验证 PR 原始 head 是 `main` 的祖先；失败时不得以内容相同或 PR 显示已合并代替历史保留证据。

## MAEF 规则与 Skill 使用（强制）

必须读取并遵守本文件及适用权威规则。显式激活取决于宿主能力，激活 UNKNOWN 本身不阻断工作。缺失强制规则时仅暂停依赖项，无依赖且已授权的工作可继续。按[激活契约](skills/maef-native-development/references/01-skill-activation.md)分别核实安装、发现、激活、读取与加载。读取不授予权限。
