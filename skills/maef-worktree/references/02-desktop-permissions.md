# Codex Desktop Worktree 边界

1. 优先复用当前 Codex Desktop 提供的 Managed Worktree，先确认其仓库、分支、基线和用途；不要重复创建同用途目录。
2. 明确区分 Local 工作区、Codex Managed Worktree 与 Agent/用户通过 Git 自行创建的 Worktree。宿主显示的 Chat 工作区不自动成为 Task Integration 工作区。
3. 使用 MAEF/Git 创建的新路径前，核实当前 Session 实际允许的文件读写范围。用户任务授权与沙箱/宿主文件访问权限是不同条件，两者都必须满足。
4. 权限不足时停止该路径上的读写并请求用户通过 Codex 支持的设置或界面授权。授权后重新检查实际路径和权限。
5. 不得扩大到用户主目录、借符号链接/绑定挂载、改 Git 配置或改用子 Agent 来绕过权限边界。子 Agent 遵循宿主实际权限继承规则。
6. 项目级初始化脚本只能创建/准备项目文件，不能授予宿主沙箱权限或替用户授权。

路径是否存在、Skill 是否可读、Git 命令成功或已创建 Worktree，均不能单独证明宿主之后会允许写入。无法观测的权限/宿主状态标 `UNKNOWN`。
