# Issue #66：Issue 验证状态与效率实验

## 基线和计时口径

- 仓库：`zwdjoin/maef`；基线 `main` / `origin/main`：`38fa116bfa7619fd1deda0520ed3e244781aa6cc`。
- 版本：0.2.0 → 0.2.1，按 Issue #65 的每个有文件变更 PR patch +1 规则。
- Issue #66 的 GitHub 授权评论创建于 `2026-12-05T09:39:23Z`，作为可核对的最早请求时间；执行后才读取系统时钟。首个精确本地计时检查点为 `2026-12-05 09:44:05 UTC`，因此从检查点计算的耗时是已知下界，不把此前恢复读取耗时伪装为精确值。
- 本报告随唯一交付 PR 更新；Issue 评论/PR 的合并记录是合并时间和合并提交权威，不另开记录 PR。

## 已完成的实际操作

- 创建功能分支：`codex/feature/66-verifying-issue-state`。
- 新增 GitHub 标签 `status:verifying`，说明为“实现已集成，实际验证或产品验收尚未完成”。
- 实时查询并按当前事实更新标签：#58 `blocked → verifying`；#59 起初按预期暂时 `blocked → verifying`，但独立评审确认其仍需两个真实消费项目功能 PR 和独立新会话，当前 MAEF 授权不允许改消费项目，因此纠正回 `blocked` 并记录阻塞原因、影响和解除条件；#60 `blocked → proposed`。保留原分类标签。
- #66 标记 `status:in-progress`。
- 新规则限于 MAEF 通用 Skill：开放 Issue 的 status 标签互斥；恢复时优先推进可执行验证；具体且无法自主消除的阻碍才用 blocked 并记录解除条件；未批准的剩余范围用 proposed。消费项目采用其现行规则，不被强制迁移。

## 验证与效率记录（本地、PR 前检查点）

| 项目 | 实际结果 |
|---|---|
| `./.venv/bin/python scripts/verify_skill_sync.py --refresh --review-note 'Issue #66…'` | REFRESHED，退出码 0。随后 `./.venv/bin/python scripts/verify_skill_sync.py` PASS，退出码 0；框架版本为 0.2.1。 |
| `./.venv/bin/python -m unittest discover -s tests -p test_skill_sync.py -v` | 初次 16 项通过（1.653 秒）；审查修正后 1 项因旧文本断言失败，更新断言后重跑 16 项通过（2.036 秒）。退出码最终为 0。 |
| `./.venv/bin/python -m pip install --no-build-isolation --no-deps -e .` | 成功，退出码 0；editable 包元数据从 0.2.0 更新到 0.2.1。 |
| `./.venv/bin/python scripts/verify_environment.py` | PASS，退出码 0；验证项目元数据、运行时和已安装分发元数据。 |
| `./.venv/bin/maef --version` 与 metadata/runtime 查询 | 分别为 `maef 0.2.1`、metadata 0.2.1、runtime 0.2.1。 |
| `git diff --check` | 退出码 0。 |
| GitHub 标签核对 | #58 只有 `status:verifying`；#59 只有 `status:blocked`；#60 只有 `status:proposed`；#66 按 PR 阶段变为 review；分类标签保留。 |
| 版本转换检查 | 本地真实 PR `38fa116… → 432d47e…` PASS，退出码 0；初次 CI 的 `base (3.11)` 也绑定同一 base/head 并输出 `0.2.0 → 0.2.1`、patch 恰好递增一次。整改后新 head 需再次验证。 |
| 命令失败与重试 | 修正规则后定向测试首次失败 1 次：断言还要求已经移除的旧句；属于测试断言过时，不是运行时产品缺陷，已修正并重跑。合并式 GitHub 状态读取有两次在 10 秒窗口后未返回最后一个/两个结果，随后以独立查询确认；这是工具等待/编排不完整。独立评审首轮发现一处实际规则文本冲突并指出 #59 被错误标记 verifying：前者是 Skill 规则缺陷，后者是 Agent 状态分类错误。两项均在同一 PR 修正；新增同 head 复评和 CI 是必要的整改验证。 |
| 本地全量测试 | 本轮不运行；现有强制完整测试交由七项 PR CI 执行，未降低门禁。 |
| PR / 独立评审 / CI | PR #68 已创建；初次 head `432d47e` 的七项 CI 通过，版本转换步骤 PASS。独立评审首轮发现状态转换冲突及 #59 验收依赖分类问题，主 Agent 按实际事实修正；因此需要同一 PR 增量复评和最新 head 的一轮 CI，非重复验证。最终评审/CI次数与等待时长在 PR 完成后追加。 |
| 起始时间 / 完成时间 / 总耗时 | 第一个精确计时检查点 09:44:05 UTC；09:48:52 UTC 时该区间已耗时 4 分 47 秒，不含先前恢复读取时间。更早的 Issue 授权评论时间 09:39:23 UTC 只作为粗略最早时间，不冒充会话精确起点。结束时补最终时间及 PR 创建至合并间隔。 |
| Token 使用量 / 额外用户介入 | Token 无法从工具证据读取，记为未知；授权后尚无额外用户介入。 |

## 结束时更新

在 PR 评论中记录最终 PR head、合并 Commit、主线 CI 结果、Issue 关闭时间及总耗时；只追加同一记录，不另建 PR。明确该实验是 Skill/Issue 标签维护任务，与 #67 的版本/打包交付复杂度不同，不据耗时差异推断模型效率变化。
