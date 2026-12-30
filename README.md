# MAEF — Multi-Agent Engineering Framework

MAEF 是独立、通用、可复用的 AI 软件研发协作框架，由 Codex 原生多 Agent 协作 Skill 和少量可选的确定性工程工具组成。它不属于任何消费项目。项目需求、架构、代码、授权和正式验收由项目自身维护。

MAEF 的目标是帮助交付可运行、可测试、可验证的产品功能。先用自然语言开始开发，只在实际需要时调用框架工具；不要求先补齐全套需求文档或建立任务数据库。

开发版本以 [pyproject.toml](pyproject.toml) 为准，最新正式版本为 `v0.5.0`。MAEF 0.5.0 的 Wheel、Native Skill ZIP、Plugin ZIP、SHA-256 和验收边界见 [MAEF 0.5.0 发布记录](historical/releases/0.5.0/MAEF_RELEASE_050.md)及 [GitHub Release](https://github.com/zwdjoin/maef/releases/tag/v0.5.0)。0.4.0 资产见 [MAEF 0.4.0 Release](https://github.com/zwdjoin/maef/releases/tag/v0.4.0)。隔离升级和回滚步骤见 [0.5.0 Upgrade Guide](historical/releases/0.5.0/UPGRADE_GUIDE_050.md)。

## 仓库导航

使用框架从下方快速开始。参与维护先看[当前阶段](PROJECT_STATUS.md)、[交接](HANDOVER.md)和[工程索引](management/README.md)；查找项目文档从[文档导航](docs/README.md)进入。产品代码与部署源在 `src/`，测试在 `tests/`，维护工具在 `scripts/`。旧发行、G7 专题与过去的交接按[历史索引](historical/README.md)查找。

## 快速开始

- 按[任务提示词](skills/maef-native-development/references/16-task-prompts.md)选一句开始。已有项目可继续用 [Codex 接管模板](docs/templates/CODEX_START_PROMPT.md)或 [ChatGPT 项目指令](docs/templates/CHATGPT_PROJECT_INSTRUCTIONS.md)。
- 新建或整理文件时查[项目组织](skills/maef-native-development/references/02-project-organization.md)。MAEF 自身路径、模板归属与历史资料见[管理索引](management/README.md)。

### 首次启用 MAEF

从 MAEF 仓库生成 Codex Plugin、原生协作 Skill ZIP，以及独立的 Cloud 环境和 Worktree Skill ZIP。仓库中的 Skill 是源文件。项目链接和安装目录只证明文件可达；宿主发现、会话激活和实际加载需要目标宿主证据。打包会检查三个 Skill 的来源和同步记录；输出版本包含 MAEF 版本、Git 提交和各自 `sync.json` 摘要：

```bash
python scripts/package_skill_plugin.py --output-dir /tmp/maef-plugin-build
```

输出包括 `maef-plugin.zip`（保留原有 MAEF Native Development Plugin）、`develop-cloud-environment-skill.zip` 和 `maef-worktree-skill.zip`（分别独立安装/上传）。Cloud 与 Worktree Skill 不会被悄悄设为 Plugin onboarding Skill，也不会改变现有插件入口。

在 Codex CLI 中，在当前用户配置安装一次：

```bash
codex plugin marketplace add /tmp/maef-plugin-build
codex plugin add maef@maef
codex plugin list --json
```

CLI 插件安装只影响当前 Codex 配置目录，在同一配置下可跨项目复用。开始新会话后，检查插件已安装，再显式调用 `$maef-native-development`。已有个人 Skill 副本时，先比较其 `sync.json` 和文件差异；不要同时启用重复版本，也不要直接覆盖有改动的副本。

Worktree 指导可单独安装 `maef-worktree-skill.zip`，并在需要隔离、恢复或集成 Worktree 的任务中显式调用 `$maef-worktree`。Codex 项目发现入口为 `.agents/skills/maef-worktree`；文件存在不证明宿主已发现或加载。

也可在 ChatGPT Work 的 **Plugins → Skills → Add → Upload from computer** 上传 `v0.5.0` Release 提供的 `maef-skill.zip`，再按需分享给工作区。若需要完整的原生 Plugin，可下载 Release 的 `maef-plugin.zip` 并通过 Plugin Creator 保存为个人或工作区私有插件；这会修改账号/工作区配置，需要用户自己发起并确认。该 Plugin ZIP 是公开 Release 资产，但没有发布到公共 Plugin Registry。

如果只需要 Codex CLI 的个人 Skill，也可直接复制唯一目录到 `~/.agents/skills/maef-native-development/`；项目级目录是 `<项目>/.agents/skills/`。新会话中还需分别核实宿主发现和实际加载；文件存在不等同于 Skill 已生效。

在项目目录打开 Codex 后直接描述研发目标即可。Skill 已在个人或工作区启用后，不需要为每个项目复制 MAEF，也不需要先安装 Python CLI。

### 新项目

在项目目录打开 Codex，启用 MAEF Skill，用自然语言描述产品愿景、关键约束和希望何时看到的结果，例如：

> 我想做一个离线可用的个人食谱管理应用，能够按食材搜索并整理收藏。请先根据这个愿景形成最小可行范围、主要场景、关键假设、首个可验证切片和测试方式，只把真正影响产品方向、安全或成本的决定集中问我。然后在当前授权范围内实现一个可运行的首个版本，测试并修复问题，把必要的产品知识和下一步保存在项目现有入口中。

Agent 会把确认内容、派生需求、技术建议和假设分开，按项目复杂度保存最少的产品知识，并根据真实代码和测试结果调整下一步。简单项目不需要一套设计文档；复杂项目再逐步补充领域、架构、需求追溯及验收细节。无需先执行 `project init`、`project integrate`，也无需创建任务数据库。方法细节见[项目启动与产品自主演化](skills/maef-native-development/references/10-project-bootstrap.md)。

### 已有项目

在项目目录打开 Codex。让 Agent 先读取现有 `AGENTS.md`、README 和当前任务相关说明，再直接描述要实现的功能。MAEF 不覆盖项目规则，也不要求先部署模板。

如果需要查看现有 MAEF 兼容性信息，可运行只读检查：

```bash
maef project audit --path /path/to/project
```

需要为已有项目部署协作资料时，可先生成 `project-sidecar` 预览，再审阅并显式应用；这不是接入前置步骤，部署器不会覆盖冲突的项目文件。详见[部署契约](docs/contracts/PROJECT_DEPLOYMENT.md)。

新项目若需要显式启用 MAEF 进度记录，`maef progress init` 默认创建 schema v3 任务级账本；可用 `--schema-version 2` 选择旧格式。初始化不会覆盖已有账本，已有 v1/v2 项目也不会自动迁移。

### 恢复之前的工作

在项目目录重新打开 Codex，说明“请从已有工作继续，不要重复实现”。若已安装 MAEF CLI，可让 Agent 执行只读恢复：

```bash
maef progress recover --project /path/to/project
```

恢复会检查当前仓库、分支、Worktree、本地提交、远程跟踪信息和交接线索；缓存远程信息不等于实时远程状态。需要查询 GitHub PR 时，且当前有权限和网络连接，再显式加 `--remote`。没有 CLI 时，Agent 仍可通过 Git 与项目交接记录恢复工作。

## 宿主支持与同步边界

安装位置和同步范围因产品而异，不能把一台设备上的本地文件当成所有宿主都能使用：

| 环境 | 可用方式 | 多项目与跨设备 |
| --- | --- | --- |
| Codex CLI | 用户级 `~/.agents/skills/`，或用生成的 Plugin 经本地 marketplace 安装 | 同一 CLI 配置可跨项目；本地文件不会自动同步到其他设备 |
| Codex Desktop | 使用支持的 Plugin Directory；本地 marketplace 也可按宿主说明配置 | 账号/工作区 Plugin 是否可用，取决于账户和宿主；本地 marketplace 文件本身不会同步 |
| ChatGPT Work | Skills 页面上传 Skill，或安装可用的私有/工作区 Plugin | 账号/工作区安装可用于多个对话；共享及可用性由套餐和管理员设置决定 |
| Codex Cloud | 仓库内 Skill 可用于 Cloud 任务；也可在支持的任务表面使用已安装 Plugin | Codex Cloud 不会同步本地个人 Skill；本次执行环境也未发现 MAEF。跨项目需使用可用的账号/工作区 Plugin，或配置可复用 Cloud 环境 |

ChatGPT 与 Codex 共用 Plugin Directory，但具体安装、启用和同步仍取决于产品表面、账号套餐及工作区权限。公开 Plugin 发布、工作区分享和 Cloud 环境发布均不由本包自动完成。

宿主能力以官方说明为准：[Codex Skills](https://developers.openai.com/codex/skills)、[Codex Plugins](https://developers.openai.com/plugins/build/plugins)、[ChatGPT Skills](https://help.openai.com/en/articles/20001066-skills-in-chatgpt)、[Codex Cloud 环境](https://learn.chatgpt.com/docs/environments/cloud-environments)。这些说明不代表当前账号已经安装或启用 MAEF。

### 版本核对与更新

源码版本不能只看版本号。在 MAEF 仓库中检查同步摘要和完整提交：

```bash
python scripts/verify_skill_sync.py
git rev-parse HEAD
sha256sum skills/maef-native-development/sync.json
```

需要区分上游、项目副本、已安装文件和本次显式读取的文件时，复用同步脚本：

```bash
python scripts/verify_skill_sync.py --inspect \
  --project-skill /path/to/project/.agents/skills/maef-native-development/SKILL.md \
  --installed-skill /path/to/installed/SKILL.md \
  --explicit-skill /path/to/read-SKILL.md
```

各路径可独立省略。输出报告文件 SHA-256、匹配的 Git 快照和可验证的包来源。宿主发现及本会话加载状态需要宿主提供观察证据，脚本报告 `UNKNOWN`。

只读盘点明确给定目录中的 Skill 副本及发行包，可输出 JSON 或文本；未提供宿主观察时，注册、启用、发现和实际加载状态不会从文件存在推断：

```bash
python scripts/verify_skill_sync.py --distribution-audit \
  --scan-dir ~/.codex/skills \
  --scan-dir ~/.codex/plugins/cache \
  --package /path/to/maef-skill.zip \
  --package /path/to/maef-plugin.zip --format text
```

报告只覆盖指定扫描范围。可读取的注册快照以及宿主明确报告的发现/加载路径可通过 `--registry-file`、`--discovered-path`、`--discovery-evidence`、`--loaded-path` 和 `--loaded-evidence` 提供；缺少证据时保持 `UNKNOWN`。该命令不安装、更新、启用或删除任何宿主文件。

生成目录中的 `provenance.json`、Plugin 的完整版本字符串和 Skill 包内的 `MAEF_VERSION.json` 记录这三项信息。更新前先用 `codex plugin list --json` 找到现有缓存路径，再比较旧、新 Skill 的 `sync.json` 与文件差异。发现用户修改时先保留并人工合并；确认无本地改动后再卸载旧 Plugin、生成新目录并安装。生成器不覆盖已有输出目录。

Codex CLI Plugin 更新示例：

```bash
codex plugin remove maef@maef
codex plugin marketplace remove maef
python scripts/package_skill_plugin.py --output-dir /tmp/maef-plugin-build-next
codex plugin marketplace add /tmp/maef-plugin-build-next
codex plugin add maef@maef
```

更新后开启新会话并确认 Skill 可调用。`codex plugin list` 只证明插件已安装/启用；真实加载仍需在新会话中调用验证。ChatGPT Work 的上传副本和工作区 Plugin 通过相应界面更新，不会因 Python wheel 更新而自动同步。

## 可选能力

### MAEF CLI

Python 3.11+ CLI 提供项目检查、只读恢复、进度账本、任务状态和部署等确定性工具。只使用 Skill 与 Codex 原生协作时不需要安装它。需要 CLI 时，从 MAEF 仓库安装：

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e /path/to/maef
maef --help
```

`project init` 仅在项目确实要使用 MAEF 项目记录时执行；它会创建 `.maef/` 记录目录和可选知识捕获/会话记录目录，不会扫描、导入或取代项目自己的产品知识。项目入口、需求系统、项目 Skill 和源码仍是产品知识的权威来源。`project integrate` 用于已有项目的兼容性评估及候选提案，不是新项目必经步骤。`project deploy` 按需部署协作资料，默认只生成计划，应用时需要显式 `--apply`。`progress recover` 仅在需要恢复已有工作时调用；它只读，不初始化数据库或修改项目状态。

`project init --mode simple|standard|strict` 当前只把所选名称记录为项目元数据，三种取值不会切换 CLI 功能、数据库、审批或质量门禁。可将 `standard` 作为团队协作描述的默认标签；实际要求仍由消费项目规则及任务风险决定。省略 `--mode` 时默认为 `standard`。

#### 本地 Codex Token 报告

MAEF CLI 可按需从 Codex 本地会话目录发现项目 Session 并生成离线报告，不需要手动复制 rollout 路径：

```bash
maef usage report --auto-codex --project . --lookback-days 30 --format text
maef usage report --auto-codex --project . --group-by source_type,model_id,thread_id --format json
```

默认读取 `CODEX_HOME` 或 `~/.codex`，只解析会话索引和匹配 rollout 的元数据/Usage 字段，不读取提示词、回答正文或认证文件。可用 `--session-id ID` 限定会话，或通过 `--all-projects` 取消项目筛选。支持的客户端版本及字段边界见 [用量统计契约](docs/contracts/USAGE_ACCOUNTING.md)。本地响应记录的精确合计不代表完整 Session 覆盖、订阅 Credits 或实际费用；未能证明的项目保持 UNKNOWN。

## 使用方式

- **轻量使用**：MAEF Skill、Codex 原生 Agent、Git 和项目已有规则。
- **标准使用（推荐）**：轻量能力，加上按需的 Git Worktree、MAEF 只读恢复工具、最小进度交接，以及项目现有测试、PR 和 CI。
- **严格使用**：仅当项目自身确有要求时，在标准方式上使用任务状态、租约、契约、审批等机制；保留项目已有强制门禁。

以上是使用组合建议，不代表 MAEF 会自动配置或强制启用所有能力。MAEF Skill 指导协作；多 Agent 调度由 Codex 宿主提供；CLI、项目规则、测试及仓库设置的状态分别核实。

### 需求追溯复核

可用 `scripts/check_traceability.py` 只读核对项目现有 YAML/JSON 需求、逐任务定义和测试。脚本使用已有 `contracts` 可选依赖中的 PyYAML。历史任务、候选条目及验收冲突需要项目维护者核对。使用方法与真实复验见[恢复和追溯验证](docs/verification/RECOVERY_TRACEABILITY_2026-12-02.md)。

## 参考

- [原生协作 Skill](skills/maef-native-development/SKILL.md)
- [Codex Cloud 环境开发 Skill](skills/develop-cloud-environment/SKILL.md)
- [MAEF Worktree Skill](skills/maef-worktree/SKILL.md)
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
