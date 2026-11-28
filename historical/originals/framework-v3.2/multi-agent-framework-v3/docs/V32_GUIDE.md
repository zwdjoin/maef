# V3.2 多项目交付与安全边界

## 安装/升级

`python3 scripts/multi_agent.py init --project /path/to/repo --template embedded`

`python3 scripts/multi_agent.py validate --project /path/to/repo`

升级必须从 V3.1 先备份，并在干净的 Git 分支上执行 `upgrade`。新版本支持自动补充新的 managed 文件；已修改的文件会拒绝覆盖，旧版本已删除的路径保留为非托管文件以避免丢失。建议先提交 Git 快照再执行 `upgrade`；仍未提供事务式回滚。

## 强制门禁

- 状态签发者必须符合专业角色；带 `--expected-revision` 的状态修改使用版本比较和本地跨进程文件锁。
- `--approval` 是本地审计标记，不是可信身份。GitHub `github_gate.py` 以 PR review API 的审核者、当前 head SHA、权限进行二次验证。须在 GitHub 设置分支保护及 required reviews / status checks（仅 workflow 文件并不能强制保护 main）。
- 必须为项目 `.multi-agent/project.json` 填入 `commands.build` 与 `commands.test`；没有配置会 fail-closed。项目专用的交叉编译/HIL 需在自己的可信 runner 进行，不能假定 GitHub hosted runner 有硬件。
- `CODEOWNERS` 中的 `@ORG/maintainers` 是占位符，必须由人替换并启用 require code owner review。
- GitHub API 限权情况下 `github_gate.py` 会失败而不是伪造通过。GitHub ruleset 与 required approval 是合并控制权的最终边界。

## 任务与隔离

在 tasks/records 中保存任务状态。`engine.py transition TASK-001 READY --agent requirements --expected-revision 0 ...` 防止基于旧版本写入；本地锁不涵盖不同计算机上同时修改相同 Git 文件的情况，跨机器冲突依靠 PR/branch protection。

`engine.py worktree-create TASK-001 --base main` 创建独立 worktree；`worktree-check TASK-001 --base main` 检查提交范围；`worktree-remove TASK-001` 仅在 MERGED/ACCEPTED 且 worktree clean 时成功。它保留分支以备审计，`--force` 允许清理未合并但干净的 worktree（必须由人授权）。文件范围检查不是强沙箱，不能防止子 Agent 在工作区外写文件。高风险任务需要容器或 sandbox 隔离。

## 质量记录

`metrics_ingest.py` 用于人工确认/CI 分类后，将需求偏离、返工、回归及相关 PR/Issue 来源链接写入 `logs/agents/observations.jsonl`。现在 `engine.py metrics` 聚合人工/CI 确认的 observations 与任务字段；**V3.2 尚未实现 GitHub Issue/PR 全量事件自动同步，自动分类与去重规则仍应审计**。不得把未成熟 cohort 视为零。

## 人工决策点

需求和架构范围变化、例外豁免、最终发布及真实硬件验证结果，都应由指定责任人确认。主协调 Agent 无权绕过质量门禁。不能只靠提示词禁止其执行业务命令；应限制其可用工具权限。

## GitHub 标签驱动自动采集

项目 Issue/PR 需标记 `ma:confirmed` 和一个类型标签（`ma:regression`, `ma:rework`, `ma:requirement-deviation`, `ma:requirement-checked`, `ma:test-failure`），标题或正文中应仅出现一个对应 `TASK-ID`。

`GITHUB_TOKEN=... python3 .multi-agent/bin/github_sync.py --project . --repo owner/repo`

脚本从 GitHub API 读取并去重保存观察事件，避免通过 LLM 猜测缺陷。当前为**按需运行**的自动同步命令，可在可信的 scheduled workflow 中触发；缺少身份审核的标签不具备强认证性。
