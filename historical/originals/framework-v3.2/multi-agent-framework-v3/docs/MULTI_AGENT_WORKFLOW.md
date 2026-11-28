# 多智能体研发流程

Orchestrator（仅调度） → Requirements → Architect → Developer → Build → Tester → Reviewer → Integration。

Platform Driver 是按需专家，不代表所有项目必须运行。Bugfix 采用简化流程。审查、集成失败根据根因退回对应 Agent；两次重复失败触发根因复核与人工确认。需要工程判断、需求变更、部署/硬件修改必须人工批准。

## 并发与隔离

每项 Task 定义 write_scope。同一工作区内不同子 Agent 并不自动拥有文件系统隔离。交叉写范围应串行处理或使用独立 Git worktree。集成 Agent 只在通过测试和审查后合并工作。

## 证据字段

`timestamp, project_id, task_id, agent, phase, action, files_changed, command, exit_code, result, evidence, next_action`。日志记录事实和可复现证据，不存储模型私有推理。
