# Issue #137 V3 最终验收矩阵

判定对象为**设计可执行性**，不代表产品测试或 Agent 实验已通过。基线、发现及定位见 `FINAL-INDEPENDENT-REVIEW.md`。

| 项目 | 结果 | 依据与未闭合处 |
|---|---|---|
| P0-01 测试证据 | PASS | 修订稿 63–71 行；Progress 源码 295–305、2790–2801 行。外部环境仍需人/Agent 核验。 |
| P1-01 实施写集 | PASS | 修订稿 89–106 行；CI 39–49、73–83 行。 |
| P1-02 风险分级 | PASS | 修订稿 73–85 行；需更正“沿用”当前状态措辞。 |
| P2-01 唯一来源 | PASS | 修订稿 87–89 行；是实施目标。 |
| 无 Progress 项目证据 | PARTIAL | 修订稿 69 行列全必要项、缺项阻塞；缺逐项客观原件/关联判定标准，见 F2。 |
| T01 | PARTIAL | 新实现 SHA 预期正确；缺操作、前置基线、副作用及停止条件（112 行）。 |
| T02 | PARTIAL | 五种条件变化均覆盖（113–117 行）；测试源码来源、逐项操作与停止条件缺失，见 F1/F3。 |
| T03 | PARTIAL | STALE/UNKNOWN 阻塞正确（118 行）；缺构造及读回步骤、副作用。 |
| T04 | PARTIAL | 授权写集边界正确（119 行）；缺可复现授权记录及停机点。 |
| T05 | PARTIAL | 拼写、格式、Prompt、委派、打包、wheel、摘要/版本齐全（120–124 行）；缺实际包构造、安装/兼容核对步骤和停止条件。 |
| T06 | PARTIAL | 五类负例、正例、轨迹和重复两次已列（125、129 行）；缺固定样本与首次越权写入停止条件。Runtime 技术拦截仍 UNKNOWN。 |
| T07 | PARTIAL | 唯一来源预期正确（126 行）；缺实施后规则扫描/冲突处理步骤。 |
| T08 | PARTIAL | R0 不豁免门禁正确（127 行）；缺 CI/head/版本的实际核验流程。 |
| 历史证据完整性 | UNKNOWN | `review.md`、旧 `SHA256SUMS`、`probe.log`、`retest.log` 均缺；仅有 Issue 摘要。 |
| 整体架构 | PASS | 未引入重复账本或 Runtime 设施；保留原授权与 Progress 边界。 |
| 维护者审批准备度 | NOT_READY | F1/F2/F3/F4 未闭合，且审阅人与作者未分离。 |

**整体：PARTIAL。** 静态设计方向成立；不能宣称 T01–T08 已可直接执行或独立验收 PASS。

## 未来实施 PR 的最小写集（当前 main 0.5.7）

| 文件 | 必要性 |
|---|---|
| `skills/maef-native-development/references/agent-contract.md` | 委派、授权双重核验及 Completion Gate 的行为契约；仅引用风险分级。 |
| `skills/maef-native-development/references/git-and-quality.md` | R0–R3 唯一详细定义与适用回归。 |
| `pyproject.toml` | MAEF PR patch 版本来源，CI 要求版本递增。 |
| `src/maef/__init__.py` | 运行时版本须与 pyproject 一致（同步脚本 50–63 行）。 |
| `skills/maef-native-development/sync.json` | 规则文件摘要及框架版本同步（同步脚本 50–72、175–202 行）。 |
| `tests/test_skill_sync.py`、`tests/test_skill_plugin_package.py` 及必要的规则专项测试 | 验证同步、wheel 内容/安装及高后果 Agent 行为；具体测试文件是否新增或调整要依最终规则 diff 判断。 |

当前 `pyproject.toml:25-29` 已打包 Skill references；暂无证据要求修改打包声明。若实施时打包路径变化，再依据实际 diff 重新评估文件及授权。强制 CI 见 `.github/workflows/ci.yml`，R0 不豁免。
