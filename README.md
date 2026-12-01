# MAEF — Multi-Agent Engineering Framework

MAEF 是独立、通用、可复用的 AI 软件研发协作框架，由 Codex 原生多 Agent 协作 Skill 和少量确定性工程工具组成。MAEF 不属于任何消费项目，也不依赖特定项目仓库、业务规则或开发状态。消费项目可以采用 MAEF；项目需求、架构、代码、授权、任务和正式验收由项目自身维护。

MAEF 优先支持可运行、可测试、可验证的产品开发。框架能力只在解决真实研发问题时演进；项目特有问题留在项目内，具备复用价值的解决方案才进入 MAEF。安装包附带 Skill 不代表宿主已自动加载它。

## 安装

需要 Python 3.11 或更新版本：

```bash
python3.11 -m venv .venv
source .venv/bin/activate
pip install -e .
maef --help
```

## 将 MAEF 用于任意项目

以下示例中，`PROJECT_DIR` 是现有项目目录，`PROJECT_NAME` 是任意项目名：

```bash
PROJECT_DIR="/path/to/your-project"
PROJECT_NAME="sample-product"

maef project init --path "$PROJECT_DIR" --name "$PROJECT_NAME" --mode standard
maef project audit --path "$PROJECT_DIR"
maef project integrate --path "$PROJECT_DIR" --framework-repo "/path/to/maef"
maef project integrate --path "$PROJECT_DIR" --framework-repo "/path/to/maef" --apply
```

集成预览只报告将创建的候选文件。显式 `--apply` 会在 `.maef/` 下创建独立集成记录、通用适配映射和按项目名命名的集成提案；此记录与部署器使用的 `.maef/framework.lock.json` 分开，支持同一项目继续部署协作资料。不会改写项目已有规范、任务、授权、验收或工程配置。检测到同名资产时停止，不覆盖。提案不会被视为项目批准或正式验收。

部署协作资料可选择 `single-agent`、`codex-collaboration` 或既有项目的 `project-sidecar` profile。默认先生成计划，审阅后显式应用：

```bash
maef project deploy --path "$PROJECT_DIR" --profile project-sidecar > /tmp/maef-plan.json
maef project deploy --path "$PROJECT_DIR" --apply --plan-file /tmp/maef-plan.json
maef project deployment-audit --path "$PROJECT_DIR"
```

部署和恢复命令只管理其明确声明的 MAEF 文件；项目已有文件视为项目自有资料。旧版 sidecar 锁继续受支持。完整限制见[项目部署契约](docs/contracts/PROJECT_DEPLOYMENT.md)。

## 开发协作与恢复

使用 MAEF Skill 前，先遵守消费项目自身的 AGENTS、任务、授权和质量要求。按需读取最新交接与直接契约；恢复时核对分支、Worktree、本地提交、远程同步、主线集成和正式验收状态。推送不会扩大授权，也不等于合并或验收。

`maef progress` 提供项目本地进度记录和只读恢复入口；部署工具提供交接模板。它们不会自动批准任务、修改项目状态、推送或合并代码。

通用入口：

- [原生协作 Skill](skills/maef-native-development/SKILL.md)
- [架构与项目边界](docs/architecture/ARCHITECTURE.md)
- [项目进度与恢复契约](docs/contracts/PROJECT_PROGRESS.md)
- [部署契约](docs/contracts/PROJECT_DEPLOYMENT.md)
- [可选消费项目案例资料](examples/consumers/README.md)

## 测试

```bash
python -m unittest discover -s tests -v
```

MAEF 自身测试使用临时项目夹具，不要求任何消费项目仓库存在。具体消费项目的集成和正式验收须在该项目自己的仓库中独立完成。
