# MAEF 项目知识引导：UIM 只读验证

日期：2026-12-02（Asia/Shanghai）  
MAEF 源码基线：本次功能分支 `feature/maef-project-knowledge-workflow`，基于 `main` `09d07a5`。  
UIM 资料基线：GitHub `zwdjoin/uim` 的 `main` `b2dd37a3d66dbc7c9e86e7e636d79d4d805b880d`（PR #27 已合并）。

本记录验证 MAEF Skill 能否引导 Agent 理解实际消费项目的产品知识结构。它是 MAEF 侧验证摘要，不是 UIM 的产品知识、批准基线、正式任务或验收记录。UIM 本地 checkout 停在 `work` / `dbd0f3a`，比远程主线旧；验证通过 GitHub 只读接口读取指定主线文件，没有修改 UIM 文件或更新其 Git refs。

## 结果

**知识理解测试：PASS WITH BLOCKERS。** 独立 Agent 在未读取本记录作者结论及既有答题报告前，按 UIM `engineering/knowledge/INDEPENDENT_KNOWLEDGE_TEST.md` 独立回答十题，再与现有 `engineering/reports/product-knowledge/INDEPENDENT_REVIEW.md` 对照。主要事实一致，未发现阻断性误读。既有 UIM 独立报告也记录了前次复核通过。剩余阻塞是 UIM 自身规范来源和 M0/M1 门禁，不是 MAEF 能代替处理的知识推理问题。

| 检查点 | 独立验证结论 | 主要来源（UIM `main`） |
|---|---|---|
| 产品目标与确认边界 | D1–D9 是方向性确认，不等于完整 SPEC、REQ 或量化验收批准。 | `PRODUCT_VISION.md`；`engineering/knowledge/history/UIM-historical-decisions-and-user-confirmations.md`；`engineering/source_manifest.yaml` |
| 已有能力与实现状态 | S1–S4 代码/测试是分层实验；不能当作稳定产品 API 或正式验收。100 个 Mesh 节点不等于 100 个真实 Core 实例。 | `PRODUCT_CAPABILITIES.md`；`PRODUCT_SCOPE.md`；`PROJECT_STATUS.md` |
| 产品缺口 | 温度 Provider 有 S1 实验；GPS 自动发现有方向来源但没有产品 API。不能将其升级成正式需求。 | `PRODUCT_VISION.md`；`PRODUCT_CAPABILITIES.md`；`registry/requirements.yaml`；`experiments/mvp-s1/` |
| 候选需求推理 | 断网无人机仅可形成受身份、只读副作用、能源预算、网络分区和 UNKNOWN 结果限制的候选；不能推出真实飞控操作。 | `engineering/knowledge/REASONING_RULES.md`；`DOMAIN_MODEL.md`；`TEST_AND_ACCEPTANCE.md` |
| 架构、接口和状态 | Device Instance 隔离、Provider 发现、资源和能耗权威等方向可识别；详细字段/状态机仍是候选，开放的事件排序、时间域和接口语义不能自行裁决。 | `engineering/knowledge/DOMAIN_MODEL.md`；`engineering/CONTEXT_OPEN_ISSUES.md` |
| 测试与正式验收 | 80 个 REQ/TC 仍是 proposed 或不可执行候选；实验 CI 不能代替正式验收。消息超时不能推出远端已停止，应保留 UNKNOWN。 | `engineering/knowledge/TEST_AND_ACCEPTANCE.md`；`M0_AUDIT_REPORT.json`；`PRODUCT_ROADMAP.md` |
| 下一批工作 | 路线图建议先审议最小 Core 生命周期切片，但任务仍 CREATED/proposed 且 BLOCKED_PENDING_DEFINITION；当前没有 READY 产品批次。 | `PRODUCT_ROADMAP.md`；`engineering/tasks/M1/UIM-ENG-CORE-001.yaml`；`engineering/tasks/M0/UIM-ENG-GATE-M0.yaml` |
| MAEF / UIM 边界 | MAEF 只协助通用工程协调；UIM 项目规则、正式任务凭据、产品需求与验收权威仍由 UIM 自身系统管理。 | `AGENTS.md`；`engineering/project.yaml`；`engineering/maef_adapter.yaml` |
| 需求来源状态 | 新候选进入正式 registry 前需来源、推导、现有实现关系、接口/副作用/测试、依赖/验收和维护者批准；未确认项保持 OPEN。 | `engineering/knowledge/REASONING_RULES.md`；`engineering/knowledge/README.md` |

这次读取同时验证了不同组织方式：根目录产品 Markdown、`engineering/knowledge/` 导航和领域规则、YAML 配置/任务、CSV 追溯表、registry、C/C++ 实验代码及测试。无需按 MAEF 模板重排。UIM 已有能力地图、推理规则、候选 registry 和知识独立题，未重复创建候选需求或产品文档。

## MAEF 回归验证

- `tests/test_maef.py`、`tests/test_progress.py`、`tests/test_deployment.py`、`tests/test_skill_sync.py`：**102 passed，18 subtests passed**。覆盖项目初始化/不覆盖已有资料、知识 capture/approve/publish、有限上下文、恢复、部署与Skill同步兼容性。
- `python scripts/verify_skill_sync.py`：PASS；`git diff --check`：PASS。
- 首次 pytest 调用从环境中的可编辑安装误导入了另一个 MAEF worktree，产生 7 个环境不相关失败。复核 `maef.__file__` 后强制 `PYTHONPATH=src` 指向本分支重新运行，得到上述最终结果；另一个 worktree 未修改。

## 跨会话恢复现状

在本机旧 UIM checkout 上运行只读 `maef progress recover --project /workspace/uim --remote`：账本 revision 2 结构有效，但结果为 `NEEDS_REVALIDATION`，没有本地 READY 任务/测试，`ready_to_resume=false`，正式验收为 `UNKNOWN_NOT_INFERRED`。本地 `work` 分支无 upstream；缓存 `origin/main` 为 `fa3c403`，抓取记录已过期，不能代表当前远程。

显式远程查询发现 PR #27（产品知识体系）已合并；GitHub 当前 `main` 为 `b2dd37a`。这证明 MAEF 恢复入口会把实际 Git 状态、账本和 PR 线索分层呈现，但不会把旧本地工作区自动升级为最新代码、不会自动批准 UIM 任务，也不会宣告正式验收。PR #27 后的 UIM `PROJECT_STATUS.md` 和知识 README 仍把快照基线写为 `7fa561e`；与当前 `b2dd37a` 不一致，应由 UIM 后续按其现有状态维护流程复核。此次未修改该项目记录。

## 能力归属与限制

- **本次新增：Skill 提示词规则。** 指导 Agent 按需发现异构项目资料、分层理解、引用依据、区分事实/推断/候选/未知并避免重复建设；不是程序级强制行为。
- **已有确定性工具：**`context build` 仅读取固定入口和可选任务需求路径；`project init` 按需建立 MAEF 记录及捕获/会话目录；knowledge CLI 执行显式 capture → propose → approve → publish；`progress recover` 只读报告 Git/交接/PR 线索。它们都不构成通用产品知识爬虫或语义检索。
- **宿主能力：**Codex Agent 的文件读取/搜索和可选原生委派。是否真正按规则运行仍依宿主实际加载与会话验证。
- **Runtime 强制：**本次没有新增 Runtime 检查、自动批准或调度能力；消费项目正式门禁继续由消费项目执行。

## 局限

UIM 最新远程主线不可直接从本地旧 checkout 推断；这里通过 GitHub 只读文件读取验证。UIM 已有独立知识测验题与报告，本次重新独立作答用于评估 MAEF Skill 引导效果，不等于再次执行 UIM 产品测试、M0/M1 验收或开工审批。当前唯一明显待维护信息是 UIM 知识/状态快照仍指向 PR #26 的旧基线；由 UIM 项目自行处理。
