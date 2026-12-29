# HIST-002 第二批：只读 scope-audit

2026-11-29（Asia/Shanghai），仅 H2-C16 路径范围检查接入，其他能力与批准状态不变。

第一批 PR #1 核查时已经合并，非本轮重复执行合并：批准 head bd33e26fba3637feaae991d6e0b653b16d5248d0，base main；合并提交 a2a28264b411df91730658dfc13cca222a476b0a，GitHub mergedAt 2026-11-28T16:12:42Z（北京时间11月29日00:12:42）。现有8项检查成功、评审/行内评论为空，没有配置 required checks。同步 main 后从该 SHA 创建 feature/project-scope-audit，保留集成分支与 v0.1.0，不自动合并第二批。

## 复用与维护边界

原件 H2-A03:018（SHA256 df45a34a42239e738bbb5000cf087c0fd1f497570b8aa9ab2e8bd7fb728bc5b9）仍在 historical/originals/policy-starter/codex-policy-starter-zh/scripts/policy_gate.py，字节不变。当前适配为 src/maef/scope_audit.py + cli.py，仅显式 project scope-audit，不修改其他旧 CLI 流程或默认启动行为。

复用历史 Task-ID 格式、base 提交读取、allowed_paths/fnmatch、治理类别保护、三点比较与禁用重命名。适配增加显式项目/base/head/选择、SHA及blob来源、NUL路径解析、固定错误码/退出码、删除/重命名双端、多个 merge-base 拒绝和防项目外部命令配置。修正历史文件前缀误判；保留治理路径集合及通配符跨目录语义。详见 [契约](../contracts/SCOPE_AUDIT.md)。

未接入 Coordinator、数据库、签名/身份、人类审批、质量验收、UIM 或自动 GitHub Gate。运行包仍 0.1.0，未发布版本。当前适配算法源自无显式许可证的已授权私有历史资产，不改写原件或推定其 MIT 再分发许可；此前 NOTICE 边界继续有效。

## 历史验证设施调整

`python scripts/history/verify.py` 保留原件摘要、完整树、来源别名、禁止制品/密钥、安装 src 边界、默认发现与补丁层检查。原 core-baseline.json 摘要**未更新**；其断言仅通过 `--batch1-core-baseline` 显式启用，用于第一批冻结快照，当前维护核心新增能力后预期失败。默认结果的 batch1_core_baseline_checked=false，不再误称 core_unchanged。未取消原件任何校验，也未将静态校验当历史测试通过。

针对性 tests/test_history_verifier.py：维护代码改动默认允许但冻结模式拒绝；恢复真实第一批原 core 文件后冻结模式通过；篡改原件、来源映射、安装边界或发现边界仍拒绝。历史包不重新安装或混入当前默认发现。

## 证据与后续

本轮命令/真实输出在 quality/reports/scope-audit-batch2/commands.json 及对应日志。首轮重命名夹具空提交失败保留 first-tests-failed.txt，修复的是测试夹具（允许空基线提交），没有删除用例或降低标准。最终数值以 results.json/CI 为准。30类能力当前增量在 batch2-capabilities.yaml，与 batch1-capabilities.yaml 原始快照对应，后者保持可追溯。

下一批最小候选：为已有 scope-audit 结果提供**离线证据校验器**，输入调用方提供的 JSON + 可信外部期望 base/head/task blob SHA，重新只读运行并比较；验收拒绝篡改 SHA、缺失字段或不同范围。不自动授予人审/测试通过、不部署自动 Gate。执行前需单独确认输入信任根；该候选本轮未实现/未批准。签名治理、数据库恢复及 UIM 保持后续独立评审。


本地最终验证：原核心15项通过；完整46项（15旧核心+25真实Git范围验收+6校验设施回归）通过，默认pytest仅发现46项。环境烟测、CLI、原件248文件/389来源及安装/发现边界通过；显式第一批冻结断言退出1为预期。CI checkout取完整历史，使保留的14e5239核心快照可用于冻结模式正向回归，不跳过此项测试。


第二批正式评审入口：https://github.com/zwdjoin/maef/pull/2 ，base main，head feature/project-scope-audit，保持 OPEN，不自动合并。功能提交 857645f5941ca5ba0d94464c3303d7a23fc91907 的 push/PR 共8项云端检查全部成功（Python3.11/3.12/3.13+文档）；原始证据 quality/reports/scope-audit-batch2/ci-implementation-857645f.json。后续本次交接提交仅记录交付证据，最新 head 和检查按 PR 查询，避免自引用SHA。main仍为第一批合并提交a2a28264b411df91730658dfc13cca222a476b0a；第一批分支和v0.1.0保留。
