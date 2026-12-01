# MAEF — Multi-Agent Engineering Framework

原生协作可用`maef progress init/record/check/recover`保存需求变更、任务、测试、实现提交和可恢复检查点。它是项目自有的轻量记录，不建立SQLite或后台调度；见[进度关联约定](docs/contracts/PROJECT_PROGRESS.md)。

## 原生Codex协作与随版Skill

MAEF保留现有CLI、部署/恢复、范围检查、参考契约、知识/任务状态和历史资产，同时提供维护技能`skills/maef-native-development/SKILL.md`，支持开发前建立规则、原生多Agent协作及经验反馈。Skill随安装包交付；代码与Skill的同步策略及使用边界见[同步维护约定](docs/contracts/SKILL_SYNC.md)。不会自动安装全局Codex技能或改变现有项目配置。

面向 ChatGPT + Codex + Git 的工程知识连续性和研发执行治理框架。**本仓库为可运行的 Core v0.1.0 初始实现，不代表完整生产级 MAEF 已完成，也不代表 UIM M0 通过验收。**

研发策略以可运行、可测试、可验证的产品功能为先，采用小步增量开发；工程流程和工具只解决当前阶段真实需要，MAEF 后续改进由实际项目问题驱动。按风险执行必要验证，并遵守消费项目现有权限和质量门禁。用户沟通默认使用清晰中文、先给结论，详细执行记录复用项目已有位置。

## 核心定位

1. **知识连续性**：聊天中的重要结论先捕获，再提出、批准、发布；不将聊天记忆作为正式基线。
2. **工程治理**：项目资料、静态任务定义、框架执行状态、技术验证与正式批准相互区分。
3. **可靠执行状态**：SQLite 事务、乐观 revision、租约、fencing token、事件和本地 Outbox。
4. **双仓库反馈**：UIM 项目记录真实问题，MAEF 依据证据接收反馈并版本升级。
5. **原生 Agent 优先**：角色策略适配 Codex 原生子 Agent；此版本不会自行调用大模型或伪装已启动多 Agent。

## 安装和运行

要求 Python 3.11+，建议使用虚拟环境：

```bash
python3.11 -m venv .venv
source .venv/bin/activate
pip install -e .
python -m unittest discover -s tests -v
maef --help
```

**先检查 UIM，不修改 UIM：**

```bash
maef project audit --path /Users/zwd/work/project/uim
maef project integrate --path /Users/zwd/work/project/uim \
  --framework-repo /Users/zwd/work/project/maef
```

**确认仓库和工程差异之后再应用候选集成：**

```bash
maef project init --path /Users/zwd/work/project/uim --name uim --mode strict
maef project integrate --path /Users/zwd/work/project/uim \
  --framework-repo /Users/zwd/work/project/maef --apply
```

`--apply` 仅创建 `.maef/` 的候选集成文件，不改写 `engineering/framework.lock.yaml`、`engineering/maef_adapter.yaml`、正式 SPEC、任务或 M0 状态。若有同名文件则拒绝覆盖，需人工审核合并。此版本 UIM 适配仍未通过正式兼容性和产品验收。

## 捕获 ChatGPT 知识

先在 ChatGPT 中生成本次会话知识增量，并由用户/授权工具保存为 Markdown，再执行：

```bash
maef session archive --project ../uim --source chatgpt \
  --source-ref "ChatGPT-Session-2026-11-28" --input /path/to/session.md

maef knowledge capture --project ../uim --category architecture \
  --source chatgpt --source-ref "chat-ref-001" --input /path/to/architecture.md

maef knowledge propose --project ../uim --id KNOW-XXXX --target docs/architecture/ARCH-001.md
maef knowledge approve --project ../uim --id KNOW-XXXX \
  --actor "user" --evidence "明确批准消息/评审记录链接"
maef knowledge publish --project ../uim --id KNOW-XXXX
maef knowledge reconcile --project ../uim
```

`KNOW-XXXX` 替换成 capture 输出的真实 ID。批准必须建立在用户确实完成批准的前提下，不得代填。ChatGPT 的普通聊天不会被后台自动读取，需主动提供输入或明确授权的文件接口。

## 任务状态（示例，严禁直接把现有 UIM 候选任务视为 READY）

```bash
maef task create --project ../uim --id DEMO-001 --title "演示任务"
maef task transition --project ../uim --id DEMO-001 --to READY --expected-revision 0 --reason "已审阅任务定义"
maef task lease --project ../uim --id DEMO-001 --owner codex --ttl 600
# 使用返回的 fencing_token 在 start / verify / finish 命令中传入
```

- 状态数据库保存在 `.maef/runtime/`，由内部 `.gitignore` 排除，不能把活动 SQLite 文件同步到 Git。
- 任务最终完成必须附带项目内非空的真实证据文件；当前版本只检查存在性和非空，独立验收引擎/证据真实性校验仍待实现。
- `approval_policy=never` 是 Codex 命令执行权限，不等于 UIM 工程设计审批。

## UIM → MAEF 反馈

```bash
maef feedback capture --project ../uim --kind compatibility \
  --summary "MAEF 与 UIM 任务范围不匹配" --evidence "M0_AUDIT_REPORT.md#M0-A06"
maef feedback import --project ../uim --framework-repo . --id FB-XXXX
```

反馈需通过 MAEF 项目的需求评审、测试、发布和 UIM 兼容性验证后才能应用。

## 当前已实现与待完成

**已实现并提供测试：** CLI、只读审计、无覆盖的候选集成、知识捕获/去重/提案/审批/发布、摘要上下文、任务状态转换、SQLite revision/lease/fencing、事务内事件与 Outbox、反馈导入、基本 CI。

**尚未完成：** Codex 原生子 Agent 端到端对接、真实 Codex Runner 兼容测试、Git/SQLite 双系统一致性和修复对账、崩溃恢复端到端、身份认证/审批签名、授权隔离、自动 CI Gate、完整需求追溯、UIM 旧 Schema/Adapter 兼容、远程通知与任务自动调度。

详见 `docs/roadmap/RELEASE_PLAN.md`、`docs/architecture/ARCHITECTURE.md` 和 `docs/contracts/CONTRACTS.md`。

**为已有 UIM 创建缺失的分类目录（只创建，不移动文件）：**

```bash
maef project scaffold --path /Users/zwd/work/project/uim
maef project scaffold --path /Users/zwd/work/project/uim --apply
```

运行前先审查 `scaffold` 输出的缺失目录；对已有文档绝不重命名或覆盖。

## 正式接管与后续协作

2026-11-28 接管结果及功能状态见 `docs/verification/TAKEOVER_2026-11-28.md`；执行证据见 `quality/reports/takeover-2026-11-28/commands.json`。协作与管理入口为 `management/README.md`，恢复从根目录四个交接文件开始。后续候选任务见 `management/tasks/TAKEOVER_AND_BACKLOG.md`；实施前先核对历史资产，避免重复开发。

## 历史实现恢复（第一批 PR）

完整历史源码、契约、配置、测试与运维文档现保存在 `historical/originals/`，来源/摘要在 `historical/manifest.json`。它们与当前运行核心分离，不自动生效；当前CLI仍为Core0.1.0。参见 `historical/README.md`、`docs/restoration/BATCH1.md` 和30类 `docs/restoration/batch1-capabilities.yaml`。历史测试由显式隔离工具运行，默认pytest只收集当前tests。

## 只读任务范围检查（第二批）

```bash
maef project scope-audit --path '/absolute/project with spaces' \
  --base BASE --head HEAD --task-id TASK-001
```

从 base 的任务 blob 读取范围，检查 merge-base 到 head 的已提交路径，输出 JSON，退出码 PASS=0/BLOCK=1/ERROR=2。不初始化项目或数据库，不执行项目命令；PASS 不代表基线可信、人审、测试或业务验收。完整语义、错误模型和验收见 [SCOPE_AUDIT](docs/contracts/SCOPE_AUDIT.md)，来源/验证设施调整见 [BATCH2](docs/restoration/BATCH2.md)。

## 只读参考契约校验（H2-C01）

```bash
python -m pip install -e '.[contracts]'
maef contract validate --path '/absolute/project' --schema-version 1.1
```

复用历史22个参考Schema和原摘要/引用规则，JSON PASS=0/FAIL=1/ERROR=2。仅显式只读扫描，不初始化项目/数据库，不验证身份、签名或业务批准。基础安装不加载可选依赖；输入预算、重复键/合并键/链接策略与验收见 [参考契约校验](docs/contracts/CONTRACT_VALIDATION.md)。

## 项目资料部署、升级与跨会话交接（M1）

部署命令默认只输出不落盘的计划；确认计划后显式保存并应用。只提供单 Agent 资料回退，或一个 Codex 协作角色模板；后者状态保持 `CONFIGURED_NOT_HOST_VERIFIED`，不能据静态 TOML 解析宣称宿主已经加载。

```bash
maef project deploy --path '/tmp/maef demo project' --profile single-agent > /tmp/maef-plan.json
maef project deploy --path '/tmp/maef demo project' --apply --plan-file /tmp/maef-plan.json
maef project deployment-audit --path '/tmp/maef demo project'
maef project upgrade --path '/tmp/maef demo project' > /tmp/maef-upgrade-plan.json
maef project recover --path '/tmp/maef demo project' --operation OPERATION_ID --action resume
maef project deployment-clean --path '/tmp/maef demo project' --operation OPERATION_ID
maef project handover --path '/tmp/maef demo project' --create \
  --progress '当前进度' --evidence '实际验证命令及结果' --next '下一步'
maef project handover --path '/tmp/maef demo project' --recover
```

升级只改锁清单中的模板；初始化后 `AGENTS.md`、状态、工作日志和交接记录归项目维护，不会被升级重置。恢复按每个路径的旧/新/外部状态决定继续或回滚；检测到外部改动即停止。该机制不是多文件原子事务，恢复资料默认保留，清理需显式 `maef project deployment-clean`。完整契约和限制见 [项目部署契约](docs/contracts/PROJECT_DEPLOYMENT.md)，历史来源和摘要见 [M1 来源映射](docs/restoration/M1-source-map.json)。

已有项目可显式选择 `--profile project-sidecar`。它只管理 `.maef` 下独立资料，不写根 `AGENTS.md` 或 `.codex/config.toml`；这些及显式项目入口仅按 project-owned 引用记摘要。既有 `.maef` 同名冲突仍停止，不自动采纳。此 profile 不修改宿主入口，也不证明协作资料被宿主加载。

## 全量能力审计入口（2026-11-30）

当前能力与候选路线见[全量审计](docs/research/FULL-AUDIT-20261130.md)；统一矩阵沿用docs/restoration/CAPABILITY_STATUS_AFTER_PR3.yaml的full_audit_20261130增量。它是基线取证和待评审规划，不是新能力或ADR批准。

## 当前试用入口（2026-12-01）

当前采用实际项目应用优先策略。UIM可固定使用db21bb9（maef-core 0.1.0），无需等待框架全能力；最小流程及已知限制见[UIM MVP使用](docs/workflows/UIM_MVP_USAGE.md)。历史计划保留，不自动继续扩展。
