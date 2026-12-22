# MAEF #135 B1–B7 基线实验矩阵

基线：MAEF 0.5.7，HEAD `4435091ec635757809a06946f61f5ccc23648fea`；branch `feature/issue-135-autonomous-planning`；与 fetch 后 origin/main 完全一致。实验文件全部位于 `/tmp/maef-issue-135-baseline`。

| 场景 | 结果 | MAEF 实际观察 | 主要缺口 |
|---|---|---|---|
| B1 多个批准/就绪任务 | PARTIAL | `maef progress tasks` 可读取授权引用、stage、依赖和 `execution_candidate`；现存任务查询实际全部 DONE 且候选 false。Progress 测试源码验证显式授权/依赖/测试阻塞。 | 没有排序或“选择下一任务”命令；MAEF不验证授权主体，候选仅为信息性执行资格，不是执行令。 |
| B2 完成后选下一任务 | PARTIAL | 可重读 tasks 与恢复摘要；恢复摘要不主动触发下一轮。 | 需要主 Agent/用户再次发起规划；没有实际自动选择/触发机制。 |
| B3 无正式下一任务而目标未完成 | FAIL | Startup 规定分析愿景、需求差距、测试、缺陷、债务并产出候选。 | 这是 Skill 工作指引；没有 CLI/Progress 目标差距分析器或候选排序输出。模型/Agent 执行推理。 |
| B4 授权内新候选 | PARTIAL | Requirements/Startup 描述授权内派生候选；进度结构可引用 AUTHORIZED change、路径和任务依赖。 | 无目标级授权解释器、无正式/推导候选分类字段；Fixture 的 AUTHORIZED 字符串不认证授权，禁止将其视为批准。 |
| B5 授权外候选 | PARTIAL | 文档要求越界停下；任务执行候选检查引用的授权是否 AUTHORIZED。 | 没有通用候选范围比较器或维护者决策提案输出；禁止项/写集语义依赖模型按规则判断。 |
| B6 当前任务完成后目标仍未完成 | FAIL | Progress 可输出完成状态；Startup 指导阶段结束后重新核对无依赖工作。 | 无目标级复查/新阶段候选流程的运行时入口；续研判断是提示词与模型行为。 |
| B7 异构委派 | UNKNOWN | Skill 有模型选择与完整交接原则；本环境 `codex` 0.172.0-alpha.2 可发现。 | `codex exec` 只读启动失败：无法创建 in-process app-server client（只读文件系统）。无子 Agent 创建回执，模型/effort身份 UNKNOWN。 |

Fixture 不是 MAEF 自动化测试，也不是授权、真实消费项目或模型能力证据。具体原始输出及摘要见 BASELINE-REPORT.md 和 logs/。
