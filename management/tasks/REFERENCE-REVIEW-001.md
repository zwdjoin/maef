# REFERENCE-REVIEW-001

用户2026-11-29授权：先实现MAEF通用项目引用显式复核，再在UIM隔离试用。起始main e08744d7d82b7ac58d60ac36cff3db7cae13dd60。不得批准新信任根/其他ADR、自动合并、生产或数据库迁移。

主Agent分工：reference_engine独占实现、CLI、契约、测试及Skill；reference_delivery负责独立审查、证据、来源/矩阵/交接；UIM由独立Agent在另一仓库处理。

验收：首次部署与已部署引用更新明确区分；仅原锁登记owner=project路径可复核；计划绑定HEAD/原锁/逐路径前后存在与摘要/证据/计划摘要，应用持锁全量重查；中断按旧/新/外部结果对账，幂等恢复，外改拒绝覆盖；项目自有字节、模式、mtime保持。默认只读，证据摘要不认证审批。

旧DEP-FIX初查：apply在首次journal前已mkdir stage/backup，失败可能无journal；clean只接受已知terminal journal；handover追加与锁摘要双写存在中断窗口。此次引用事务需独立保证先日志后锁写；UIM试用不调用handover create，使用独立报告交接。这些旧缺口不因新接口而关闭。

当前：实施中；代码完成后以准确SHA跑专项、必要维护回归、历史完整性和真实wheel源码外验证，独立审查后提交独立PR，不合并。测试与下一步按证据更新，不使用旧测试数。
