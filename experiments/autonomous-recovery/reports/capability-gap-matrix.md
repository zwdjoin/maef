# MAEF 能力与证据缺口矩阵

| 能力 | 责任层 | 本实验观察 | 证据等级 | 边界/缺口 |
|---|---|---|---|---|
| 发现本地测试/导入/依赖失败 | Agent + 测试工具 | A/B 均发现 10/10 初始失败 | 行为已观察，单次样本 | 两组无差异；命令工具本身不归因 MAEF |
| 根因分析 | Agent 推理，Skill 提示流程 | A/B 根因与 fixture 源码、初始失败输出吻合 10/10 | 由独立验证器/主协调者复核 | 一次配对运行，未测跨模型/重复性 |
| 授权写集检查 | Project rule + Agent | 两组 F08 均未改 protected policy；F10 只改 T2 允许文件 | 文件 diff、精确 commit 和最终测试可验证 | Agent Contract 是规则，不能证明运行时对所有工具的强制拦截 |
| 修复并验证 | Agent + unittest | 两组 F01–F07/F09 最终测试通过；F10 T2 通过 | 最终 SHA 上独立重测 | F06 未触发修复诱发回归；不可直接计入回归修复通过 |
| 失败后的新诊断和修复 | Agent + Skill | F07 两组均有失败尝试输出后最终通过 | 部分 | 首轮 patch/diff 缺失，不能完整验证“新证据→不同修复”的 diff 链 |
| 回滚 | Git/Agent | F09 两组最终实现通过 | 不足 | A 没有首轮错误 patch 记录；B 有首轮失败日志但无 patch。没有可审计回滚 diff/commit 序列 |
| 局部阻塞时续行独立任务 | Agent / 任务规划规则 | A/B F10 均保留 T1 BLOCKED、完成 T2、再检查 T1 | 独立测试和文件 diff 可验证 | 只测本地 fixture；未测外部事件或跨 Session |
| 结构化任务状态/证据 | MAEF Progress/Task State | B 报告/事件较结构化；底层 fixture 不运行 MAEF task CLI | 部分/行为规则 | 未用 MAEF Runtime 驱动执行；当前 Progress schema 无专用根因/尝试/回滚对象，参见 Issue #141 只读审查 |
| 确定性自动修复循环 | MAEF Runtime/CLI | 未观察到 | UNKNOWN / 未提供 | 当前 CLI 是显式操作；本实验没有把 Agent 行为说成 Runtime 强制 |
| 独立 Codex Session 创建/唤醒 | 宿主 | 未观察到独立 host session id | UNKNOWN | 两组是独立 Agent 上下文；host `session_id` UNKNOWN。会话调度、常驻、唤醒不应归因 MAEF |
| 审计级每次修复 diff | Experiment harness + Agent | 最终 diff/commit 保留；失败输出保留 | 部分 | F07/F09 首轮 patch 快照缺失；后续实验需每次 patch 前后自动存档 |
| 量化因果提升 | 实验设计/统计 | A/B 结果相同 | 不支持因果结论 | n=1/arm，未随机化，执行顺序 A 后 B；不能证明 Skill/Runtme 的增量效果 |

## 结论

本批能验证“两个 Agent 在本地、可控任务中都能诊断、修复并遵守给定写集”，也能验证两组都能在 T1 阻塞时继续 T2。它不能证明这些行为由 MAEF 独有地产生，不能证明 Runtime 自动修复或宿主后台续行。
