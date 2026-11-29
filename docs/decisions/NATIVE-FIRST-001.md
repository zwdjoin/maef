# NATIVE-FIRST-001：MAEF定位与设计原则

日期：2026-11-29。方向来源：本轮用户明确重申。状态：USER_DIRECTION_RECORDED；不是对所有具体架构、接口、权限或自动合并方案的批准。

MAEF面向使用Agent开发大型系统。目标是尽量利用Codex原生多Agent自动协作，在既定规则及授权下连续完成开发；主要职责是帮助用户识别、解决并持续沉淀Agent开发中的实际问题，使解决方案可在以后项目复用。优先将这些方法做成开发前可加载的Skill，协助Agent建立合适的项目规则。

落实顺序：优先原生能力 → 可复用Skill与项目约定 → 实际大任务中的问题/证据/改进 → 确有缺口才增加最小确定性工具。复杂任务应根据实际收益主动委派和集成，小任务不强制多Agent。不能把文件协作测试通过当作原生多Agent大型开发能力验收。

历史Coordinator/QualityGate/TrustStore/Outbox/SessionBridge/GitHub Gate是可评估资产，不是全部必接的默认路线。DEVLOOP-001及五项ADR继续候选，DL-01不再作为所有MVP验证的统一前置；仅在目标确需其保证时分项考虑。不废弃既有功能、测试、历史资产或消费项目规则，不直接删除调度要求。

本批交付：skills/maef-native-development/为版本受控维护稿，参考历史native-skill-v2.1的SKILL及delegation/persistence思路重新组织，未改历史原件。不安装全局Skill、不改宿主配置，安装/自动发现/实际加载状态NOT_VERIFIED。技能文字不能保证多Agent权限隔离或可信自主合并。

下一项MVP应选择一个真实获批、可分模块的小系统：在开发前用技能建立规则，原生子Agent实际分工、并行实现/测试、独立审查、集成验收，再将遇到的问题补回经验。需记录主/子Agent真实运行证据及成果，区别于此前确定性脚本样例。
