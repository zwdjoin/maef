# MAEF 项目 Agent 约束

## 2026-12-01 当前有效：实际项目应用优先

用户已明确调整策略：停止非必要历史恢复、全量能力审计、新架构和通用治理扩展；保留现有成果与候选状态。未完成PR只修实际使用阻断，不扩范围。以原生多Agent Skill、任务分工、worktree、自动测试、工作日志和进度恢复支撑UIM；87项全能力、生产治理和完整自主闭环不是MVP前置。

固定试用运行版本：maef-core 0.1.0，Git db21bb9dba19f602908c9c6dd04ec6fe302a1a99（PR13合并，Python/Docs CI成功）。包版本号不足以辨别版本，必须同时记录SHA。最小使用与限制见docs/workflows/UIM_MVP_USAGE.md。当前文档变更不要求消费项目升级或改规则；旧候选计划不自动排入执行队列。

后续仅由UIM真实阻断驱动框架修改。低风险改动只读本节、当前任务及直接契约，保留一份准确SHA/命令/退出码/短交接；按风险使用专项测试与适量独评，不重复全量审计/多份报告。安全、公共接口、审批和阶段放行继续遵守有效规则。已有“开发前全量历史核对”要求收敛为首次或出现来源/复用疑问时定向核对，不反复加载历史全量上下文。

下一步：在UIM有效授权内选一项产品任务/证据核对任务，按本使用说明开始；若被项目规则阻断，只列具体决策并继续独立获准工作。框架不再主动新增研发批次。本轮未修改UIM；UIM PR6/PR1仍OPEN，MAEF当前无未完成实现PR（查询时点）。


- 默认简体中文；代码标识符及 API 保留原样。
- 先读取 README、当前任务及适用的 docs 契约，严禁凭聊天记忆覆盖已批准基线。
- 小任务 Simple 单 Agent；较大任务 Standard；跨会话、高风险及多模块任务 Strict，按需委派，不机械创建所有角色。
- Codex 原生子 Agent 优先。不要为子 Agent 自建 `codex exec` 循环、私有模型路由或自动化消息服务。
- ChatGPT 讨论内容先进入知识 inbox；未获明确批准，不得将 proposed 变成 approved。
- UIM 当前 M0 未通过；SPEC-001 D1-D9 仅总体设计方向已确认，SPEC-002 仍需恢复；不得降低验收门禁。
- 修改代码前检查 Git 状态、范围和权限；不得覆盖其他 Agent 的未提交修改。
- 任何声称测试成功的结论必须有真实运行命令与证据。
- 任务结束写明修改摘要、测试结果、未验证项以及下一位 Agent 读取位置。
- 角色、权限和工作流见 `.agents/`；本文件尽量保持简洁以减少 Token 开销。

## MAEF 正式接管后的协作约定

- MAEF 与 UIM 使用独立 Git 仓库；框架只保存通用能力、模板及带来源的反馈，项目业务数据留在消费项目。
- 每次恢复先读本文件、CONTEXT.md、PROJECT_STATUS.md、HANDOVER.md，再执行 Git 状态检查，按任务读取契约与证据。
- ChatGPT 负责需求、架构、技术决策和评审；Codex 负责开发、测试、问题分析与交付。讨论或代码提交不自动构成正式基线批准。
- 重要成果完成后必须更新 PROJECT_STATUS.md、HANDOVER.md；记录命令、退出码、证据、未验证项和下一步，并使用清晰中文提交说明。
- 需求、研究、验证、ADR、任务、质量和版本记录入口见 management/README.md；候选事项必须保留待评审状态。
- 开发前核对 docs/verification/HISTORICAL_ASSETS.md；不得将 Core v0.1.0 等同于历史 P1/P2/P2.5 或原生 Skill，不未经评审替换架构。
- 不提交 Bundle、运行数据库、虚拟环境或凭据；保留原始历史与正式标签，禁止强推或自动合并无关历史。

## 2026-11-29 用户重申：原生能力与经验复用优先

- MAEF目标是尽量使用Codex原生多Agent自动协作，在已授权规则下完成大型系统开发；主要职责是把开发中遇到的问题解决方案沉淀为可复用方法。
- 优先开发前Skill/项目规则、原生分工、实际验证和经验反馈；按实际收益使用原生子Agent，不机械配置角色数。
- 优先复用historical/originals/native-skill-v2.1资料；维护技能位于skills/maef-native-development/SKILL.md。本条不代表已安装或宿主加载成功。
- 调度器、数据库、Bridge或模型路由不作为默认新增目标。只有原生能力缺口明确且获授权时才增加必要工具；消费项目既有强制执行规则仍需受控变更。
- 设计方向不自动批准DEVLOOP分项ADR、签名信任、自动合并、消费项目产品范围或对外发布。来源/边界见docs/decisions/NATIVE-FIRST-001.md。

## 框架与Skill同步维护

- 用户要求保留MAEF原有能力，并将维护Skill作为框架组成部分一同更新。核心接口、参考Schema、历史原件及现有CLI不得因Skill路线被静默删改。
- 改动src/maef、相关docs/contracts、pyproject或维护Skill时，复核其说明和边界，补必要回归，然后显式刷新skills/maef-native-development/sync.json并说明本次复核内容。默认CI只检查，不自动刷新。
- 运行python scripts/verify_skill_sync.py；交付wheel时增加--wheel检查，保证包中完整Skill与源码一致。摘要同步不替代语义评审或审批。
- canonical Skill仅维护skills/下的一份，安装包随框架包含同版资料；不自动覆盖全局/消费项目Skill副本，不把文件交付当宿主已加载。

## 主Agent的原生协作进度约定

- 多Agent或跨会话任务复用现有任务与交接，明确变更ID→任务ID→测试ID→实现SHA→证据与下一步；选用进度账本时使用maef progress记录并注明revision。
- 主Agent单点维护协调记录，在需求/分工变化、测试结束、提交、阻塞及交接时更新；子Agent提供实际证据，不争写状态文件。
- 失败测试保留，复跑新ID；未提交或旧SHA结果不算当前完成。新会话先核对Git并运行只读recover，过期证据/代码变化先复核。
- 本账本不替代数据库正式状态，不认证授权或验收，不建立新的scheduler/runner；具体字段和边界见docs/contracts/PROJECT_PROGRESS.md。
