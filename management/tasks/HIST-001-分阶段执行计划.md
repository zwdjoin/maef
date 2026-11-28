# HIST-001 分阶段最小执行计划

> 优先级已调整：先执行HIST-002全量成果对账与恢复优先计划；EVID-04、DESIGN-03和原型新增实施后置。下表保留为HIST-001历史建议，不是当前恢复阶段的启动顺序。见HIST-002-恢复优先开发计划.md。

评审建议，非架构/实施批准；起点97766e6。当前用户已授权只读证据复核、文档完善及独立合成验证，故EVID/DESIGN任务无需等待ADR批准；涉及核心代码/契约变更的IMPLEMENT任务按具体决定设前置。所有验证均不得访问/修改UIM、覆盖历史原件、发布版本或合并main。

## 1. 当前可开展与已完成任务

| ID / 状态 | 目标与范围 | 前置条件/依赖 | 输入与交付物 | 验收 | 验证命令 / ADR依赖 |
|---|---|---|---|---|---|
| EVID-01 / 本轮完成 | 重跑15/49/26及原探针，只执行新历史副本 | 本地原件、已有隔离依赖；摘要相符 | 原始manifest→recheck/commands.json、original-integrity.json | 命令/导入路径/节点数可定位，原件不变；失败不隐藏 | `.venv/bin/python quality/reports/HIST-001/recheck/recheck.py`；无ADR批准依赖 |
| EVID-02 / 本轮完成 | 17能力源码/测试定位，区分四种事实轴 | EVID-01 | 原矩阵→capability-evidence.yaml及复核报告 | 每项列可定位符号或明确“不存在”，不把测试名当行覆盖率 | `review_checks.py`（见下）；无ADR批准依赖 |
| DESIGN-01 / 本轮完成 | 十项ADR逐项评审，不改批准状态 | EVID-01/02 | 原ADR→HIST-001-ADR评审意见.md | 每项有问题、理由、兼容/治理/恢复、证据、依赖、建议结论 | `review_checks.py`；无批准依赖 |
| DESIGN-02 / 本轮完成 | P0契约v2与19族33个场景设计 | C-03/C-04、原P0提案 | 契约/输入语义→v2、p0-01-scenarios.yaml | 身份/版本/重复/未知/过期/中断/无写均可测试；不声称已实现 | `review_checks.py`；无批准依赖 |
| EVID-03 / 本轮完成 | SQLite只读原语及知识换行/来源边界夹具 | 仅临时合成目录 | probe源码→sqlite-readonly-result.json、knowledge-boundary-result.json | 写SQL被拒绝/中断重读/缺库不创建；C-04实际复现；明确不是扫描器验收 | 运行同目录sqlite_readonly_probe.py和knowledge_boundary_probe.py；无批准依赖 |
| EVID-04 / 可立即开展，下一任务 | 在新历史副本验证全局容量竞争/过期queued意图的边界，使用Fake/Patch夹具，不调用真实模型 | EVID-01定位成功；不修改原件/核心 | historical Coordinator/Store→新capacity_expiry_probe.py及结果 | 固定并发屏障重复运行；列实际领取数/状态/epoch；区分queued-expired与in_flight unknown；若不复现风险如实记录 | 后续由该任务创建并运行`.venv/bin/python quality/reports/HIST-001/recheck/capacity_expiry_probe.py`，再用历史解释器/新副本；无ADR批准依赖 |
| DESIGN-03 / 可立即开展 | 把K4和报告中断/截断/旧run_id的场景转为独立夹具/预期样例，不接生产入口 | DESIGN-02 | 33场景→合成输入清单与审阅用expected报告 | 不含项目真数据/私钥；样例显式SYNTHETIC；缺/错字段不冒充真实执行 | 后续创建`quality/reports/HIST-001/recheck/fixture_design_check.py`并执行；无ADR批准依赖，不冻结生产Schema |

未来任务的验证脚本路径是**该任务应创建的交付物**，目前EVID-04/DESIGN-03命令NOT_RUN，不宣称文件已存在。已存在并可立即重跑的命令在第3节列出。无需等待用户决定即可继续证据与夹具工作，但不要把研究夹具变成核心实现。

## 2. 依赖具体决定后的最小实现任务

这些任务当前**不在本轮实施范围**。收到对应限定决定与实施授权后再开发，不要求十项ADR全部批准。

| ID | 目标/允许候选范围 | 前置与具体决定 | 输入/交付物 | 验收与验证命令（未来） |
|---|---|---|---|---|
| P0-I01 | 新只读输入层：静止快照/manifest/当前知识表读取；不导入可写Store，不改旧schema | ADR-01/02限定条款、08/09边界；Q-02选择A、Q-06显式预算；明确新增模块/测试授权 | 契约v2→候选src/maef/knowledge_audit_read.py与tests/test_knowledge_audit_read.py | 预检失败不建库/目录/sidecar；外部路径不读；`.venv/bin/python -m unittest discover -s tests -p 'test_knowledge_audit_read.py' -v` |
| P0-I02 | 纯检测规则：孤立/缺失/重复/状态/审批/发布/双摘要；不修复 | I01；Q-03全.md、Q-05检查深度、Q-08换行策略；ADR-04仅非可信身份约束，无需实施签名系统 | 只读结构/文件字节→纯检测模块及参数化用例 | AC-01～06/11～13/19与确定性排序，遗留数据不写；`.venv/bin/python -m unittest discover -s tests -p 'test_knowledge_audit_rules.py' -v` |
| P0-I03 | 报告序列化、身份/摘要/新鲜度、中断/无有效报告模型；不写审计DB | I02；Q-04输出/退出码、v2身份/摘要语义明确；实施授权 | 检测结果→report模型、摘要与消费者样例测试 | AC-08/14～18；同输入semantic_digest相同，partial不得CLEAN；`.venv/bin/python -m unittest discover -s tests -p 'test_knowledge_audit_report.py' -v` |
| P0-I04 | 新knowledge audit CLI在创建Store前分流；保持旧reconcile语义 | I01～03；Q-02/Q-04接受独立入口；明确cli.py最小改动授权 | 只读API→CLI参数/文档和负向进程测试 | 0/1/2/3退出与完整JSON一致；缺库/预算/取消无写；`.venv/bin/python -m unittest discover -s tests -p 'test_knowledge_audit_cli.py' -v` |
| P0-V01 | 集成19族33场景、只读挂载和写调用审计、完整回归 | I01～04；隔离OS验证环境可用；不要求发布授权 | 新CLI+合成快照→不可写证明、审计及回归报告 | AC-09 OS检查不得以哈希替代；所有场景明确结果；`.venv/bin/python -m unittest discover -s tests -v`、`.venv/bin/python scripts/verify_environment.py`；OS探针平台命令由验证任务依据实际环境记录 |
| SEC-I01 | H-01/C-01/C-02修复设计与受信API改动另案 | ADR-03/04/07限定决策和修复授权；不混入P0 | 重现证据→保护状态/租约策略及负向测试 | 所有受支持完成入口无授权拒绝；过期/旧epoch拒绝；待明确来源实现后指定目标测试命令，不伪造当前可执行修复命令 |
| MIG-D01 | 真实P1/P2数据无损迁移设计深化，非执行 | ADR-09建议修订；真实脱敏旧库/来源是具体输入缺口 | 新只读样本→字段/事件/关系损失清单 | 无真实样本不能称迁移验证完成；只读SQL检查命令需绑定样本版本后记录 |
| COMPAT-D01 | 框架侧版本/格式兼容清单，可先研究；真正UIM升级另案 | 格式清单无ADR批准依赖；升级须ADR-10裁决+UIM独立授权 | 历史/current契约→差异与回滚验证要求 | 本轮及框架侧研究不访问UIM；不标兼容通过；仅清单/引用检查 |

依赖链：EVID/设计可继续 → 具体Q项与限定ADR条款裁决+实施授权 → I01 → I02 → I03 → I04 → V01。ADR-06/10暂缓不阻塞P0。OS环境缺失仅阻塞V01对应层，不妨碍纯检测夹具/单测；V01未全验收仍不能宣称端到端只读满足。

## 3. 当前已有命令

```bash
.venv/bin/python quality/reports/HIST-001/recheck/recheck.py
.venv/bin/python quality/reports/HIST-001/recheck/sqlite_readonly_probe.py
.venv/bin/python quality/reports/HIST-001/recheck/knowledge_boundary_probe.py
/private/tmp/maef-hist-001/venv/bin/python quality/reports/HIST-001/recheck/review_checks.py
```

这些脚本使用明确本机路径和已有隔离依赖；缺历史venv时只记录真实阻塞，先在新临时环境恢复依赖，不装进当前环境或原件。它们执行研究/验证，不实现或修复P0扫描器。

## 4. 需要集中裁决的最小决策包

1. 是否限定接受ADR-01/02的P0语义及08/09只读隔离边界？推荐限定，不一揽子批准迁移。
2. P0首版是否选择静止快照端到端只读、独立audit入口、显式预算与0/1/2/3退出？推荐是，旧reconcile保持原行为；在线/默认大库参数后置。
3. 是否接受全.md盘点、完整关系检查、legacy+raw双摘要、不确定信息不CLEAN？推荐是，source_ref未知不补造、C-04不改原数据。
4. 以上裁决后是否另发明确I01～I04允许路径/测试范围的实施授权？推荐独立记录；本轮不据建议自行开发。

其余ADR建议：02/08建议接受；01/03/04/05/07/09建议修改后接受；06/10建议暂缓。原文及逐项证据/前置问题见docs/decisions/HIST-001-ADR评审意见.md，均仍PROPOSED。
