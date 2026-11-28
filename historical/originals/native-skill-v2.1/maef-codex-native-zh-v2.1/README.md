# MAEF Codex Native v2.1（中文优先）

这是将 MAEF 作为 **Codex CLI 原生多 Agent 的工程工作流 Skill** 的 v2.1 中文增强配置包。与原 Python 编排框架不同，这个版本：

- 原生委派：使用 Codex 当前会话的子 Agent 能力，不在 Python 中调用 Agent。
- 动态模式：按任务范围、技术不确定性、依赖、验证难度和风险，自动选择 Simple / Standard / Strict。
- 中文优先：指令、角色、交接、文档和报告默认中文；API 名称、路径、代码符号保持原状。
- 轻量默认：小任务不启动子 Agent、不创建 `.maef`；大任务按需启用持久化、独立评审和 CI。
- Git worktree：按需隔离并行写入，要求明确文件所有权、真实工作目录、基线、集成与二次验证。
- 需求与日志：需求变更版本、影响分析、跨会话里程碑 WORKLOG，默认只在复杂任务创建。
- 质量与指标：明确 PASS/FAIL/BLOCKED/NOT_RUN、可选 CI 示例、四项 AI Coding 指标及可选纯 Shell 汇总。
- 保留边界：提示词不等于强制权限、事务或 CI。用户已有代码、配置、历史数据不可被无条件覆盖。

## 包内结构

```text
skill/maef/
├── SKILL.md                         # 唯一必需入口，简短路由
├── references/
│   ├── complexity.md               # 五维评分、动态调整
│   ├── workflow.md                 # 三种工作流
│   ├── delegation.md               # 子 Agent 契约和并发边界
│   ├── quality.md                  # AI Coding 防错及验证
│   ├── persistence.md              # 大任务恢复和日志
│   ├── worktree.md                 # Git worktree 协作和集成
│   ├── change-and-log.md           # 需求变更与轻量工作日志
│   └── quality-gates-and-metrics.md # 门禁与质量指标
├── scripts/
│   └── metrics-summary.sh          # 可选：有真实数据时计算指标
└── assets/
    ├── project-template/
    │   ├── AGENTS.md               # 可选：仓库常驻规则
    │   └── .codex/
    │       ├── config.toml         # 可选：原生多 Agent 上限
    │       └── agents/*.toml       # 六种按需使用的自定义角色
    ├── templates/
    │   ├── STATUS.md               # 严格/长任务才生成
    │   ├── TASK.md
    │   ├── DECISION.md
    │   ├── CHANGE.md
    │   ├── WORKLOG.md
    │   ├── REVIEW.md
    │   └── metrics-tasks.csv
    └── ci/                           # 可选 CI 示例（不会自动安装）
        ├── README.md
        └── github-actions-optional.yml
```

## 1. 全局安装 Skill（推荐，适用多个项目）

在解压后的 `maef-codex-native-zh-v2.1` 目录运行：

```bash
mkdir -p "$HOME/.agents/skills"
mkdir -p "$HOME/.agents/skills/maef"
cp -R skill/maef/. "$HOME/.agents/skills/maef/"
```

安装后**重新启动 Codex 会话**。在会话中输入 `$maef` 显式调用该 Skill。

## 2. 可选：为某个项目配置六种原生子 Agent

请在项目仓库根目录操作。

**仅当该项目没有重名文件时，可直接复制模板**：

```bash
mkdir -p .codex/agents
cp /path/to/maef-codex-native-zh-v2.1/skill/maef/assets/project-template/.codex/agents/*.toml .codex/agents/
```

如需限制子 Agent 数量，且项目**不存在** `.codex/config.toml`：

```bash
cp /path/to/maef-codex-native-zh-v2.1/skill/maef/assets/project-template/.codex/config.toml .codex/config.toml
```

已有 `.codex/config.toml` 时只合并 `[agents]` 相应字段；**不要直接覆盖**其他模型、MCP、审批或沙盒配置。已有 `AGENTS.md` 时也只合并不冲突的项目原则，勿覆盖。

**完全不安装自定义 Agent 文件也可以使用**：默认使用 Codex 内置的 `worker`/`explorer` 等可用角色，并在委派时传递角色约束。角色文件用于标准化，而不是 Skill 的强制依赖。

> `.codex` 项目配置一般要求仓库被 Codex 识别为受信任项目；相关字段及多 Agent 能力以安装的 Codex CLI 版本为准。

## 3. 直接使用

```text
$maef 实现功能：...。请自动判断 Simple/Standard/Strict，并按需委派原生子 Agent；中文汇报。

$maef 修复这个 Bug：...。先检查范围和风险，避免过度设计。

$maef 仅评估这个任务的复杂度、风险和建议的 Agent 分工，不修改任何代码。

$maef 用 Strict 模式重构 XX 模块，保留可跨会话恢复的计划、状态和验证记录。

$maef 恢复当前项目此前未完成的任务；先核对实际 Git/测试状态与状态文件，不要重复应用变更。
```

## 4. 工作模式

| 模式 | 选择规则（建议初值） | Agent 策略 | 持久化 |
| --- | --- | --- | --- |
| Simple | 总分 0–3 且无高风险 | 主 Agent 直接做 | 不创建 |
| Standard | 总分 4–6 且无高风险 | 有收益时委派 1～3 个 | 通常只记录简短计划 |
| Strict | 总分 ≥7 或风险=2 | 需求/设计/实现/验证按需角色隔离 | 长任务建 `.maef/STATUS.md` 等 |

评分是 MAEF 的**建议策略**，不是 Codex 内建算法。用户明确指定模式可覆盖日常流程选择，但不能跳过实际需要的安全边界、授权或验证。

## 5. 适用边界

- 角色 TOML 的开发指令是行为约束，不是文件系统强制权限。权限、沙盒、审批仍由 Codex 当前会话设置决定。
- 多 Agent 并行不等于自动使用不同 Git worktree。共享工作区写入默认串行；可明确划定文件所有权或使用独立 worktree 后再并行。
- `Strict` 不等于强制创建 6 个 Agent；它意味着更高的证据要求和独立检查。
- 不默认提供 Python、SQLite、CAS、Lease、Outbox。需要真实多进程共享状态、事务一致性时，应另行设计确定性保护。
- 不自动迁移或删除旧 MAEF 数据；老项目必须先核对原状态、分支、测试及历史记录。

## 6. 自检

```bash
codex --version
```

进入新会话，确认 `$maef` 可调用；以只读任务验证模式判断和角色委派。**本配置包通过静态格式校验，但未在用户的 Codex 环境中执行端到端测试。**

参考：
- https://developers.openai.com/codex/skills
- https://developers.openai.com/codex/subagents
- https://developers.openai.com/codex/config-basic


## 7. v2.1 新增：三项功能如何使用

### A. Git worktree（并行写入才启用）

```text
$maef 让两个子 Agent 并行实现独立模块。先核对代码基线、权限与文件所有权；
有写冲突风险时按 worktree.md 创建独立工作树，最后由主 Agent 集成并重新验证。
```

不会自动将 Codex 子 Agent 的工作目录切换到新 worktree。必须让被委派 Agent 验证其 `pwd`、仓库根目录和分支；不具备路径权限就串行。

### B. 需求变更与日志（长任务/实质变更启用）

```text
$maef 将当前验收变更记录为 CHG，分析对任务、接口、测试的影响；
保持旧需求与决策来源可追溯，按里程碑更新 WORKLOG。
```

### C. 质量门禁与指标（高风险或长期优化启用）

```text
$maef 采用 Strict 模式，执行代码审查和实际测试，区分 PASS/FAIL/BLOCKED/NOT_RUN。
如项目已有 CI，请核对真实检查结果；如需统计质量指标，先检查是否有完整事实数据。
```

如果项目已有 `.maef/metrics/tasks.csv`，可以运行以下**只读统计**脚本：

```bash
sh "$HOME/.agents/skills/maef/scripts/metrics-summary.sh" .maef/metrics/tasks.csv
```

该脚本**不会自动采集指标或读取 Codex 运行记录**，只能汇总真实填写的数据。GitHub Actions 示例存放在 Skill 的 `assets/ci/`，不会自动进入项目；复制后若未替换占位真实测试命令会故意失败。

## 8. 从 v2.0 升级

建议先备份旧 Skill：

```bash
cp -R "$HOME/.agents/skills/maef" "$HOME/.agents/skills/maef.bak-v2"
```

再在 v2.1 解压目录执行 `cp -R skill/maef/. "$HOME/.agents/skills/maef/"`。不要把 `.maef/` 项目数据当作 Skill 文件删除或覆盖；项目 Agent 配置也仅按需合并。新开 Codex 会话后再验证 Skill 是否加载。
