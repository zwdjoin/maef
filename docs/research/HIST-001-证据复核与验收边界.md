# HIST-001 证据复核与验收边界

状态：评审工作记录，非架构批准。源成果13306414b8d9a942dd577ba19166375b8ff749af已定位；本轮起点97766e6c07365835c726c6c3f6f6bde031f6b9c6，评审分支原工作区干净。

## 复核方法及实际结果

读取根目录四入口、原评审报告/矩阵/迁移设计/十项ADR/P0草案及相关源码与测试。历史源码原件与首次asset-manifest匹配；本轮从原件创建新临时副本，复用已有隔离依赖venv，通过PYTHONPATH和import路径输出确认执行新副本，不在历史原件或UIM执行。保留命令/环境/退出码，未使用测试名或旧总结替代执行结果。

证据：`quality/reports/HIST-001/recheck/commands.json`（实际重跑、收集节点及缺陷探针）；`original-integrity.json`（原件摘要）；`capability-evidence.yaml`（17项逐符号/逐测试定位及文件摘要）；`sqlite-readonly-result.json`、`knowledge-boundary-result.json`（新增独立夹具探针）。所有路径均在本仓库，不要求访问UIM。

| 套件 | 本轮实际结果 | 验证对象 | 不能推断 |
|---|---|---|---|
| 当前unittest | 15项通过，退出0 | Project 4项、Knowledge 6项、Task 3项、Feedback/Context 2项 | 无真实并发去重、完整只读入口、断电恢复或新P0契约验收 |
| 历史Core/P2/Bridge | 49项通过，退出0；收集49节点 | Core18项：通用加载、CAS/Fake/Mock/作用域；P2 15项：签名/Gate/PatchRunner/合成升级；Bridge16项：本地会话/MCP/游标/触发器事务/脱敏 | 不是独立P1/P2发行版验证；不是实际Codex或UIM闭环；不能抵消H-01 |
| contracts参考层 | 26项通过，退出0；收集21+5 | 21项契约与参考语义；5项ReferenceStore事务/CAS/幂等/租约与pending intent保留 | 不是maef.store.Store；不是真实外部Outbox投递/重放验收 |
| 配置检查 | 退出0 | 当前隔离配置/知识会话/SQLite/反馈导入 | 没有正式JSON Schema或实际UIM适配认证 |
| 原C/H探针 | 两组退出0，再次出现原输出 | C-01/C-02/C-03/H-01及H-02文本身份边界 | 退出0表示成功复现缺陷，不是产品PASS |

本轮没有真实Runner/原生角色加载/生产WAL迁移/OS挂载隔离/云端新提交结果证据；这些仍未验证。旧CI证据属于其指定commit，不转用于新契约实现。

## 17项能力逐项证据与边界

详细文件 `quality/reports/HIST-001/recheck/capability-evidence.yaml` 为每项给出当前/历史源码绝对路径、符号行号、摘要、测试函数定位、当前支持状态和验收缺口。主能力矩阵增加了独立复核字段，保留原策略供评审；这些不是代码行覆盖率。

| 能力 | 本轮确认 | 未满足的验收/关键限制 |
|---|---|---|
| CAP-01 加载/锁 | 两代入口存在，候选JSON/旧YAML夹具校验有测试 | 开发manifest不是真实发布来源 |
| CAP-02 契约 | 当前SQL/局部验证；历史v1.1/p2/p2.5校验与参考回归存在 | 同名对象/表不等价，不能混合DB |
| CAP-03 Coordinator | 历史sync/plan/schedule/dispatch及离线/并行测试存在 | 当前无运行时实现；全局容量竞争与真实执行未验证 |
| CAP-04 状态机 | 当前/历史状态转换与签名接受测试存在 | H-01通用API完成旁路、C-01无token转VERIFYING |
| CAP-05 SQLite | 两套存储和历史migrate存在 | 真实P1原库缺失；P2改meta测试不能证明P1升级 |
| CAP-06 revision/lease | 当前token、历史CAS/epoch/heartbeat存在 | C-02；错epoch测试名含expired不等于完整时钟/心跳恢复验收 |
| CAP-07 Event/Outbox | 当前PENDING通知、历史runner.start意图/unknown隔离存在 | 两类Outbox语义不同；外部效果未知不能安全自动重放 |
| CAP-08 治理 | 文本批准与历史Ed25519专用验证有测试 | 历史完成仍有通用入口旁路；本地可写DB非信任根 |
| CAP-09 Gate | 历史候选/摘要/命令/集成提交约束有负向测试 | 全树/环境/外部认证不足；PatchRunner并非真Codex |
| CAP-10 Bridge | 本地会话、消息、游标、stdio MCP、触发器回滚有实现和测试 | 非跨机聊天传输；非批准入口 |
| CAP-11 Runner | 历史CLI适配及Mock失败关闭实现存在 | 本轮未运行真实模型；旧probe不证明sandbox |
| CAP-12 原生协作 | Skill/六角色/工作流资产存在 | 仅原有语法记录，未激活或实际加载验证 |
| CAP-13 Worktree | detached checkout/路径检查夹具有实现 | 非安全沙盒，共享Git/OS用户资源 |
| CAP-14 测试/恢复 | 可重复运行及unknown对账/合成备份测试存在 | 没有kill/断电/磁盘损坏/跨代真实数据全恢复 |
| CAP-15 知识 | 当前capture到publish与基础reconcile存在 | C-03；本轮C-04换行歧义；部分来源元数据仅DB保存 |
| CAP-16 UIM适配 | 当前候选集成/反馈、历史通用loader存在 | 无真实UIM薄映射兼容验收，本轮未访问UIM |
| CAP-17 Context | 有界文档摘要和Bridge派生handoff存在 | 语义/来源不同，不等于完整恢复；大任务字段总预算未全面测试 |

## 历史遗漏与语义差异补正

1. P1/P2文档和对应实现存在于P2.5快照，但无独立Git版本或真实旧库。必须分开记录“历史能力存在”和“该发行版通过”。本轮不能补造发行历史。
2. 之前矩阵对MCP仅简写stdio，现补充BridgeMCP及`test_mcp_stdio_roundtrip/test_mcp_no_governance_mutations`定位。该端点仅协作动作，不提供批准、任务状态变化或任意执行。
3. 参考层 `test_outbox_replayed_after_restart_and_no_duplicate_intent` 实际只验证pending意图保存及命令去重，未执行外部副作用。历史执行层 `reconcile_unknown` 则将in_flight置needs_reconciliation；两者并非一套投递/重放协议。不能从26项推断真实runner.start可自动重放。
4. 历史版本轴pyproject0.2.5、manifest1.1.0（夹具）、contracts1.1、DBp2.0、Bridgep2.5与Skill2.1须分别登记；不按数字推演迁移关系。
5. 当前capture文件头不含source_ref、proposed_target或审批记录；source_ref在SQLite。Git原文足以恢复正文，不足以无损重建全部来源/状态/批准。迁移设计应明确保留这些DB原始元数据，未索引文件的缺失元信息必须为UNKNOWN，不得从头部或聊天猜测补齐。

## 缺陷与迁移设计追踪

| 缺陷 | 本轮证据/影响 | 建议措施与迁移前门禁 |
|---|---|---|
| H-01 Major | planned→completed，acceptance=None；同原探针 | 受信API/DB边界+保护完成状态；无Gate/签名不得提升；不是声称能限制拥有DB写权限的管理员 |
| C-01 Major | 无token调用transition仍到VERIFYING | 所有活跃执行转换统一租约校验；旧执行令牌不能迁入新域 |
| C-02 Major | VERIFYING过期recover拒绝 | 定义过期待复核/作废策略和故障注入，不自动重试外部副作用 |
| C-03 Major | 孤立文件存在而reconcile返回ok=true | 双向只读盘点；未索引报告不自动导入/删除/批准 |
| C-04 Major（完整性误判） | direct capture('alpha\r\nbeta')后文件未变，approve仍报正文已变化；源码/探针见knowledge-boundary-result.json | 明确原始字节摘要与legacy文本摘要；将已知换行歧义单独报告，不伪称正文被篡改；不在本轮修复 |
| H-03 Major / H-04待验证 | 旧manifest仍夹具；P1升级样本仍不足 | 发布来源证明、原库只读预检/副本迁移和逐行对账；不能以现有49项放行 |

迁移设计原稿已覆盖H-01/C-01/C-02/C-03的大方向，但缺少明确缺陷→门禁追踪、元数据不可全重建和换行语义说明；本轮已补充。P0-01只检测这些知识不一致，不负责修复任务治理缺陷。

## SQLite只读可行性探针限制

临时rollback-journal夹具上，mode=ro&immutable=1 + query_only读取成功；INSERT被拒绝、进度中断后可重新读取、缺失DB未创建，前后内容/mtime/模式/目录清单不变且无sidecar。证据sqlite-readonly-result.json。该探针不是P0扫描器、不是活动WAL/跨文件一致快照或OS syscall审计；只支持“值得采用该原语做后续候选试验”，不等于端到端只读验收已通过。
