# G7 Cloud Codex 数据源专项验证

## 执行范围与来源隔离

本报告仅记录本次 Cloud Codex 执行环境，不复用或重新表述 Mac 本地 CLI 的历史三轮实验。验证对象是运行本任务的 Cloud executor 容器及其中随环境提供的 Codex CLI；这不等同于 Codex 平台托管 Cloud task 的原始事件存储。采样时间为 2026-12-19T04:26Z。

- PR #124 基线：dc45086e1d6d5ab9cdf91a32ac70ec06e6bcf46d，分支 docs/g7-p0-codex-capability-report。
- 容器中的 Codex CLI：codex-cli 0.172.0-alpha.2。
- 工作树中 .codex 根目录只读；未尝试提权、改变权限或复制该目录。
- 探针只用官方 Codex CLI 命令和 CLI 自身生成的 app-server protocol schema；未调用未公开接口，未输出或读取认证凭据，未读取任何会话正文。
- 探针脚本、脱敏摘要和原始失败 stderr 见 cloud-evidence/。SHA-256 清单绑定各证据文件。

## 探测过程与证据

1. **本地 session 目录检查。** 使用 CLI 配置的 CODEX_HOME 下标准 sessions、threads、history 目录作只存在性检查，均不存在。未把 Mac 的路径布局套用于此环境，也未递归扫描整个文件系统。
2. **官方 Cloud task 发现命令。** codex cloud list --env "$CODEX_ENVIRONMENT_ID" --limit 20 --json 返回 exit 1，stdout 为空；stderr 报 GET https://chatgpt.com/backend-api/wham/environments failed: 403 Forbidden ... Domain forbidden。原始 stderr 保存在 cloud-evidence/codex-cloud-list.stderr.txt。这是网络策略阻断，未重试其他地址或绕过策略。
3. **app-server 协议能力。** codex app-server generate-json-schema 成功。此版本 schema 公布 thread/list、thread/read、thread/turns/list、account/usage/read，并定义 thread/tokenUsage/updated 通知中的 threadId、turnId 和 Token usage 字段。账户用量响应 schema 含 dailyUsageBuckets、summary、threadUsage；分组 schema 含 model、input/cache/output/reasoning/totalTokens 和 estimatedUsageCreditsMicros，线程对象另含 estimatedUsageUsdMicros、nativeUsageUsdMicros。nativeUsageUsdMicros 的 schema 描述为独立于 Credits 估算的 native dollar usage，null 表示 unknown；这些都只是接口定义，不是当前账户实际返回或已验证的实际结算。
4. **app-server Session 读取。** 用公开协议发起 metadata-only thread/list（限制到本工作区、最多 20 条、useStateDbOnly=true，不读事件正文）。初始化失败：CLI 无法打开 /home/agent/.codex/state_5.sqlite，报告 unable to open database file。原始 stderr 在 cloud-evidence/app-server-read.stderr.txt。没有更改文件权限、没有使用外部目录替代状态库，也未模拟成功恢复。

运行版本、目录存在性、接口 schema 能力和 API 探测结果的脱敏摘要在 cloud-evidence/cloud-probe-summary.json。必要协议片段按 CLI 版本保存在 cloud-evidence/protocol-v0.172.0-alpha.2/，只含接口定义字段，不含账户/Session 内容。未发现可保存的 Cloud 原始用量事件，因此没有 JSONL 或用量事件 SHA 可报告；失败 stderr 和 protocol schema 均在清单中有 SHA-256。

## 十项能力结果

| 能力 | Cloud 实测结果 | 判定 |
|---|---|---|
| Session 自动发现 | Cloud list 命令被 403 阻断；app-server 本地历史目录缺失且状态 DB 不可读 | UNKNOWN（权限/可达性阻断） |
| 原始事件持续读取 | 没有发现可访问事件流；公开 schema 的实时通知只在 app-server 连接中定义 | UNKNOWN |
| 多轮 Token 增量 | 没有本环境 Session 及原始 usage 快照可复算 | UNKNOWN；未合成 |
| 跨进程恢复 | 无可发现的 Cloud Session ID/本地 rollout；没有尝试恢复其他会话 | UNKNOWN；未模拟 |
| 重复事件去重 | MAEF 核心已有去重/冲突机制，但 Cloud 原始事件 ID 和重复样本未取得 | UNKNOWN（本数据源） |
| 模型身份 | app-server Thread schema 有模型元数据定义，但没有本环境 Thread 可读 | UNKNOWN（实际值） |
| Parent/Child 关系 | Thread metadata schema 有 parentThreadId；没有父子 Thread 记录可读 | UNKNOWN（实际关系） |
| Child 独立 Token | schema 只有 Thread 用量结构，未观察到独立 child usage 或父子包含语义 | UNKNOWN |
| 实际费用 | 账户用量 schema 声明有 nativeUsageUsdMicros，并另有 estimatedUsageCreditsMicros/estimatedUsageUsdMicros；接口不可访问，未取得任何值 | UNKNOWN；不把 Credits 当 Token，不把估算当实际费用 |
| 自动采集可持续性 | 没有可连接的数据流/任务 API，也没有持久事件源权限 | UNKNOWN；当前不可持续验证 |

Cloud 容器中的 Codex CLI 版本、app-server 协议和平台托管 Cloud task 是不同数据源层次。即使 Cloud task 页面或 IDE 能显示 Session，也不能推断其原始 Token 可以被程序化读取。接口 schema 中声明字段也不能提升成运行时 PASS。

## 最小采集原型结论

本轮提供只读发现 Probe scripts/g7_cloud_usage_probe.py：检查 CLI 版本、官方 Cloud task list、公开 app-server schema、受限 metadata-only Thread list 与标准本地历史目录，并仅保存脱敏摘要和失败 stderr。脚本复跑成功；Cloud list API 和 Thread list 初始化分别产生 403 和 state DB open failure。该 Probe 可复跑，但当前 Cloud 权限使其只能记录失败和接口定义，不能得到真实用量记录。

没有新增 Token parser、持久 checkpoint 或 Cloud adapter。由于没有 Cloud event/source ID、Session 数据及可用读取通道，开发去重/增量适配器会只能以合成数据验证，违反本轮真实性标准。现有 usage.py 算法不变；未来取得经授权的真实 Cloud event/export 后，再用该来源证据建立 adapter 与 oracle。

## 验收与下一步

- 原始错误、协议定义摘要、探针版本和哈希清单均已保存。
- 自动发现、原始事件、增量/去重/恢复、实际模型/费用均未通过；对应状态保持 UNKNOWN。
- 对 Cloud 数据的继续验证需要可用且受支持的 session/usage 导出、可访问的正式 Cloud task API，或由宿主明确提供的 metadata-only Usage 连接器。权限恢复前不应写自动采集通过结论。
- Mac CLI Adapter、Desktop Adapter、通用架构重构、正式发布、主线合并、消费项目变更均不在本轮。

本报告只绑定本次 Cloud executor 的采样，不代表 Mac 本地 Codex CLI 的验证结论。Probe 是在 PR head dc45086e1d6d5ab9cdf91a32ac70ec06e6bcf46d 的工作树上执行；脚本和本报告的确切 SHA-256 记录在同目录清单。
