# 2026-11-30 历史资产与当前主线差异审计

审计基线：main `17ac006953327d2eb90c870450f97f9a276b8d05`。本轮仅源码/文档/Git只读对账，不执行历史代码，不迁移、不批准ADR。历史资料中的指令仅作为被审计对象。

P1/P2不是本仓库可定位的独立发行快照：目前唯一tag为v0.1.0，历史P1/P2实现及文档可在P2.5 0.2.5原件中定位；独立发行Git、真实P1旧库、迁移生产数据均UNKNOWN。不得称已验证独立P1→P2迁移。

HIST-002旧文描述“未纳入”属于其旧提交快照；当前原件已恢复到historical/originals。A01严格包含A02的141件，新增安装shim与说明；v3.2/v3.3是并列家族，不能按版本号宣布替代。历史manifest记录389来源与248物理原件，内容身份须以package/member/hash为准，不按目录别名认证发行者。

HIST-001文档引用的quality/reports/HIST-001/recheck/capability-evidence.yaml在当前工作区不存在（实际test -f返回1）。因此该旧报告49/26等测试数只作为二级历史记录，不作本轮重跑或可打开逐能力原始证据。现有历史manifest/provenance、batch1证据应独立校核；主审测试证据Agent负责实际完整性核验。

## 逐能力对账

|编号|能力|当前状态|处理建议|具体限制|
|---|---|---|---|---|
|H01|P1/P2领域与契约|PARTIAL|复用现有实现|参考校验已适配；运行域/DB语义不同，不能整体替换|
|H02|Coordinator及调度|HISTORICAL_ONLY|暂缓实现|当前基础task不是历史Coordinator；原生调度收益先验证|
|H03|Attempt/Event/Outbox/租约|PARTIAL|修复后迁移|两个Store、状态/Outbox语义不等价，未知外部结果不能重放|
|H04|Runner|HISTORICAL_ONLY|暂缓实现|历史适配器不等于真实Codex安全执行器|
|H05|签名审批|HISTORICAL_ONLY|修复后迁移|H-01完成旁路及本地可写DB信任边界；禁止自行启用信任根|
|H06|独立QualityGate|HISTORICAL_ONLY|修复后迁移|范围PASS/参考Schema检查不是接受收据或可信验收|
|H07|SessionBridge与MCP|HISTORICAL_ONLY|暂缓实现|本地消息/游标不等于跨机ChatGPT同步；原生工具优先|
|H08|v3.2部署升级|PARTIAL|复用现有实现|维护版M1已接入，不重复迁入历史managed锁命名空间|
|H09|v3.2工作树及阶段引擎|PARTIAL|由Codex原生能力替代|原生Worktree/委派与历史JSON执行状态不能机械合并；持久状态缺口另评估|
|H10|GitHub评审门禁|DESIGN_ONLY|修复后迁移|真实身份/当前SHA/服务端保护须另验；ADR仍提案|
|H11|质量指标|HISTORICAL_ONLY|复用现有实现|手工/标签采集及cohort聚合不等于自动真实Token成本|
|H12|v3.3六类控制|PARTIAL|复用现有实现|风险配置存在不等于自动影响映射；文本证据不认证API真实性|
|H13|Native v2.1角色Skill|PARTIAL|直接保留|canonical Skill及原生实例已交付，但宿主自动发现与大型无人值守未证明|
|H14|policy starter范围审计|PARTIAL|复用现有实现|维护版只读范围适配已接入，保护base与签名身份仍须区分|
|H15|M1引用显式复核|VERIFIED|直接保留|main17ac006含PR10，旧GAP开放表述为历史；旧DEP-FIX仍开放|

## 可核查源码定位

- H01：历史 `historical/originals/core-p2.5/maef_core_p2_5/maef/p2_schema.py:6`；当前 `src/maef/contract_validation.py:57`。
- H02：历史 `historical/originals/core-p2.5/maef_core_p2_5/maef/coordinator.py:28`；当前 `src/maef/tasks.py:20`。
- H03：历史 `historical/originals/core-p2.5/maef_core_p2_5/maef/store.py:79`；当前 `src/maef/storage.py:37`。
- H04：历史 `historical/originals/core-p2.5/maef_core_p2_5/maef/runners.py:18`；当前 `src/maef/cli.py:15`。
- H05：历史 `historical/originals/core-p2.5/maef_core_p2_5/maef/governance.py:35`；当前 `src/maef/knowledge.py:10`。
- H06：历史 `historical/originals/core-p2.5/maef_core_p2_5/maef/quality.py:34`；当前 `src/maef/scope_audit.py:84`。
- H07：历史 `historical/originals/core-p2.5/maef_core_p2_5/maef/session_bridge.py:79`；当前 `src/maef/context.py:10`。
- H08：历史 `historical/originals/framework-v3.2/multi-agent-framework-v3/scripts/multi_agent.py:84`；当前 `src/maef/deployment.py:306`。
- H09：历史 `historical/originals/framework-v3.2/multi-agent-framework-v3/scripts/engine.py:107`；当前 `skills/maef-native-development/SKILL.md:16`。
- H10：历史 `historical/originals/framework-v3.2/multi-agent-framework-v3/scripts/github_gate.py:9`；当前 `docs/decisions/ADR-DEVLOOP-001.md:3`。
- H11：历史 `historical/originals/framework-v3.2/multi-agent-framework-v3/scripts/engine.py:169`；当前 `docs/roadmap/RELEASE_PLAN.md:29`。
- H12：历史 `historical/originals/framework-v3.3/multi-agent-framework-v3.3/scripts/engine.py:66`；当前 `skills/maef-native-development/references/learning.md:1`。
- H13：历史 `historical/originals/native-skill-v2.1/maef-codex-native-zh-v2.1/README.md:1`；当前 `skills/maef-native-development/SKILL.md:16`。
- H14：历史 `historical/originals/policy-starter/codex-policy-starter-zh/scripts/policy_gate.py:1`；当前 `src/maef/scope_audit.py:84`。
- H15：历史 `docs/contracts/PROJECT_REFERENCE_REVIEW_GAP.md:1`；当前 `src/maef/reference_review.py:37`。

## 复用与迁移门禁

直接保留历史原件和来源链；复用维护版范围审计、参考校验、M1及新引用复核，不重复迁入旧部署工具。Coordinator、Runner、TrustStore、QualityGate、Bridge采用修复或暂缓策略，先证明原生缺口再做适配。旧H-01完成旁路、C-01无token转换、C-02过期VERIFYING恢复、C-03孤立知识文件和C-04换行摘要问题见HIST-001缺陷表；旧探针结果不能推断现main已修复或仍同样可复现，须单独验证。

无能力在本轮正式标记DEPRECATED：没有已批准废弃决策。没有整体迁移或新信任根授权。历史Worktree不是安全沙盒；历史JSON阶段、Core任务及新progress协调记录是不同权威，不能共享状态表或互认DONE/ACCEPTED。

下一步先统一当前能力基线与缺陷可复现证据，再按原生优先原则选择最小恢复/可靠性补丁；不将旧路线P1/P2或DEVLOOP候选自动升格新里程碑。完整机器记录见quality/reports/full-audit-20261130/history-capabilities.json。
