# MAEF全量能力基线、缺口与候选研发规划

日期2026-11-30；审计基线main `17ac006953327d2eb90c870450f97f9a276b8d05`，独立分支`audit/full-capability-20261130`。状态：AUDIT COMPLETE / PLAN PROPOSED（独立评审记录另见证据目录）。本轮仅审计、证据核查和文档；没有功能实现、ADR批准、历史迁移、UIM升级、发布或合并授权。聊天清单只是覆盖输入，不是能力事实。

## 当前统一能力入口

复用`docs/restoration/CAPABILITY_STATUS_AFTER_PR3.yaml`，在原30类及M1历史快照后增加`full_audit_20261130`。新条目编号`FA-A-*`至`FA-F-*`逐项覆盖用户六组功能，另有`FA-X-*`维护工具扩展项。每项保留来源、范围、状态、当前/历史、版本分支、代码位置、测试/证据、缺陷、依赖、原生归属、自研必要性、重复/迁移与建议。旧条目不改写成今天的事实；不能把两个时期的分类相加计算完成率。

- 当前源码细审：`FULL-AUDIT-20261130-current.md`，覆盖角色/执行/知识46项。
- 项目/质量/指标与验证：`FULL-AUDIT-20261130-evidence.md`，覆盖38项。
- 历史资产差异与处置：`FULL-AUDIT-20261130-history.md`及`quality/reports/full-audit-20261130/history-capabilities.json`。
- 架构依赖、权威和原生边界：`FULL-AUDIT-20261130-architecture.md`。
- 原始命令与Git/PR/测试证据：`quality/reports/full-audit-20261130/`。
- 后续路线更新在原`docs/roadmap/RELEASE_PLAN.md`；首批候选细化在原`management/tasks/DEVLOOP-001-实施与验收计划.md`，不建立平行批准队列。

## 已确认能力基线

main已包含独立包/初始化、候选无覆盖集成、M1部署/sidecar/漂移/冲突/恢复、范围审计、22参考Schema校验、维护Skill随版同步、进度账本及显式引用复核。知识capture→propose→approve→publish、SQLite任务/revision/lease/event/outbox和有界上下文是当前原型能力，不能合计为已验收的自主执行链。

原生Agent负责推理与角色委派、开发/测试/评审和可用宿主工作目录；MAEF提供项目规则、持久记录和确定性检查。当前原生实例和库存案例支持“可开展真实协作”的限定事实，不证明大型系统无人值守、独立权限隔离或跨限额自动继续。官方资料仅作外部机制边界：

- [子Agent](https://learn.chatgpt.com/docs/agent-configuration/subagents)：说明宿主管理及委派，MAEF不应重复建设角色执行服务。
- [Git worktree](https://learn.chatgpt.com/docs/environments/git-worktrees)：支持工作目录分离，不能替代执行权或安全沙盒。
- [Skill](https://learn.chatgpt.com/docs/build-skills)：支持按需读取规则和资源，文件交付不等实际调用。

历史Coordinator、Scheduler、Runner、QualityGate、TrustStore、SessionBridge/MCP以及v3.2质量算法真实存在；其中维护运行接入程度各不相同。P1/P2在P2.5原件中可定位，独立发行/真实旧库证据为UNKNOWN。历史质量算法含需求偏离、返工、回归和交付时间；应复用核查，不能因当前未接入就重新设计同一算法。自动真实Token/费用采集及可信基线比较仍无当前端到端证据。

## 功能缺口与影响

|缺口|可核查依据|影响与候选处置|
|---|---|---|
|部署首次journal前窗口/无日志目录|deployment.apply先建stage/backup后journal；clean需要终态journal|保留未知结果阻断；FA-T01先补所有权和恢复语义，不能删目录重装|
|交接追加/锁摘要双写|deployment.handover先append再persist锁|中断可能漂移；FA-T02修复前UIM试用避开该工具，不把reference-review当未知追加的自动采纳|
|任务活跃转换执行权不统一|tasks.transition:40–54与verify:91–99；HIST-001 C-01|通用转换不要求token，不能宣称所有路径均有lease/fencing保护；FA-T04兼容设计后专项修复|
|过期VERIFYING缺少恢复去向|tasks.recover:116–127及HIST-001 C-02|不能安全自动继续；先定义待复核/作废，不盲目重跑外部副作用|
|知识正文/索引/来源非同一事务|knowledge.capture/reconcile；ARCHITECTURE最终一致性段及HIST-001 C-03/C-04|Git不足以重建全部来源/批准；FA-T03只读双向盘点先补证据，缺原始元数据为UNKNOWN|
|历史治理与当前接线缺失|HIST-001专用验签/Gate及通用完成旁路记录；DEVLOOP ADR|历史函数存在不等可信当前服务；先离线证据门禁，禁止自述批准|
|原生加载/停止/限额恢复边界|UIM试用加载未验证、当前无持久额度执行链|先宿主探针与真实缺口复现，未知额度不承诺自动继续，不重建模型循环|
|指标定义/来源/自动采集不完整|v3.2 engine.metrics与当前无运行适配|保留算法，先统一分母/时间窗/真实来源，缺样本不报质量百分比|
|旧证据引用缺失和旧状态混杂|HIST-001 capability-evidence.yaml不存在，旧M1待合并字样|不可将旧总结当新执行；本矩阵绑定基线，分开原件/提案/维护适配|

## 验证与状态边界

本轮在准确main17ac006运行维护测试：176 passed、38 subtests passed，exit0；历史完整性PASS_ORIGINALS_AND_BOUNDARIES，Skill同步PASS。命令、退出码及原始输出见证据目录。没有把历史49/26等计为本轮执行，没有重跑真实模型、历史迁移或UIM产品验收。静态代码审计与真实测试证据分开标注，VERIFIED只覆盖行内限定功能。

Git/Tag/worktree已取证；唯一可见正式tag为v0.1.0（包版本仍0.1.0），不能把P2.5目录、Schema1.1、历史DB版本、Skill版本合并成一条发行升级链。PR10已合入main；其它本地feature分支保留不等尚未合入，应按祖先关系/远端PR逐项解释。UIM #2/#3本轮API仍OPEN，#3基于#2分支，隔离worktree已部署不等UIM main已部署。此轮不延续此前合并授权，不合并UIM PR。

## 需要人工裁决的事项

1. D1/D3：正式定义、SQLite执行与JSON协作记录的权威和映射。建议保留分层，先隔离适配，不原地迁未知库；审批仅阻塞相关接线，不阻塞当前模板/文件工具。
2. D2/DL-D2：可信批准主体、信任库管理者、撤销规则、独立验证器身份。Agent文字或可写DB不是信任根；本轮不要求用户交付密钥。
3. DL-D3：是否需要真实自动合并，以及repo/路径/风险/期限/预算/撤销/服务端保护。建议保持默认禁用，先离线门禁和只读观察。
4. 实际宿主/原生工具验证范围与模型预算；没有额度接口时保持UNKNOWN，不承诺定时自动续跑。
5. 历史迁移需要真实P1样本库/发行来源；获取不到时可研究适配，不宣称生产迁移通过。
6. 指标观测与Token/费用来源、隐私和保留策略；先做显式样本，不默认持续采集。
7. 是否授权首批候选FA-T01/02/04/05/06。它们是独立可选批次，不因本轮规划进入正式任务或新里程碑。

没有已批准废弃决定，所有“原生替代/暂缓/重设计/迁移”均为处置建议，不删除原功能、历史和测试。

## 推荐下一项

推荐FA-T01 / DEP-FIX-A：修复现有部署首次持久日志和未知操作目录边界。它已有真实使用场景和源码缺口，可在临时项目通过中断注入及项目文件保持验证，不依赖签名信任、数据库迁移、生产Runner或UIM产品开发批准。FA-T02交接双写为紧邻候选；正式执行接线前必须处理FA-T04任务执行权和过期状态语义。若目标改为自主PR闭环，先申请DL-01离线证据门禁，不直接启用自动合并。

## 协作与评审证据

/root负责架构、依赖、统一矩阵、候选路线及状态；current_audit审当前源码；history_audit审历史；evidence_audit审测试及外部PR事实；consistency_review独立核对最终一致性。各作者输入是待交叉验证材料，主Agent已核查关键实现位置及历史metrics源码，独立评审记录在quality/reports/full-audit-20261130/REVIEW.md。

本轮发现一次证据文件命名碰撞：两子任务最初都写history.json，现明确history.json仅为原件完整性输出，历史能力记录恢复为history-capabilities.json，评审按分工路径复核；不冒充两份证据相互独立。未以更改框架Skill或产品代码掩盖协作问题。
