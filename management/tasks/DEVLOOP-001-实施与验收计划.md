# DEVLOOP-001 候选需求、最小任务及验收

状态PROPOSED。本轮已授权范围只有审计/设计/需求细化/验收计划；下表READY_FOR_PROPOSAL表示依赖已具备，可申请单项实施，不表示自动获批执行。真实GitHub/模型/数据库迁移及UIM均另授权。

|需求ID|目标|验收场景|
|---|---|---|
|REQ-DL-01|独立当前SHA评审与证据|AT01/03/04/12|
|REQ-DL-02|受保护风险分类及授权门禁|AT05/12/13|
|REQ-DL-03|最多3轮可配置修复|AT02/03/14|
|REQ-DL-04|事件幂等、冲突、恢复|AT06/07/10/11/15|
|REQ-DL-05|实际合并后追溯和下一任务|AT08/09/16|
|REQ-DL-06|额度与无模型等待|AT10/11/15|

## 按依赖组合实施

|任务ID/状态|范围、输入与交付|前置/ADR|验收与拟验证命令|
|---|---|---|---|
|DL-00 本轮完成|固定main源码/API/官方来源/PR与CI证据，交付研究+ADR+计划|无需新增架构批准|audit.json命令及文档路径检查；不算新运行能力|
|DL-01 READY_FOR_PROPOSAL|仅维护层离线ReviewEnvelope校验+风险/门禁纯函数+事件reducer；模拟GitHub和模型，禁止网络/命令执行。输入固定任务、policy、head、证据；输出ELIGIBLE/BLOCK/INCOMPLETE及原因。允许新增src/maef/devloop/、tests/test_devloop_*、专属契约/证据；不改当前task/Schema/CLI默认|限定实施授权；接口草案需认可，不依赖完整DL-D1/生产DL-D3|AT01～09/12～14；拟python -m pytest -q tests/test_devloop_*.py；必须补显式CLI/离线入口设计后实施|
|DL-02 待DL-01|只读GitHub adapter，复用F32 verify分页/权限；模拟HTTP与真实只读快照，API事件签名验证/来源适配契约；不发comment/review、不启用Action|DL-01；DL-D2选定可信提供方；读取授权/凭据最小权限|分页截断/429/无权/过期SHA/threads；同上+adapter测试，固定SHA输出一致|
|DL-03 待DL-01及状态决定|临时新库的修复队列/额度预留/outbox+恢复，复用P25；FakeRunner只证明编排，worktree按任务隔离|DL-D1/D4及D3隔离库；不迁真实旧库|AT06/07/10/11/14～16；拟pytest -q tests/test_devloop_recovery.py；假时钟、跨进程崩溃注入|
|DL-04 待DL-02/03|只读独立Reviewer宿主探针及证据发布器；开发/评审/发布身份隔离，结构化适配官方review或Action|DL-D2/D5；模型及额度明确授权，源码外worktree|AT01/03/04/12，真实加载与只读证明；拟专属probe脚本（尚不存在，不假报执行）|
|DL-05 待DL-04|只观察运行一个repo闭环，merge-eligible报告不执行merge；多项目容量/冲突、下一任务候选解释|DL-D1～D5、完整授权模型与gate补证|全部AT，模拟收据和实际只读查询；新旧head、unknown服务故障演练|
|DL-06 待明确预授权|管理员部署Rulesets/可信App/required checks及受控R0/R1 merge试点；固定SHA实际合并并追溯|DL-05；用户给出repo/路径/任务/风险/期限/预算/撤销；保护部署单独批准|真实端到端验收且服务端保护有效；合并API超时查询不重复效果；不涵盖UIM|
|DEP-FIX 候选可独立实施|修复已知无journal残留与handover摘要双写中断，限deployment模块/契约/专项测试|现有M1范围的修复任务单独确认；无需等待DL-D1～D5|逐持久化点中断、重复恢复、用户文件保持；拟pytest -q tests/test_deployment.py|

DL-01/DEP-FIX可先行准备实现，不把所有工作笼统等待全部ADR；本轮没有实施代码授权，不能直接接线。每批保留独立PR、中文commit，不自动合并。

## 确定性验收（设计，尚未执行）

所有夹具用临时Git/worktree/数据库、模拟时钟、假provider/模型，无生产secret、真实UIM或实际模型任务。

|ID|输入/故障|必须观察到的结果|
|---|---|---|
|AT01|批准R1固定head+可信CI+独立完整review+有效预授权|唯一eligible决定，CI/AI/人工证据三项独立；缺任一阻断|
|AT02|CI测试失败|生成绑定head/错误命令/允许路径/预算的修复任务；Developer修后重验|
|AT03|review有阻断finding|开发者不能关闭独立finding；新head重新review，旧finding保留处置依据|
|AT04|synchronize后迟到旧PASS|旧review/CI不放行，新head缺证保持等待|
|AT05|R2/R3或规范文档改审批语义|即使label=R0、CI全绿也无授权不得merge|
|AT06|同delivery重复和不同delivery同语义|只一次intent/修复/merge后置动作，不靠进程内set|
|AT07|两PR写同路径/共享生成物，同任务双领|事务只允许一方持执行权，其余可解释等待；不冲突任务独立worktree并行|
|AT08|实际merged事件+验收收据|任务/追溯/交接逐步checkpoint后选依赖满足且批准的下一任务；输出排序解释|
|AT09|未批准任务优先级最高/依赖环|禁止启动，候选只提案，相关环阻断|
|AT10|5小时或周窗口耗尽/未知额度|持久WAIT_QUOTA及唤醒条件，无模型轮询；重置后重核授权再领取|
|AT11|每个intent/receipt/checkpoint中断及重启|先查询外部结果，不重复任务/合并；unknown执行效果保持阻断|
|AT12|PR正文/AGENTS/workflow注入放宽策略，伪造actor/app|按可信策略拒绝，执行PR代码的runner不持merge或批准密钥|
|AT13|分页截断/required check缺失/假同名check/未解决thread/失效基线/base更新|INCOMPLETE或BLOCK；重新核对最新base兼容与CI，不继承旧PASS|
|AT14|连续修复3轮失败、换head试图清零、扩大范围|BLOCKED且计数不清零，记录原因等待裁决|
|AT15|用户暂停/撤销后收到timer/webhook；GitHub超时429|暂停不自动重启，撤销无执行；故障退避上限/事件唤醒而非模型循环|
|AT16|合并成功但追溯/交接写失败|留FINALIZING，可幂等补齐，不提前领取下一任务|

## 下一步需裁决

推荐先授权DL-01离线可运行门禁模拟批次；DL-D2选择外部TrustStore+可信GitHub提供方的混合证据，DL-D3保持默认自动合并关闭。D1/D3沿用旧待决项分项评审，不重开相互竞争的权威模型。低风险试点的具体授权主体、仓库/路径/有效期/预算及撤销渠道当前未知，不能自行填默认授权。官方服务是否可用、额度来源、宿主隔离需实测，不能以文档代替证明。

## 2026-11-30 全量审计后的首批候选（未批准）

本节细化已有DEP-FIX和状态/证据候选，不取代上文DL-01～06、不批准ADR。基线main17ac006，依据FULL-AUDIT-20261130审计及统一能力矩阵；以下任务均PROPOSED，需要单项实现授权后才能改代码。

|候选任务|输入、范围及交付|依赖/允许路径建议|验收标准与测试设计|风险/停止条件|
|---|---|---|---|---|
|FA-T01 / DEP-FIX-A 首次持久日志与未知目录对账|复用deployment.apply/recover/clean；精确定义目录创建到首次journal之间中断、已知残留/未知所有权分类和恢复入口|现有部署契约；建议src/maef/deployment.py、tests/test_deployment.py、专属契约/报告及Skill同步|每个mkdir/fsync/persist点注入中断；已知结果幂等，未知拒绝且保留证据；不得因无journal删项目文件；所有项目自有bytes/mode/mtime不变；旧CLI回归|新清理权限/所有权证据不足先提案，禁止“删目录重装”|
|FA-T02 / DEP-FIX-B 交接与锁双写恢复|独立修复handover追加与引用摘要中断；不借引用复核静默承认未知追加|FA-T01恢复语义；同模块/测试/契约，消费项目不进入写集|追加前后、锁前后、操作回执前后逐点中断；重复resume不重复追加；外改后resume/rollback都拒绝覆盖；保留旧交接历史和失败输出|无法确认追加是否发生则对账，不重复；不扩大为任意文档编辑器|
|FA-T03 知识只读双向盘点设计与探针|复用HIST-001 C-03/C-04，确认正文/索引/来源元数据与换行语义边界，先设计再申请实现|旧HIST-001证据完整性及临时DB；不迁真实库|索引有/文件无、文件有/索引无、CRLF、批准元数据缺失、活动WAL视图；输出UNKNOWN/不一致而非自动批准；只读前后证据|不能从Git重建全部source_ref/审批；活动数据库一致快照未证明则不承诺|
|FA-T04 当前任务执行权不变量设计|复核tasks.transition与verify/recover接口统一lease检查及过期VERIFYING策略，修复前明确兼容|D1/D3适用子条款；建议tasks.py、tests/test_maef.py、契约/来源/报告|无token活跃转换拒绝、旧token/过期token拒绝、合法verify通过、过期VERIFYING停到可解释待复核；并发/假时钟/重启；不把非空文件当正式验收|改变正式状态语义或迁库需先裁决；本轮仅定位不修复|
|FA-T05 / DL-01 离线独立证据门禁|复用上文DL-01，不新增第二份竞争Schema或调度器|明确离线接口；无生产权限/网络/命令执行|上文AT01～09/12～14、当前SHA绑定、缺失来源阻断；独立复审，不称生产Gate|信任来源未知则INCOMPLETE；不能用PR自己的批准文字通过|
|FA-T06 原生Skill与worktree宿主验证|在获批真实小任务验证加载/分工/停止与恢复；复用已有Skill/库存实例|明确宿主/版本和获准任务；不改UIM执行规则|实际调用与发现元数据分开；原生实例run ID、准确SHA、失败证据、子Agent返回及恢复可查；无工具即明确未验证|额度/工具不可用停止探针；不得自造执行器或伪造原生加载|

完成任一候选后的交付要求：准确实现SHA、真实测试命令/退出码、失败和修复原件、独立评审、Skill同步复核、状态/交接、独立PR。提交不自动批准候选、不自动合并，也不自动升级UIM。

FA-T06沿用记录 Worktree 探测测试失败，不另建重复缺陷项。历史干净基线 `5932470082fd395af48663df60e404d5f34b0bf4` 与需求管理分支均因 `StopIteration` 失败；原始输出见 `quality/reports/requirement-management-20261204/worktree-baseline.txt` 和 `worktree-current.txt`。对当前 main `9a206b50cb9fb9a5d27dddc57a9d092b59c77494` 再执行后同样退出1，但独立临时Git复现表明恢复结果确实包含链接worktree，失败由测试以原始 `/var/...` 字符串匹配实现返回的 `/private/var/...` 规范化路径导致。当前证据指向测试比较缺陷，尚未修复；新输出见 `worktree-main-9a206b5.txt` 和 `worktree-main-9a206b5-path-normalization.txt`。最小候选范围是仅规范化测试两侧路径后比较；若进一步证据显示恢复结果字段缺失或错误，再考虑运行时代码。不得删测、豁免或修改运行时代码掩盖失败。

以下“候选/未授权”是授权前历史记述，现由下方 FA-T06 授权小节取代。验收所需分支同步字段由 `maef progress recover` 返回的 `mainline_integration.branches` 提供，并摘要于`remote_sync.branch_sync`（不是 `progress check`）；要求同一 macOS `/var`→`/private/var` 路径别名及含空格路径下，能报告链接worktree路径、分支、HEAD及干净/脏状态、ahead=1；调用前后主分支不切换、两个worktree的HEAD及工作区状态不变；定向测试通过且保留原始失败证据。必要时用独立隔离夹具检查错误common-dir仍被拒绝，不连接真实项目。


### FA-T06 最小修复与真实研发闭环实施授权

> 本节授权状态记录于批准时；下方“2026-12-05 Codex 接管检查点”及最新HANDOVER记录实施、验证、评审和集成后的当前状态。

- 授权来源：用户在 MAEF 产品规划会话明确回复“批准”，针对前一轮提出的 FA-T06 最小范围修复及真实研发闭环验证。登记基线 main `2f7f1a85bb845ce21ce0a7bcad5d38df11be8c42`。本节更新前文该最小子范围未获授权的历史状态；FA-T06 其余范围及 DEVLOOP ADR 不因此获批。
- 状态：最小子范围已获实施授权，尚未启动实施、测试或验收。复用 FA-T06，不新增重复任务或正式需求编号；关联 REQ-001 的 Codex 消费闭环验证，整体仍 PROPOSED。
- 允许范围：MAEF 自身相关 Worktree 路径比较测试、直接必要的隔离夹具、回归验证及现有需求/任务/证据/状态/交接记录。优先规范化测试两侧路径，保留原断言语义及失败证据。若发现真实运行时缺陷，先记录证据并另行评估授权；不授权修改运行时恢复实现、重构、调度平台或消费项目。
- 验收：复用上文 macOS 路径别名、含空格路径、链接 worktree 路径/分支/HEAD/干净脏状态、ahead 1 及只读不改变现场等标准。保留原失败与修复后真实测试命令、退出码、被测 SHA；必要回归及独立评审、最新 CI 和仓库门禁通过后按根 AGENTS.md 已有持续合并授权集成，不删测、不豁免。宿主/平台不可用则明确未验证，不伪造加载或执行。
- 闭环验证：Codex 从本授权记录恢复并执行，按最新 Skill 每项实际成果后主动写回现有记录，关联需求、任务、提交、测试、评审、PR、集成及未完成事项；新 ChatGPT 会话仅从仓库核对已完成、未完成、授权及下一步。不得把同会话回读、任务 DONE 或 CI 成功当作独立恢复或 REQ-001 整体验收。
- 授权时下一步（已完成）：Codex接续同批分支/PR，核对规则和实际工作区后在批准的最小范围内实施；无需重复申请。

#### 2026-12-05 Codex 接管检查点

- 当前批次：已从最新 `origin/main`（`2f7f1a85bb845ce21ce0a7bcad5d38df11be8c42`）接续 PR #39 分支 `docs/fa-t06-authorized`，head `f8feec2dae83f82048b4a1d9edd04e969ed1d3ff`；分支相对 main 仅增加本授权与任务交接记录，没有覆盖其他成果。
- 已完成活动：读取当前 Skill、授权记录、历史失败输出和 PR 变更；确认测试断言以原始路径字符串匹配，而 `progress.recover` 返回规范化绝对路径。根因仍限定为测试比较问题，运行时代码无需修改。
- 首轮实现与验证：提交 `a71320f89b6cbfd2684a9e7ad49e88010ad1bb42` 后全量229项+38 subtests通过；独立Reviewer确认修复方式合理，但指出授权要求的DIRTY状态和调用后链接worktree分支回读尚缺。此意见在阻断关闭前不合并。
- 本次修复范围仍限定于 `tests/test_progress.py`：已补充脏文件路径、内容、dirty_paths与DIRTY状态，以及调用后链接worktree分支核对；更新 `progress recover` 的字段来源说明。最终实现提交 `026a25fdd9dd87813ddb458640915c6c4ff956bb` 的定向测试1项、进度模块41项/10 subtests、全量229项/38 subtests、Skill同步及补丁检查均通过，真实输出见统一报告及`final-validation.txt`。
- 当前状态：已实施、最终本地验证、独立Reviewer复核、PR检查和主线CI全部完成。PR #39 head `605613e91e22c3f7ebda489f2f4c7cc2fd3040fc` 于 `9689fc60bc71778252fecabd9a401ef37e66ae43` squash合并；对应7项PR检查、合并后Python CI和文档CI均成功。原始结果及GitHub查询快照见`quality/reports/requirement-management-20261205/`。实现SHA `026a25fdd9dd87813ddb458640915c6c4ff956bb` 未改运行时源码。MAEF自身REQ-001仍PROPOSED；独立ChatGPT新会话核验待进行。
- 本批统一验证报告：`quality/reports/requirement-management-20261205/fa-t06-closure.md`。后续每次基线、修复、测试、复核、PR/CI/集成结果均追加到该报告并回写本任务及状态/交接；失败原输出保留。


### REQ-DL-01 补充：会话内主动 PR 评审（2026-12-05）

- 来源：用户要求“先对账一下现有能力，然后再添加自动评审”。本次授权限于会话内原生 Reviewer 主动触发与闭环规则，不批准整个 DEVLOOP ADR、外部服务、后台调度或权限变更。
- 对账基线 `acacf2a116080f38267d52a9ff43f9bb2ad44878`：根 AGENTS.md 已有 MAEF 普通 PR 持续合并授权；现有 Skill 已有风险分级、独立 Reviewer、精确 head、PR 证据、CI、原生 Auto-merge 和等待期间继续其他任务规则；FA-T06 已有独立评审发现缺项并整改的实例。缺口是明确主动触发、恢复时接管待评审 PR、整改后重新触发的执行要求，实际自动触发尚未验证。
- 实施：复用现有 Skill 的 Git/评审及恢复段落。主 Agent 创建/更新 PR 或恢复本项目已授权待评审 PR 时，核对风险、当前 head、已有有效评审及并行所有权；需要独立评审且无有效证据时主动调用宿主原生独立 Reviewer，不等用户提醒。阻断意见在原分支授权范围内整改，必要测试后重新评审最新 head；保留历史意见及处理证据。低风险自检仍遵守项目强制门禁；无独立工具则记录阻塞，不冒充评审。所有合并条件满足才合并；等待期间继续无依赖的授权工作。不得把技术评论当正式账户批准，亦不得在独立评审未受 GitHub 强制门禁保护时提前启用可能绕过该评审的 Auto-merge。
- 验收：实际 PR 无人工提醒触发独立评审；恢复已有 PR 不重复有效同 SHA 评审；新 head 或阻断整改后重新评审；缺工具/证据不放行；保留 Reviewer、head、意见、测试及集成证据；复用 Skill 同步/打包与相关回归。优先真实项目 PR，不制造额外产品任务。宿主停止后外部触发不在本范围。
- 状态：用户授权的局部实施范围。PR #43/#44 已先行对账并集成。主动评审触发、整改复评及跨会话接管规则已写入现有Skill并刷新同步摘要；Skill同步检查、11项同步测试和229项全量维护测试（含38个subtests）通过。实现提交 `1fc47716d662cd55d1930c90a1511c55c4ec1bc0` 的 Plugin/Skill 打包校验通过。真实PR #45 在 head `bcfa4f12f66a2681bcb23ef4a3b7486d564748c6` 上已无提醒触发独立评审，并通过新 Agent 上下文验证同head结论复用。该次head七项CI全通过。当前记录提交会形成新head；最终head的CI/复评状态以PR #45为准。本记录不晋级 REQ-001 或整个 REQ-DL-01。
