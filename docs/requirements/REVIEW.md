# 需求管理轻量实现独立评审

日期：2026-12-04
评审对象：`src/maef/requirements.py`、`src/maef/cli.py`、`src/maef/progress.py`及对应测试/规则。

## 结论

建议接受本批范围，附带已识别限制：该命令是Markdown记录格式与证据字段存在性检查，不是证据真实性或内容关联校验，更不是正式产品验收。命令输出明确将`product_acceptance`置为`NOT_ASSESSED`。

## 检查边界

- 格式校验：检查可识别标题、编号重复、状态字段及声明的状态名。
- 证据关联检查：当前仅检查升级状态要求的批准/实现/验收引用字段是否非空；**不解析路径/提交/哈希、不确认引用目标存在或与该需求相关**。
- 正式验收：不执行测试、不判定验收条件、不认证身份或批准。VERIFIED字段齐备至多表示记录结构完整；结果总包含`product_acceptance=NOT_ASSESSED`，退出0仅为结构VALID。
- 项目状态兼容：支持显式声明“状态映射”的本地状态词；不推断其语义，不改项目权威状态。
- 隔离与只读：路径参数指向调用者所选的单文件；工具只读该文件，不初始化项目、不创建数据库或写文件。两个仓库可各用自己的路径/编号/状态。本批未把MAEF REQ-001写入Skill资源正文或默认部署模板。

## 验证

- 独立评审发现并修正：旧措辞容易让人将“字段存在”理解为证据已关联。实现docstring、输出notice、每条记录的`product_acceptance`及本评审现明确上述边界。
- 需求工具回归：重复ID、缺失批准/实现/验收字段、自定义状态映射、两个独立注册表、CLI实际输出均有测试。
- Worktree探测用例：本分支与干净基线`5932470082fd395af48663df60e404d5f34b0bf4`分别运行均失败，结果均为`StopIteration`；准确表述是测试断言未按原始路径字符串找到条目，并不能据此断言恢复命令未发现链接worktree。原始命令输出分别保存在同目录`worktree-current.txt`和`worktree-baseline.txt`。本轮`progress.py`只改check返回字段，不涉及`_worktrees`；保留为基线失败，不是本轮回归，尚待定位。
- Wheel：`maef_core-0.1.0-py3-none-any.whl`源码外安装，包内Skill同步清单核验PASS；安装后`maef --version`为0.1.0，CLI help及`requirement check`可执行。wheel SHA与构建记录见`wheel-verification.json`。
- 全量测试实测228 passed、38 subtests、1 failed（上述基线失败）；不能标为全量通过。排除该单一已证实基线失败后MAEF/进度测试64 passed、10 subtests。

## 风险与后续

校验器没有通用的证据路径/提交语义，因为项目需求格式各异；不应据此自动升级状态。若未来具体项目需要机器检查引用，应在该项目格式和明确授权下扩展适配，不建立第二套需求数据库或状态引擎。当前没有阻断本批新增需求记录及轻量规则使用的实现缺陷；全量测试仍有已知基线失败，持续保留并单独跟踪。

## 后续独立会话恢复与 FA-T06 证据复核（2026-12-04）

- 用户报告：独立 ChatGPT 新会话以 main `9a206b50cb9fb9a5d27dddc57a9d092b59c77494` 为基线，通过 GitHub 读取规则、愿景、架构、需求、项目状态、交接、PR、CI 和验证证据，成功恢复产品规划上下文且无需全量源码审计。仅此子范围记为用户报告通过，详细记录见 `quality/reports/requirement-management-20261204/new-session-product-context-recovery.md`。本评审没有原始会话导出，故不声称独立复现了宿主操作。
- 类型边界：产品知识恢复有上述报告；工程执行恢复（工作区/分支/提交/worktree/任务下一步）未由该实验验证；验收决策恢复（需求批准、实施授权及正式验收主体/证据）也未验证。REQ-001 整体仍为 `PROPOSED`，消费项目验收未发生。
- FA-T06 旧探针：main `9a206b50cb9fb9a5d27dddc57a9d092b59c77494` 实际运行 `PYTHONPATH=src python3.11 -m pytest -q tests/test_progress.py::ProgressTests::test_worktree_ahead_of_remote_is_reported_without_switching`，退出码 1，`StopIteration`，完整输出见 `worktree-main-9a206b5.txt`。独立临时 Git 复现见 `worktree-main-9a206b5-path-normalization.txt`：测试中的路径为 `/var/folders/.../linked worktree`，`_worktrees()` 返回规范化路径 `/private/var/folders/.../linked worktree`；恢复结果包含 `feature/worktree` 且分支 `ahead_of_cached_upstream=1`、`sync_state=AHEAD_OF_CACHED_UPSTREAM`。调用前后主/链接 worktree 的 HEAD、当前分支及 porcelain 工作区状态一致。
- 当前证据更支持“测试路径比较没有规范化”而非“恢复逻辑漏报”，但 FA-T06 仍是未修复的测试失败。未修改运行时代码；最小候选修复是只调整测试比较双方为 `Path.resolve()` 后再比，并保留准确输出。只有在相同夹具上重现报告数据缺失时，才扩大到 `progress.py`。
- FA-T06 可作为下一次真实需求闭环候选：读取既有 REQ-001/FA-T06、确认授权范围、拆解工作、实施最小修复、定向测试及相关回归、独立评审/PR集成后回写已有需求与交接证据。此记录不创建新任务、不改变候选任务状态，也不授权修复。
