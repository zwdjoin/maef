# 当前源码能力审计：B/C/D
基线：main 17ac006；只读源码核查，未运行测试。历史状态由历史审计合并复核；UNKNOWN不能推断不存在。现有POST_PR3矩阵的M1/Skill未合并描述已过期，应由本轮基线增量覆盖，原记录保留。

## B-01 主Agent与子Agent角色分工 — NATIVE_PROVIDED
- 实现与位置：skills/maef-native-development/SKILL.md:14；.agents/roles/coordinator.md:1
- 当前：宿主原生委派和主Agent按Skill分工；MAEF无spawn实现，不固定自动建立全部角色。真实库存案例是一次实例验证。
- 测试定位：examples/native_inventory；quality/reports/NATIVE-INVENTORY-001/REVIEW.md；本轮未重跑。
- 边界：角色文档不等权限隔离、生命周期服务或所有宿主支持
- 原生边界：是，限当前宿主委派能力；后续：保持现有入口与权限边界，先补证据和缺口分析

## B-02 需求分析Agent — NATIVE_PROVIDED
- 实现与位置：skills/maef-native-development/SKILL.md:14；.agents/roles/coordinator.md:1
- 当前：宿主原生委派和主Agent按Skill分工；MAEF无spawn实现，不固定自动建立全部角色。真实库存案例是一次实例验证。
- 测试定位：examples/native_inventory；quality/reports/NATIVE-INVENTORY-001/REVIEW.md；本轮未重跑。
- 边界：角色文档不等权限隔离、生命周期服务或所有宿主支持
- 原生边界：是，限当前宿主委派能力；后续：保持现有入口与权限边界，先补证据和缺口分析

## B-03 架构及详细设计Agent — NATIVE_PROVIDED
- 实现与位置：skills/maef-native-development/SKILL.md:14；.agents/roles/coordinator.md:1
- 当前：宿主原生委派和主Agent按Skill分工；MAEF无spawn实现，不固定自动建立全部角色。真实库存案例是一次实例验证。
- 测试定位：examples/native_inventory；quality/reports/NATIVE-INVENTORY-001/REVIEW.md；本轮未重跑。
- 边界：角色文档不等权限隔离、生命周期服务或所有宿主支持
- 原生边界：是，限当前宿主委派能力；后续：保持现有入口与权限边界，先补证据和缺口分析

## B-04 开发Agent — NATIVE_PROVIDED
- 实现与位置：skills/maef-native-development/SKILL.md:14；.agents/roles/coordinator.md:1
- 当前：宿主原生委派和主Agent按Skill分工；MAEF无spawn实现，不固定自动建立全部角色。真实库存案例是一次实例验证。
- 测试定位：examples/native_inventory；quality/reports/NATIVE-INVENTORY-001/REVIEW.md；本轮未重跑。
- 边界：角色文档不等权限隔离、生命周期服务或所有宿主支持
- 原生边界：是，限当前宿主委派能力；后续：保持现有入口与权限边界，先补证据和缺口分析

## B-05 测试Agent — NATIVE_PROVIDED
- 实现与位置：skills/maef-native-development/SKILL.md:14；.agents/roles/coordinator.md:1
- 当前：宿主原生委派和主Agent按Skill分工；MAEF无spawn实现，不固定自动建立全部角色。真实库存案例是一次实例验证。
- 测试定位：examples/native_inventory；quality/reports/NATIVE-INVENTORY-001/REVIEW.md；本轮未重跑。
- 边界：角色文档不等权限隔离、生命周期服务或所有宿主支持
- 原生边界：是，限当前宿主委派能力；后续：保持现有入口与权限边界，先补证据和缺口分析

## B-06 独立评审Agent — NATIVE_PROVIDED
- 实现与位置：skills/maef-native-development/SKILL.md:14；.agents/roles/coordinator.md:1
- 当前：宿主原生委派和主Agent按Skill分工；MAEF无spawn实现，不固定自动建立全部角色。真实库存案例是一次实例验证。
- 测试定位：examples/native_inventory；quality/reports/NATIVE-INVENTORY-001/REVIEW.md；本轮未重跑。
- 边界：角色文档不等权限隔离、生命周期服务或所有宿主支持
- 原生边界：是，限当前宿主委派能力；后续：保持现有入口与权限边界，先补证据和缺口分析

## B-07 Agent并行执行 — NATIVE_PROVIDED
- 实现与位置：skills/maef-native-development/SKILL.md:14；.agents/roles/coordinator.md:1
- 当前：宿主原生委派和主Agent按Skill分工；MAEF无spawn实现，不固定自动建立全部角色。真实库存案例是一次实例验证。
- 测试定位：examples/native_inventory；quality/reports/NATIVE-INVENTORY-001/REVIEW.md；本轮未重跑。
- 边界：角色文档不等权限隔离、生命周期服务或所有宿主支持
- 原生边界：是，限当前宿主委派能力；后续：保持现有入口与权限边界，先补证据和缺口分析

## B-08 Codex原生多Agent集成 — NATIVE_PROVIDED
- 实现与位置：skills/maef-native-development/SKILL.md:14；.agents/roles/coordinator.md:1
- 当前：宿主原生委派和主Agent按Skill分工；MAEF无spawn实现，不固定自动建立全部角色。真实库存案例是一次实例验证。
- 测试定位：examples/native_inventory；quality/reports/NATIVE-INVENTORY-001/REVIEW.md；本轮未重跑。
- 边界：角色文档不等权限隔离、生命周期服务或所有宿主支持
- 原生边界：是，限当前宿主委派能力；后续：保持现有入口与权限边界，先补证据和缺口分析

## B-09 Agent输入输出契约 — PARTIAL
- 实现与位置：src/maef/contract_schemas/v1_1/agent-contract.schema.json；skills/maef-native-development/SKILL.md:14
- 当前：参考Schema和行为约定存在；未接Agent运行时强制执行
- 测试定位：tests/test_contract_validation.py；本轮未重跑。
- 边界：结构校验不能认证调用者或执行结果
- 原生边界：否；后续：保持现有入口与权限边界，先补证据和缺口分析

## B-10 Agent生命周期管理 — DESIGN_ONLY
- 实现与位置：.agents/roles/coordinator.md:1
- 当前：文档分工存在，无当前运行Agent生命周期控制器
- 测试定位：未定位当前对应运行测试；本轮未重跑。
- 边界：未据此证明完整业务验收
- 原生边界：否；后续：保持现有入口与权限边界，先补证据和缺口分析

## B-11 Codex原生Skill集成 — PARTIAL
- 实现与位置：skills/maef-native-development/SKILL.md:1；pyproject.toml:26；scripts/verify_skill_sync.py
- 当前：canonical Skill随wheel交付并检测漂移；不自动安装/加载消费项目副本
- 测试定位：tests/test_skill_sync.py；本轮未重跑。
- 边界：UIM模型调用超时，宿主实际遵循未验证
- 原生边界：宿主提供Skill加载；框架提供内容/包装；后续：保持现有入口与权限边界，先补证据和缺口分析

## B-12 多模型支持 — NOT_IMPLEMENTED
- 实现与位置：src/maef/cli.py:15（完整命令面）；.agents/workflows/simple-standard-strict.md
- 当前：当前核心无模型API/路由执行器；复杂度workflow不是模型路由
- 测试定位：无；本轮未重跑。
- 边界：不能以宿主可选模型推断MAEF已路由
- 原生边界：UNKNOWN：取决宿主，非MAEF实现；后续：保持现有入口与权限边界，先补证据和缺口分析

## B-13 基于任务复杂度的模型路由 — NOT_IMPLEMENTED
- 实现与位置：src/maef/cli.py:15（完整命令面）；.agents/workflows/simple-standard-strict.md
- 当前：当前核心无模型API/路由执行器；复杂度workflow不是模型路由
- 测试定位：无；本轮未重跑。
- 边界：不能以宿主可选模型推断MAEF已路由
- 原生边界：UNKNOWN：取决宿主，非MAEF实现；后续：保持现有入口与权限边界，先补证据和缺口分析

## C-01 统一任务模型 — PARTIAL
- 实现与位置：src/maef/tasks.py:8-55；src/maef/storage.py:9-65
- 当前：SQLite六字段任务与受控转换/revision事务已实现；不等参考v1.1 TaskDefinition/Execution统一领域模型
- 测试定位：tests/test_maef.py；本轮未重跑。
- 边界：完成检查非空证据，不解析证据结果/签名；存在独立progress协调状态
- 原生边界：否；后续：保持现有入口与权限边界，先补证据和缺口分析

## C-02 持久化任务状态机 — PARTIAL
- 实现与位置：src/maef/tasks.py:8-55；src/maef/storage.py:9-65
- 当前：SQLite六字段任务与受控转换/revision事务已实现；不等参考v1.1 TaskDefinition/Execution统一领域模型
- 测试定位：tests/test_maef.py；本轮未重跑。
- 边界：完成检查非空证据，不解析证据结果/签名；存在独立progress协调状态
- 原生边界：否；后续：保持现有入口与权限边界，先补证据和缺口分析

## C-03 任务拆解与依赖DAG — PARTIAL
- 实现与位置：src/maef/progress.py:139-226；src/maef/tasks.py:20
- 当前：progress检查依赖存在/无环/DONE前置；SQLite任务没有DAG调度或自动拆解
- 测试定位：tests/test_progress.py；本轮未重跑。
- 边界：账本DAG不驱动任务执行
- 原生边界：否；后续：保持现有入口与权限边界，先补证据和缺口分析

## C-04 Coordinator — HISTORICAL_ONLY
- 实现与位置：.agents/roles/coordinator.md:1；src/maef/cli.py:15-100；docs/research/DEVLOOP-001-研发闭环审计与设计.md
- 当前：当前可安装核心无这些运行控制器；Coordinator仅角色约定。参考attempt/execution Schema不能视为执行实现
- 测试定位：当前无运行闭环测试；本轮未重跑。
- 边界：历史Fake/Codex Runner等应独立审计；限额自动续跑及Token预算完整历史来源UNKNOWN
- 原生边界：原生仅提供部分Agent/Git能力，不能代替持久恢复；后续：保持现有入口与权限边界，先补证据和缺口分析

## C-05 Scheduler — HISTORICAL_ONLY
- 实现与位置：.agents/roles/coordinator.md:1；src/maef/cli.py:15-100；docs/research/DEVLOOP-001-研发闭环审计与设计.md
- 当前：当前可安装核心无这些运行控制器；Coordinator仅角色约定。参考attempt/execution Schema不能视为执行实现
- 测试定位：当前无运行闭环测试；本轮未重跑。
- 边界：历史Fake/Codex Runner等应独立审计；限额自动续跑及Token预算完整历史来源UNKNOWN
- 原生边界：原生仅提供部分Agent/Git能力，不能代替持久恢复；后续：保持现有入口与权限边界，先补证据和缺口分析

## C-06 Codex CLI Runner — HISTORICAL_ONLY
- 实现与位置：.agents/roles/coordinator.md:1；src/maef/cli.py:15-100；docs/research/DEVLOOP-001-研发闭环审计与设计.md
- 当前：当前可安装核心无这些运行控制器；Coordinator仅角色约定。参考attempt/execution Schema不能视为执行实现
- 测试定位：当前无运行闭环测试；本轮未重跑。
- 边界：历史Fake/Codex Runner等应独立审计；限额自动续跑及Token预算完整历史来源UNKNOWN
- 原生边界：原生仅提供部分Agent/Git能力，不能代替持久恢复；后续：保持现有入口与权限边界，先补证据和缺口分析

## C-07 Execution / Attempt — HISTORICAL_ONLY
- 实现与位置：.agents/roles/coordinator.md:1；src/maef/cli.py:15-100；docs/research/DEVLOOP-001-研发闭环审计与设计.md
- 当前：当前可安装核心无这些运行控制器；Coordinator仅角色约定。参考attempt/execution Schema不能视为执行实现
- 测试定位：当前无运行闭环测试；本轮未重跑。
- 边界：历史Fake/Codex Runner等应独立审计；限额自动续跑及Token预算完整历史来源UNKNOWN
- 原生边界：原生仅提供部分Agent/Git能力，不能代替持久恢复；后续：保持现有入口与权限边界，先补证据和缺口分析

## C-08 Git Worktree自动隔离 — HISTORICAL_ONLY
- 实现与位置：.agents/roles/coordinator.md:1；src/maef/cli.py:15-100；docs/research/DEVLOOP-001-研发闭环审计与设计.md
- 当前：当前可安装核心无这些运行控制器；Coordinator仅角色约定。参考attempt/execution Schema不能视为执行实现
- 测试定位：当前无运行闭环测试；本轮未重跑。
- 边界：历史Fake/Codex Runner等应独立审计；限额自动续跑及Token预算完整历史来源UNKNOWN
- 原生边界：原生仅提供部分Agent/Git能力，不能代替持久恢复；后续：保持现有入口与权限边界，先补证据和缺口分析

## C-09 执行超时与重试 — HISTORICAL_ONLY
- 实现与位置：.agents/roles/coordinator.md:1；src/maef/cli.py:15-100；docs/research/DEVLOOP-001-研发闭环审计与设计.md
- 当前：当前可安装核心无这些运行控制器；Coordinator仅角色约定。参考attempt/execution Schema不能视为执行实现
- 测试定位：当前无运行闭环测试；本轮未重跑。
- 边界：历史Fake/Codex Runner等应独立审计；限额自动续跑及Token预算完整历史来源UNKNOWN
- 原生边界：原生仅提供部分Agent/Git能力，不能代替持久恢复；后续：保持现有入口与权限边界，先补证据和缺口分析

## C-10 Codex限额中断后自动继续 — UNKNOWN
- 实现与位置：.agents/roles/coordinator.md:1；src/maef/cli.py:15-100；docs/research/DEVLOOP-001-研发闭环审计与设计.md
- 当前：当前可安装核心无这些运行控制器；Coordinator仅角色约定。参考attempt/execution Schema不能视为执行实现
- 测试定位：当前无运行闭环测试；本轮未重跑。
- 边界：历史Fake/Codex Runner等应独立审计；限额自动续跑及Token预算完整历史来源UNKNOWN
- 原生边界：原生仅提供部分Agent/Git能力，不能代替持久恢复；后续：保持现有入口与权限边界，先补证据和缺口分析

## C-11 持续自主研发循环 — UNKNOWN
- 实现与位置：.agents/roles/coordinator.md:1；src/maef/cli.py:15-100；docs/research/DEVLOOP-001-研发闭环审计与设计.md
- 当前：当前可安装核心无这些运行控制器；Coordinator仅角色约定。参考attempt/execution Schema不能视为执行实现
- 测试定位：当前无运行闭环测试；本轮未重跑。
- 边界：历史Fake/Codex Runner等应独立审计；限额自动续跑及Token预算完整历史来源UNKNOWN
- 原生边界：原生仅提供部分Agent/Git能力，不能代替持久恢复；后续：保持现有入口与权限边界，先补证据和缺口分析

## C-12 资源预算及Token管理 — UNKNOWN
- 实现与位置：.agents/roles/coordinator.md:1；src/maef/cli.py:15-100；docs/research/DEVLOOP-001-研发闭环审计与设计.md
- 当前：当前可安装核心无这些运行控制器；Coordinator仅角色约定。参考attempt/execution Schema不能视为执行实现
- 测试定位：当前无运行闭环测试；本轮未重跑。
- 边界：历史Fake/Codex Runner等应独立审计；限额自动续跑及Token预算完整历史来源UNKNOWN
- 原生边界：原生仅提供部分Agent/Git能力，不能代替持久恢复；后续：保持现有入口与权限边界，先补证据和缺口分析

## C-13 Event / Outbox — PARTIAL
- 实现与位置：src/maef/storage.py:27-35,61-65；src/maef/cli.py:99
- 当前：同事务写event与PENDING outbox；events可查询；无消费者、ack/重试投递
- 测试定位：tests/test_maef.py；本轮未重跑。
- 边界：outbox表存在不代表可靠投递
- 原生边界：否；后续：保持现有入口与权限边界，先补证据和缺口分析

## C-14 Lease / Fencing — PARTIAL
- 实现与位置：src/maef/tasks.py:57-129
- 当前：事务领取递增token，start/verify/finish校验token与到期；recover过期转BLOCKED
- 测试定位：tests/test_maef.py；本轮未重跑。
- 边界：未绑定真实runner输出/进程写集，无续租心跳闭环
- 原生边界：否；后续：保持现有入口与权限边界，先补证据和缺口分析

## C-15 幂等与重复执行保护 — PARTIAL
- 实现与位置：src/maef/tasks.py:116；src/maef/progress.py:278-357；src/maef/reference_review.py:56-146；src/maef/deployment.py:471
- 当前：不同层有revision、历史测试ID、引用重复apply对账、部署resume/rollback及只读checkpoint；不是统一执行事务
- 测试定位：tests/test_progress.py；tests/test_reference_review.py；tests/test_deployment.py；本轮未重跑。
- 边界：旧无journal目录和handover双写仍开放；未知外部操作不能盲重放
- 原生边界：否；后续：保持现有入口与权限边界，先补证据和缺口分析

## C-16 异常中断恢复 — PARTIAL
- 实现与位置：src/maef/tasks.py:116；src/maef/progress.py:278-357；src/maef/reference_review.py:56-146；src/maef/deployment.py:471
- 当前：不同层有revision、历史测试ID、引用重复apply对账、部署resume/rollback及只读checkpoint；不是统一执行事务
- 测试定位：tests/test_progress.py；tests/test_reference_review.py；tests/test_deployment.py；本轮未重跑。
- 边界：旧无journal目录和handover双写仍开放；未知外部操作不能盲重放
- 原生边界：否；后续：保持现有入口与权限边界，先补证据和缺口分析

## C-17 Checkpoint — PARTIAL
- 实现与位置：src/maef/tasks.py:116；src/maef/progress.py:278-357；src/maef/reference_review.py:56-146；src/maef/deployment.py:471
- 当前：不同层有revision、历史测试ID、引用重复apply对账、部署resume/rollback及只读checkpoint；不是统一执行事务
- 测试定位：tests/test_progress.py；tests/test_reference_review.py；tests/test_deployment.py；本轮未重跑。
- 边界：旧无journal目录和handover双写仍开放；未知外部操作不能盲重放
- 原生边界：否；后续：保持现有入口与权限边界，先补证据和缺口分析

## C-18 跨会话任务恢复 — PARTIAL
- 实现与位置：src/maef/tasks.py:116；src/maef/progress.py:278-357；src/maef/reference_review.py:56-146；src/maef/deployment.py:471
- 当前：不同层有revision、历史测试ID、引用重复apply对账、部署resume/rollback及只读checkpoint；不是统一执行事务
- 测试定位：tests/test_progress.py；tests/test_reference_review.py；tests/test_deployment.py；本轮未重跑。
- 边界：旧无journal目录和handover双写仍开放；未知外部操作不能盲重放
- 原生边界：否；后续：保持现有入口与权限边界，先补证据和缺口分析

## C-19 安全停止条件 — PARTIAL
- 实现与位置：src/maef/progress.py:318；src/maef/reference_review.py:37,86；skills/maef-native-development/SKILL.md
- 当前：证据变更/过期/冲突拒绝，以及Skill升级人工决策；无自治循环统一预算停止器
- 测试定位：tests/test_reference_review.py；tests/test_progress.py；本轮未重跑。
- 边界：未据此证明完整业务验收
- 原生边界：否；后续：保持现有入口与权限边界，先补证据和缺口分析

## D-01 知识生命周期 — PARTIAL
- 实现与位置：src/maef/knowledge.py:10-114
- 当前：capture去重→propose→approve→publish、正文hash及reconcile；actor/evidence为本地文字
- 测试定位：tests/test_maef.py；本轮未重跑。
- 边界：审批没有可信身份认证；文件/DB跨资源中断非统一事务
- 原生边界：否；后续：保持现有入口与权限边界，先补证据和缺口分析

## D-02 知识候选及评审机制 — PARTIAL
- 实现与位置：src/maef/knowledge.py:10-114
- 当前：capture去重→propose→approve→publish、正文hash及reconcile；actor/evidence为本地文字
- 测试定位：tests/test_maef.py；本轮未重跑。
- 边界：审批没有可信身份认证；文件/DB跨资源中断非统一事务
- 原生边界：否；后续：保持现有入口与权限边界，先补证据和缺口分析

## D-03 有界上下文管理 — PARTIAL
- 实现与位置：src/maef/context.py:8-43；src/maef/knowledge.py:10
- 当前：读取四入口、可选任务与需求路径，字符预算2000..100000；不是token检索或语义知识库
- 测试定位：tests/test_maef.py；本轮未重跑。
- 边界：context任务查询会初始化Store；字符预算不保证模型Token上限
- 原生边界：否；后续：保持现有入口与权限边界，先补证据和缺口分析

## D-04 项目知识管理 — PARTIAL
- 实现与位置：src/maef/context.py:8-43；src/maef/knowledge.py:10
- 当前：读取四入口、可选任务与需求路径，字符预算2000..100000；不是token检索或语义知识库
- 测试定位：tests/test_maef.py；本轮未重跑。
- 边界：context任务查询会初始化Store；字符预算不保证模型Token上限
- 原生边界：否；后续：保持现有入口与权限边界，先补证据和缺口分析

## D-05 需求管理 — PARTIAL
- 实现与位置：src/maef/knowledge.py:8；src/maef/progress.py:139；src/maef/contract_schemas/v1_1
- 当前：知识分类、文档ADR与引用Schema、progress变更到任务关联；未实现统一正式需求/设计/变更运行生命周期
- 测试定位：tests/test_progress.py；tests/test_contract_validation.py；本轮未重跑。
- 边界：AUTHORIZED仅协调元数据，Schema不构成批准
- 原生边界：否；后续：保持现有入口与权限边界，先补证据和缺口分析

## D-06 设计决策管理 — PARTIAL
- 实现与位置：src/maef/knowledge.py:8；src/maef/progress.py:139；src/maef/contract_schemas/v1_1
- 当前：知识分类、文档ADR与引用Schema、progress变更到任务关联；未实现统一正式需求/设计/变更运行生命周期
- 测试定位：tests/test_progress.py；tests/test_contract_validation.py；本轮未重跑。
- 边界：AUTHORIZED仅协调元数据，Schema不构成批准
- 原生边界：否；后续：保持现有入口与权限边界，先补证据和缺口分析

## D-07 变更管理 — PARTIAL
- 实现与位置：src/maef/knowledge.py:8；src/maef/progress.py:139；src/maef/contract_schemas/v1_1
- 当前：知识分类、文档ADR与引用Schema、progress变更到任务关联；未实现统一正式需求/设计/变更运行生命周期
- 测试定位：tests/test_progress.py；tests/test_contract_validation.py；本轮未重跑。
- 边界：AUTHORIZED仅协调元数据，Schema不构成批准
- 原生边界：否；后续：保持现有入口与权限边界，先补证据和缺口分析

## D-08 反馈管理 — PARTIAL
- 实现与位置：src/maef/feedback.py:8-35
- 当前：capture项目反馈、import到框架TRIAGE_REQUIRED，不自动批准
- 测试定位：tests/test_maef.py；本轮未重跑。
- 边界：evidence非空文本，不认证内容真实性
- 原生边界：否；后续：保持现有入口与权限边界，先补证据和缺口分析

## D-09 自动工作日志 — PARTIAL
- 实现与位置：src/maef/storage.py:61；src/maef/deployment.py:334；src/maef/progress.py:278
- 当前：框架显式操作写事件/journal/历史；原生Agent全过程日志仍主Agent主动记录
- 测试定位：tests/test_maef.py；tests/test_progress.py；本轮未重跑。
- 边界：没有捕获所有Codex操作的后台采集器
- 原生边界：否；后续：保持现有入口与权限边界，先补证据和缺口分析

## D-10 历史资产管理 — PARTIAL
- 实现与位置：tools/history/verify.py；historical/manifest.json；docs/research/HIST-002-能力对照矩阵.yaml
- 当前：历史来源/完整性管理及能力台账，未激活为当前runtime
- 测试定位：tests/test_history_verifier.py；本轮未重跑。
- 边界：旧能力状态台账含过期PR状态，需本轮增量澄清
- 原生边界：否；后续：保持现有入口与权限边界，先补证据和缺口分析

## D-11 ChatGPT与Codex上下文同步 — HISTORICAL_ONLY
- 实现与位置：src/maef/cli.py:86-89；docs/research/DEVLOOP-001-研发闭环审计与设计.md
- 当前：当前session archive需显式输入，再走knowledge捕获；不是后台聊天同步或MCP服务
- 测试定位：tests/test_maef.py；本轮未重跑。
- 边界：宿主连接器不等MAEF接口；不得抓取普通聊天后台
- 原生边界：宿主可能提供连接器，实际能力需核实；后续：保持现有入口与权限边界，先补证据和缺口分析

## D-12 Session Bridge — HISTORICAL_ONLY
- 实现与位置：src/maef/cli.py:86-89；docs/research/DEVLOOP-001-研发闭环审计与设计.md
- 当前：当前session archive需显式输入，再走knowledge捕获；不是后台聊天同步或MCP服务
- 测试定位：tests/test_maef.py；本轮未重跑。
- 边界：宿主连接器不等MAEF接口；不得抓取普通聊天后台
- 原生边界：宿主可能提供连接器，实际能力需核实；后续：保持现有入口与权限边界，先补证据和缺口分析

## D-13 MCP接口 — HISTORICAL_ONLY
- 实现与位置：src/maef/cli.py:86-89；docs/research/DEVLOOP-001-研发闭环审计与设计.md
- 当前：当前session archive需显式输入，再走knowledge捕获；不是后台聊天同步或MCP服务
- 测试定位：tests/test_maef.py；本轮未重跑。
- 边界：宿主连接器不等MAEF接口；不得抓取普通聊天后台
- 原生边界：宿主可能提供连接器，实际能力需核实；后续：保持现有入口与权限边界，先补证据和缺口分析

## D-14 跨Agent知识共享 — PARTIAL
- 实现与位置：skills/maef-native-development/SKILL.md:14；src/maef/context.py:10；src/maef/progress.py:278
- 当前：共享项目文件/主Agent汇总与上下文包；无自动发布订阅或分布式一致性协议
- 测试定位：tests/test_progress.py；本轮未重跑。
- 边界：原生消息由宿主提供，不等MAEF可靠投递
- 原生边界：部分原生消息；文件持久化由项目/MAEF提供；后续：保持现有入口与权限边界，先补证据和缺口分析


## 补充关键缺口

源码tasks.transition:40-54可RUNNING→VERIFYING而不校验token；专用verify校验token。recover:116仅LEASED/RUNNING，不处理过期VERIFYING。故当前持久状态机/Lease链仅PARTIAL，不能作正式执行安全闭环。来源为本轮主Agent源码复核，历史HIST-001 C01/C02亦须复核保留。
