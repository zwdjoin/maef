# MAEF 项目 Agent 约束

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
