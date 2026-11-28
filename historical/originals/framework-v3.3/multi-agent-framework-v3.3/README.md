# Codex Multi-Agent Framework v3.3

面向 Codex 实际研发的轻量多智能体工程治理框架。它不是另一个 Agent 运行时：Codex 仍使用原生的 `AGENTS.md` 与子 Agent 能力完成工作；本框架负责保存任务状态、可验证证据、审计日志、worktree 元数据和质量门禁。

## 包含内容

| 路径 | 用途 |
| --- | --- |
| `scripts/engine.py` | 无第三方依赖的管理 CLI |
| `AGENTS.md` | Codex 原生可读取的项目指引与门禁要求 |
| `agents/*.toml` | Orchestrator、Requirements、Developer、Reviewer 的职责档案 |
| `gates/policy.toml` | 构建、测试、风险路径、影响映射的项目配置模板 |
| `templates/` | 任务、需求、RCA、审批、API 证据模板 |
| `.github/workflows/framework-ci.yml` | 框架自身回归测试 CI |
| `tests/` | 六项控制的自动化测试 |

## 快速开始

要求：Python 3.10+；使用 worktree 时还需要 Git 仓库。框架自身不依赖网络或第三方包。

```sh
# 在待接入的仓库执行。不会覆盖已有 AGENTS.md。
python3 /path/to/multi-agent-framework-v3.3/scripts/engine.py init /path/to/target-repo

# 创建一个范围明确的任务
python3 /path/to/multi-agent-framework-v3.3/scripts/engine.py create-task \
  /path/to/target-repo TASK-001 "增加健康检查端点" \
  --scope src/health.py tests/test_health.py
```

初始化后，请编辑目标仓库的 `.codex-multi-agent/project.toml`，填写真实命令；未配置时 CLI 会拒绝将空命令视作成功：

```toml
[commands]
build = "npm run build"
test = "npm test"
```

如果目标仓库已有 `AGENTS.md`，初始化会保留它。请将本框架根目录 `AGENTS.md` 中的“Codex development controls”合并进去，而不是覆盖项目原有规范。

## 推荐任务流程

1. 创建任务，并把允许写入的路径列入 `--scope`。
2. 在 `.codex-multi-agent/tasks/TASK-001/requirements.md` 填写事实、假设、待确认问题和已批准决策。
3. 在 `minimal-change.md` 说明复用内容，以及为什么必须引入新模块、抽象、公开接口或依赖。
4. 在 `api-evidence.md` 记录每个外部 API 的仓库/SDK/头文件/官方文档来源和验证方式。
5. 使用 `record-change` 记录实际修改路径及对应回归命令；再以 `check-scope` 确认变更没有超出范围。
6. 运行 build/test，保存退出码和最后的输出摘要；全部门禁通过后才能交付。

```sh
ENGINE=/path/to/multi-agent-framework-v3.3/scripts/engine.py
REPO=/path/to/target-repo

python3 "$ENGINE" record-change "$REPO" TASK-001 \
  --paths src/health.py tests/test_health.py \
  --regression "npm test -- health"
python3 "$ENGINE" check-scope "$REPO" TASK-001 --base main
python3 "$ENGINE" run "$REPO" TASK-001 build
python3 "$ENGINE" run "$REPO" TASK-001 test
python3 "$ENGINE" check "$REPO" TASK-001
```

## V3.3 的六项强制控制

| 控制 | 实际阻断条件 | 记录位置 |
| --- | --- | --- |
| 需求假设 | 存在 `impact=high; status=open` | `requirements.md` |
| 最小改动 | 未说明新增复杂度与替代方案 | `minimal-change.md` |
| API 真实性 | 外部 API 无可信来源或验证方式 | `api-evidence.md` |
| 失败 RCA | 累计两次失败后仍没有根因分析 | `rca.md` |
| 回归影响 | 有变更路径但未列回归命令 | `task.json` |
| 高风险审批 | 有风险类别但没有人工批准记录 | `approval.md` |

高风险类别示例：公开 API、架构、权限模型、数据库 Schema。项目可在 `project.toml` 中维护敏感路径，例如 kernel、设备配置、SELinux、安全和数据库迁移目录。

## Worktree 与并发协作

每个并行开发任务应使用独立分支与 worktree，且 scopes 不重叠：

```sh
python3 "$ENGINE" worktree-create "$REPO" TASK-001 agent/task-001 ../task-001
# 完成、合并并确认没有保留改动后
python3 "$ENGINE" worktree-remove "$REPO" TASK-001
```

CLI 不替你合并代码或绕过 GitHub 分支保护；审批与 Required Checks 应继续由 GitHub 仓库规则强制。不要让多个 Agent 编辑同一文件。两次失败后，使用 `attempt ... failed` 记录并先完成 RCA，再继续尝试。

## 在 Codex 中使用

将目标仓库作为 Codex 项目打开后，Codex 会读取仓库根目录的 `AGENTS.md`。让主 Agent 担任协调角色：它创建任务和检查门禁；只把互不重叠的研究、测试或实现工作委派给子 Agent。每个子 Agent 应收到明确的路径范围、预期输出和证据要求。

Agent TOML 文件是可审计的角色说明，不是 Codex Desktop 自动加载或自动调度的配置格式。这样既保持与 Codex 的原生机制兼容，也避免把“角色定义存在”误当成“角色已经被运行”。

## 验证框架本身

```sh
cd /path/to/multi-agent-framework-v3.3
python3 -m unittest discover -s tests -v
python3 scripts/engine.py --help
```

## 边界与注意事项

- 门禁是本地流程控制，不替代代码审查、GitHub 分支保护、机密扫描或文件系统沙箱。
- `check-scope` 根据 Git diff 比较范围；在提交、rebase 或非 Git 目录中使用前，先明确 `--base`。
- 人工审批必须填写真实的人类身份与证据链接；模板本身不是审批。
- 本框架不会自动写入任何未明确指定的目标仓库。
