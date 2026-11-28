# HIST-002 历史成果补全对账

状态：RECONCILED RECORD / 纳入建议PROPOSED；不改变任何ADR、任务、业务或生产批准状态。
对照提交：`3a7662abf17d6060a03a0462a18547914040c31c`；新分支 `review/hist-002-asset-recovery`，从HIST-001成果继续，开始时工作区干净。

## 结论与本轮边界

历史成果明显多于当前Core v0.1.0原型。此前HIST-001主要覆盖P2.5和Native Skill，遗漏了attach中的v3.2、v3.3与policy starter。**不能用当前仓库没有某模块推断历史未实现，也不能以新版本名淘汰旧包。** 本轮先把完整成果放入可追溯记录和恢复批次，不再把原型当作所有功能的起点。

完整读取范围：`/Users/zwd/work/project/attach` 当前全部6个普通文件，均为ZIP；验证每包CRC、读取每个成员的完整字节并UTF-8解码，共389个文件成员、931255字节，按SHA256内容去重200份，无二进制或跳过成员。Python用AST、JSON/TOML/YAML用解析器检查，文档/模板全文读取并保存来源索引；全部格式读取无错误。ZIP目录项另保留在packages.json。完整读取不等于全部运行或生产验收。

原件不改动，临时物化保留原相对路径（含隐藏配置），未导入模块或执行任何历史包程序。压缩包内AGENTS/Skill仅为被盘点资料，不作为本轮工作区指令激活。未复制压缩包或历史源码到核心/真实项目；本轮交付为台账、对照、计划和证据。

## 1. 全量资产与版本

| 包ID | 原始完整路径 | 实际成员/独立内容 | 声明版本与内容 |
|---|---|---:|---|
| H2-A01 | /Users/zwd/work/project/attach/MAEF_Core_P2_5_Editable_Install_Fix.zip | 143 / 95 | maef-core 0.2.5；P1/P2执行域+P2.5桥接+安装兼容补件 |
| H2-A02 | /Users/zwd/work/project/attach/MAEF_Core_P2_5_Session_Bridge.zip | 141 / 93 | maef-core 0.2.5；P1/P2/P2.5同一可取得快照 |
| H2-A03 | /Users/zwd/work/project/attach/codex-policy-starter-zh.zip | 22 / 22 | README v1.1中文配置包；与领域Schema v1.1无版本等价关系 |
| H2-A04 | /Users/zwd/work/project/attach/maef-codex-native-zh-v2.1.zip | 29 / 29 | Native Skill v2.1；工作流/角色/模板/指标脚本 |
| H2-A05 | /Users/zwd/work/project/attach/multi-agent-framework-v3.2.zip | 36 / 36 | framework.json version3.2.0/schema2；部署升级、JSON阶段引擎、GitHub门禁/指标 |
| H2-A06 | /Users/zwd/work/project/attach/multi-agent-framework-v3.3.zip | 18 / 18 | pyproject3.3.0；轻量原生治理记录、六类控制/任务CLI/Worktree |

每包完整SHA256见 `quality/reports/HIST-002/packages.json`。每个文件的资产ID、包内原名、完整SHA256/CRC、类别、符号/测试函数、当前精确匹配情况及能力归属见 `members.json`。人类可读全量389行见 `HIST-002-全量文件台账.md`。200份是内容去重统计，不意味着删去189个路径或其职责。

### 包间重复、包含与替代

- **A01严格包含A02**：规范化顶层目录后141个同路径文件全部逐字节相同，无修改/删除；仅多`setup.py`和`INSTALL_TROUBLESHOOTING.md`。恢复时以A01为候选主源、A02保留交付来源，不重复合入141份代码。两新增文件不代表运行模型升级；兼容安装仍待验证。
- A01与此前Downloads/maef_core_p2_5的141个既有文件相同，仅上述两件旧目录没有。A04的29个文件与此前Downloads Native目录全部相同。原HIST-001的P2.5/Skill来源因此可精确关联，不能重复计新增能力。
- A05与A06不是包含关系：同逻辑路径6件内容全部不同，A05独有30路径、A06独有12路径；没有相同路径相同字节的文件。A06缺少A05多项目部署/managed升级、GitHub review API、指标聚合/同步和完整角色流。A06新增RCA/假设/最小改动/API/回归控制，属于并列演进形态，不能宣布全面替代。
- A03的保护基线policy_gate与A05的github_gate职责互补：前者从base提交读取已批准任务并校验PR路径，后者验证当前head SHA的非作者人审/权限。Native Skill是协作指令资产，不是这两个执行器或Core运行域的替代品。
- A01内存在同字节多路径：22个v1.1 Schema同时供contracts参考层与maef运行包使用，25个demo文件两处存放，根/包内framework-build相同，共48个重复出现。未来可以统一来源生成，但当前打包/测试路径必须保留，不直接删重复文件。
- 全部15对包关系及每一处同路径变更/各自独有路径见 `package-relations.json`；跨/包内内容重复组见 `duplicate-content.json`。除A01/A02的物理包含，不从文件名或时间戳推导Git祖先或正式替代。

## 2. 完整成果与当前实现对照

`HIST-002-能力对照矩阵.yaml`共30类，比原17项覆盖更多资产家族。每项有可定位的资产ID/member/hash/符号、当前实现、纳入程度、REUSE/ADAPT/MERGE/KEEP/UNKNOWN策略、证据限制、批次及验收。全部389个成员均有至少一个能力归属，可从成员反查，未覆盖的角色/配置/文档不因不是代码而被遗漏。

必须分四层判断：文件/实现存在；测试源存在；是否有绑定相同内容的实际测试证据；当前核心是否支持或已验收。**“已完成历史成果”在本文指有可恢复代码/契约/配置/测试/文档，不等于已批准或生产通过。**

| 家族 | 已找到的具体成果 | 当前差异 | 后续方向 |
|---|---|---|---|
| P1/P2/P2.5 | 完整领域Schema/交叉校验、需求修订/变更/基线/Relation、SQLite CAS/Attempt/Event/Outbox、Coordinator/Runner、签名治理、QualityGate、Bridge/MCP、操作员工具和运维报告 | 当前仅简化原型；历史执行器/完整Schema未合入 | 恢复原件和测试，再适配；不重新实现 |
| v3.2 | 多项目init/validate/upgrade、managed哈希锁、三种workflow/八角色、JSON阶段引擎/文件锁、命令证据、GitHub review gate、手动/标签指标采集和cohort聚合 | 当前不存在等价完整模块 | 复用/适配/修复/验证任务；不能直接丢弃 |
| v3.3 | Task记录、六类开发控制、失败计数/RCA、API/最小变更/需求模板、变更回归记录、Worktree创建移除 | 部分只有文字约束，未含历史引擎 | 保留控制/模板/测试；先核对接线与语义 |
| policy starter | L1/L2/L3、受保护base任务、路径范围/治理路径阻断、CODEOWNERS/PR/CI、六角色与9项测试源 | 当前只有部分相似治理规则 | 恢复保护基线门禁，不把提示词当机器验证 |
| Native v2.1 | Simple/Standard/Strict、原生委派/Worktree/变更/持久化/质量/指标及六角色 | 当前AGENTS有部分规则；完整Skill未纳入/激活 | 先原件归档与冲突合并，不替换Core执行器 |

当前与历史精确相同的只有两包中各一份`maef/__main__.py`，它们共享同一个47字节入口内容；不能据此称Core历史实现已纳入。其他原件未完整复制，但若当前能力部分重叠，也不能称“全部缺失”。原件恢复、语义适配、实际激活须单独记账。

## 3. 已存在未纳入、部分纳入、限定缺失和待验证

### 已存在但未作为原件纳入

- P2.5除共享入口外的所有库模块、22+3+3运行Schema及参考contracts、示例/工具/测试/原运维文档；安装shim与故障指南此前未记录。
- v3.2全部36件、v3.3全部18件、policy包全部22件、Native完整29件原件。部分思想已写入当前文档，不等于这些原始成果丢失或不存在。
- 文件级清单与source/test/config/doc类别都有完整成员列表，统一状态`NOT_IMPORTED_AS_ORIGINAL_ARTIFACT`；共享入口单列，不夸大纳入。

### 部分纳入/语义重叠

当前知识生命周期、任务状态/租约/通知、上下文、候选集成、角色规则及基本CI，与不同历史家族有部分用途交集；实现/表/状态/批准语义不同。尤其`.multi-agent`、`.multiagent`、`.codex-multi-agent`、`.maef`四种命名空间不得机械覆盖；JSON阶段状态NEW→ACCEPTED不等P2 planned→completed，更不等原型CREATED→DONE。详见矩阵中各项。

### 确实未随本次资料交付的内容（限定六包及当前仓库）

- 未包含独立P1/P2发行Git仓库/Bundle或真实旧业务SQLite库/历史批准私钥；P1/P2在P2.5内的实现存在，不能说“历史P1/P2没有实现”。
- 未发现完整自动化知识正文capture→propose→approve→publish等价历史实现；当前该功能存在，Bridge和需求修订是互补资产而非替代。新P0只读对账实现仍未发现，继续作为受限待决缺口，而非默认下一项开发。
- 未发现已验收UIM专属薄适配/真实部署证据、生产签名发行来源、真实远程持续守护或跨机一致性完整方案。这里只说明交付材料未包含，不声称其他历史来源绝不存在。
- v3.3风险paths/impact_map配置存在，但本包engine主要依赖显式risk_categories，未定位完整自动影响映射消费逻辑；API证据采用文本检查，不等于自动验证API真实性。归为“部分历史实现、可适配/修复”，不是因当前没有就断言历史没有。

### 待验证/已有证据的严格边界

- A01/A02的141件与已复核P2.5目录逐字节相同，原HIST-001已有49项Core/P2/Bridge+26项contracts实际记录；这是同源内容的既有证据，不是本轮新跑或新的完整生产验收，也不覆盖setup.py兼容性。
- policy有9个测试函数、v3.2有3个、v3.3有5个，Native无Python自动测试源。本轮只读取/解析，未执行这些历史测试，不能把函数数目当通过数。
- README/旧验证报告中的75/59等结果是历史声明；当前HIST-001实际结果须从其commands.json核对。A05 README有“CI SKIP/聚合待扩展/未支持升级”等陈旧表述，而ci_project.py已fail-closed、engine.metrics/github_sync/upgrade已存在；后续应保留原文、另记勘误，不能按旧README遗漏代码。
- 实际GitHub API身份/权限、配置加载/required checks、生产来源、Linux editable、跨机恢复和自动影响映射未验证。相关模块即使有代码，也不自动满足生产验收。

## 4. 分批纳入建议与修订计划

详见management/tasks/HIST-002-恢复优先开发计划.md。顺序调整为：完整对账（本轮）→隔离原件纳入/来源固化→各家族基线测试与勘误→复用适配设计→最小修复/接口整合→真正缺口补充。EVID-04/旧P0新实现后置，不再让当前原型主导历史成果恢复。

所有批次建议保持PROPOSED；原件纳入可在隔离历史路径保留源码，不代表激活、替换核心、批准迁移或改变任何业务批准。当前只交付台账/计划，未做该源码纳入。不要将本对账完成等同于30项能力已合入。

## 5. 本轮验证与可追溯性

- 六ZIP CRC和全字节读取通过；389文本/AST/JSON/TOML/YAML检查通过；30类能力引用和全文件归属、包包含差分及原件前后hash检查见checks.json。
- 初次inventory命令遇到Git默认转义中文路径导致退出1；已改为NUL分隔读取并重跑成功，未发生源写入/覆盖；如实保留在commands说明中。
- 本轮未执行历史测试、网络GitHub同步、安装Skill、签名、升级CLI或EVID-04，也不改源码/冻结契约/批准状态。
- 台账是对照指定Git提交的字节事实；临时物化目录用于审阅，不作为唯一来源。以后从原ZIP/member+完整hash即可重建，不依赖临时目录继续存在。

资产ID为本次清单的别名；长期内容身份以原ZIP SHA256 + 原member名 + member SHA256固定，不能在附件集合变化后仅凭A01等别名关联旧记录。校验哈希是内容证明，不是发行者或批准身份认证。
