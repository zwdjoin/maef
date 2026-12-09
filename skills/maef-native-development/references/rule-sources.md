# MAEF 规则来源与宿主加载边界

本页维护规则来源的唯一索引。详细内容由下表中的唯一文件维护；其他入口只负责引用和路由，不复制规则全文。

| 内容 | 唯一权威来源 | 其他入口的职责 |
| --- | --- | --- |
| MAEF 仓库专属边界、持续合并授权及 Merge Commit 约定 | 仓库根目录 `AGENTS.md` | Skill 链接到此文件；不把 MAEF 专属授权复制给消费项目 |
| 通用任务分类与普通 Bug 短路径 | `references/task-routing.md` | `SKILL.md` 仅提供任务路由 |
| 需求、状态与授权规则 | `references/requirements.md` | `SKILL.md` 指明何时加载 |
| 新项目/复杂任务的启动与分析 | `references/startup.md`、新产品启动细节 `references/project-bootstrap.md` | 按任务类型加载，不默认加载 |
| 复杂技术设计的通用建议 | `references/design-principles.md` | `SKILL.md` 仅在复杂设计及架构评审时路由；不替代项目契约和验收规则 |
| 进度、证据和跨会话恢复 | `references/progress.md` | `SKILL.md` 仅规定何时需要恢复 |
| PR、分支、评审和 Issue 状态 | `references/git-and-quality.md` | 根 `AGENTS.md` 只保留 MAEF 仓库专属合并约定 |
| MAEF 仓库内额外的可信审批约束 | `.agents/policies/approval.md` | 仅适用于 MAEF 仓库；消费项目不继承，需求状态定义仍由 `requirements.md` 负责 |
| Simple/Standard/Strict 复杂度选择 | `references/startup.md` | `.agents/workflows/simple-standard-strict.md` 只提供该权威规则的入口，不维护第二份定义 |
| 子 Agent 委派与 Reviewer 工作边界 | `references/agent-contract.md` | `.agents/roles/*.md` 仅维护该角色的专属任务输入/输出，不覆盖通用边界 |
| 用户沟通 | `references/communication.md` | 需要向用户汇报时加载；不再在主 Skill 重复全文 |
| MAEF CLI、经验和工具 | `references/maef-tools.md`、`references/learning.md`、`references/maintenance.md` | 仅在使用工具或沉淀经验时加载 |
| 当前项目状态和恢复摘要 | `PROJECT_STATUS.md`、`HANDOVER.md`及项目权威任务记录 | 只读当前标记/本任务关联条目；历史章节是历史证据，不是实时状态 |
| 当前 PR、CI、评审和合并状态 | GitHub Issue、PR、Actions | 项目摘要只保存需要长期恢复的实质上下文；不复制动态状态开新提交 |

## 版本与宿主状态

`pyproject.toml` 的项目版本是 MAEF 发布版本的源；`src/maef/__init__.py` 与 Skill `sync.json` 中的版本/文件摘要是受现有校验器检查的同步数据；发行包的 `MAEF_VERSION.json` 由打包工具生成。不要手工维护第二个版本权威。

仓库 `skills/maef-native-development/` 是可审查的源副本。用户级目录、项目级目录和插件缓存是分发副本，不是规则作者入口。`verify_skill_sync.py` 可读取明确给定的目录并比较整个 Skill 文件树；它不会证明宿主实际使用了哪份内容。

必须分别有宿主证据才能报告 Built、Installed、Registered、Enabled、Discovered 或 Loaded。文件/缓存存在只证明扫描到副本；版本元数据只声明来源；显式读取文件不证明宿主选中它。无法观察的状态标为 UNKNOWN。发现多个同名副本时报告重复入口及差异，但除非观测到宿主同时选择或混合规则，不称为已证实的运行时加载冲突。

本仓库规则无法删除、禁用或覆盖宿主管理的旧缓存。遇到副本冲突时，报告已扫描路径、摘要差异、状态证据和未知项；安装/清理必须使用宿主正式管理流程并按独立授权进行。
