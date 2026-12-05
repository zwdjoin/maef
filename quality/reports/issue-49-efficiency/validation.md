# Issue #49：提交、评审与 CI 效率验证

## 范围与基线

- 本轮只处理 MAEF 通用研发流程效率，不触及 IMU 仓库或正式项目账本。
- 输入基线：PR #51—#53 的交付统计为 3 个 PR、4 次独立评审、18 次工作流运行、63 项必需检查、约 65 分钟证据跨度、0 次额外用户介入；Token 使用量未知。来源为用户本轮给出的 PR 实际统计。
- PR 实际记录复核：#51、#52、#53 均已合并到 main；每个 PR 的检查汇总都能看到相同工作流对同一变更分别由 `push` 与 `pull_request` 触发的重复 job。`main` 分支保护当前要求 `base (3.11)`、`base (3.12)`、`base (3.13)`、`contracts (3.11)`、`contracts (3.12)`、`contracts (3.13)`、`document-contract` 七项状态。
- Issue #46、#48 当前均为 CLOSED；本轮仅复用其已合并成果，不重新实施。

## 历史进度账本：只读诊断

检查对象为 MAEF `main` `6b4f7ce833e6b0544328530b6c6883592bd2f333`、`.maef/progress.json` revision 11；正式账本未被写入。

| 对象 | 本地状态 | 解释 |
|---|---|---|
| `6cb4144dbec6d1731aa9ae7c920e53c8cf7c4e41` | 存在，main 祖先 | 历史提交可直接检查 |
| `b95ce195d727c62048911727793842c11ea127fd` | 存在，main 祖先 | 历史提交可直接检查 |
| `865e79a51522a69b976938bd199e9157a1c3b56b` | 当前克隆缺少 | 远端存在、main 外分支历史中的对象；隔离精确获取后可读 |
| `928af9e0d602a676e9144b2241a1127ca0ca9d57` | 当前克隆缺少 | 远端存在、main 外分支历史中的对象；隔离精确获取后可读 |
| `ccd649d02f7fe59fbffa3f28f26d9aadb04c14ff` | 当前克隆缺少 | 远端存在、main 外分支历史中的对象；隔离精确获取后可读 |

本克隆 `git rev-parse --is-shallow-repository` 输出 `false`，故缺少后三个提交不是浅克隆截断。按已提供的远端事实，在临时 bare 仓库逐个 `git fetch --depth=1 origin <完整SHA>`，三个提交均获取成功；没有查询或下载远端全量历史。用独立 `git clone --no-hardlinks` 创建主线副本，并仅对该副本配置临时 object alternate 后执行：

| 命令 | 退出码 | 结果 |
|---|---:|---|
| 原始主线 `.venv/bin/python -m maef progress check --project .` | 1 | `INVALID`；列出 8 条 `commit object unavailable`（对应后三个对象在多处重复引用） |
| 隔离副本 `PYTHONPATH=src <MAEF venv python> -m maef progress check --project <temp clone>`（提供精确获取的对象） | 0 | revision 11 `VALID`，无账本结构/引用/证据摘要错误；状态只是记录一致性 |
| 同一隔离副本 `... maef progress recover --project <temp clone>` | 1 | `NEEDS_REVALIDATION`；`VALID` 账本，但历史测试证据相对当前 head 过期；`TEST-MAEF-PHASE1-CONSUMER-NEUTRALITY` 保留原始 `FAIL`；正式验收 `UNKNOWN_NOT_INFERRED`；不具备安全续做条件 |

结论：这是**对象未在当前克隆中获取**，不是提交 SHA 错误、主线外历史被 squash 后失去远端来源、缺失证据文件或账本格式损坏。后三个提交位于主线外的历史分叉，当前 main 的常规提交图不包含它们；已知它们在 GitHub 仍存在，精确获取可以解析记录。历史报告文件在主线树中存在，`progress check` 对全部历史证据摘要、路径和账本结构复核通过。`progress recover` 的失败原因是证据陈旧和保留的真实失败记录，不代表历史测试当年未通过或当前产品验收通过。本轮不修改正式账本、不替换 SHA、不伪造证据、不复跑历史产品测试。

隔离副本/对象仓库位置：`/private/tmp/maef-ledger-check.nerFPt`、`/private/tmp/maef-ledger-objects.OFfEIS`。这些是短期诊断产物，不是持久工程证据依赖；核心事实和命令结果已记录于本文件。

## 实施策略

1. `.github/workflows/ci.yml` 与 `doc-check.yml`：PR 继续执行既有工作流；push 仅在 `main` 执行合并后验证。保持七个 job/context 名称、base/contracts 安装隔离和 Python 3.11/3.12/3.13 矩阵。
2. 两个 workflow 分别使用 PR 编号（非 PR 事件使用 Git ref）作为并发组，新 head 到达时取消同一 PR 的过期运行。并发组包含 workflow 名称，避免 Python CI 与文档检查互相取消。
3. Skill 明确低风险纯文档的作者自检、普通代码的针对性独立评审；Skill、依赖和核心改动按其行为影响增加专项验证。same-head 评审仅在 head、基线、范围、阻断状态均未变时复用；新 head 复核增量及受影响范围。相同提交/输入/环境的有效本地证据可复用，GitHub 每个 head 的必需 CI 仍不可省略。状态复查只在有新进展时执行，不紧密轮询；一个批次维护一份验证报告。
4. 不实施工作流路径过滤、分支保护变更或 CI 矩阵降级。当前必需检查固定为七项；跳过 job 可能形成 required-check 中性/待定状态，并会改变质量边界。不同风险层的本地检查可精简，但 PR 仍满足现有七项必需检查。

## 变更分类与防误跳过验收

| 改动类别 | 本地/专项验证 | PR 门禁 |
|---|---|---|
| 普通代码 | 相关测试及必要回归；非作者按增量范围审查 | 七项全跑 |
| 纯文档 | 作者检查内容、链接、格式及 `git diff --check` | 七项全跑；文档约定检查保留 |
| Skill | 同步摘要、同步测试、受影响规则验证；按普通行为变更针对性审查 | 七项全跑 |
| 依赖/打包 | base 与 contracts 安装边界、wheel/资源及支持 Python 矩阵 | 七项全跑 |
| 核心状态/权限/契约 | 完整相关回归与专项独立审查 | 七项全跑 |

分支保护读回结果与工作流定义核对确认：required contexts 名称和 Python 版本均未改变；触发规则不按路径跳过测试。真正的 GitHub 端行为将在本 PR 的 head 检查与合入后 `main` 检查中验证。

## 命令与结果

| 命令/检查 | 退出码 | 结果 |
|---|---:|---|
| `git status --short --branch`（开始） | 0 | `main...origin/main`，工作区干净 |
| `git rev-parse --is-shallow-repository` | 0 | `false` |
| `git cat-file -e <五个 commit>^{commit}` | — | 两个祖先对象存在；三个主线外对象在本地克隆缺失 |
| 精确 SHA 临时 fetch（3 次） | 0 | 三个提交对象全部成功获取 |
| `git diff --check` | 0 | 通过（本地初检；最终 head 另记） |
| `actionlint` | — | 当前本机未安装；以 GitHub Actions 实际解析及运行作为最终验证 |
| Ruby `YAML.load_file` 解析两份 workflow，并断言 PR/main 事件、无 paths skip、并发组隔离、7个 job contexts 与 3.11/3.12/3.13 矩阵 | 0 | PASS；没有减少必须验证的项目 |
| 首次 `.venv/bin/python scripts/verify_skill_sync.py` | 1 | 预期发现本次 Skill 修改导致 `skill_files` 摘要过期；没有手工改摘要规避 |
| 显式 `scripts/verify_skill_sync.py --refresh --review-note 'Issue #49: ...'` 后再次运行校验 | 0 | `REFRESHED` 后 `PASS`；仅更新官方同步摘要 |
| `.venv/bin/python -m unittest discover -s tests -p test_skill_sync.py -v` | 0 | 11 项通过 |
| 文档工作流中的 9 个 `test -s` 文件检查 | 0 | 全部文件存在且非空 |
| `git diff --check`（Skill/状态/工作流更改后） | 0 | 通过 |

待 PR 创建后追加：最终 head、Skill 同步/针对性回归命令、七项 PR 检查状态、独立评审结论、合并提交、main 合并后 CI、Issue #49 关闭状态。Token 遥测不可得时继续标记未知。
