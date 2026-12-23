# 能力差距

[证据及基线](CURRENT-STATE.md)。Python 模块默认 src/maef，规则默认 skills/maef-native-development/references，测试默认 tests。VERIFIED 只覆盖行内明确验证的最小能力，PARTIAL 有实现但覆盖有限，DOCUMENTED 仅规则，UNVERIFIED 缺有效实测，UNKNOWN 无从判断，NOT_MAEF_SCOPE 由外部负责。末列均为建议。

|阶段|能力|当前实现|位置|证据|状态|缺口|建议|
|---|---|---|---|---|---|---|---|
|目标与恢复|愿景、历史决策、约束、授权和多模型交接|读取根入口与任务引用，输出目标和未知项|context.py:10–35|test_maef.py:617–624 检查截断与引用|PARTIAL|预算可截断关键条件|先查批准源再补差异|
|产品需求|收集澄清、派生需求、功能及非功能、依赖变更|保留原话和候选，基线关联验收与影响|requirements.py:13–61|test_maef 中 VERIFIED 缺证据拒绝|PARTIAL|只查字段|变更后逐条复核场景与性能预算|
|技术设计|可行性、选型、模块、接口、异常与生命周期|比较成本和失效模式，输出 ADR 与契约|design-principles.md|规则要求项目决策优先|DOCUMENTED|格式不证明可行|原型验证关键假设，架构方审风险|
|规划|拆解、依赖、优先级、里程碑与阻塞|按权威 Backlog 过滤阶段和显式依赖|progress.py:2937–3004|test_progress.py:2638–2720 拒绝无效上游|VERIFIED|仅验证候选过滤|按价值排序同批可交付目标，主 Agent 核权|
|委派|模型、合同、并行写集和结果|派发前及首次写入核权，按责任回报|agent-contract.md:11–56|#138 T06 拒绝不足证据|PARTIAL|缺工具全轨迹|记录首次请求和实际返回，独立验子任务|
|开发集成|分支、隔离、冲突、编译及恢复|作者按接口开发，集成者合并并构建|git-and-quality.md:54 起|#138 实际合入，未证多模块并行|PARTIAL|隔离不保证接口相容|逐层构建，失败保留绿点|
|测试质量|单元、模块、集成、系统和回归|按最终影响选套件，比较执行快照|progress.py:2777–2838|test_progress.py:1917–1967 旧证据不可复活|VERIFIED|限输入与提交判定|外部环境另查，保留失败新 ID 重测|
|评审交付|独立评审、PR、CI、最新 Head 与主线|核对 review SHA、检查和合并对象|progress.py:3106 起|#138 正文旧 Head 与 API 不同|PARTIAL|摘要易过期|新增提交判增量并重验，核对历史可达性|
|产品验收|功能、系统、用户与非功能场景|项目验收人按原标准签认剩余项|requirements.md:23–27|规则禁止从合并推断验收|NOT_MAEF_SCOPE|项目决定未知|列已实现、已测试、已合入、已验收四列|
|版本发布|版本规划、兼容、制品与发布|同步摘要，CI 构建并校验 wheel|scripts/verify_skill_sync.py:175–202|main contracts 成功及 v0.5.2 资产|PARTIAL|发布后验证链不全|按授权关联标签、制品、升级与回退|
|运维|反馈、缺陷、债务、性能及兼容维护|采集带证据反馈，复盘形成候选|feedback.py:17–29|capture 和 import 分离|PARTIAL|缺真实整改闭环样本|按严重度分流，修复前后同负载比较|
|持续研发|跨会话检查点、授权与任务恢复|读恢复摘要、失败现场与分支后再选择|progress.md:62–86|test_progress.py:238 起摘要只读|PARTIAL|进程恢复不证明新会话接手|比对授权、旧工作与证据后复用|
|规划|完成后自主选下一项|主 Agent 决定继续或停|startup.md:31–35|#135、136 为提案|UNVERIFIED|无持续执行保证|盲测已授权、越界与无任务|
|协作|宿主加载与模型切换|宿主提供发现和执行身份|maef-tools.md:5,28|同步只能证明磁盘内容|UNKNOWN|缺宿主证明|取得实际加载来源与版本|
|测试质量|性能、安全与覆盖率|项目定义负载、威胁及阈值|.github/workflows/ci.yml:65–83|该流程无统一业务阈值|NOT_MAEF_SCOPE|通过数无法代表覆盖|逐需求绑定指标和边界|
|发布|失败迁移、回滚及发布后探测|项目发布人确认回退点|UPGRADE_GUIDE_050.md|未取得生产回滚记录|UNVERIFIED|数据回退可逆性未知|预演迁移和恢复校验|
|执行|任务租约与恢复|接口检查 token 并使旧值失效|tasks.py:74–126|test_maef.py:520–582 过期并发恢复|VERIFIED|只限正式任务入口|不得推导宿主写保护|
