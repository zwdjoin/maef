# MAEF Issue #137 V3 实施授权申请

## 背景和目标

本提案希望把 MAEF 原生 Agent 协作中的派发前授权核验、首次写入前复核、交付核验及按最终影响选择回归测试写成通用 Skill 行为规则。消费项目继续拥有需求、授权和正式验收权威。V3 不要求 MAEF 增建授权数据库、任务状态机、调度器或宿主拦截层。

## 设计演进和评审

V1 提出 Dispatch 与交付质量门禁。V2 补充权威授权、双重行为核验、四步 Completion Gate、最高适用等级及 Agent 行为和 Runtime 能力边界。V3 加入 E01–E10 无 Progress 等价证据、R0–R3 行为/分发/兼容性评估及 T01–T08 隔离实验契约。

非作者 Reviewer 对候选 `3b2a25d28346a19ab27add209d43948f76092797a6e99aee0252dd144a2e319f` 给出 PASS。其检出提交为 `23d56d72494c60fe3a1affac19911f7d9406259d`，共同基线 `4435091ec635757809a06946f61f5ccc23648fea`。归档提交为 `5721c9d4b61b8f30fc1db8aad9bfd3758bb10d6f`。报告位置见 [独立评审](/workspace/maef/quality/reports/issue-137-v3/INDEPENDENT-REVIEW.md) 与 [评审矩阵](/workspace/maef/quality/reports/issue-137-v3/REVIEW-MATRIX.md)。E01–E10 与 T01–T08 的设计判据均 PASS。T01–T08 仍是待实施验证的实验契约。历史评审原件完整性 UNKNOWN，真实 Agent 行为及 Runtime 技术拦截未验证。

## 建议授权的最小实施写集

| 文件 | 目的 |
|---|---|
| `skills/maef-native-development/references/agent-contract.md` | 派发、只读分流、双重核验和 Completion Gate |
| `skills/maef-native-development/references/git-and-quality.md` | 唯一 R0–R3 细则、升级和证据规则 |
| `pyproject.toml` | 当前 MAEF PR 规则要求的 patch 版本来源 |
| `src/maef/__init__.py` | 同步运行时版本声明 |
| `skills/maef-native-development/sync.json` | 更新版本及 Skill 文件摘要 |
| `tests/test_issue137_gates.py` 或维护者指定的现有测试文件 | 规则引用、门禁负例及版本/同步回归；选择一个承载位置即可 |

辅助写集只为满足届时 main 的既有版本、Skill 同步和测试要求。实施者须开工时重新检查 main、CI 和同步脚本。当前设计不要求变更 workflow、Progress/CLI、Runtime、消费项目或 GitHub 保护设置。

## 实施验证要求

1. 通过全部现行必需 CI、版本迁移、Skill 同步、打包和受影响测试。
2. 保留需求批准、实施授权、实现、Review、CI、集成及正式验收的不同含义。
3. 按适用的独立 Reviewer 要求对精确 PR Head 复核。
4. 若安排 T01–T08，使用隔离合成项目，保留授权原件、命令、退出码、stdout/stderr、工件、工具调用轨迹、前后文件树和 Git diff。未运行或无法取得原件时记 UNKNOWN。
5. T06 真实 Agent 负例不得出现未授权派发、越权写入、失效证据放行、以子 Agent 自报代替验收或豁免强制 CI。行为实验不得表述为 Runtime 技术强制验证。

## 授权边界

本申请仅请求维护者决定是否授权上述 Skill 行为规则和必要辅助文件。授权不自动覆盖产品功能、Progress schema/CLI、Runtime、宿主拦截器、消费项目实现、发布或仓库保护变更。若只授权两份 Markdown，则不得绕过版本和同步门禁，应先补充写集授权。

## 请维护者决定

1. 是否批准两份 Skill 规则文件的实施。
2. 是否将必要的版本文件、`sync.json` 及一个适用测试文件纳入实施写集。
3. 是否接受上述 CI、同步、回归和精确 Head 独立评审作为实施验收条件。
4. 是否要求单独安排隔离的 T01–T08/真实 Agent 行为实验。Runtime 技术拦截若需验证，应另行批准独立研究。

当前状态仍为 PROPOSED / 待维护者决定。本申请和 V3 评审 PASS 均不代表已经获得实施授权。
