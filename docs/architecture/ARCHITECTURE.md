# MAEF Core 架构与系统边界（v0.1.0）

## 架构

- `Project Adapter`：项目只读审计、初始化、候选适配及版本锁定；旧版 UIM YAML 不自动修改。
- `Knowledge Manager`：会话捕获、来源、去重、提案、审批、正式发布。文件为共享资产，SQLite 为索引/事件状态。
- `Task State Engine`：强制状态机、revision、lease 和 fencing；与 UIM 的静态 `engineering/tasks/` 分离。
- `Event/Outbox`：在 SQLite 事务里同时保存状态变化及待投递事件；本版本不提供外部投递器。
- `Context Builder`：按需构建受长度限制的交接上下文，不无条件加载整个仓库。
- `Feedback Loop`：UIM 的真实缺陷记录进入 MAEF 需求池，经改进/回归/版本冻结再升级 UIM。

## 权威数据与状态所有权

| 数据 | 权威位置 | 当前实现 | 约束 |
|---|---|---|---|
| 已批准规范与代码 | UIM Git | 不编辑 | 必须遵守审批与基线 |
| 知识原文及来源 | UIM Git knowledge/ | capture 实现 | 幂等及一致性待增强 |
| 动态任务状态与租约 | UIM .maef/runtime SQLite | 已实现基础版 | 禁止将活动 DB 提交 Git |
| 框架源码与模板 | MAEF Git | 已实现基础版 | 通过 commit lock 升级 |
| MAEF 改进提案 | MAEF management/feedback | 已实现入口 | 不得自动批准 |
| ChatGPT/Codex 会话 | 产品本身 | 不可自动读取 | 用户/授权接口主动归档 |

## 不做的事情

- 不以 MAEF 替代 UIM 正式技术规范或产品测试执行器。
- 不在后台抓取聊天消息，不自动强行访问本地文件。
- 不在未经批准时运行候选 UIM 任务、冻结 SPEC 或宣布 M0 完成。
- 不把 Codex `approval_policy=never` 当作人的工程批准。

## 最终一致性风险

SQLite 状态和 Git 文件不是同一数据库，当前代码先写文件再写索引，或发布文件后记录事件。若进程中断，可能存在不一致；需 `knowledge reconcile` 发现问题，并在下一版本引入幂等写入、状态机意图日志与修复机制。**本版本不宣称跨系统原子提交。**
