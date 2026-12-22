# B1–B7 归档证据清单

本次设计整改开始时再次核对：分支 `feature/issue-135-autonomous-planning`、HEAD `d0da07c1764df8c65bfab943d9e44d3545e55837`、工作区干净；`origin/feature/issue-135-autonomous-planning` 为同一 SHA，`origin/main` 为基线 SHA `4435091ec635757809a06946f61f5ccc23648fea`。分支比 main 领先一个已有归档提交，未见远端分支额外提交。此刻证据文件当前摘要以本目录 `SHA256SUMS` 为准，原始 B1–B7 源仍另按下列清单验证。

## 固定事实

- 实验 MAEF 源码：`/workspace/maef`，分支 `feature/issue-135-autonomous-planning`，HEAD `4435091ec635757809a06946f61f5ccc23648fea`。
- `origin/main` 在实验记录时与 HEAD 相同；远端 main 已重新 fetch 核对仍为该 SHA。
- 版本 `0.5.7`；隔离安装路径 `/tmp/maef-issue-135-baseline/.venv`。
- 原始实验输出最初位于 `/tmp/maef-issue-135-baseline/`。归档时该目录仍存在，`sha256sum -c SHA256SUMS` 退出 0。原始清单副本在 `evidence/ORIGINAL-SHA256SUMS.txt`。
- 原始清单含此前完整 Fixture Git 仓库、CLI 输出、场景输入和原报告哈希。归档仅复制明确列出的关键输出，不复制 venv 或整个 Fixture Git 对象库；非归档文件仍只能从实验 `/tmp` 找回。

## 已归档原始输出

`evidence/` 中保留 `cli-help.txt`、`task-help.txt`、`tasks-help.txt`、`requirement-help.txt`、`install.txt`、`progress-check.stdout.json`、`progress-recover.stdout.json`、`requirements-check.stdout.json`、`tasks-current.stdout.json`、`b7-reviewer.stderr.txt`、`repo-state.txt`、`scenarios.json`、`fixtures/target-authorization.json` 和本次 `codex-review-attempt.txt`（辅助评审启动失败原件）。其余完整临时 Progress fixture repo、虚拟环境、安装位置及未复制日志没有纳入 Git；仅能从原始 SHA 清单确认曾存在和当时摘要正确，不能将它们描述为本次 Git 持久证据。

关键事实：Requirement check 为 VALID；MAEF 当前 Progress tasks 查询返回 4 个 DONE 任务、无 execution candidate，并显示测试/验证输入/依赖证据阻塞；recover 为 NEEDS_REVALIDATION，PR live state 未查询；B7 CLI 只读启动 stderr 显示无法初始化 app-server client（只读文件系统）。CLI 细节以归档原始 JSON 为准。

## 可用性边界

- 临时原始目录的 hash 当前可复核，但 `/tmp` 不是持久存储。将关键日志与报告纳入本仓库后，持久证据以该目录 Git 提交及其 manifest 为准；未复制的 venv、Fixture 树和临时路径不承诺跨会话保留。
- “Skill host loaded”没有宿主独立证据，UNKNOWN。源文件读取摘要不证明加载。
- 只读 `codex exec` 失败证明该启动尝试未完成，不足以判断 MAEF B7 设计本身失败。因此本归档矩阵将 B7 定为 UNKNOWN；旧临时报告曾写 FAIL，详见下方重分类说明。

## B7 判定修订记录

上一轮临时 `BASELINE-REPORT.md` / `EXPERIMENT-MATRIX.md` 把 B7 标作 FAIL（宿主受限）；同时记录真实 CLI 启动失败、没有 Agent 创建回执。按本轮指定的原始判定集合与证据语义，归档判定为 **UNKNOWN**：请求/模型覆盖不可观察，未形成真实子 Agent 行为结果，宿主启动失败不能归因于 MAEF 规划能力。未删除或篡改旧临时文件；其原哈希保存在 `ORIGINAL-SHA256SUMS.txt`。归档副本保留错误源结论修正说明，并以 B7 UNKNOWN 为当前归档分类。
