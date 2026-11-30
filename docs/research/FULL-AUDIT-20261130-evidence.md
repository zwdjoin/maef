# 全量能力审计：项目、质量与证据

基线main `17ac006`，2026-11-30。证据状态严格限定能力子范围；不是生产、业务或UIM批准。

本轮运行命令：`PYTHONPATH=src PYTHONDONTWRITEBYTECODE=1 /private/tmp/maef-contracts-py311/bin/python -m pytest -q tests`，真实输出及退出码保存在quality/reports/full-audit-20261130/maintained.*。

|编号|能力|状态|实现及验证入口|边界|
|---|---|---|---|---|
|A-01|独立框架及多项目复用|VERIFIED|src/maef/projects.py:24；tests/test_maef.py|独立Python包；项目路径显式传入，部署资源可用于多个项目|
|A-02|项目初始化|VERIFIED|src/maef/projects.py:24；tests/test_maef.py|初始化目录与模板；非已批准产品基线|
|A-03|项目模板管理|VERIFIED|src/maef/deployment.py:119；tests/test_deployment.py|包内模板及内容摘要|
|A-04|已有项目非侵入式部署|VERIFIED|src/maef/deployment.py:214；tests/test_deployment.py|计划先行，显式apply，保留已有文件|
|A-05|项目边车模式|VERIFIED|src/maef/deployment.py:132；tests/test_deployment.py|四份独立模板和锁，项目文件仅外部引用|
|A-06|框架版本锁定|PARTIAL|src/maef/deployment.py:192；tests/test_deployment.py|锁含版本和资源摘要；不等同可安装Git commit依赖锁|
|A-07|配置漂移检测|VERIFIED|src/maef/deployment.py:399；tests/test_deployment.py|audit区分受管漂移与项目引用变化|
|A-08|部署冲突保护|VERIFIED|src/maef/deployment.py:306；tests/test_deployment.py|同名、链接、缺失受管、计划后变化拒绝|
|A-09|框架升级及回滚|VERIFIED|src/maef/deployment.py:471；tests/test_deployment.py|新计划应用资源变更；日志恢复/回滚；本地合作锁范围|
|A-10|项目自有文件保护|VERIFIED|src/maef/reference_review.py:37；tests/test_reference_review.py|引用复核只改锁和操作元数据，专项核对bytes/mode/mtime|
|A-11|项目交接|PARTIAL|src/maef/deployment.py:572；tests/test_deployment.py|显式append和只读recover；追加与引用摘要双写中断缺口未修|
|A-12|项目审计|VERIFIED|src/maef/projects.py:8；tests/test_maef.py|读取Git与工程信息，部署audit为独立入口|
|A-13|候选集成管理|PARTIAL|src/maef/projects.py:45；tests/test_maef.py|显式候选锁/脚手架无覆盖集成，不认证批准|
|E-01|需求理解与验收标准|DESIGN_ONLY|skills/maef-native-development/SKILL.md:8；无自动验收引擎|规则指导Agent明确来源/标准，语义理解由Agent承担|
|E-02|需求偏离检测|PARTIAL|src/maef/scope_audit.py:84；tests/test_scope_audit.py|路径范围检测，不自动判断语义需求偏离|
|E-03|防止过度设计|DESIGN_ONLY|skills/maef-native-development/SKILL.md:29；无专门指标测试|先原生后补充的规则约束，不是自动检测器|
|E-04|需求与测试双向追踪|PARTIAL|src/maef/progress.py:139；tests/test_progress.py|变更任务测试引用校验；未解析全部代码/需求双向覆盖|
|E-05|范围审计|VERIFIED|src/maef/scope_audit.py:84；tests/test_scope_audit.py|Git差异与任务允许路径核对，不认证任务批准|
|E-06|契约校验|VERIFIED|src/maef/contract_validation.py:315；tests/test_contract_validation.py|22参考Schema及部分跨引用语义，非业务验收|
|E-07|自动化测试|VERIFIED|tests/；tests/test_*.py|维护套件及CI矩阵；通过不等完整业务验收|
|E-08|独立Quality Gate|HISTORICAL_ONLY|historical/originals/core-p2.5/；历史独立测试另审|当前没有接入可信独立验收收据闭环|
|E-09|CI质量门禁|PARTIAL|.github/workflows/ci.yml；GitHub Actions|Python多版本回归；服务端required checks保护未证明|
|E-10|签名审批与可信授权|HISTORICAL_ONLY|docs/decisions/ADR-DEVLOOP-001.md；当前签名信任链无验收|历史TrustStore等存在，当前actor/evidence不认证身份|
|E-11|三级治理|DESIGN_ONLY|.agents/；规则文档|强制/建议/人工决策约定不等系统强制权限|
|E-12|PR自动评审|DESIGN_ONLY|docs/research/DEVLOOP-001-研发闭环审计与设计.md；无当前自动评审闭环验收|评审提供方候选，当前需原生Agent人工协调|
|E-13|PR合并治理|DESIGN_ONLY|docs/decisions/ADR-DEVLOOP-001.md；无自动合并验收|当前SHA/可信主体/保护策略门禁仍候选|
|E-14|测试失败自动修复|PARTIAL|skills/maef-native-development/SKILL.md:20；真实原生库存样例证据|原生Agent可修复复验，无持久自动调度服务|
|E-15|回归检测|VERIFIED|.github/workflows/ci.yml；tests/|现有回归测试发现行为变化，未保证所有领域覆盖|
|E-16|交付验收|PARTIAL|src/maef/progress.py:139；tests/test_progress.py|DONE需同SHA PASS记录；记录一致性不证明执行真实性|
|E-17|质量基线管理|PARTIAL|quality/reports/；历史原件检查及现有测试|保存基线报告，不存在统一自动质量基线比较系统|
|F-01|需求偏离率|HISTORICAL_ONLY|historical/originals/framework-v3.2/multi-agent-framework-v3/scripts/engine.py:169–207（历史原件）；历史tests/test_engine.py未定位metrics专门断言；本轮仅静态复核算法，未运行历史指标测试|engine.metrics按任务requirements_inspected/rejected计算；独立observations存在checked分母时按(task,source_url)去重覆盖。分母为空返回null，不是0%。 当前未接入。|
|F-02|返工率|HISTORICAL_ONLY|historical/originals/framework-v3.2/multi-agent-framework-v3/scripts/engine.py:169–207（历史原件）；历史tests/test_engine.py未定位metrics专门断言；本轮仅静态复核算法，未运行历史指标测试|engine.metrics仅纳入完成后成熟14天任务，rework_count>0或human/ci observation计返工；口径成熟窗口非全部交付。 当前未接入。|
|F-03|回归问题率|HISTORICAL_ONLY|historical/originals/framework-v3.2/multi-agent-framework-v3/scripts/engine.py:169–207（历史原件）；历史tests/test_engine.py未定位metrics专门断言；本轮仅静态复核算法，未运行历史指标测试|engine.metrics仅纳入完成后成熟30天任务，defects.regression或human/ci observation计回归；缺采集不等无回归。 当前未接入。|
|F-04|完整交付时间|HISTORICAL_ONLY|historical/originals/framework-v3.2/multi-agent-framework-v3/scripts/engine.py:169–207（历史原件）；历史tests/test_engine.py未定位metrics专门断言；本轮仅静态复核算法，未运行历史指标测试|engine.metrics对completed_at-created_at计算小时，线性插值得p50/p90；无完成样本返回null。 当前未接入。|
|F-05|Token与执行成本|DESIGN_ONLY|docs/roadmap/RELEASE_PLAN.md；未定位当前指标采集/计算测试|经验规则与反馈可手工维护；未发现统一口径、采集器及可重算指标流水线|
|F-06|自动指标采集|HISTORICAL_ONLY|historical/originals/framework-v3.2/multi-agent-framework-v3/scripts/metrics_ingest.py:6；scripts/github_sync.py:8；本轮静态检查，无当前自动采集验收|历史metrics_ingest.py及github_sync.py存在来源链接观测写入和GitHub标签分类；未接入当前主线 当前未接入。|
|F-07|历史基线比较|DESIGN_ONLY|docs/roadmap/RELEASE_PLAN.md；未定位当前指标采集/计算测试|经验规则与反馈可手工维护；未发现统一口径、采集器及可重算指标流水线|
|F-08|质量持续改进|PARTIAL|docs/roadmap/RELEASE_PLAN.md；未定位当前指标采集/计算测试|经验规则与反馈可手工维护；未发现统一口径、采集器及可重算指标流水线|

## UIM与合并状态

本轮GitHub接口核对UIM #2仍OPEN，head43d6b5f；#3仍OPEN，head60d1a77，base为#2分支。不能把merge_commit_sha预计算值当已合并。当前UIM main未因这两PR部署。#3独立试用报告记录首次apply及引用复核成功，不等正式适配或M0放行。此前真实CI：macOS/Linux bootstrap通过，strict冻结检查因15/15原文缺失或未批准、产品验收未满足而exit2；本轮不改UIM或重跑其业务。

## 已知缺陷及证据边界

部署先建操作目录后journal，可能遗留无journal目录；clean只接受终态journal。handover先append后锁摘要更新存在双写中断缺口。reference-review对未知目录拒绝、不盲重放，未宣称上述旧缺陷关闭。服务端保护查询此前403，不得将工作流成功当强制保护已生效。框架版本0.1.0仍是原型，不以30类旧矩阵分类推算生产完成率。

## 建议

优先补可复现的部署恢复缺口与一致性回归；Metrics先定义数据源和口径，再按真实使用价值决定采集。自动合并、签名信任、额度恢复仍候选，不能因当前审计直接实施。

### 历史指标补核

已直接复核framework-v3.2 engine.py:169–207，确认需求偏离、14d成熟返工、30d成熟回归与lead-time p50/p90真实算法；同时定位metrics_ingest.py与github_sync.py采集脚本。此前笼统DESIGN_ONLY不准确，已将F01–04/F06改为HISTORICAL_ONLY。算法存在不证明输入可信、自动采集运行成功或已接入当前MAEF；历史指标专项验证UNKNOWN。Token成本来源仍未确认。
