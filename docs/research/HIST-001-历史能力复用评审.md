# HIST-001 历史能力复用与迁移评审

状态：**PROPOSED / 待 ChatGPT 技术评审和授权批准**。日期：2026-11-28（Asia/Shanghai）。本轮评审交付完成，不表示迁移方案获批，也不表示两代框架达到生产准入。

## 结论

保留当前知识生命周期与消费项目隔离边界；有条件适配历史 P2.5 的领域校验、签名治理、执行控制面、质量门禁和桥接机制，按能力渐进迁移。历史 Skill 提供原生协作流程，不能替代数据库事务、认证或 CI。**不整体覆盖、不启动第二套 Agent 编排服务、不重写已有成熟能力。** 当前无证据支持 REWRITE；没有模块达到无条件 REUSE 标准。

完整比较在 `HIST-001-capability-matrix.yaml`：17 个能力，逐项给出当前/历史实现、完整度、契约/API/覆盖差异、缺陷、安全风险、成本、策略、验收、依赖和证据。ADAPT/MERGE/KEEP 是评审建议，不是实施授权。成本是相对复杂度，不是工期估算。

## 会话恢复与资产实证

- 初始分支 main、HEAD `14e5239dec0342e752e1aaddc84c33e204530828`、工作区干净；与用户已知基线差异为零。origin 为 `git@github.com:zwdjoin/maef.git`，远程 main 相同；v0.1.0 标签对象保持 `1d6d13535984d349ff35570cffe80c09e451d5f4`。
- 基线 MAEF Python CI 与 Docs CI 实际均 success，见 `quality/reports/HIST-001/baseline-ci.json`；不推断本评审分支云端状态。
- 本轮在 `review/hist-001-reuse-migration` 工作；没有已有未提交修改需要移置；不合并 main、不移动标签、不改运行源码或 UIM。

| 资产 | 位置与可证明版本/完整性 | 入口及限制 |
|---|---|---|
| 当前原型 | 本仓库，pyproject maef-core 0.1.0；上述 Git 基线 | src/maef/cli.py；标准库；.venv Python 3.11.17 |
| 历史实现 | /Users/zwd/Downloads/maef_core_p2_5；pyproject 0.2.5，无 .git | maef/cli.py、coordinator.py、store.py、governance.py、quality.py、session_bridge.py；依赖 PyYAML/jsonschema/referencing/cryptography；pytest 为 dev |
| 历史 wheel | /Users/zwd/Downloads/maef_core-0.2.5-py3-none-any.whl | ZIP 完整性通过，42 个 maef 文件与源码逐字节一致；SHA256 fb50e79d645de1234d979134993d260cca52d290abad85d95d9dd9c3da9bda9e |
| P1/P2 | P2.5 内含 ARCHITECTURE_P1/P2、test_core/test_p2、相应实现 | 本轮已验证的是 P2.5 快照内这些路径；没有独立 P1/P2 发布源码或 Git 祖先证据，不能称独立版本已验证 |
| 原生 Skill | /Users/zwd/Downloads/maef-codex-native-zh-v2.1，README 声明 v2.1 | skill/maef/SKILL.md、references、6 个角色 TOML、根配置与模板；本轮仅作为评审资产读取，未安装/激活 |

原文摘要清单：`asset-manifest.json`；wheel 对比：`asset-check.json`；函数/类位置：`source-index.json`。摘要证明本次可定位的字节，不证明可信发布者。包内 framework-build.json 的 commit/artifact_digest 明确标记 DEVELOPMENT FIXTURE；其 version=1.1.0 与包版本 0.2.5、契约 1.1、数据库 p2.0、桥接 p2.5 是不同且未统一的版本轴，禁止混用。

## 实际验证

历史源码先复制到 `/private/tmp/maef-hist-001/source`，使用独立 `/private/tmp/maef-hist-001/venv` 安装。原目录只读，未全局安装、未覆盖当前 .venv；执行前给 PATH 加入历史 venv/bin，使测试内 `python` 子进程解析到同一环境。

| 验证 | 实际结果 | 证明范围 |
|---|---|---|
| 当前 unittest discover | 15 passed，退出 0 | 当前原型基础回归 |
| 当前 scripts/verify_environment.py | PASS，退出 0 | 隔离配置、知识会话、SQLite、反馈 |
| 历史 test_core.py/test_p2.py/test_bridge.py | 49 passed，退出 0 | 离线/Fake/Mock/PatchRunner 夹具，不是真实 Codex 交付 |
| 历史 contracts pytest | 26 项通过，退出 0 | 契约参考实现与校验，不是真实项目迁移 |
| CodexCLIRunner.probe | codex-cli 0.166.0，flags_verified=true，sandbox_attested=false | 仅 --version/exec --help；未执行 codex exec 或模型任务 |
| Skill 配置与脚本 | 7 个 TOML 可解析，bash -n 退出 0 | 仅语法；真实角色注册、加载和权限未验证；未伪造质量指标 |
| 当前/历史独立探针 | 退出 0，复现下述缺陷 | **探针成功执行不等于安全门禁通过** |

全部命令、工作目录、退出码、stdout/stderr、依赖版本在 `validation.json`；安装记录在 `install.txt`。未运行真实 UIM 集成、跨机器桥接、真实 Codex Runner、权限攻击隔离或生产崩溃恢复。当前无法验证真实 P1 原库迁移，因为独立旧库样本及来源不足。

## 已确认缺陷与风险

| ID | 触发与代码 | 结果/影响 | 迁移前要求 |
|---|---|---|---|
| H-01 / Major | 历史 store.Store.transition 接受调用者提供 target/allowed/command；探针注册后直接 planned→completed | 无 Gate/签名亦完成，acceptance=None。要求调用者具备库调用/DB 权限，非远程未认证漏洞；说明专用 complete 校验不能构成整个 API 的不可绕过授权边界 | 保留专用签名流程，禁止通用 API 提升可信状态；界定受信服务/DB访问权限，添加负向测试 |
| C-01 / Major | 当前 tasks.transition RUNNING→VERIFYING | 无 fencing token 也成功，削弱专用 verify 的租约约束 | 明确可信操作方与所有活跃状态转换的租约规则，再修复并回归 |
| C-02 / Major | 当前 VERIFYING 租约过期后 recover | 拒绝恢复，可能停滞 | 设计失效 attempt 与待复核恢复，不自动 DONE |
| C-03 / Major | inbox 有真实未索引文件后 knowledge.reconcile | 返回 ok=true；文件尚存但恢复会漏检 | 先增加只读全量对账报告，再批准修复策略，禁止自动删孤立文件 |
| H-03 / Major | 历史 framework-build.json 为开发夹具 | 锁匹配不是可信发布来源 | 建真实来源清单、可复现构建/摘要及授权发布流程 |
| H-04 / 待验证风险 | P1迁移测试由P2库改schema_version模拟；构造器执行DDL后才检查版本 | 不能证明真实P1完整迁移；禁止对未知库试开；无真实源库故不能作全量结论 | 只读预检 + 新库迁移 + WAL一致备份 + 全表对账/回滚 |

H-02 探针允许任意 actor 文本，是 SessionBridge 的非可信元数据设计边界，本身不作为身份认证漏洞。Skill 提示词和 worktree 也都不是安全沙盒。QualityGate 已绑定候选/测试命令/摘要/集成提交且有负向测试，但仍为本地执行与局部变更集合校验，需要补全源/测试树和独立环境证明；不因49项通过宣布完整安全。

## 架构冲突与推荐路径

1. 两代同名 maef Python 包和 CLI 安装不能并存为同一解释器的同一命令；保持隔离，先引入受控适配层。
2. 当前任务与历史执行身份/状态/版本不同，旧 DONE 只导入为“报告完成、待复核”，不直接变 completed；revision 与 version 不作机械 +1。
3. 两代 events/outbox 表列与副作用语义不同，禁止连接同一路径执行 CREATE IF NOT EXISTS；迁移到新库并保留来源ID。
4. 当前知识正文生命周期与历史会话消息是互补关系：消息进入候选知识需显式来源；桥接不能自动批准或发布。
5. Git 负责不可变需求/决策/定义/证据；SQLite 负责运行状态、attempt/lease/event/outbox 与可重建索引；派生 Markdown 不授权状态变化。
6. 原生子 Agent 负责宿主内委派；历史 Runner 仅保留有界执行适配职责。二者不得双重领取同一任务、嵌套启动委派循环或互相自证权限。

迁移阶段、数据对账和回滚设计见 `../architecture/历史框架迁移设计.md`。十项 ADR 在 `../decisions/ADR-HIST-001-*.md`，全部 PROPOSED。未新增或修改冻结契约、未实施数据库迁移。

## 待决与最小下一步

请 ChatGPT 评审后由用户/授权流程决定：Git/SQLite 权威边界、知识与桥接分层、执行状态映射、外部签名信任根、质量证据绑定、原生委派/Runner 边界、恢复与副作用政策、项目隔离、无损迁移、UIM 兼容升级。逐项批准，不把本评审视为整体架构授权。

最小可实施任务为 P0-01：仅补充当前 knowledge.reconcile 的只读一致性检测及负向测试，不写修复数据、不升级数据库、不触达 UIM。先确认 REQ-HIST-P0-01 的具体检测契约；验收为能报告孤立、缺失和已变更记录，保留所有原文件，现有测试保持通过。余下候选需求与依赖见 `management/tasks/HIST-001-P0-P3候选计划.md`。
