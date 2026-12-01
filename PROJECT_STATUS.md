# MAEF 项目状态

## 当前目标

维护独立通用的多 Agent 研发协作 Skill 和少量确定性工程工具。只根据实际问题改进框架，不将消费项目特定事项作为 MAEF 的强制前置或发布条件。

## 当前基线

- 源码与版本状态以当前仓库 Git 分支、提交及工作区为准；包版本号不唯一标识源码。
- 本轮框架与消费项目解耦已实现并完成本地验证；工作分支与交付状态见 `HANDOVER.md`。
- MAEF 的功能验证不等于任何消费项目的兼容性验收、产品验收或正式发布。

## 入口

- 通用协作与恢复：[MAEF 原生协作 Skill](skills/maef-native-development/SKILL.md)
- 项目边界：[CONTEXT.md](CONTEXT.md)、[架构说明](docs/architecture/ARCHITECTURE.md)
- 进度与恢复接口：[PROJECT_PROGRESS 契约](docs/contracts/PROJECT_PROGRESS.md)
- 部署与升级：[PROJECT_DEPLOYMENT 契约](docs/contracts/PROJECT_DEPLOYMENT.md)
- 可选消费项目案例：[examples/consumers/README.md](examples/consumers/README.md)
