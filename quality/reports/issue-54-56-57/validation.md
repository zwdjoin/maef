# 首批 Issue #57 / #54 / #56：历史、分支及 Issue 状态协作

## 范围

- 基线：MAEF `main` `c5180555d1fd233576dd921f258b9a132f379036`。
- 批次分支：`codex/feature/57-54-56-git-issue-workflow`。
- 实施来源：用户本轮授权及 GitHub Issues #57（Merge Commit 保留历史）、#54（类型化短分支命名）、#56（GitHub Issue 状态标签）。
- 不改 GitHub 分支保护、消费项目配置/数据、历史分支或 `.maef/progress.json`。

## 已核对的起始事实

- `main` 与 `origin/main` 相同，工作区干净；没有开放 PR；没有 `status:*` Issue 标签。
- 仓库允许 Merge Commit、Squash 和 Rebase。MAEF 本轮将明确选择 Merge Commit，而不是更改仓库允许的合并设置。
- #54、#56、#57 原为开放 Issue；#58/#59/#60 原为开放候选。用户已授权前三者与第二批 #58/#59；#60 当前仅按后续明确边界实施基线测量、读取优化与评估，不做账本 schema/迁移/历史改写。
- 旧临时 worktree `/private/tmp/maef-takeover-sidecar-20261129` 的 gitdir 指向不存在位置，保留现状，不清理或重建；当前没有未提交修改。
- GitHub API 复核 PR #22：PR head `7c3181a4cb6a9111a496e4063b052aa322340bd1` 与 merge `e06e8ff5f5b3e9959d2ed31274fa090a9f112286` 的 tree 同为 `44c8f81131aab9bf059311003141522423034efa`；merge commit 只有一个父提交 `3e404f7613907db9b980e35a84310825c25609f6`。原 head 的提交链为 `928af9e` → `ccd649d` → `865e79a` → `7c3181a`，前三个完整 SHA 可从 GitHub API/精准 Git fetch 读取，但不在 main 祖先链。这属于 squash 保留内容 tree、未保留原提交 ancestry；不是“SHA 无效”或内容丢失。旧账本对象/证据诊断详见 `quality/reports/issue-49-efficiency/validation.md`。

## 本批实施

- MAEF 根 `AGENTS.md` 明确规定本仓库 PR 一律使用 Merge Commit，合并后检查 merge commit 的双父关系和原始 head 对 main 的祖先关系。该规则仅适用于 MAEF，不传递给消费项目。
- 通用 Skill 增补带类型的分支命名及宿主命名空间组合方式；一个研发批次跨阶段复用原分支，不重命名历史分支。
- 通用 Skill 增补 GitHub Issue 状态标签轻量约定：每个开放 Issue 只保留一个 `status:*` 标签；标签不代表授权、租约、执行者在线或验收。项目现有状态规则优先。
- GitHub 仓库原先没有状态标签，按 #56 创建 `status:proposed`、`status:ready`、`status:in-progress`、`status:review`、`status:blocked`。首批 #54/#56/#57 开发期间标记 `in-progress`；第二批 #58/#59 标记 `ready`；#60 保持 `proposed`，待第三批标注获授权子范围后再转为 `in-progress`。

## 验收计划与结果

1. Skill 同步摘要与测试：验证技能修改可正确进入安装/打包资源；运行 `scripts/verify_skill_sync.py` 及 `tests/test_skill_sync.py`。
2. 文档检查：`git diff --check` 与 GitHub 文档约定检查。
3. 真实 Issue 状态流：首批由 `in-progress` 转 `review`，合并后关闭且移除 `status:`；次批由 `ready` 转 `in-progress`。每次只替换状态标签，保留 `enhancement` 等分类。
4. 真实 Git 历史验收：PR #57/#54/#56 使用同一个合并 PR；在合入后确认 merge commit 有两个父提交，最终 PR head 是 `origin/main` 祖先，且 #57/#54/#56 均关闭。
5. PR 的七项保护检查与独立复核绑定准确 head；若 head 变化，旧结论作废并复审。

| 检查 | 结果 |
|---|---|
| 分支命名符合 Agent 命名空间 + Issue/功能类型 + 简短主题 | 批次分支已按此命名 |
| 状态标签创建及初始分配 | 已完成；后续转移/互斥/关闭待 PR 流程验证 |
| Skill 同步摘要 | `scripts/verify_skill_sync.py --refresh --review-note 'Issues #54 #56 #57: 类型化分支、GitHub Issue 状态及 MAEF Merge Commit 规则'` 后校验 PASS，退出码 0 |
| Skill 同步回归 | `python -m unittest discover -s tests -p test_skill_sync.py -v`，11 项通过，退出码 0 |
| 必需项目文档 | 执行 docs CI 的 9 项 `test -s` 检查，通过，退出码 0 |
| `git diff --check` | 通过，退出码 0 |
| 独立评审 | 本批最终 head 的结论将写入 PR 评审评论；变更后重评 |
| GitHub PR CI 与 Merge Commit 验证 | 原始 PR head、检查结果、merge SHA 和祖先关系以关联 Issues/PR 的 GitHub 记录为准 |

本地仅运行 Skill 同步与文档相关检查，没有重跑不受本次文档规则影响的全量产品测试；PR 的既有七项必需 CI 将执行完整 base/contracts 矩阵和文档检查。

本文件先保存可确认的评审前资料；最终 head 评审、PR CI、真实 Merge Commit 与 Issue 关闭记录在本批关联 GitHub PR/Issue 中。不得因这份评审前快照或 squash 的相同 tree 推断集成完成，也不为单纯登记 merge SHA 新开 PR。Token 遥测不可用时记为未知。
