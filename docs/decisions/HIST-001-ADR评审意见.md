# HIST-001 十项 ADR 评审意见

状态：RECOMMENDATION ONLY；十项原ADR均继续PROPOSED，本文件不批准任何架构或实施。
来源：本轮证据复核，起点97766e6c07365835c726c6c3f6f6bde031f6b9c6；原ADR内容绑定13306414，原件未改。

建议分布：2项建议接受（02/08）、6项建议修改后接受（01/03/04/05/07/09）、2项建议暂缓（06/10）。接受建议不等于现有实现满足验收。

## ADR-HIST-001-01：Git与SQLite权威边界

- 问题：知识文件/索引非原子，Git正文不足以重建所有source_ref/审批元数据。
- 推荐方案及理由：保留Git正式文档与SQLite执行态分层，但明确“可重建索引字段”和“必须单独保留的原始元数据/运行事件”；知识来源不能只声明Git权威便丢弃DB。
- 兼容性、治理与恢复影响：兼容：保留现有无revision知识行；治理：文本元数据仍不认证；恢复：必须同时对账文件与索引/审批/来源，不从孤立头部恢复批准。
- 证据：knowledge.capture/_body/reconcile；C-03/C-04及knowledge-boundary-result.json；CAP-05/15。
- 未决问题与前置依赖：哪些元数据后续进入Git需另行设计，P0只报告不移动；依赖只读来源清单，不依赖执行器迁移。
- 建议结论：**建议修改后接受**。
- 适用边界：P0只读检测可接受限定条款，不等于批准意图日志或元数据格式迁移。

## ADR-HIST-001-02：知识管理与SessionBridge分层

- 问题：消息/游标/快照与知识正文生命周期不同，混为一体会把actor自述当批准。
- 推荐方案及理由：保留知识生命周期，Bridge仅为非可信协作元数据；显式source_ref关联，不自动发布。现有分层方向有源码/测试支持。
- 兼容性、治理与恢复影响：兼容：旧archive仍知识条目；治理：消息无授权效力；恢复：游标续读与正文对账独立，Bridge并非异地备份。
- 证据：session_bridge.py/mcp_server.py；test_sessions_messaging_ack_resume、test_mcp_no_governance_mutations；CAP-10/15。
- 未决问题与前置依赖：待定后续消息保留/私信标题导出策略；P0不依赖Bridge实现，不扩大依赖。
- 建议结论：**建议接受**。
- 适用边界：仅架构分层建议；Bridge合入及实际角色/传输实现仍另立任务。

## ADR-HIST-001-03：任务状态与Coordinator适配

- 问题：DONE不等completed，通用Store.transition可绕过专用完成校验；状态兼容不能只做字母大小写转换。
- 推荐方案及理由：补明保护状态和命令白名单由受信状态机决定，不由调用者传allowed；旧DONE作为报告完成待复核，禁止重用租约和版本号。
- 兼容性、治理与恢复影响：兼容：状态映射保留源语义/版本；治理：无签名/Gate完成旁路需负向测试；恢复：模糊attempt隔离，不让新执行使用旧token。
- 证据：H-01、C-01/C-02重现；store.transition/complete与tasks.transition；CAP-03/04/06。
- 未决问题与前置依赖：依赖ADR-04/07及定义的API/DB写权限威胁模型；原生/Runner调度路径未选定，不能冻结执行实现。
- 建议结论：**建议修改后接受**。
- 适用边界：需明确“公开受信操作API”边界，不能声称防止任意SQL管理员写入。

## ADR-HIST-001-04：签名审批与Agent自述可信边界

- 问题：专用路径验签有效，但本地可写DB和通用API不自动受同一授权限制。
- 推荐方案及理由：保留外部Ed25519信任根并绑定project/subject/修订/task摘要；增加信任库/验签器隔离、密钥轮换/撤销及审计历史规则。
- 兼容性、治理与恢复影响：兼容：旧actor/evidence保持未认证文本；治理：签名才授权精确主体，Agent声明不提升；恢复：旧签名按当时策略/时间校验规则需明确，不能自行重签。
- 证据：governance.TrustStore/ApprovalVerifier；test_forged_signer_and_bad_policy、test_unsigned_mutated_task_denied；H-01/H-02。
- 未决问题与前置依赖：先确定谁能写信任库/运行DB、撤销后旧批准处理；依赖ADR-03；P0仅做结构一致性无需等待密钥政策。
- 建议结论：**建议修改后接受**。
- 适用边界：不要把本地Python函数调用权限和密码学验证混作已隔离的安全服务。

## ADR-HIST-001-05：QualityGate与代码测试证据绑定

- 问题：changed_paths摘要及本地命令不能覆盖完整基线/测试/依赖环境，也不是外部CI身份认证。
- 推荐方案及理由：绑定source/test树、依赖/环境、命令/退出码、attempt与集成commit；独立验证器产生收据，Gate/验收与开发/需求批准分离。
- 兼容性、治理与恢复影响：兼容：旧非空证据仅弱证据；治理：Fake/模型completed不验收；恢复：部分或截断日志不算最终收据，失效策略变化需重验。
- 证据：quality.candidate/run/acceptance_subject；test_mutated_worktree_fails_integrity、test_policy_change_invalidates_old_gate、test_current_head_undoes_integration；CAP-09。
- 未决问题与前置依赖：外部验证器身份、完整树摘要算法、环境描述和可信时间边界待定；依赖ADR-03/04/08。
- 建议结论：**建议修改后接受**。
- 适用边界：先独立负向实验，不宣称历史15项P2测试已达到生产Gate。

## ADR-HIST-001-06：原生子Agent与CodexRunner职责

- 问题：宿主原生委派与历史CLI执行入口可能双领、互相嵌套或自证沙盒。
- 推荐方案及理由：接受原生优先原则，但暂不冻结统一调度协议；先绘制每种宿主能力/领取/结果回写边界，保留Runner作显式有界适配候选。
- 兼容性、治理与恢复影响：兼容：历史CLI不直接注册为原生Agent；治理：同一task一次领取，双方无批准权；恢复：明确进程中断由哪一方对账，禁止后台重放。
- 证据：Native references/delegation.md、runners.CodexCLIRunner、Coordinator.dispatch_once；仅Mock路径/旧probe，不是实际宿主闭环。
- 未决问题与前置依赖：缺实际原生角色加载、受信回写接口与权限证明；依赖ADR-03/07/08；不阻塞P0。
- 建议结论：**建议暂缓**。
- 适用边界：暂缓统一执行架构定案；允许立即进行只读能力清单和隔离探针设计，不默认安装Skill或调用真实模型。

## ADR-HIST-001-07：租约FencingOutbox与异常恢复

- 问题：过期、陈旧epoch和外部效果未知不同；当前VERIFYING无法recover，参考层pending保留不证明外部重放安全。
- 推荐方案及理由：区分通知/执行intent；复用CAS/epoch/幂等，显式VERIFYING过期转待复核，unknown不自动重放；补充heartbeat、时间基准和全局容量事务边界。
- 兼容性、治理与恢复影响：兼容：旧PENDING不得变runner.start；治理：所有活跃状态写入核验attempt；恢复：in_flight/queued-expired/结果已落盘分别处理。
- 证据：C-01/C-02；store.reconcile_unknown/heartbeat；test_restart_unknown_outbox_never_replayed；contracts test_outbox_replayed仅pending与去重。
- 未决问题与前置依赖：精确状态表、容量/时钟容差及外部查询接口待定；依赖ADR-03/06；允许独立历史夹具并发/过期探针。
- 建议结论：**建议修改后接受**。
- 适用边界：不改变冻结事件契约，新增意图类型需后续专门版本化评审。

## ADR-HIST-001-08：框架核心与项目数据隔离

- 问题：框架通用实现不应持有UIM业务批准、私钥和活动库。
- 推荐方案及理由：延续单项目边界与项目自有数据；反馈去敏保留来源；跨项目ID/路径逃逸拒绝，不把旧config.name当认证身份。
- 兼容性、治理与恢复影响：兼容：项目业务格式不迁入框架；治理：外部信任根按项目授权；恢复：备份/回滚以单项目为单位。
- 证据：project.safe_path/load_project、test_project_db_isolation、test_bridge_not_shared_between_projects；CAP-01/05/16。
- 未决问题与前置依赖：反馈去敏详细政策可后置；对P0只要求显式合成/授权快照和禁止自动访问UIM，无全局迁移依赖。
- 建议结论：**建议接受**。
- 适用边界：本次建议不改变现有项目隔离约束，仍保持PROPOSED等待正式裁决。

## ADR-HIST-001-09：历史项目数据无损迁移

- 问题：现有P1迁移测试为P2库改meta，构造器先DDL；没有真实P1快照证明。
- 推荐方案及理由：补只读格式预检→一致备份→新库转换→逐字段/关系/事件顺序对账→显式切换；保留无法重建来源/批准和换行原始字节。
- 兼容性、治理与恢复影响：兼容：未知字段不得静默丢弃；治理：签名不能由迁移器代造；恢复：新业务事件产生后不能简单覆盖旧库回滚。
- 证据：test_migration_from_p1_has_backup原文；Store.__init__/migrate；C-03/C-04；CAP-05/14/15。
- 未决问题与前置依赖：真实脱敏P1库/来源缺失；实施暂不具备前提，但预检夹具/失败关闭验证可立即做；依赖ADR-01/03/07/08。
- 建议结论：**建议修改后接受**。
- 适用边界：接受无损原则不等于批准迁移工具或访问真实业务库。

## ADR-HIST-001-10：框架版本升级与UIM兼容

- 问题：开发夹具不能当发行证明，两代配置/任务/结果Schema不同，未有真实UIM兼容验证。
- 推荐方案及理由：先固定版本轴与真实来源证据要求；暂缓升级协议和支持范围定案，先给出只读能力/格式差异和回滚证明要求。
- 兼容性、治理与恢复影响：兼容：不根据版本数字升级，不动v0.1.0；治理：消费项目单独批准；恢复：需隔离回滚演练和新增事件对账。
- 证据：framework-build.json标DEVELOPMENT FIXTURE；CAP-01/02/16；历史包无Git发布祖先证明。
- 未决问题与前置依赖：待真实发布来源、UIM独立授权/样本和适配契约；依赖ADR-01/08/09；本轮不能以未访问UIM证明其现状。
- 建议结论：**建议暂缓**。
- 适用边界：可立即制作框架侧格式差异表；不自动访问或修改UIM，不发布版本。

## 决策记录要求

请分别记录ADR ID、建议处理结果、精确适用条款、理由、批准主体/来源及内容版本；限定接受P0相关语义时明确排除Bridge/执行器/数据库迁移。具体待裁决事项与推荐选项见P0契约Q-01～08及执行计划。尚未收到正式决定时不把本意见写入approved字段。
