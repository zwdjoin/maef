# 项目引用复核验证

基线main e08744d；实现92e59d2，写集约束修正ef526c7，独立评审修复90d566b、b95ce19。本次真实实现与验证，旧测试仅作历史。

专项：29项通过，review-metadata-evidence.stdout；90d566b维护回归173项、38 subtests通过（maintained-90d566b.stdout/stderr）。历史原件完整性history.json通过。wheel按SHA另存，不覆盖旧结果。

原生作者reference_engine完成初版/CLI/独立专项，reference_delivery加固日志和恢复并集成；independent_review独立archive复审稳定提交。两项实际发现：空证据删除被误当空字节；操作锁可被误选为自身证据。均修复并新增反例，失败/首轮注入点调整证据保留。原始失败specialist-first.stdout是测试故障注入点与新实现不一致，未放宽产品断言。

写集仅.maef/framework.lock.json、deploy.lock、deployments/<op>/journal.json、journal.tmp及lock.tmp。所有项目引用只读，临时项目核对bytes/mode/mtime不变。首次无框架锁用deploy，不能reference-review制造部署。未知无journal目录阻断对账；旧handover双写未修，UIM不调用它。

没有新增审批身份/签名/自动合并/scheduler/runner/数据库迁移，未改变UIM规范/任务/M0/M1。证据摘要仅内容绑定，不证明可信审批。UIM事实、实际写集及检查结果以其独立报告为准。

最终b95ce195d727c62048911727793842c11ea127fd维护回归176项、38 subtests通过，专项29通过；准确SHA独立复审无阻断，真实wheel源码外验证通过。账本新增本轮ID，保留旧任务历史，revision4。
