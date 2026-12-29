# MAEF 文档导航

本目录按文档职责组织。**当前产品事实、需求、设计决策、实施记录和验收证据必须分开维护**；导航只提供入口，不复制权威内容。

## 当前权威资料

| 主题 | 权威入口 | 用途 |
|---|---|---|
| 愿景、产品边界与总体架构 | [架构与项目边界](architecture/ARCHITECTURE.md) | MAEF 做什么、不做什么，以及与消费项目的职责边界 |
| 产品需求 | [需求索引](requirements/README.md) | MAEF 自身正式需求；通用记录规则见 Native Skill |
| 架构决策 | [ADR 索引](decisions/README.md) | 已批准、候选及被替代的技术决策 |
| 技术契约 | [contracts/](contracts/) | 工具、状态、部署、同步和证据的可验证接口约定 |
| 当前专项报告 | [reports/](reports/) | 有明确问题、结论和后续动作的专项分析/实施报告 |
| 验收结论 | [verification/](verification/) | 验收范围、判据、结果和限制；原始证据按其索引定位 |
| 可复用模板 | [templates/](templates/) | 人工选择使用的项目/会话模板 |

## 历史与研究资料

| 位置 | 内容 | 使用方式 |
|---|---|---|
| [research/](research/) | 历史技术研究、审计和候选方案 | 仅在追溯相关问题或决策来源时读取 |
| [restoration/](restoration/) | 历史代码恢复、来源映射和能力对账 | 仅在历史恢复或资产核验时读取 |
| [reports/](reports/) 与 [verification/](verification/) | 包含已结束版本和阶段的历史记录 | 以文档中的基线、日期和状态为准，不作为当前状态 |
| [vision/](vision/) | 旧愿景路径兼容入口 | 当前权威内容已合并至 architecture |
| [roadmap/](roadmap/) | 问题驱动维护原则及历史规划 | 不将旧候选路线视为已批准承诺 |

历史资料不因不再是当前入口而失去追溯价值。不要为减少文件数量删除原始日志、证据、哈希清单、历史决策或发布依据。

## 按任务读取

- 新会话/产品方向：先读仓库根 README.md、PROJECT_STATUS.md、HANDOVER.md，再读本索引及相关权威文件。
- 需求分析/变更：读目标需求和 [需求规则](../skills/maef-native-development/references/03-product-requirements.md)。
- 架构/接口变更：读相关 ADR、契约和 architecture/ARCHITECTURE.md。
- 实施/问题调查：读对应报告，不要加载整个 reports 目录。
- 验收/审计：读对应验收记录和它引用的原始证据。
- 文档整理、合并、归档：先读 [文档治理](../skills/maef-native-development/references/17-document-governance.md) 和 [项目组织](../skills/maef-native-development/references/02-project-organization.md)。

## 文档状态判断

- 文档内明确的状态、日期、版本和 Git 基线优先于文件所在目录。
- 当前权威文档用于维护现行规则/产品事实；报告描述特定时间范围的工作；验收记录只对其明确范围和证据负责；历史文档不得自动转化为当前授权或承诺。
- GitHub PR、CI、Issue 和发布的动态状态以对应平台实时数据为准，文档中的快照只作历史证据。
