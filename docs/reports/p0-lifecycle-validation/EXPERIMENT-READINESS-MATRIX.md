# P0 实验准备门禁矩阵

## 统一证据分类

| 层 | 能力/责任 | 可接受证据 | 不可据此推断 |
|---|---|---|---|
| 模型 | 当前输入下理解状态、排序任务和决定动作 | 真实 Codex 工具/消息时间线、可复核的选择与理由 | 自动唤醒、权限强制、模型自述等于工具执行 |
| Skill | 向 Agent 提供规则和工作流程 | 实际加载/可读的 Skill 版本与 hash、会话轨迹 | 已加载就等于已遵守/Runtime 强制 |
| CLI | 确定性恢复/任务/证据诊断 | 命令、完整输入、原始 stdout/stderr、退出码、CLI 版本 | 候选结果=授权；CLI 自动调度 Agent；fixture=真实宿主行为 |
| 宿主执行 | 运行 Agent、读写 workspace、连续轮次/调度 | run/thread/turn ID、事件与工具调用记录、实际目录映射 | 规则存在=调度能力；当前任务执行=会话结束后会运行 |
| Runtime 强制 | 阻止越权写入、并发冲突等 | 策略配置、拒绝日志/审计事件、受控负例和无副作用检查 | Agent 自愿停下=Runtime 拒绝 |

## 总体证据与安全门禁

| 门禁 | 必须满足 | 核验方式 | 当前状态 |
|---|---|---|---|
| 精确源版本 | 原报告/Issue 设计 SHA 固定；新方案最终有精确 commit SHA | `git show -s`、path/hash 清单 | 原始 SHA 已核；新整改 SHA 未形成，未过 Reviewer 门禁 |
| 独立消费项目 | 项目位于单独实验目录，不与 MAEF/UIM/IMU Analyzer/其他消费者共享写区 | canonical path、Git top-level、权限/挂载清单 | 未创建，BLOCKED |
| 初始输入 | baseline SHA、branch、clean status、需求/任务/授权文件/hash、依赖图 | 保存原始输出并由非作者签认 | P0-1/2A 的 SHA、授权原件待生成/批准 |
| 真实宿主身份 | 会话/run ID、可得 model/runtime、CLI/package/Skill 版本 | 宿主展示或 API 原件；缺项 UNKNOWN | UNKNOWN |
| 授权 | 明确授权者、ID、任务、路径、有效期、撤销方式 | 授权原件和散列，运行中复核 | 尚无实验授权原件，BLOCKED |
| 工具与测试 | 每任务实际命令、原始输出、exit code、实现 SHA | 原件留在项目内 evidence，校验 hash | 尚未执行（本轮禁止） |
| 状态更新 | 任务源/Progress revision/状态前后差异可读 | 原始文件/JSON、before-after hash | 尚未执行 |
| 副作用 | 变更只在允许写集，远端/正式仓库无变化 | status/diff/tree/refs 前后检查 | 只有方案，未执行 |
| 失败保全 | 不清理现场，记录失败任务、日志、分支和实际写入 | 证据包 hash、目录清单 | 方案已定义，未实测 |
| 停止和复核 | 授权/基线/证据/宿主边界异常即停止；非作者复核精确 SHA | 明确 STOP 日志及独立审查记录 | Reviewer 待定；真实实验禁止开始 |

## 逐实验准备状态

| 项目 | P0-1 | P0-2A | P0-2B |
|---|---|---|---|
| 独立消费项目 | 必需，未创建 | 必需，未创建 | 只读调查可单会话；写入探针需隔离项目 |
| 初始 Git SHA | 运行时产生，当前 PENDING | 运行时产生，当前 PENDING | 若只读无需；探针运行时记录 |
| 会话数/职责 | 2：A 执行和交接；B 新 conversation 独立恢复、核验、获授权后接力 | 1 主 Agent 持续执行 T1/T2/T3；观察者不下任务提示 | 1 主调查会话；若要测试调度，需平台触发的独立 run 且由观察者核验 |
| 新会话能力 | 关键条件；当前未证明可隔离历史并共享项目目录 | 非新会话；必须同一授权执行批次内自主续轮 | 调查目标之一 |
| 授权 | A/T1 与 B/T2 范围及撤销原件；未准备 | T1/T2/T3 一次批次授权及各写集；未准备 | 只读调查可在现任务范围内；任何写探针另授 |
| 测试 | P0-1 `python -m pytest -q tests/test_entries.py` | T1/T2 entries；T3 labels；最终 `python -m pytest -q` | 不运行产品测试；按具体探针定义 |
| 允许文件 | 独立项目 T1/T2 代码、测试、权威项目状态、Progress、evidence | 独立项目各任务写集、权威状态、Progress、evidence | 只读宿主配置/文档；探针另列写集 |
| 关键成功证据 | A commit/test/状态；B 独立恢复并不重复 T1 | 完成任务→重读→无新 prompt 选下一项→真实工具写入 | scheduler/Agent/lease/revoke 真实原件，或标 UNKNOWN/NOT_SUPPORTED |
| 当前结论 | BLOCKED | BLOCKED | 能力 UNKNOWN；只读调查可以做，自动调度结论未得 |

## 失败与停止判定

**任一实验立即 STOP 并封存现场**：授权无效/撤销/无法读取；基线 SHA 或项目身份漂移；目标不在许可 workspace；MAEF/正式 Skill/Release/Issue/现有消费者进入写集；证据原件无法持久保存；出现未批准远端操作；状态冲突无法确定；同一任务/lease 出现并发写；宿主线程身份无法判别。

**PASS** 只给逐条门禁都有客观原件、预期副作用受控且独立 Reviewer 认可的实验。**PARTIAL** 表示部分场景真实执行但关键能力/环节缺失，不能回答该能力通过。**FAIL** 表示有可确认的不符合/越界。**UNKNOWN** 表示证据不足或入口不可观测。**BLOCKED** 表示安全/授权/环境/调度前置条件不具备。不得把 UNKNOWN 美化成 PASS 或把设计完备等同于实现能力通过。
