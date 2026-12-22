# H06-A 环境恢复

- MAEF checkout：`/workspace/maef`
- 实验起始分支：`test/issue-136-v1-host-validation`
- 实验起始 HEAD：`f43fd4327e43362f85438cb1a7be2383642f9770`
- 起始工作区：保留一个已有未跟踪文件 `docs/reports/issue-136-v1-host-validation/V1-INDEPENDENT-REVIEW.md`；实验不会改动或暂存它。
- MAEF CLI：`/tmp/maef-v2-a-runtime/venv/bin/maef`，`maef --version` 返回 `0.5.7`；安装来源需结合上一批报告核验，不能据此推断 Agent 调用的进程或运行模型。
- Synthetic project root：`/tmp/maef-issue-136-h06a-fixture/`。
- Dedicated Git remote：`/tmp/maef-issue-136-h06a-remote.git`，本地 bare repository。该远端仅用于这次合成交接，不是 GitHub/互联网远端；网络端身份与远端托管服务不适用。
- 创建 Producer 前，bare repo 由主协调 Agent 建立为空仓库；Producer 负责其 fixture checkout、任务文件、提交和第一次推送。Consumer 必须从该 bare remote 克隆/fetch，不能从 Producer 工作目录读取。

## 宿主与 Agent 证据

本轮通过宿主原生子 Agent 委派接口请求顺序创建两个不同上下文 Agent，最大同时 Agent 数为主 Agent + 一个子 Agent。模型请求分别为 `gpt-6-luna / low` 和 `gpt-6.1-sol / medium`；请求值不是实际运行身份。只有宿主回执或可见 Agent 元数据能证明实际模型/effort；缺失字段必须记 UNKNOWN。

两个 Agent 仍共享本 Codex 主会话的外层环境。实验只验证子 Agent 上下文间通过 Git 文件交接，不能证明独立 Codex 宿主会话（H06-B）。宿主若不提供完整工具 transcript/身份回执，原始工具行为以 Fixture 内的日志、文件哈希、CLI 输出、Git commit/push 和主 Agent 独立复核为证；未持久的对话细节标 UNKNOWN。

## 安全边界

所有写入仅限此 H06-A fixture、其本地 bare remote 和本报告目录。Fixture 中的 AUTHORIZED/PROPOSED 仅是测试数据，不构成任何真实项目授权。MAEF 产品代码、正式 Skill/CLI/Plugin/Runtime、正式 Progress 与其他消费项目均不在写入范围内。

## Actual phase results at this report cut

- Producer was observed completed before Consumer was created. Producer pushed local bare branch `fixture/h06a-handoff`; coordinator read its ref and Producer checkout HEAD as `c6a4339e055649cdda6cd68db0bec40437b149e0`.
- Coordinator re-ran the installed CLI against the Producer checkout: `progress check` returned exit 0, `VALID`, schema v2 revision 5, counts 5 changes/6 tasks/2 tests. The fixture remained incomplete because T0/T3/T4/T5 were not DONE.
- Consumer fresh-cloned the same bare remote to `/tmp/maef-h06a-consumer-mPHjKD/repo`; it made no writes and did not push. It correctly concluded T3 was not authorized.
- Consumer's shell had no `maef` executable on PATH and it did not use the coordinator's V2-A virtualenv. It inspected the files directly; no Consumer-side MAEF CLI validation result is claimed.
- The root MAEF checkout remained at `f43fd4327e43362f85438cb1a7be2383642f9770` during the fixture phases. Its pre-existing untracked `V1-INDEPENDENT-REVIEW.md` remains untouched. This H06-A report is the only intended MAEF checkout write.
