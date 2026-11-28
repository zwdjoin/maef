# Codex 多智能体框架 V3（中文）

## 核心设计

框架仓库与业务项目分离。本工具**不会直接启动 Codex Agent**：它负责项目初始化、配置部署、版本锁定、升级、验证；任务调度由 Codex 内的 Orchestrator 按 `AGENTS.md` 完成，质量门禁的实际执行仍需接入 CI / 任务管理器。

- 默认按项目**固定版本**部署配置，避免全局升级影响多个项目。
- `AGENTS.md`、`.codex/config.toml` 为 Codex 识别的规则/配置入口。
- `.multi-agent/project.json`、锁文件、状态文件、流程 JSON 是**框架自定义约定**，Codex 不会自动执行这些 JSON。
- 已存在的配置不覆盖：初始化默认拒绝；升级会保留 `project.json`、状态及工作记录，只替换框架生成的 Codex Agent 及框架管理的引导文件，发生本地修改则拒绝升级。

## 安装与运行

仅需 Python 3.11+。解压框架，运行：

```bash
python3 scripts/multi_agent.py init --project /path/to/project-android --template embedded
python3 scripts/multi_agent.py validate --project /path/to/project-android
python3 scripts/multi_agent.py upgrade --project /path/to/project-android
python3 scripts/multi_agent.py install --dest ~/.local/bin
```

安装命令创建 `~/.local/bin/multi-agent` 启动脚本。确保 PATH 包含此目录；可以从任何目录运行 `multi-agent init --project ...`。

打开 Codex Desktop 中的业务项目目录（信任该仓库后项目 `.codex/` 配置才会加载），然后要求 Codex：

> 请担任本项目 Orchestrator；先读取 AGENTS.md 和 .multi-agent/project.json，调度 requirements Agent 进行需求分析，不直接修改业务代码。阶段性产出 Task 和证据，未通过质量 Gate 不进入下一阶段。

## 注意

请在真正使用的 Codex 版本中确认多智能体功能和具体角色配置支持情况。`[agents.<name>] config_file` 为 Codex 原生代理配置入口；框架自身的版本锁及 JSON 工作流不属于 Codex 原生功能。构建和测试命令在项目配置中是数据，不会自动执行，避免对未信任项目执行任意命令。

CI 示例见 `scripts/ci_check.py`。流程和质量指标见 `docs/`。

## V3.1 新增执行引擎（真实强制门禁）

初始化项目后，项目内会部署 `.multi-agent/bin/engine.py`，无需依赖框架仓库路径。

```bash
cd /path/to/project
python3 .multi-agent/bin/engine.py create TASK-001 --requirement REQ-001 --scope 'src/**' --scope 'tests/**'
# 保存 docs/requirements/REQ-001.md、docs/requirements/AC-TASK-001.md 后：
python3 .multi-agent/bin/engine.py transition TASK-001 READY --agent requirements \
  --evidence requirements=docs/requirements/REQ-001.md \
  --evidence acceptance=docs/requirements/AC-TASK-001.md
# 按顺序执行 DESIGNED / IMPLEMENTED / VERIFIED / REVIEWED / MERGED / ACCEPTED。
# MERGED、ACCEPTED 需要 --approval merge=<人工ID> / acceptance=<人工ID>
python3 .multi-agent/bin/engine.py worktree-create TASK-001 --base HEAD
python3 .multi-agent/bin/engine.py run --agent developer TASK-001 -- python3 -m compileall src
python3 .multi-agent/bin/engine.py quality
```

状态：`NEW → READY → DESIGNED → IMPLEMENTED → VERIFIED → REVIEWED → MERGED → ACCEPTED`。
异常状态：`BLOCKED`、`WAITING_APPROVAL`、`REWORK_REQUIRED`，恢复只能进入 `READY` 并说明原因，防止绕过门禁。

审计日志自动写入 `logs/agents/events.jsonl`；命令输出存到 `reports/commands/`，建议过滤敏感信息后再提交 Git。

`.github/workflows/multi-agent-quality.yml` 检查状态、证据、审批与被框架管理文件的哈希，但不会代替项目自身 build/test CI。生产环境还必须设置 GitHub 分支保护和 CODEOWNERS，才能阻止绕过 GitHub Actions。macOS 和嵌入式交叉编译请使用匹配的自托管 runner。

`worktree-check` 检查指定 Git 分支相对基线的已提交文件变更是否超出 `write_scope`；不是文件系统级沙箱。worktree 管理需运行在项目 Git 主目录，worktree 修改不能绕过合并审核。部分规则属于流程约束，不能保证防恶意篡改。

四项 KPI 采用此前讨论口径：需求偏离率、14 天返工率、30 天回归问题率、完整交付时间 p50/p90。当前版本提供字段与口径，跨任务自动 KPI 聚合仍待扩展。

### CI 构建/测试与指标

CI 中的 `ci_project.py` 读取 `.multi-agent/project.json` 的 `commands.build` 和 `commands.test`，按参数列表执行（不经 shell）。未配置时报告 SKIP；正式项目应配置实际的构建/测试命令，并用仓库规则要求相关 Job 成功。不可仅凭此工作流认定软件已通过硬件在环（HIL）验证。

```bash
python3 .multi-agent/bin/engine.py --project . metrics
```

JSON 结果中的 `null` 表示还没有足够的样本/成熟观察窗口，**不能解释为 0%**。需求偏离率依赖任务记录的 `requirements_inspected`、`requirements_rejected` 字段；回归率依赖 `defects[].regression`，指标结果仍需审计数据来源。审批身份目前是人工填写的审计字段，不是安全认证；必须借助 GitHub Environment protection / branch protection 实现可信审批。日志与报告可能包含敏感信息，CI 上传前需脱敏。


## V3.2 强制门禁与迁移

请阅读 [docs/V32_GUIDE.md](docs/V32_GUIDE.md)。新增可信 PR 审批验证、CAS 任务版本锁、本地互斥锁、worktree 清理和 fail-closed CI。此版本尚未支持 V3.1 自动升级迁移。
