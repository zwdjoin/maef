# DEVLOOP-001 研发闭环审计与设计

状态：PROPOSED / REVIEW ONLY。日期：2026-11-29。审计基线 f6e266b0b612ddc1b6b2a6c88840202cade17793，运行版本0.1.0，非生产批准。本轮不安装服务、不执行模型、不修改运行核心、保护规则或UIM。原始命令、退出码、源码摘要：quality/reports/DEVLOOP-001/audit.json。

## 当前事实与授权

PR4合并295197f4c4ba0bf67d43c47ca45aab8ac2524df5，PR5合并f6e266b0b612ddc1b6b2a6c88840202cade17793；两次合并属于用户逐次授权，不是持续自动合并授权。main最新Python/Docs CI成功；开放PR及保护实际查询见audit.json，Rulesets和main protection查询实际均HTTP 403，响应要求升级GitHub Pro或公开仓库；未获保护配置证据，也不能以客户端门禁替代服务端保护。公开仓库涉及可见性决策，不自行改变。根入口旧OPEN文字被本轮最新事实覆盖，保留历史记录。

C01只读参考校验、C16只读范围检查和M1部署/文件交接已有限接入；资料部署不证明宿主加载。UIM专属试用见其独立PR1，不在框架内复制业务数据；M0/冻结/业务验收未因接入改变。本轮没有重新执行UIM检查。D1任务权威、D2审批信任根、D3运行库边界及HIST-001十项ADR仍未批准。当前允许研究、文档及隔离验证；不据用户研发目标推导自动合并预授权。

## 复用清单与剩余边界

HIST-001证据入口：docs/research/HIST-001-证据复核与验收边界.md、docs/decisions/HIST-001-ADR评审意见.md、quality/reports/HIST-001/recheck/capability-evidence.yaml；其中quality/reports/HIST-001/recheck/capability-evidence.yaml在当前main缺失，不能作为可打开的证据；十项原ADR和17项原矩阵不随当前选择性集成完整进入main，恢复仍需按原评审commit核对。现有评审意见只是二级证据，本轮以原件源码重新定位。HIST-002完整资产关系/30类矩阵及docs/restoration/CAPABILITY_STATUS_AFTER_PR3.yaml继续有效。旧绝对路径只作为历史来源，以下仓库原件为可定位实现；不重复生成原矩阵，不因当前缺模块推断历史未实现。

下表P25指historical/originals/core-p2.5/maef_core_p2_5；F32指historical/originals/framework-v3.2/multi-agent-framework-v3；N21指historical/originals/native-skill-v2.1/maef-codex-native-zh-v2.1。历史套件位置P25/tests/test_core.py、test_p2.py、test_bridge.py；旧49/26等基线不作为本轮重新测试结果。

|能力|可定位实现/测试|策略及接入缺口|
|---|---|---|
|Coordinator/DAG|P25/maef/coordinator.py:sync/plan/schedule/dispatch_once；test_p2.py|ADAPT，保留有界调度，三套任务模型先映射；不直接启用CLI循环|
|Task/lease/fencing|src/maef/tasks.py、storage.py；tests/test_maef.py；P25/maef/store.py:claim/heartbeat/finish|MERGE契约后适配；当前VERIFYING不能recover、普通transition可绕过verify专用租约检查；修复需独立任务|
|Event/Outbox|P25/maef/store.py:claim_outbox/mark_outbox/reconcile_unknown；test_p2.py|ADAPT；unknown效果不重放，容量/过期/重启并发需补验|
|QualityGate|P25/maef/quality.py:candidate/run/acceptance_subject/accept；test_p2.py|ADAPT；复用摘要/策略失效/独立签名，完整树/CI来源/PR主体需扩展；历史本地测试进程非沙箱|
|签名治理|P25/maef/governance.py:TrustStore/ApprovalVerifier；test_core.py/test_p2.py|ADAPT；外置信任根、私钥不交Agent；历史通用Store完成旁路H-01仍须封堵|
|SessionBridge|P25/maef/session_bridge.py:feed/ack/handoff；test_bridge.py|ADAPT；复用游标/幂等恢复，消息和actor不授予批准；当前仅文件交接接入|
|Runner/worktree|P25/maef/runners.py:GitWorkspace/CodexCLIRunner/FakeRunner；test_p2.py|ADAPT；原生优先，真实宿主加载/沙箱未证明；不嵌套创建私有模型调度器|
|Native角色/质量资料|N21/skill/maef/references/{delegation,quality,worktree,persistence}.md|REUSE资料、ADAPT宿主接线；只读Reviewer独立运行，提示词本身不是权限隔离|
|GitHub Adapter|F32/scripts/github_gate.py:verify、github_sync.py:sync；F32/tests/test_framework.py|ADAPT；已有API当前SHA/非作者批准/权限与分页；无完整threads/CI/policy/risk判定。sync标签指标不认证人审，不等事件收件箱|
|范围/Schema|src/maef/{scope_audit,contract_validation}.py；tests/test_scope_audit.py及参考校验测试|KEEP；scope PASS不证明基线可信；22个历史Schema不改语义|
|额度/恢复调度|P25 store/Bridge有中断原语；当前检索未定位等价完整Quota Manager/Recovery Scheduler|UNKNOWN完整来源，补来源请求及候选契约；不将固定5小时当所有产品/API限额事实|
|部署恢复|src/maef/deployment.py；tests/test_deployment.py|KEEP+REPAIR；上一轮探针发现无journal目录无法clean、handover追加与锁更新间失败永久漂移；保留为未修复问题|

## 官方集成选项（2026-11-29只读调研）

- 官方GitHub Code Review可按仓库设置自动评审或显式请求；作为发现提供方，不能把未出现评论解释为通过。设置、权限和额度本轮未启用/实测：[官方指南](https://learn.chatgpt.com/docs/third-party/github)。
- 独立Reviewer Agent：在只读worktree/隔离宿主读取固定base/head，无push/merge凭据；适合安全/架构专项和结构化输出。执行者与Reviewer必须不同运行身份/实例，有可核查run ID；开发者自述独立不合格。实际隔离机制待宿主探针。
- [官方Codex Action](https://github.com/openai/codex-action)可在Actions运行Codex；建议固定审核过的Action commit、只读内容权限，输出由独立可信发布器验证。模型执行与状态发布/合并分离，不给不可信PR代码secret或merge token。真实成本和凭据类型另行确认，不假定桌面额度可用于CI。
- [Rulesets](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/available-rules-for-rulesets)支持required checks来源及过期批准规则；建议固定可信App、禁止绕过/直接推送，并检查最新base组合。[Auto Merge](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/configuring-pull-request-merges/managing-auto-merge-for-pull-requests-in-your-repository)只是执行机制，不代替MAEF门禁。是否启用由管理员另行批准。

推荐：先离线证据验证/模拟事件，再只读GitHub观察，最后小范围R0/R1预授权试点。官方评审和Native Reviewer通过统一候选结果适配，不先建立两套调度器。架构评审仍负责接口/权威变更，ChatGPT无需成为所有普通PR的必经环节；正式角色约定变更待ADR批准。

## 候选风险与可信策略

risk=max(批准任务的最低风险、实际路径/语义规则、未知分类保守升级)。策略来自外部受保护版本/已批准target基线；head中的AGENTS、labels、PR描述和workflow均是待检查数据。策略变更自身R3，由旧有效策略评审，不能自举生效。仅路径不足时升级专项评审，不能用改扩展名降级。

|风险|判定下限|合并条件（候选）|
|---|---|---|
|R0|纯文档注释且不改变规范、批准、任务、权限和行为|范围明确的有效预授权+独立Reviewer+文档CI及全部强制门禁|
|R1|已批准需求内普通开发/修复，无更高风险触发|有效R1预授权+独立review+受影响/完整必需CI+范围/基线验证|
|R2|跨模块重构、接口/迁移/升级|专项评审及精确范围人工授权，不走低风险自动通道|
|R3|基线/核心架构/审批安全/质量策略/重大版本|架构与安全专项、授权主体批准；发布另授权|

修复次数候选默认3轮，可由受保护策略减少/调整。一次轮次为对同一任务/PR发出一次Developer修复授权，绑定父head及问题集；push不能重置计数。CI基础设施故障进入WAIT而不烧修复轮数；scope扩大/架构冲突/三轮耗尽进入BLOCKED。修复后重新运行受影响测试、强制CI和当前head评审；不能删除测试、减门禁或改信任策略过关。

## 候选证据及合并判定

ReviewEnvelope v0草案字段：repository_id/project_id、pr、base/head/merge-base/test_merge SHA、task_id/definition_digest、requirement/baseline_digest、policy_digest、attempt/epoch、provider、reviewer_subject/run_id、implementation_run_id、started/finished、scope、findings[id,severity,path,line,evidence,status]、outcome[PASS/CHANGES_REQUIRED/INCOMPLETE/ERROR]、artifact_uri/sha256。缺字段/来源不可信/分页截断/未完成评审为INCOMPLETE；无意见仅在提供方明确完成且覆盖范围足够时可PASS。该候选包不是已批准Schema，不写入22个参考资源。

CIRecord独立保存check run ID、可信App ID、head或test_merge SHA、workflow有效版本、命令/退出码、原始日志摘要及结论；HumanAuthorization独立保存授权主体、作用域、风险上限、有效期、撤销状态、subject digest与可验证来源。AI PASS不转为人工批准。旧head评审立即失效；base变化使集成/范围CI失效并重算，保守重新review。修复记录绑定旧新head、finding与测试。

merge-eligible = 精确head + 有效需求/架构/策略 + 当前CI + 独立评审 + 无阻断threads/findings + 有效风险授权 + scope + base兼容 + 无撤销/暂停。读取GitHub reviews、threads、checks必须完整分页；pending/unknown/network error均不eligible。合并前再读取head/base/策略/授权；使用服务端expected head CAS，base兼容由strict required checks或merge queue保证。未部署服务端保护之前不承诺消除base竞态，也不启用自动合并。合并API超时先查询PR和merge SHA，确认结果，不能直接重试产生外部效果。

## 编排、恢复与下一任务

候选独立生命周期（不修改既有任务枚举）：ELIGIBLE→CLAIMED→DEVELOPING→CI_WAIT/REVIEW_WAIT→FIX_REQUIRED→MERGE_READY→MERGE_PENDING→MERGED→FINALIZING→FINALIZED；可进入WAIT_QUOTA、WAIT_SERVICE、WAIT_APPROVAL、BLOCKED、PAUSED、CANCELLED。PAUSED/CANCELLED/FINALIZED无定时重启；只有显式有效恢复授权可解除暂停，撤销需重新授权。完成任务仅在实际merge确认且验收收据齐备后推进；PR merged不直接等任务DONE，验收缺失停FINALIZING。

每个外部效果先持久intent（task/attempt/epoch/repo/head/action/idempotency key），再调用，最后保存receipt；消息重复键用repository_id+delivery_id，语义幂等键用pr+head+action+policy_digest。重启先对账in-flight，未知runner状态不重放；查询GitHub实际结果，持久outbox只由受信调度处理。历史状态/事件格式扩展另经版本评审。单项目和全局容量分配需事务仲裁，不以worktree隔离代替领取隔离；路径重叠、同基线任务、共享生成物和依赖变更串行。

合并后按顺序保存merge收据→当前task验收/事件→需求测试追溯→Git状态交接增量→DAG重算。每步有幂等checkpoint；追溯/交接更新失败留FINALIZING，禁止盲目下一领任务。依赖循环/未知批准/失效证据阻断相应任务。只有批准定义且依赖验收有效、授权覆盖、预算已预留的任务进入队列；排序固定为priority、critical_path、risk、estimated_cost、task_id（前两项降序，其余升序），每次输出解释和未选原因。未知成本只生成待估候选。互不冲突任务可在不同worktree和容量槽并行；候选新需求不入执行队列。

额度记录按provider/account/project及窗口保存remaining/reset_at/observed_at/reservation/source；支持5小时/周窗口作为配置，不猜测重置时刻。缺官方额度接口则UNKNOWN，停止自动启动并等待人工预算；API费用独立预算。WAIT状态持久next_wakeup/event/cursor，使用webhook/宿主回调/到期计时器，无模型忙轮询；网络退避有上限，重启恢复等待。用户暂停/撤销优先于任何迟到事件。

## 决策与实施入口

见docs/decisions/ADR-DEVLOOP-001.md和management/tasks/DEVLOOP-001-实施与验收计划.md。本轮仅提交提案，不部署GitHub Gate，不迁库，不激活Reviewer或自动修复。可立即开展的取证/文档已经完成；下一项建议为隔离事件与证据验证器，获得该项限定实施授权即可开始，无需先批准真实Runner、全局调度或UIM升级。
