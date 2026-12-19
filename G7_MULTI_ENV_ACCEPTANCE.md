# G7 多环境自动采集验收矩阵

绑定代码基线：PR #124 原始 Head `b10a8c51758b6f4286d6ff817a1dac9eaef3126c`；本轮解析代码及回归测试最终提交 `c75d998b5078e31aaf7a9e7bf83d66a83fb6b7ef`（包含 `0ac73f6` 的实现和本轮 Session ID 匹配加固）。该 SHA 上 Python 3.11.17 专项回归 88 项通过。后续文档/证据提交组成 PR 最终 Head，CI 尚待推送后执行。证据仅涵盖本轮 allowlist Session，未重新运行历史 CLI 三轮 stdout 实验。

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
| Python 3.12/3.13 与 Docs CI | `UNKNOWN` | 尚待 PR 最终 Head CI |
| TUI 单独采集 | `UNKNOWN` | 本轮未单独执行交互 TUI |

## 对缺失证据的分类

- MAEF 可直接修复的缺口：旧 adapter 原本未认 0.179.0 response record，现已提供原型适配与回归测试；是否进入稳定发布须经 PR review/CI。
- 宿主/权限缺口：Desktop 当前应用访问被拒；Cloud 数据 connector 不可用；不归类为 MAEF 产品缺陷。
- 仍无法证明的语义：rollout 全生命周期覆盖、跨 Session 父子 usage 是否互斥、实际结算费用。

本轮不合并 main、不更新正式发布资产、不升级消费项目。PR #124 应保持 Open，等待独立评审。

## CI 复验记录

GitHub Actions 首轮 PR merge-ref `553ce0a323018a34d1ffe3093e05c2bac39d3dd9`：Docs CI 通过；Python CI 中完整 3.11 测试有 466 passed、77 subtests passed 和 1 项插件打包测试失败，失败原因是 `skills/maef-native-development/sync.json` 未反映本轮 `usage.py` 与 `usage_codex.py` runtime 摘要，3.12/3.13 对应 jobs 因失败被取消。随后仅刷新 runtime digest/review note，canonical Skill 内容未改，提交 `a458910ed7fee8493b6700a637cf54ec90e1990c`。本机 `verify_skill_sync.py` PASS、skill sync/plugin/usage 118 项 PASS，仓库 `pytest -q tests` 为 467 passed、77 subtests passed。最新 PR Head 的 GitHub Python CI 尚待提交后重跑，不能把本机回归代替 CI。
