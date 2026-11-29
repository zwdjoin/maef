# 项目引用复核

reference-review plan 默认只读，必须已有project-sidecar框架锁。指定已登记owner=project的精确路径和项目内普通证据文件；证据摘要只绑定人工复核资料，不认证身份或签名。计划绑定Git HEAD、锁原摘要、全部观察前态、所选旧/新引用及证据和计划摘要。首次部署无锁仍用deploy plan。

apply显式绑定计划，在部署互斥中重查；仅写框架锁及独立操作日志。未列引用变化、未完成部署、受管漂移、链接和过期计划拒绝。日志先持久化before/after锁完整内容及摘要，随后原子提交锁；resume/rollback先对账，未知状态不重放。当前锁仅能为before或after，外部变化拒绝。恢复仍检查项目HEAD、证据和引用，不能回滚项目文件。合作POSIX锁，不声明敌对写进程或断电事务保证。

CLI：`maef project reference-review --path ROOT --reference PATH --evidence REVIEW`输出计划（reference可重复）；`--apply --plan-file PLAN`显式应用；`maef project reference-review-recover --path ROOT --operation OP --action resume|rollback`恢复。证据必须项目内普通文件，内容可为人工审查记录，不解析其中actor/approved等自述为授权。新身份/签名体系不在本次实现中。

重复apply同计划定位原日志，先对账再返回原operation；不创建第二个操作。中断prepared可resume；完成可显式rollback；rolled_back重复rollback幂等，禁止resume复活已撤销操作，需重新生成计划。终态恢复仍重查HEAD、引用、证据及受管文件，外部状态变更即拒绝。

日志校验完整结构、计划摘要、前后锁摘要，并重建精确允许的引用差异，拒绝修改managed、profile或其他锁字段。日志为本地可编辑元数据，不能抵御持有项目写权限者同时伪造全部证据和历史，不构成可信审批。

旧DEP-FIX仍开放：部署首次journal前目录残留和旧handover双写。新复核若创建操作目录后尚无journal便中断，锁尚未写入；后续操作报告未知操作并停止，须人工保存目录/锁/项目证据对账，不能盲目clean或重放。已持久journal后可按前后摘要恢复。本次不承诺无journal未知操作自动清理；UIM试用不调用旧handover create。

有效journal存在时，lock.tmp只接受已记录before/after的精确字节；resume/rollback先重查全部外部前置状态，然后仅复用与目标方向匹配的暂存数据。未知暂存摘要或链接拒绝，不删除。journal.tmp仅在与本次待写journal字节完全一致时对账提交，不盲目重放。证据缺失与空证据严格区分，任一恢复都要求证据仍存在且摘要匹配。

复核证据不能使用framework.lock.json、deploy.lock或deployments操作元数据作自身证据，避免应用改写证据导致不可恢复；应使用独立项目审查报告。
