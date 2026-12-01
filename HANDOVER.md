# MAEF 当前交接检查点

## 本轮：框架与消费项目解耦

- 工作分支：`feature/generic-framework-boundary`。
- 工作目录：`/workspace/maef`。
- 目标：清除活跃核心代码和默认入口中的项目专属假设；隔离已有案例资料；保留旧 sidecar 部署锁兼容；验证多个任意名称项目可独立使用同一 MAEF 版本。
- 授权来源：用户本轮“MAEF 通用框架与具体项目解耦”请求。仅修改 MAEF 仓库，不修改消费项目仓库。
- 当前状态：核心集成提案已改为通用项目名生成；部署 sidecar 新记录采用通用引用清单，兼容旧版引用集合；项目案例模板和工作流文档已移至 `examples/consumers/uim/`。集成记录与部署锁已分离，新旧路径兼容逻辑已覆盖。
- 验证结果：完整 pytest 为 203 passed、38 subtests passed；集成/部署针对性用例 57 passed。另用临时 `orbit-ledger` Git 项目实际执行初始化、集成、sidecar 部署与部署审计，结果 CLEAN；未依赖其他消费项目仓库。Skill 同步检查与 `git diff --check` 通过。
- Git：变更尚未提交、推送或创建 PR；结束前须重新检查是否有重要成果未推送。
- 正式验收：尚未完成；MAEF 本地验证不代表消费项目兼容性或产品验收。

## 恢复方式

先检查当前分支、工作区及 Worktree，再阅读本交接和 `PROJECT_STATUS.md`。运行针对性测试及完整现有测试；确认默认入口与活跃核心代码没有具体消费项目假设。遵守 MAEF Git 协作规则推进 PR 和集成。
