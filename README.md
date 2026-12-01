# MAEF — Multi-Agent Engineering Framework

MAEF 是独立、通用、可复用的 AI 软件研发协作框架，由 Codex 原生多 Agent 协作 Skill 和少量可选的确定性工程工具组成。它不属于任何消费项目。项目需求、架构、代码、授权和正式验收由项目自身维护。

MAEF 的目标是帮助交付可运行、可测试、可验证的产品功能。先用自然语言开始开发，只在实际需要时调用框架工具；不要求先补齐全套需求文档或建立任务数据库。

## 快速开始

### 首次启用 MAEF

1. 获取本仓库或 MAEF 发布包。
2. 将 `skills/maef-native-development/` 目录安装或复制到 Codex 能发现的 Skill 目录。对支持该目录布局的 Codex CLI，个人范围可运行：

   ```bash
   mkdir -p ~/.agents/skills
   cp -R /path/to/maef/skills/maef-native-development ~/.agents/skills/
   ```

   项目范围可复制到项目的 `.agents/skills/`。保持 `SKILL.md` 及其 `references/`、`agents/` 子目录结构。
3. 开始新的 Codex 会话，确认宿主已发现并加载 Skill。文件存在只代表 Skill 文件已安装；宿主发现与当前会话实际加载需要分别确认。

Codex 的 Skill 发现方式可能随宿主版本和产品形态变化。本仓库附带 Skill，不会自动将其安装到用户配置，也不能仅凭文件存在证明当前会话已加载。若 Codex 提供 Skill 列表或管理界面，可在那里检查；否则按目标版本文档确认发现目录，并在新会话中显式调用 `$maef-native-development` 或询问 Agent 是否可用。MAEF CLI 不是启用 Skill 的前置条件。

**Skill 已在个人范围启用后，后续项目不必重复安装。** 在新项目目录打开 Codex，直接描述目标即可。

### 新项目

在项目目录打开 Codex，用自然语言说明产品目标，例如：

> 使用 MAEF 协作规则开发这个项目。先了解现有文件和约束，再实现一个可运行的最小版本：用户可以创建待办事项、标记完成并保存到本地。完成后运行必要测试，简要说明结果和下一步。

Agent 会遵守项目已有规则，按需拆分工作、测试和恢复；由项目实际需要决定是否补充文档或调用工具。无需先执行 `project init`、`project integrate`，也无需创建任务数据库。

### 已有项目

在项目目录打开 Codex。让 Agent 先读取现有 `AGENTS.md`、README 和当前任务相关说明，再直接描述要实现的功能。MAEF 不覆盖项目规则，也不要求先部署模板。

如果需要查看现有 MAEF 兼容性信息，可运行只读检查：

```bash
maef project audit --path /path/to/project
```

需要为已有项目部署协作资料时，可先生成 `project-sidecar` 预览，再审阅并显式应用；这不是接入前置步骤，部署器不会覆盖冲突的项目文件。详见[部署契约](docs/contracts/PROJECT_DEPLOYMENT.md)。

### 恢复之前的工作

在项目目录重新打开 Codex，说明“请从已有工作继续，不要重复实现”。若已安装 MAEF CLI，可让 Agent 执行只读恢复：

```bash
maef progress recover --project /path/to/project
```

恢复会检查当前仓库、分支、Worktree、本地提交、远程跟踪信息和交接线索；缓存远程信息不等于实时远程状态。需要查询 GitHub PR 时，且当前有权限和网络连接，再显式加 `--remote`。没有 CLI 时，Agent 仍可通过 Git 与项目交接记录恢复工作。

## 可选能力

### MAEF CLI

Python 3.11+ CLI 提供项目检查、只读恢复、进度账本、任务状态和部署等确定性工具。只使用 Skill 与 Codex 原生协作时不需要安装它。需要 CLI 时，从 MAEF 仓库安装：

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e /path/to/maef
maef --help
```

`project init` 仅在项目确实要使用 MAEF 项目记录时执行；它会创建 `.maef/` 记录目录和知识子目录。`project integrate` 用于已有项目的兼容性评估及候选提案，不是新项目必经步骤。`project deploy` 按需部署协作资料，默认只生成计划，应用时需要显式 `--apply`。`progress recover` 仅在需要恢复已有工作时调用；它只读，不初始化数据库或修改项目状态。

`project init --mode simple|standard|strict` 当前只把所选名称记录为项目元数据，三种取值不会切换 CLI 功能、数据库、审批或质量门禁。可将 `standard` 作为团队协作描述的默认标签；实际要求仍由消费项目规则及任务风险决定。省略 `--mode` 时默认为 `standard`。

## 使用方式

- **轻量使用**：MAEF Skill、Codex 原生 Agent、Git 和项目已有规则。
- **标准使用（推荐）**：轻量能力，加上按需的 Git Worktree、MAEF 只读恢复工具、最小进度交接，以及项目现有测试、PR 和 CI。
- **严格使用**：仅当项目自身确有要求时，在标准方式上使用任务状态、租约、契约、审批等机制；保留项目已有强制门禁。

以上是使用组合建议，不代表 MAEF 会自动配置或强制启用所有能力。MAEF Skill 指导协作；多 Agent 调度由 Codex 宿主提供；CLI、项目规则、测试及仓库设置的状态分别核实。

## 参考

- [原生协作 Skill](skills/maef-native-development/SKILL.md)
- [Skill 同步契约](docs/contracts/SKILL_SYNC.md)
- [项目进度与恢复契约](docs/contracts/PROJECT_PROGRESS.md)
- [项目部署契约](docs/contracts/PROJECT_DEPLOYMENT.md)
- [架构与项目边界](docs/architecture/ARCHITECTURE.md)
- [可选消费项目案例资料](examples/consumers/README.md)

## 开发和测试 MAEF

```bash
python -m unittest discover -s tests -v
```

MAEF 自身测试使用临时项目夹具，不要求任何消费项目仓库存在。消费项目功能、验收和发布仍由对应项目独立管理。
