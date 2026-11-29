# HIST-002 恢复优先开发计划

> 当前有效（2026-11-29，PR #3合并后）：原件恢复、C16只读范围及C01只读参考校验已经合入main；旧批次序号不再是执行顺序。最新30类事实见docs/restoration/CAPABILITY_STATUS_AFTER_PR3.yaml，候选连贯里程碑及D1/D2/D3见docs/restoration/POST_PR3_CAPABILITY_PLAN.md。推荐下一批M1受控部署/升级/协作资料，不自动实施；真正依赖决策仅阻塞相应后续运行接线。

> 最新覆盖（2026-11-29）：历史原件恢复已完成；H2-C16随PR #2合并点1e173872ccd4bc71027a477dcca2e33d8dd03ea7接入。下一项改为H2-C01只读参考契约校验，详见docs/restoration/NEXT_CAPABILITY_RECOMMENDATION.md，状态PROPOSED。本表旧批次和命令保留为历史来源，不再按其序号机械排期，不授权新能力实施。

> 第一批集成进度：B1/B2/B4原件已在historical/originals隔离恢复，适用基线测试实际通过；无默认运行接入。源表保留原阶段建议，当前结果及下一批scope-audit见docs/restoration/BATCH1.md。本集成尚待PR审查，未合并main/发布。

状态：PROPOSED，依据本轮六包389文件对账；不批准核心替换/迁移/生产使用。此计划优先于旧EVID-04和以简化原型为起点的新增开发。先恢复完整历史成果、复用已有实现，再讨论真正缺口。

## 执行顺序与批次

| 批次/任务 | 范围和来源 | 依赖 | 交付物 | 验收标准 | 类型/授权边界 |
|---|---|---|---|---|---|
| B0 / H2-REC-00（本轮完成） | attach六包全部读取，对比3a7662a当前仓库 | 原始ZIP可读 | 全量成员/关系/30能力矩阵/分类清单 | 389成员都有完整hash/出处/能力归属；6包CRC；不能用当前缺失否认历史实现 | 只读对账/文档，无执行器或批准变更 |
| B1 / H2-REST-01 | A01完整P2.5来源树、A02包含关系与原运维报告、安装补件；不丢contracts/example重复路径 | B0；保留当前基线快照 | 建议隔离historical/maef-core-p2.5/原件树+source-manifest，保留原相对路径与字节 | 143成员字节一致；141件映射A02；全部Schema/测试/示例/脚本/文档保留；无root maef包覆盖/自动生效 | 原件恢复；下一恢复阶段可做，不要求先批准总体架构，仍不激活/移入src |
| B1 / H2-VERIFY-01 | 同源Core/P2/Bridge49+contracts26，另安装兼容项 | REST-01；隔离环境 | 新副本测试日志、打包安装报告、报告勘误 | 所有原测试保留，失败原样记录；同源旧证据与新执行分开；setup兼容与Linux环境未验证则标未验证 | 现有成果验证，不新造功能、不运行真实模型 |
| B2 / H2-REST-02 | A03 policy、A04 Native、A05的workflow/角色/模板与A06模板/文档全集 | B0，原件哈希清单 | 独立家族原件目录+规范冲突/版本对照；保留不同角色格式 | 22/29/角色/流程/模板逐项可追溯；不复制进根.codex/AGENTS/.github；示例draft或approved均标fixture，不提升真实状态 | 原件恢复/文档适配；不自动安装Skill、注册角色或改宿主配置 |
| B2 / H2-VERIFY-02 | policy 9测试源、Native脚本/配置、全部JSON/TOML/示例 | REST-02 | 独立执行结果/未覆盖列表 | 结构/Mock/真实平台证据分开；policy示例Task仍draft；CODEOWNERS占位不算保护已启用 | 基线验证；无GitHub网络请求 |
| B3 / H2-ADAPT-01 | P2.5签名/状态/Coordinator/Bridge/MCP/Runner/SQLite原实现 | B1原件和基线；相关限定ADR/接口选择 | 基于原实现的适配设计/依赖图/数据无损映射，不从零重做 | 原API/Schema/来源保留；冻结字段不动；H-01/C-01/C-02/C-03/C-04追踪到复用/修复/验证点 | 设计/适配；具体核心接线/真实库迁移需另行明确授权，不因归档自动批准 |
| B4 / H2-REST-03 | A05 v3.2完整36件和A06 v3.3完整18件，包括代码与测试 | B0（可与B1/2恢复并行，但写入目录独占） | 各自独立来源树/command contract/function/test映射 | 不以v3.3覆盖v3.2；保留init/upgrade/GitHub门禁/指标与RCA等不同成果 | 原件恢复；不在MAEF/UIM执行init/upgrade/run |
| B4 / H2-VERIFY-03 | v3.2三项和v3.3五项原测试；各自独立副本 | REST-03 | 基线测试日志、静态与动态不一致清单 | 实际退出码为准，不将测试数量当通过；先确认模板/文本Gate/风险映射接线行为，再提出最小修复 | 现有测试验证，不做EVID-04类专项扩展抢占恢复 |
| B4 / H2-FIX-01 | 仅对VERIFY暴露的真实缺陷/陈旧文档最小修复 | 相应基线失败证据；明确修复范围 | 原件不变，修复分支/补丁+前后结果 | 不删除测试、不改旧报告伪装通过；保留README与代码矛盾的来源，勘误单独记录 | 修复已有成果；批准/核心契约变化仍需对应明确决策 |
| B4 / H2-ADAPT-02 | A03保护基线范围检查+A05 GitHub当前SHA审核验证、指标采集聚合、managed升级 | REST-02/03+VERIFY；明确信任源/指标口径 | 平台侧适配方案/Mock测试计划/缺口清单 | 复用原脚本，不重写同类门禁；分清base-SHA范围与head-SHA人审；不据可编辑标签称强认证 | 适配/验证；真实API访问/凭据/分支规则配置另行授权 |
| B5 / H2-GAP-01 | 对照原P0/P1/P2/P3任务，确认残余缺口 | B1/B2/B4至少原件纳入与基线记录；B3接口候选 | 缺口最小化清单与修订ADR/实现任务 | 每项新增开发必须引用“历史未找到等价实现”的检索范围和复用排除理由 | 补缺决策；不是先继续围绕0.1.0堆模块 |
| B5 / EVID-04（后置） | P2.5容量/queued过期专项夹具 | B0完整对账完成+相关原件恢复/基线确定 | 绑定确切历史版本的专项结果 | 不改变原件，不混用v3.x或原型语义；实际结果决定是否需要修复 | 对账后再安排，不作为本轮下一优先任务 |

“原件恢复”建议保持未激活的独立目录，不代表总体架构定案或已获生产批准；本轮尚未执行任何源码纳入。包内AGENTS/CI只作为历史文件，迁出隔离目录前必须与项目实际规则比对。

## 将原有新开发任务转向复用

| 原方向 | 新任务性质与具体来源 | 不再默认做的事情 |
|---|---|---|
| P0知识/跨会话恢复 | 先恢复P2.5 SessionBridge/MCP/状态导出与Native persistence；仅正文对账残余缺口保留P0候选 | 不把Bridge当不存在重新设计会话系统；P0-I01～I04不抢先实施 |
| P1需求/审批/基线 | 复用完整v1.1契约、validate/compatibility、governance/operator_sign；补平台侧policy_gate/github_gate关系 | 不从原型字符串引用开始重造需求修订或签名系统 |
| P2协调/执行/恢复 | 适配P2.5 Coordinator/Store/Runner；保留v3.2阶段/文件锁和v3.3记录控制作为不同层选择 | 不先重写已有CAS/Outbox/Worktree；不将三种任务状态强制合成一表 |
| P3质量/持续改进 | 恢复QualityGate、policy starter、GitHub审核、metrics_ingest/github_sync/engine.metrics、Native metrics脚本 | 不把指标/平台审批验证说成历史全无；不凭文档旧结论新造功能 |
| 版本升级 | 复用v3.2 managed-hash锁和upgrade冲突保护，和Core发行锁区分 | 不按v3.3名称推断已有完整升级替代 |
| 六项控制 | 恢复v3.3 API/假设/最小变更/RCA/回归/风险模板和Gate，再验证执行深度/接线 | 不把模板规则当未写过，也不把文本存在当强制语义正确 |
| UIM兼容 | 先形成四命名空间及任务/结果格式映射，再请求具体项目材料/验证范围 | 不动UIM，不把通用loader认作已验收薄适配 |

## 基线验证命令（未来批次，不是本轮执行结果）

全部在相应原件的新临时副本内执行，解释器和cwd写入证据；禁止直接在当前MAEF、历史原件或UIM运行部署/升级命令。不同tests/test_engine.py隔离进程/目录，避免导入缓存交叉。

- A01：历史隔离venv `python -m pytest -q tests/test_core.py tests/test_p2.py tests/test_bridge.py -p no:cacheprovider`；contracts目录 `python -m pytest -q -p no:cacheprovider`；安装兼容另用新venv，记录pip/backend及Linux可用性。
- A03：依次 `python -m unittest discover -s policy_tests -v`、`-s tests -v`、`-s contract_tests -v`。测试使用Mock，不等于真实GitHub审批/分支规则。
- A05、A06：分别在自身副本 `python -m unittest discover -s tests -v`，预期发现3和5个测试源；实际通过数以运行结果为准，不能预写通过。
- A04：TOML/引用完整性与 `bash -n skill/maef/scripts/metrics-summary.sh`；不得从语法检查推出角色加载成功或运行真实指标。

本轮实际只执行CRC/全量读取/AST与配置解析/关系/覆盖和不改原件检查，见quality/reports/HIST-002/checks.json。本轮没有运行以上测试或init/upgrade/sign/GitHub同步。后续的所有验证/修复任务必须绑定来源包hash、文件hash和独立提交，避免恢复后丢失来源。

## 下一阶段最小交付

建议先执行H2-REST-01和H2-REST-02/03的隔离原件恢复，按家族分提交，再跑原有测试；这比EVID-04或新P0实现优先。只有恢复/基线对账说明某项确为残余缺口，才将其列新增开发。尚缺真实P1/P2旧业务库、签名发布来源、真实平台运行证据的事项明确留为待取得材料，不妨碍先恢复现有389件成果。


## 第二批进展覆盖（2026-11-29）

第一批 PR #1 已合并，原件恢复已完成；第二批 H2-C16 只读路径审计适配及真实 Git 验收见 docs/restoration/BATCH2.md、docs/contracts/SCOPE_AUDIT.md 与 batch2-capabilities.yaml。其余29类不得标记运行接入。第二批独立PR待审，未部署自动Gate，未接DB/签名/UIM。后续最小候选为离线审计结果复核，先明确可信外部期望SHA与验收，不把现有PASS当批准；不扩大本PR。


H2-C01实施覆盖（2026-11-29）：CV-01～CV-04的只读参考子能力已按用户限定授权完成本地适配和验收，独立PR待审；来源/30类增量/验收在docs/restoration/H2-C01-source-map.json、H2-C01-capabilities.yaml、docs/contracts/CONTRACT_VALIDATION.md。原26项与维护81项分开记录；不把本地批准字段等同可信审批，不扩大到H2-C02/03或运行loader。下一步核对本PR CI并评审，未授权自动合并/发布。
