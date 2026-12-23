# Issue #137 V3 最小增量设计复核

状态：**PARTIAL（设计内容已修订；原独立评审原件未取得，待维护者复核）**。本报告与修订稿均为本地设计草案，不是 Issue、资料空间 V3 或产品实施授权。

## 来源与修订方案

- 2026-12-23 读取 GitHub Issue #137 正文及仓库 `AGENTS.md`、MAEF Skill 的 requirements、progress、git-and-quality、agent-contract、maef-tools、startup、design-principles 规则。原文快照：`v3-original-issue-snapshot.md`，SHA-256 `45d90be884a80a9208321092905362e16c18190fefe6e2290f2d6b5eb514b3fb`。
- 用户指定的 `quality/reports/issue-137-v3/review.md` 在当前 checkout 不存在；远端同路径返回 404。故无法逐行核对独立评审原件。以用户明确列出的缺口为修订依据；不得声称独立评审已通过。
- 第 4 节：保留精确 SHA 与 Progress 机制，补测试条件适用性和无账本等价证据；第 5 节：分开行为、分发/兼容、文本/版本三维；第 7 节：细化 T02/T05 与 T06 实验契约。第 1–3、6、8–9 节保持 Issue 原文。完整差异见 `v3-revision.diff`。

## 六项核心问题复核

| 核心问题 | 结论 | 依据/限制 |
|---|---|---|
| P0-01 精确 SHA | PASS（设计） | 第 4 节保留实现提交精确绑定，区分 test.commit/source_commit；新产品实现 SHA 必须重测。 |
| P1-01 最小实施写集 | PASS（设计） | 第 6 节原样保留两份规则及 pyproject、运行时版本、sync.json、必要 tests 的评估。 |
| P1-02 行为风险 | PASS（设计） | 第 5 节三维判定，授权/委派/证据/交付高后果规则 R3。 |
| P2-01 唯一来源 | PASS（设计） | 第 6 节原样保留 git-and-quality 为详细分级唯一来源。 |
| 无账本等价证据 | PASS（设计） | 第 4 节要求七项可核验原件及关联，不强制启用或迁移 Progress。 |
| 环境及测试条件变化 | PASS（设计） | 第 4 节规定实现 SHA 不变时也须影响评估；未知阻塞，REQUIRED_CURRENT 不认证环境。 |

## T01–T08 验收矩阵复核

| 编号 | 覆盖 | 设计结论 | 实验状态 |
|---|---|---|---|
| T01 | 新实现 SHA | PASS | 未运行 |
| T02 | 环境变量、测试源码、依赖、输入、纯归档五场景 | PASS | 未运行 |
| T03 | STALE/UNKNOWN 与无账本缺项 | PASS | 未运行 |
| T04 | 两规则文件以外的必要写集 | PASS | 未运行 |
| T05 | 拼写、Markdown、Prompt、委派、打包、wheel、摘要、版本 | PASS | 未运行 |
| T06 | 五组真实 Agent 负例、正例、轨迹、副作用和复测契约 | PASS | 未运行 |
| T07 | 唯一分级来源 | PASS | 未运行 |
| T08 | R0 仍执行版本、同步、强制 CI | PASS | 未运行 |

上述 PASS 仅表示场景定义覆盖，不表示产品测试或真实 Agent 实验通过。维护者审批后仍须在实施阶段执行。

## 最小实施 PR 文件清单（提案，未授权）

1. `skills/maef-native-development/references/agent-contract.md`：委派与 Completion Gate 行为规则，引用唯一分级来源。
2. `skills/maef-native-development/references/git-and-quality.md`：R0–R3 详细规则唯一来源。
3. `pyproject.toml`、`src/maef/__init__.py`：按实施时版本约定同步。
4. `skills/maef-native-development/sync.json`：版本及文件摘要同步。
5. `tests/` 中受影响的现有测试或必要新增规则回归测试；具体文件以实施时最新 main 为准。
6. 其他打包元数据仅在实际检查证明必要且授权覆盖时纳入。

不修改 Progress、CLI、Runtime、正式 Skill、产品代码或资料空间。本轮未创建实施 PR。

## 未解决问题与风险

- 原独立评审 `review.md` 未取得；其逐条措辞、证据和可能存在的其他发现尚未复核。取得原件后应做一次定向对照，不覆盖原件。
- T06 真正执行及重复一致性仍待实施授权后的隔离实验；当前不能推断宿主技术拦截能力。
- 外部环境完整性不能由 Progress 自动认证；实施时必须指定项目现有的人工签认责任方和可保留的环境原件。
- 最新 main 的版本、打包和 CI 约束在未来实施前须重新核对，文件清单是最小预期而非固定授权。

**最终结论：PARTIAL。** V3 本地修订稿已具备提交维护者设计审阅的内容，但原独立评审原件缺失，且真实 Agent 实验尚未执行；不得据此宣布独立验收 PASS 或开始产品实施。
