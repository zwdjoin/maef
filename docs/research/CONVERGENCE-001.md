# MAEF/UIM职责收敛与分阶段开工

2026-11-30；本轮仅通用工具收敛、薄适配及候选方案。MAEF基线d664544；UIM基线PR6 ca23a05（main fa3c403），PR6未合并。两个原工作区保留，不修改其脏树或分支。来源快照见quality/reports/convergence-001/。

已读取主线能力矩阵CAPABILITY_STATUS_AFTER_PR3.yaml及full-audit-20261130，现有progress、scope-audit、contract_validation、reference_review契约/代码；本次不重复建设这些工具。HIST原件不变，最新引用复核已存在，不沿用旧聊天“缺少接口”的结论。UIM PR6的14契约、24任务、18路径建议及独评记录位于其engineering/reports/m0-engineering-20261130；源码ca23a05。候选不是批准。

## 职责和迁移映射

|职责|归属及源码依据|本次动作|
|---|---|---|
|产品契约：身份/时间/错误/ABI/内存/HAL-Provider/能力/能源/消息/安全/业务执行权/RNG/快照/序列化编码|UIM contracts/ct-001至014.candidate.yaml；engineering/candidates/m0-contract-baseline-20261130；公共include/schemas及experiments/mvp-s1/include/uim_s1.h|全部留UIM；不移植到MAEF、不冻结；每批按直接依赖批准|
|需求任务测试提交证据关联|MAEF src/maef/progress.py与PROJECT_PROGRESS.md|复用现有账本，不替换正式任务或新建库|
|范围/参考契约/引用复核|MAEF scope_audit.py、contract_validation.py、reference_review.py|继续调用；范围PASS/Schema通过/引用更新均不授予验收权|
|候选证据结构/摘要/路径/提交绑定|UIM tools/m0/gates.py原通用evaluate与confined|提取到MAEF candidate_evidence.py；UIM只委派，不整体复制工具|
|门禁及任务覆盖、产品时间Schema、候选加载|UIM gate_policy.yaml、check_task.py、tests/m0、time.uint64.schema.json|保留薄适配及产品测试；同CLI/退出码，不改变mandatory名单|
|批准状态/版本/评审/恢复|MAEF现有knowledge/progress/deployment加原生独立评审；可信签名/全自动验收仍缺接线|复用记录与恢复；不把reviewer字符串提升成认证|

业务执行权是设备/Runtime安全与产品状态语义；开发执行权是工程任务范围、版本、租约/授权及worktree。二者ID、时钟、token和状态不能转换或互认。S1局部原生执行例外不证明全UIM scheduler/lease/runner接入。

## 三层条件与现行M0逐项映射（建议，未生效）

当前gate_policy required/release名单完整保留。分类只说明准备/最终验收位置；现行strict仍照原规则阻断。

|现行要求|层级/处置|开工前或最终验收|
|---|---|---|
|sources|B/C保留，按直接受影响产品规范逐批恢复/批准；全量来源最终验收|下一批所依赖原文/批准开工前；15份全量freeze属最终C，放宽现行全局门禁须另批|
|baseline、contract_review|B/C保留，具体契约版本+摘要+批准来源；候选不能代替原规范|依赖契约开工前；完整公共基线最终C|
|task_definitions|A保留：准确任务/允许路径/输出/测试/依赖；18路径仅建议|开工前；有效权限未扩大|
|executable_acceptance|A/B/C拆分提案：当前批可执行测试入口前置，业务阈值按直接契约，完整集成最终|不得以候选脚本PASS充当产品验收|
|maef、runner、framework_e2e|A保留独立worktree/授权/证据/恢复；全量调度适配延后候选|现行强制条款继续有效，只有已批S1局部例外可采用原生模式；未获例外任务仍阻断|
|independent_review|A/C保留，准确实现SHA独评，问题关闭后交付|每批交付前及阶段最终|

|release G0–G11|C全部保留，按原阶段/发布条件；禁止移除必需组|最终阶段验收；是否适用于某开工批次需批准映射|

A还须独立工作区、明确范围、真实构建测试入口、证据、独评、交接恢复；满足A只允许有效授权的工作。B只要求下一批直接依赖的已批准局部契约，不自动解除其他领域阻塞。C为M0/M1完整交付，局部通过不能计整体完成。任何调整A01～A10或strict映射须在UIM原CR-M0-001～005内逐条决定，不另造审批系统。

## 分批方案

1. 本轮：候选纯函数通用化及UIM兼容包装；临时项目合成测试，真实UIM仍BLOCKED。MAEF API先独立PR；UIM PR堆叠PR6并明确依赖MAEF固定提交，回退可恢复PR6的旧包装，删除新依赖，不改状态库。
2. 下一批推荐UIM S1现有组件验收/CLI依赖决策准备：组件已在experiments/mvp-s1，ROOT_REVIEW.md绑定7b44b24，Debug/ASan/UBSan各11/11是历史证据，本轮不冒称重跑。批准记录在engineering/recovery/mvp-s1-start-20261130/APPROVAL_RECORD*，旧approval_manifest仍空不能覆盖后续批准。CLI相关TC01/11/12/14及JSON许可选择仍需具体批准，先做已有组件跨会话恢复/证据核对和依赖选项，不擅自写CLI。
3. 公共契约按CT001–005（身份、时间、内存、异步、Provider）直接依赖分批审查；其余领域保留阻塞。不得将S1 uint64局部身份替换公共128位，不从小实验推导公共ABI冻结。未恢复原文先按既有CR批准重建规则。

需要裁决：批准哪一批精确契约/来源摘要；18项路径哪些成为有效权限；普通工程开工是否允许局部原生例外及期限；候选工具是否承担正式验收权威（本次推荐否）；S1 CLI/JSON依赖与许可。各项决定仍属于UIM，MAEF只保存通用经验。

### 原M0缺陷逐项定位（以M0_AUDIT_REPORT.md标题为准）

|缺陷|条件映射/处置|
|---|---|
|A01完整规范缺失|B直接依赖原文前置/C全量恢复；保留，重建需批|
|A02任务定义不足|A任务输入输出/路径/测试前置；保留|
|A03产品验收不可执行|B本批可执行验收前置/C完整产品验收；不得拿合成测试替代|
|A04时间Schema ABI溢出|B时间相关领域前置；候选uint64验证不批准公共Schema修改|
|A05跨表示语义缺口|B本批身份/时间/编码转换前置；其他领域延后但阻塞不消失|
|A06写入范围不覆盖目标|A有效允许路径前置；18建议须单项批准|
|A07 MAEF兼容性不可核验|A选定工具链验证；全框架兼容C，不从包安装推断|
|A08固定阻塞脚手架|C正式门禁替换待决；A候选只读检查可独立验证，strict不改|
|A09状态模型边界未冻结|B业务状态与开发状态分离前置；总体冻结C待决|
|A10工具不等执行兼容|A本批真实模式/恢复/独评；全scheduler等延后且未获例外任务仍阻断|
