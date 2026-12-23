# 现状与证据索引

审计基线 [main 85ab288c1509ae0eb78c38b2039b054ad28a8846](https://github.com/zwdjoin/maef/tree/85ab288c1509ae0eb78c38b2039b054ad28a8846)。原 work 检出 4435091 有未跟踪 #137 材料，另从 main 干净克隆。README、CONTEXT 开头定位为原生 Skill 加可选工具。AGENTS 第 9–25 行限定合并和加载。PROJECT_STATUS 与 HANDOVER 第 1–4 行仍指 #100、0.3.17，不能用于决定当前版本。

## 可复核的证据

- [PR 138](https://github.com/zwdjoin/maef/pull/138) 实现 21a67a0eb8e5b0ab359076ea31d9cad6e67715da，API head 9003c6c0a6ad1599fd069999f85cbf12b8947e8a。正文中间 head 与开放描述已过时。合入提交只有父 4435091，勿推断保留 PR 祖先。与 AGENTS 的 Merge Commit 约定存在差异，需维护者核对合并方式。
- [main checks](https://github.com/zwdjoin/maef/commit/85ab288c1509ae0eb78c38b2039b054ad28a8846/checks) API 七项 success。base 3.11–13 为 158372065242/531/325（后两项完整编号 158372065531、158372065325），contracts 158372065150、158372065176、158372064847，文档 158372064197。.github/workflows/ci.yml 39–83 包括同步、PR 版本、全 tests、wheel 异地安装。doc-check.yml 查文件存在，不能识别过期。未重跑或测量覆盖率。
- [实验报告](../../../quality/reports/issue-137-v3-implementation-report.md) 142–145、174–227 记录父级检查 DONE、环境漂移、七种定级、#139 缺 CONTEXT 的负例。tests/test_issue137_gates.py:13–28 是文本断言。仓库根 sha256sum -c quality/reports/issue-137-v3-implementation-SHA256SUMS 缺 /tmp/maef-wheels 下 wheel 和 T05-6 的 baseline、candidate 两个 whl.zip，其余匹配。缺件的原包复验 UNKNOWN。G7_CODEX_CAPABILITY_REPORT.md:7–9,34 证明同线程 resume 和累计值差分，未证明独立新线程自主接手。
- pyproject.toml:7,25–28 与运行时 0.5.8。[最新正式发布](https://github.com/zwdjoin/maef/releases/tag/v0.5.2) ID 489783148，含 Plugin、Skill、wheel。不可假定正式包已有 #138。
- src/maef 下 cli.py:158 起路由，storage.py:38 起本地 Store，knowledge.py:184–223 审批发布与对账，feedback.py:17–29 采集导入。部署和契约校验分别在 deployment.py、contract_validation.py。没有证据说明任意宿主写入经过 Store。详见[能力矩阵](CAPABILITY-MATRIX.md)。

目录可按 git ls-tree -r --name-only 85ab288 重建。src 49 文件、skills 17、tests 59、quality 399、historical 262、docs 94、examples 18。历史快照不当现行能力。唯一正式 Skill 的入口按 rule-sources 路由，project-bootstrap / startup 建立背景，requirements / design-principles 控制决策，task-routing 选短路，agent-contract / model-selection 管协作，git-and-quality / progress 管交付恢复，communication / learning 管汇报复盘，maintenance / maef-tools 管框架维护。
