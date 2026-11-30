# 全量审计：架构、状态权威与原生边界

日期2026-11-30；基线main `17ac006953327d2eb90c870450f97f9a276b8d05`。状态AUDIT / PROPOSED PLAN，不批准ADR或生产架构。审计者主Agent /root；当前源码、历史与测试证据由独立子Agent核对，一致性评审在稳定文档后执行。

## 已存在的三类状态不能合并计算完成率

1. Core v0.1.0：`src/maef/storage.py`、`tasks.py:8–127`提供SQLite任务、revision、领取、token及基本事件。运行时DONE只检查非空证据路径，不认证业务验收。`tasks.transition:40–54`可从RUNNING进入VERIFYING却不要求lease；`recover:116–127`只接受LEASED/RUNNING，不能恢复过期VERIFYING。HIST-001 C-01/C-02仍有当前源码依据，不能因普通测试通过关闭。
2. 原生协作账本：`src/maef/progress.py`独立JSON修订、依赖和SHA/证据引用检查，主Agent显式更新。它不是SQLite任务的第二批准入口，AUTHORIZED/DONE不认证主体，不自动领取/调度，文件协作恢复也不等外部执行恢复。契约`docs/contracts/PROJECT_PROGRESS.md`。
3. 历史P2.5：`historical/originals/core-p2.5`下Coordinator、Runner、Gate、TrustStore、Bridge分别有实现，但没有成为当前CLI的可信执行链。历史API/表/版本与当前不同，不能直接共享数据库或用大小写映射替代状态语义。

依据：`docs/architecture/ARCHITECTURE.md`、HIST-001评审、`docs/restoration/POST_PR3_CAPABILITY_PLAN.md`、`docs/decisions/ADR-DEVLOOP-001.md`。旧架构文档是v0.1视图，不据此推断后续部署/Skill/账本不存在。

## Codex原生与MAEF补充边界

|职责|优先承载|当前证据及不足|补充条件|
|---|---|---|---|
|角色推理、拆解、编程、测试、评审、子Agent并行|Codex原生+Skill约定|本轮实际spawn，仓库NATIVE-INVENTORY-001有真实协作记录；实例分开不等权限凭据隔离|仅记录角色/输入输出/稳定SHA，不重建模型循环|
|worktree创建与隔离工作目录|Codex/Git原生|本轮独立worktree；不同worktree共享Git和OS用户资源|如需持久任务归属、冲突仲裁、生命周期恢复，再明确最小适配；不称安全沙盒|
|Skill发现、加载和模型执行|Codex宿主|canonical Skill随MAEF包交付可验证；具体UIM宿主实际调用未验证|做版本绑定的只读宿主探针，不把安装包存在当加载证明|
|持久项目进度/证据关联/资料引用|MAEF已有确定性工具|progress、deployment、reference_review已在main；人工显式调用|先修复有实际证据的可靠性缺陷，不引入新状态权威|
|正式任务定义/执行权/验收|项目规则+未来获批适配|当前Core/历史/JSON三域并存；D1/D3待决|先域映射和负向验证，禁止以协调记录批准正式任务|
|可信审批/独立Gate/自动合并|受保护策略及可信提供者，MAEF可校验证据|历史专用验签不覆盖所有入口；当前ADR均未批准|先离线门禁/来源证明，另获信任根与自动合并授权|
|Token/成本/额度恢复|宿主/提供方权威数据，MAEF仅保存必要摘要|当前无可靠自动额度采集或跨限额自动恢复|UNKNOWN停启动，禁止猜测固定恢复时刻或模型忙轮询|
|聊天与跨工具知识共享|授权导出/文件优先|当前显式archive及context；历史Bridge/MCP仅本地协作|确有跨工具缺口再评估Bridge，不能抓取后台聊天或提升审批权|

官方产品来源： https://developers.openai.com/codex/multi-agent 、 https://developers.openai.com/codex/app/worktrees 、 https://developers.openai.com/codex/skills 。官网能力说明不证明当前宿主某配置已开启；以本轮工具与版本限定的实际记录为准。查询失败/重定向以取证记录说明，不扩大为MAEF实现事实。

## 依赖和治理决策

- 原生开发/文件协作无需统一等待Coordinator、Scheduler或全部ADR；正式UIM任务则继续遵守其现有执行要求。
- D1（定义与派生视图）、D2（审批主体/信任根）、D3（状态权威/旧库）及DL-D1～D5保持未决；`NATIVE-FIRST-001`是用户方向记录，不是这些具体决策的批准。
- 当前规则MUST/SHOULD/HUMAN为指导与人工流程，并未自动构成可强制的运行时策略。批准文字/actor/source_ref/签名结构存在都不能替代可信主体验证。
- 知识Git文件与SQLite索引不是原子事务；`knowledge.capture`先文件后事务，来源部分仅DB，`reconcile`的历史双向遗漏和换行语义风险需保留，不能自动导入/删除/重建批准。
- 部署引用复核已补缺口，但首次journal前目录残留与旧handover双写仍开放。修复这些确定性问题比重建调度器更贴近当前复用需求。
- 现有DEVLOOP离线证据门禁可作为有界候选；自动修复/下一任务/真实Runner/自动合并不能因提案被当作实现。

本轮没有新批准、迁移、弃用或自动启用决定。后续所有“废弃”仅可在确认替代、兼容和回退后另行批准。
