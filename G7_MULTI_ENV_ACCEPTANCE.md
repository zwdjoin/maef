# G7 多环境自动采集验收矩阵

绑定代码基线：PR #124 最终代码修改为 `c75d998b5078e31aaf7a9e7bf83d66a83fb6b7ef`（包含 `0ac73f6` 的实现及 Session ID 匹配加固）；该实现 SHA 上 Python 3.11.17 专项回归 88 项通过。PR 最终集成 Head `4955f613ced473d4cdc3cc31110ed23f69b23cd6` 的 Python CI 和 Docs CI 均通过（run 439，详见下方 CI 记录）。证据仅涵盖本轮 allowlist Session，未重新运行历史 CLI 三轮 stdout 实验。

| 能力 | 状态 | 证据/边界 |
|---|---|---|
| 统一字段契约 | `PARTIAL` | `G7_MULTI_ENV_USAGE_CONTRACT.md` 明确 Token、来源、事件、完整性、费用与 provenance；与 `maef_usage_event.v1` 缺字段的向后兼容 envelope 仍是原型 |
| 0.179.0 rollout 精确 ID 发现 | `PASS`（显式 allowlist） | `discover_sessions()` 只查调用方提供 ID；不做全目录扫描 |
| 单线程逐 Response Token/Turn/Model | `PASS`（选定样本） | 12 个真实 response rows，native IDs/model/turn 可见；三个末次线程累计逐字段复算相等 |
| 事件去重 | `PASS`（原型） | 稳定 response ID 复用 MAEF 去重器；合成重复/冲突和父子保护测试 |
| 旧 snapshot + response 避免重复 | `PASS`（0.179.0 adapter） | 0.179.0 忽略重叠 token_count 快照，只把 response rows 计入；thread snapshot 作为独立核对 |
| 完整 Session 起点/无缺行 | `UNKNOWN` | 文件读取无法证明 rollout 从 Session 生命周期起点完整生成；观察小计不能冒充完整 Session |
| 跨进程 resume | `PASS`（历史 B 样本复用） | 不重跑；已存在 CLI 三轮恢复原始 stdout。rollout 样本跨记录含三 Turn，末累计核对 |
| 父子链接 | `PASS`（选定 D 样本） | child meta 的 parent thread id 与父数据一致 |
| 父子可加性及不重计 | `UNKNOWN` | host schema 未明确 includes-child 语义；组合汇总强制 UNKNOWN，单独小计可见 |
| Cloud 实际用量采集 | `UNKNOWN` | `--cloud` 样本 usage 全零，不作为真计量；resume ID 可复用 |
| Desktop 原始 usage 自动读取 | `UNKNOWN` | Computer Use 宿主拒绝 app 访问；无受支持 connector 响应 |
| ChatGPT Usage UI/API 自动读取 | `UNKNOWN` | API 权限和账号未提供；企业 Analytics 为聚合 API，不得假定逐事件明细 |
| 模型识别 | `PASS`（0.179.0 rollout 样本） | `token_usage_record.payload.model` 原生绑定，观测为 `gpt-6-luna` |
| 实际费用 | `UNKNOWN` | 源记录无 cost，未访问账单/结算数据；Credits/公开价格换算不替代结算 |
| Python regression | `PASS`（当前 Mac Python 3.11.17） | `tests.test_usage`, `tests.test_usage_codex`, `tests.test_benchmark_usage`: 88 passed |
| Full repository regression | `PASS`（本机 Python 3.11.17） | `pytest -q tests`: 467 passed、77 subtests passed；SHA `a458910` 更新 Skill runtime digest 后执行 |
| GitHub Python CI 矩阵 | `PASS`（Head `4955f613ced473d4cdc3cc31110ed23f69b23cd6`） | run 439：base 与 contracts jobs 在 Python 3.11、3.12、3.13 全部成功 |
| GitHub Docs CI | `PASS`（Head `4955f613ced473d4cdc3cc31110ed23f69b23cd6`） | MAEF Docs run 439 成功 |
| TUI 单独采集 | `UNKNOWN` | 本轮未单独执行交互 TUI |

## 对缺失证据的分类

- MAEF 可直接修复的缺口：旧 adapter 原本未认 0.179.0 response record，现已提供原型适配与回归测试；是否进入稳定发布须经 PR review/CI。
- 宿主/权限缺口：Desktop 当前应用访问被拒；Cloud 数据 connector 不可用；不归类为 MAEF 产品缺陷。
- 仍无法证明的语义：rollout 全生命周期覆盖、跨 Session 父子 usage 是否互斥、实际结算费用。

本轮不合并 main、不更新正式发布资产、不升级消费项目。PR #124 保持 Open/Draft，等待最终评审。

## CI 复验记录

GitHub Actions 首轮 PR merge-ref `553ce0a323018a34d1ffe3093e05c2bac39d3dd9`：Docs CI 通过；Python CI 的 base Python 3.13 job 发现插件打包测试失败（测试中 466 passed、77 subtests passed），根因为 `skills/maef-native-development/sync.json` 未反映本轮 `usage.py` 与 `usage_codex.py` runtime 摘要；base Python 3.11/3.12 jobs 被取消，contracts jobs 均成功。随后仅刷新 runtime digest/review note，canonical Skill 内容未改，提交 `a458910ed7fee8493b6700a637cf54ec90e1990c`。本机 `verify_skill_sync.py` PASS、skill sync/plugin/usage 118 项 PASS，仓库 `pytest -q tests` 为 467 passed、77 subtests passed。版本转换门禁随后发现 PR 版本仍为 `0.4.1`，依仓库规则升至 `0.4.2`（提交 `4955f61`）。

最终集成 Head `4955f613ced473d4cdc3cc31110ed23f69b23cd6` 的 Actions 记录：

- **MAEF Python CI**：run `50445530763`（workflow run 439）成功。`base` 和 `contracts` 两类 job 在 Python 3.11、3.12、3.13 六项全部 `success`。
- **MAEF Docs**：run `50445530752`（workflow run 439）`success`。
- 所以上述版本矩阵与 Docs CI 状态为 `PASS`，不再是待验证或 `UNKNOWN`。本地专项 88 项和完整测试 467 passed、77 subtests passed 是各自对应的本地测试证据，不替代 CI 记录。

## Cloud root-cause addendum (2026-12-19, independent branch)

This addendum is bound to the separate branch based on main merge commit 42a8b55. It does not alter the already merged PR #124 evidence or claim a Cloud usage PASS.

| Cloud capability | Current status | Root cause / evidence |
|---|---|---|
| Current execution identity | PARTIAL | Host injects UUID-shaped CODEX_SESSION_ID and CODEX_THREAD_ID values; the probe records only their presence/shape, not values. Mapping to a queryable Cloud usage Session is unverified. |
| Enumerate accessible Cloud tasks/Sessions | BLOCKED | Current environment reports enforced restricted egress and chatgpt.com is not allowlisted. First-party codex cloud list receives 403 Domain forbidden before account authorization is observed. |
| Local Session discovery | ABSENT | CODEX_HOME sessions/threads/history and state_5.sqlite/WAL/SHM are absent. |
| App-server Thread/Usage API | DEFINED, UNAVAILABLE HERE | The CLI marks app-server experimental; its generated protocol defines thread/list/read/turns and account/usage/read; app-server cannot initialize because the state DB is absent and the overlay is read-only. |
| Real Cloud Tokens/model/child-agent usage | UNKNOWN | No Cloud usage record was returned. The previously merged 0.179.0 minimal Cloud task reported all-zero usage and no rollout; zero is not treated as a valid measurement. |
| Cloud resume | PARTIAL CONTROL-PATH EVIDENCE | The prior minimal task could reuse its resume identifier, but it produced no usable usage data. The current local app-server cannot resume any Session. |
| Fees | UNKNOWN | Protocol declares native USD and estimates/Credits fields, but no account response was obtained. |

The DNS resolver returned gaierror (-3); a no-credential HTTPS HEAD through the Cloud Envoy proxy returned HTTP/2 403 with TLS verification successful. These observations corroborate the enforced allowlist block and do not establish account denial. Root-cause evidence and hashes are under docs/reports/g7/cloud-root-cause-evidence/.

Minimum host action to continue: either allow the exact observed official CLI destination chatgpt.com and provide the executor an account-scoped CLI context, or expose a host-managed app-server endpoint / persistent session store with metadata-only Thread and authorized Usage reads. Do not provide credentials or broad wildcard egress. This branch has no reader/collector because there are no real accessible Cloud events.
