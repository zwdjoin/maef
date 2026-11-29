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
