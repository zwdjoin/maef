# V3.1 变更摘要

- 任务 JSON 记录及阶段状态机：NEW、READY、DESIGNED、IMPLEMENTED、VERIFIED、REVIEWED、MERGED、ACCEPTED；BLOCKED、WAITING_APPROVAL、REWORK_REQUIRED。
- 固定步骤的角色与证据要求；主 Orchestrator 禁止工程命令和 Gate 自我认证。
- 工程命令运行捕获：时间、代理角色、命令参数、退出码、STDOUT/STDERR、报告路径，事件 JSONL 文件。
- Git worktree 按任务独立分支、要求主工作树干净、变更文件范围检查，禁止自动合并。
- GitHub Actions 结构门禁、受管理文件哈希验证，运行项目配置的构建与测试命令。
- L1/L2/L3 策略分类，KPI 14天返工、30天回归、需求偏离率及交付时长 p50/p90。

## 当前有意保留的边界

1. 不直接控制 Codex Desktop 内部的自动委派；Agent 按项目 AGENTS.md 指令调用 CLI。
2. `--approval` 是自报告字段；正式项目靠代码审查和受保护环境的人工审批来防伪。
3. `write_scope` 基于 Git diff 检查已提交文件，而非 OS 级写入限制。
4. 项目初始化模板默认 `build/test` 未配置时 CI SKIP，真实项目必须填入适用的命令。
5. 构建和测试结果尚未与每个 task 的具体证据完全自动关联，工程师或 Agent 需要提供对应 evidence 文件。
6. 质量指标对需要观察期的数据延后纳入分母，以防将尚未观察到的问题算作零缺陷。
7. GitHub Actions 不等于分支保护：仓库管理员需要将检查设为 required status check 并限制直接推送。
