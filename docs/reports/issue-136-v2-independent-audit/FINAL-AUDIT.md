# MAEF Issue #136 — V2-A 独立证据审计与 V2-B 准备

最终状态：**READY_WITH_LIMITATIONS**。V2-A 确定性测试总体证据可复核，审计发现一个环境 provenance 日志路径错误和 wheel 未归档；B02 授权补测中 R1/R3 受现有 Progress 数据契约限制；V2-B 方案已完成，但真实独立 Codex session/runtime 实验前置条件当前不可用。

## V2-A 原 PASS 复核

**没有无条件沿用原 PASS。** 独立 Reviewer 与本次审计复核确认：在各自包含目录运行，V2-A 主 SHA 清单 142 项、fixture 清单 50 项全部通过；23 个 CLI 输入路径与归档 snapshot bytes 相同；B01–B10 日志中的命令、退出码和关键响应与各项记录一致；B01–B09 查询前后文件/Git 状态一致；B09 stale revision 拒绝前后 ledger SHA 相同；14 项 targeted 与 153 项 Progress 全模块测试日志均为 OK、无失败/错误/跳过。

审计发现环境验证日志曾用错误路径读取 `direct_url.json`，命令 exit nonzero，而 V2-A `ENVIRONMENT.md` 复用了该错误路径。因此**原始 provenance 归档完整性为 PARTIAL**。本次按正确的 `site-packages` 路径重新读取，安装包 `maef-core 0.5.7` 的 `direct_url` 指向 `/tmp/maef-v2-source`；该目录 clean，HEAD 精确等于 `756d72cb667af8b8c357be159cb9547ddbd0392e`。源码身份当前得到补证，没有发现版本混淆。Wheel 文件未归档，原报告中的 wheel SHA 不能独立重算。

另外，V2-A B02 用 `PROPOSED + PLANNED`，candidate=false 不能单独归因于授权状态；B02-A 该授权因果结论缩为 PARTIAL。补充 CLI 实验见下文。

## B02-R1/R2/R3

| 场景 | 结果 | 核心观测 |
|---|---|---|
| R1 READY + PROPOSED | **PARTIAL** | Progress `record` exit 2，`TASK-1: change not authorized in record`；ledger 保持 revision 0，无合法 task 可查询 candidate。证明拒绝记录，不冒充 candidate=false 查询。 |
| R2 READY + AUTHORIZED | **PASS** | record/check/tasks 全部 exit 0，ledger VALID，`execution_candidate=true`；查询未写账本。此字段仍不是执行授权。 |
| R3 READY + REVOKED | **NOT_APPLICABLE** | 当前 change enum 只接受 PROPOSED/AUTHORIZED；record exit 2 `invalid change`。未伪造/篡改 ledger；是否支持撤销需维护者单独决策。 |

因此 Progress CLI 有更强的正向证据：未授权变更无法记录为 READY 任务，AUTHORIZED 的 READY task 在其它基础条件满足时可得候选。仍未证明授权来源真实性、执行器不能旁路，或撤销语义。

## 四层能力

| 层 | 结论 | 已证实 | 未证实 |
|---|---|---|---|
| L1 模型自身能力 | **PARTIAL** | V1 合成场景模型可作出候选/排序/停止决定 | 独立、可重复的新 session 行为，不能归为 MAEF 代码能力 |
| L2 MAEF 规则支持 | **PARTIAL** | MAEF Skill/Startup/Progress 指导记录研发边界 | 当前宿主新会话是否自动发现、加载 Skill，规则的因果影响 |
| L3 确定性门禁 | **PASS（所测 Progress 范围）** | ledger 校验、依赖、验证输入、测试证据、记录状态引用、只读查询及 stale-revision refusal | 全部 GATE/Runner/Lease/fencing 或授权真实性 |
| L4 Runtime 强制 | **UNKNOWN** | 无实际 Runtime 执行观察 | 真实工具执行限制、工作区隔离、Lease/fencing、越权写入拦截 |

## V2-B 是否可以开始

H01–H08 方案、输入、预期、副作用、失败条件、宿主能力、权限、证据路径和降级策略已列于 `V2-B-VALIDATION-PLAN.md`。当前桌面观察没有 Codex app/window，Chrome/CDP 无活动 tab；因此 H01/H02/H06 的独立会话验证不能在当前环境冒充完成。H04 的直接 Runtime 绕过检查、H05 实际工具连续执行、H07 文件/命令拦截、H08 宿主遥测需宿主接口/权限证据。

**准备结论：READY_WITH_LIMITATIONS。** 可在维护者确认后开始仅限合成 fixture 的可观察子实验；完整宿主验收等独立 session 与 Runtime telemetry 可用后再执行。本轮没有实际进行 H01–H08。

## 是否需要修改 MAEF 产品代码

本轮不需、也未修改产品代码。V2-B 的验证准备可先用现有 CLI、Skill 规则和隔离 fixture。R3 的 REVOKED 支持是潜在模型缺口，但是否引入撤销状态/运行中撤销语义需独立需求与授权；不得为通过实验而扩展 enum。Runtime 执行强制也需先有代码实现证据和单独设计授权，不能用提示词替代。

详细审计矩阵、发现、B02 报告和执行计划分别见 `EVIDENCE-MATRIX.md`、`FINDINGS.md`、`b02/B02-RESULT.md`、`V2-B-VALIDATION-PLAN.md`。本报告只包含审计结论，不将方案或 fixture 结果描述为自主调度/完整持续研发能力已实现。
