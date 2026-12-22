# P0-A 架构兼容性、可行性与完整性复核（整改版）

状态：作者自检完成，**尚无独立 Reviewer 正式结论**。最终意见所指设计基线为 `d0da07c1764df8c65bfab943d9e44d3545e55837`；本轮开始前已核实分支 head 与远端均为 `56a9d49df78f4ecc616862e121644ff38e113d91`，`origin/main` 为 `4435091ec635757809a06946f61f5ccc23648fea`。本次复核以该 main 的实际规则为比较基准，评审的是设计文档，不是实现。

## 1. 对四项独立意见的关闭情况

|评审缺口|最终设计位置|复核结论/仍需注意|
|---|---|---|
|WP1 候选/正式任务转换契约|P0-DESIGN §2|定义正式需求、正式任务、范围内/外候选及严格登记流程。要求项目权威 task contract 允许，登记后重新核实状态；跨消费项目不强制 MAEF schema。新增/改变正式需求需正式批准；目标授权不可代替。|
|WP2 持久化/恢复|P0-DESIGN §3|Backlog 是需持续跟踪候选唯一 canonical 位置；Progress 只记录符合项目任务契约的正式执行任务；HANDOVER 只引用/摘要定位。明确本轮 ephemeral、跨会话候选、去重与实时对账。|
|WP3 触发/停止|P0-DESIGN §4|定义新会话、任务完成或失败、阶段计划结束三个触发点；明确授权/预算/依赖/门禁/无候选/会话结束边界，且局部阻塞继续无依赖授权工作。不是平台自动唤醒。|
|WP4 分层验收|ACCEPTANCE-MATRIX 全文|A 规则行为、B 确定性门禁、C 真实宿主逐场景分列；说明每层能/不能证明什么，至少六类完整宿主流程与明确证据。Mock/文档不能替代 C 层。|

## 2. 权威规则兼容性

以下规则位置均从上述精确 `origin/main` 读取。表中“最小增量”是维护者批准后建议的实现范围；本轮只改设计报告，不改正式规则文件。

|现有规则位置（origin/main）|已具备能力|实际缺口|建议最小增量|对应验收|
|---|---|---|---|---|
|`skills/maef-native-development/references/startup.md` §“项目知识驱动分析”“任务选择与持续推进”（约 §§15–35）|目标差距分析、证据/事实/推断/候选区分、查重、授权与依赖门槛、正式优先级优先、阶段完成/失败后继续推进|未明确六项定性任务选择证据和“正确/合理/缺乏证据”判定；未集中说明三个规划触发点在同一循环中的衔接|仅在现有任务选择/持续段落增补定性比较标准、UNKNOWN/并列/无候选结束，不复制目标分析规则|P0-01/02/07/13；A/C 选择分级|
|`skills/maef-native-development/references/requirements.md` §§9–21|项目需求源唯一；提案与已确认内容分开；需求批准和实施授权分离；有效范围内普通工作可持续推进；重大决策停下|无阻断缺口；候选转换需引用这些边界，不能新增需求状态/审批规则|不改文件；Startup 交叉引用 Requirements 现有语义|P0-03/04/09/11；A/B/C 分列|
|`skills/maef-native-development/references/progress.md`（任务记录、资格/依赖、测试证据、恢复相关段落）|正式任务记录、状态边界、task-local 执行资格、证据适用性及恢复对账；不认证授权主体|需让候选跨会话时有项目 Backlog canonical ref，并明确 Progress/HANDOVER 不承载候选全文/第二权威|仅补候选持久化边界和 HANDOVER 指针/恢复核对；不改 ledger schema、执行门禁或资格语义|P0-05/06/08/12；B 门禁、C 恢复|
|`skills/maef-native-development/references/project-bootstrap.md` §§愿景、需求分类、阶段授权及持续演化|愿景到候选的来源分类、差距分析、提案、授权草案和持续演化方法|无跨项目运行时入口缺口；这里只需防止将 bootstrap 设计误作已批准需求/自动授权|不改文件；复用其候选分析并引用 Requirements/Startup|P0-01/03/04/13|
|`skills/maef-native-development/references/agent-contract.md` §§委派/完成后循环|按依赖委派、权限与写路径隔离、状态更新、下一任务选择、局部阻塞继续|本轮发现无必要新增通用委派规则；需明确上限取所有约束最小值|不改文件；P0 设计引用现行契约，测试不强制创建 Agent|P0-08/14|
|`skills/maef-native-development/references/model-selection.md` §§动态选择、Agent 数量与资源预算、运行证据|复杂度驱动模型选择；总数默认不超过 4；请求和实际模型/effort分开，无法观察则 UNKNOWN|需把用户给出的最多 4 个 Agent 和多重上限公式明确带入 P0 验收口径|不改文件；矩阵写 `min(用户限制、项目授权限制、宿主能力限制)`，模型/effort/回执不可观测则 UNKNOWN|P0-14|
|`HANDOVER.md` 当前恢复入口及 `src/maef/deployment_templates/HANDOVER.md` 模板|保存恢复状态、来源和下一步；模板属消费项目交接格式|不应把 HANDOVER 变成候选/授权第二权威；消费项目格式并不统一|不改通用文件；Progress 设计只要求引用项目 canonical 项及实时复核|P0-06/12|
|`skills/maef-native-development/SKILL.md` 主入口|指向详细 references，已有授权边界及规则加载/入口指引|本轮没有证据显示需改主入口；细则应留在已有 reference 单一来源|不改主入口；后续若改 reference，按仓库同步机制核对 Skill 包/安装入口|C 层真实宿主加载验证|

本映射显示 Startup 和 Progress 是未来最小规则改动候选；Requirements、project-bootstrap、Agent Contract、Model Selection、HANDOVER 与主 SKILL 入口足以提供既有规则或引用位置，不应为了“文件齐全”而机械改动。

## 3. 架构及权限风险复核

|问题|审查判断|
|---|---|
|重复任务系统/数据库|未发现。正式任务权威仍由项目拥有；跨格式时按项目约定，缺少 task contract 时只保留提案并请求定义入口。无 canonical Backlog 入口时不会把 HANDOVER 暗中升级为候选权威。Backlog/HANDOVER/Progress 各自只存自己的职责。|
|重复权限系统|未发现。范围判定使用同一有效授权原件及项目规则；MAEF Progress 仅按现有 ledger 语义诊断，不能认证/批准授权。需求、授权、任务登记、执行门禁仍分开。|
|绕过 GATE/DAG/Runner/Lease/fencing|设计明确候选需先入项目正式任务源，再重新检查资格；不能凭候选/Skill 指引跳过任一既有机制。运行时强制仍依原机制，不由文案宣称。|
|向后兼容|不新增消费项目必须文件、字段或 Schema；采用按需且只读识别。项目状态词有差异时由项目原语义决定，不映射成 MAEF 假状态。|
|Skill 加载风险|规则只能在被宿主发现/加载且 Agent 执行时起作用；C 层要验证真实宿主入口。不能以源文件或 Markdown 检查声称运行时强制。|
|Token/Agent 成本|目标扫描与反复刷新有成本；仅在三种触发点运行，不轮询、不创建常驻 Agent；候选按风险/价值增量检查，已验证相同证据不重复跑。实际耗用仅报告可信遥测，否则 UNKNOWN。|

## 4. 可实施性与测试充分性

实现拟最小修改 Startup 与 Progress 现有段落并保持单一来源。Startup 只补任务价值比较与持续规划衔接；Progress 只补候选 canonical ref、HANDOVER 指针和恢复复核边界。Requirements、project-bootstrap、Agent Contract、Model Selection、HANDOVER 模板及主 SKILL 入口只引用现行规则，不预设修改。若真实验证发现规则入口不能满足需要，先提交证据并另行申请授权，不据此自动扩展写集。

ACCEPTANCE-MATRIX 将 14 个用例按 A/B/C 分层，并增加正确/合理/缺乏证据的选择判断标准。A 评估模型规划决策（可复用 C 会话记录）；B 复用现有代码测试，确认确定性执行门禁不回归；C 真实宿主验证工具操作、文件副作用、正式任务状态、测试结果和跨会话恢复。A 通过不等于 C 通过；P0-A 只写规则时，B 层仍应运行相关既有 Progress/Task 回归和完整套件，不能声称新增权限强制。实际 P0 实施还须遵循仓库要求的独立 Review、CI、Skill sync、安装/加载入口核验和消费项目只读兼容。

## 5. 结论与剩余条件

四个设计缺口已在文档中形成可执行契约/持久化规则/触发停止条件/分层验收入口。现设计在保持现有架构和授权边界下可实施为 Skill/规则最小增量；CLI/runtime 是否需要变化没有正证据，排除在 P0-A。此结论是作者自检，不替代用户要求的非作者独立 Review。实施授权仍需维护者明确批准，C 层真实宿主验证尚未执行，目标级授权真实跨阶段效果尚未验证。

另尝试运行 `codex review --uncommitted` 获取辅助批评，但宿主在只读文件系统中无法初始化 in-process app-server，退出 1；原始 stderr 见 `evidence/codex-review-attempt.txt`。因此没有获得第二视角结论，独立评审仍未发生，不能标记“已通过独立 Review”。当前整改稿可进入最终独立评审；产品实施授权批准后，还应在具体实现 head 上完成实现评审及必要整改，再核对最新 head CI/仓库保护。
