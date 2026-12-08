# D1-A / D1-B 知识记录契约与显式捕获实施记录

> 状态快照：2026-12-08 15:04（Asia/Shanghai）。下述评审和 CI 结论均绑定各自列出的精确 Head；报告-only 更新后的当前 Head 状态另行注明。

## 范围与基线

- 基线：MAEF `main` `774ec5aa159e67860b48537a32b1be681b158814`，版本 0.3.20。
- 工作分支：`feature/d1-knowledge-contract-capture`。
- 本批：D1-A 知识记录契约、D1-B 显式讨论捕获及 Skill 工作流。
- D1-C 仅核对当前 GitHub 工具能力；未对远端进行写入。
- GitHub Issue #75 经实时查询仍为 OPEN / `status:proposed`；本批未更新 Issue。
- 未实施 D2、D3、自动监听、后台同步、自动批准、自动合并或消费项目修改。

## 实际改动

1. 为现有 `knowledge` SQLite 表增加可选 `topic_id`、`title`、`relations_json` 列和主题索引。旧行只增加空字段，不推测主题或关系。
2. 新捕获文件使用版本 2 可移植元数据头：不可变的捕获状态、当前生命周期状态、否决/批准依据、冲突关联、来源、主题、关系、正文 SHA256 和捕获时间；旧文件头仍可读取，正文摘要仍只计算正文。
3. 同一主题的不同捕获按时间追加并可查询。关系由调用者显式提供，支持 requirement、decision、issue、document 和 knowledge 引用；不会推断新旧主题关系。
4. 重复检测在现有 SQLite `BEGIN IMMEDIATE` 事务中完成，按相同正文摘要与来源引用拒绝重复；并发本地写入不会各自产生一条重复记录。数据库事务失败留下的捕获文件保留为可核对证据，不自动删除或注册。
5. 来源引用为 `UNKNOWN` 时记录保持只读未知状态。否决和冲突需要显式主体及依据；当前生命周期快照写回同一 Git 跟踪的捕获文件头，冲突双方各保存对方 ID，正文和正文摘要不变。冲突只允许标记同一主题的两条未批准记录；不会自动判定语义冲突，也不能把拒绝/冲突内容重新批准。
6. 带主题知识发布后，正式文档保留同一元数据头；未提供主题元数据的历史发布格式保持兼容。发布仍要求原有明确批准，且不覆盖目标内容。
7. CLI 增加主题查询、来源/主题元数据、显式关系、否决及冲突入口；Skill 说明只有用户明确要求保存时才捕获，并区分本地捕获、批准、正式文档写入、远程 GitHub PR 和产品验收。

## 状态与来源边界

沿用现有 `CAPTURED → PROPOSED → APPROVED → PUBLISHED` 生命周期，补充 `UNKNOWN`、`REJECTED`、`CONFLICT` 的显式处理。文件头同时区分不可变捕获状态与当前生命周期状态；拒绝/冲突主体、依据和关联因此可以随知识文件提交到 GitHub。`knowledge reconcile` 会把版本 2 的完整状态头（含来源、关系、目标、主体、依据、关联 ID）与 SQLite 当前记录比较，并核验所有状态下的正文 SHA256；发现差异就保留双方、报告问题并跳过该记录的自动发布/状态恢复。旧版本头仍按其可验证字段兼容读取。GitHub 写入需要独立的 Git 提交/推送或远程工具操作；本地捕获不代表已同步。来源和批准证据用于追溯，不认证账号身份或实施授权。CI、需求批准、实施授权和正式验收保持各自独立。

## D1-C：GitHub Draft PR 能力核对

| 能力 | 结果 |
| --- | --- |
| 读取仓库文件 | 已实际只读调用 GitHub 文件读取工具，成功读取 MAEF 仓库文件。 |
| 创建分支、创建/更新文件、创建 Draft PR | 当前集成工具声明提供对应操作入口；本轮没有安全的、明确授权的临时测试仓库，故未实际写入验证。 |
| 读取 PR Head 与识别 PR 状态 | 当前工具声明提供 PR 读取能力；本轮未创建测试 PR，故未端到端验证 Head 变化或关闭/合并识别。 |
| 权限不足、网络故障、并发更新/Head 变化处理 | 未实际故障注入或写入验证，结果未知。 |

因此 D1-C 不是通过状态。工具声明能力不代表该账号对任意仓库有写权限，也不能证明当前宿主具备条件更新或防覆盖保障。没有对 MAEF main 或其他仓库进行测试写入。

## 验证

在 Python 3.12.14 环境执行：

- `PYTHONPATH=src python -m pytest -q tests/test_maef.py`：59 passed，4 subtests passed（事件 JSON 结构校验后）。
- `PYTHONPATH=src python -m pytest -q tests`：377 passed，66 subtests passed（事件 JSON 结构校验后）。
- `PYTHONPATH=src python -m pytest -q tests/test_skill_sync.py`：25 passed，7 subtests passed。
- `python scripts/verify_skill_sync.py`：PASS，Skill 同步记录与实际文件一致。
- `python scripts/verify_environment.py`：PASS；工具自身提示没有正式 JSON Schema validator，也未验证消费项目或真实 Runner。
- `python tools/history/verify.py`：PASS_ORIGINALS_AND_BOUNDARIES。
- Ruff：`src/maef/knowledge.py` 通过；本次知识模块修复使用该范围的定向检查。
- `git diff --check`：通过。
- 新增/修改的 Markdown 相对链接检查：前一版本 17 个 Markdown 文件无断链；最终报告更新后的链接检查待复核。
- MAEF 版本入口为 `0.3.21`；版本门禁已针对当前实现分支验证为 `0.3.20 → 0.3.21`，PATCH 递增一次。

本机没有 Python 3.11；Python 3.13 可执行文件缺少 pip/venv，因此未在本机完成 3.11/3.13 安装矩阵。独立评审发现状态/否决/冲突仅保存在被忽略的 SQLite 事件中的阻断缺口，已改为可提交文件头快照并增加不一致只报告、不自动覆盖的检查；修复后的专项与完整测试通过，最终评审和修复提交 CI 仍待完成。

## 评审与集成状态

- 独立评审：首轮发现“否决/冲突依据只在本地”；后续评审发现完整快照未校验全部元数据、损坏 JSON/错误事件结构可能导致恢复崩溃。已补可移植完整快照校验、正文摘要检查及事件 JSON 语法/结构错误回归测试。代码评审通过，绑定实现 Head `09e3c27cb1104e3a51761afc95b43991fbf60fcd`；Reviewer 确认随后仅有本报告文档修改，未改动实现/测试。报告-only 后的当前 PR Head 整体门禁仍待新 Head CI 完成。
- PR #105：OPEN / Draft；截至本报告快照的当前 Head 为 `ba5b3c6767c0f9f3f1bb3b1dafe1983bb9e4dbc3`。
- 远程 CI：对实现 Head `09e3c27`，独立 Reviewer 当时记录 base 3.11/3.12/3.13、document-contract 均通过，但 contracts 检查仍 pending。报告-only Head `ba5b3c6767c0f9f3f1bb3b1dafe1983bb9e4dbc3` 的必需检查截至 2026-12-08 15:04 已全部通过：document-contract、base 与 contracts 的 Python 3.11/3.12/3.13。
- 合并：未授权且未执行。
- Issue #75：保持 OPEN / `status:proposed`。

## 后续建议

PR #105 保持 Draft 且不合并。若本报告本身再次发生修改，必须对新 Head 重新执行文档检查、CI 和独立复评。若后续需要验证 GitHub 写入能力，应先提供明确授权的隔离测试仓库，并验证工具真实返回的 PR Head 与错误行为。D2/D3 另行授权前不启动。
