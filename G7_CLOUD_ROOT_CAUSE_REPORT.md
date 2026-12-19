# MAEF G7 Cloud Codex 数据访问根因与最小授权报告

采样：2026-12-19 UTC。报告只涉及当前 Cloud executor。它不把 Mac CLI 的本地 rollout 结果作为 Cloud 证据。来源文件、命令输出、脱敏 Probe 摘要及 SHA-256 位于 docs/reports/g7/cloud-root-cause-evidence/。

## 结论

当前阻断有两个彼此独立的根因：

1. **平台出口策略阻断官方 Cloud 列表请求。** Cloud 环境状态报告网络策略为 restricted/enforced，chatgpt.com 不在有效允许域名中。官方 codex cloud list --env … 被代理返回 403 Domain forbidden，请求未到达账户权限检查；因此不能据此判断账户本身有权/无权查看任何 Session。
2. **本地 app-server 没有可用状态库或会话文件。** /home/agent/.codex 由当前执行用户拥有（uid/gid 1000，mode 0700），但其 overlay 挂载为只读。state_5.sqlite、WAL/SHM 和 sessions、threads、history 均不存在。app-server 初始化需要打开/初始化该状态库，因无法打开/创建而失败。当前容器没有可读取的本地 Codex rollout 数据。

宿主确实向当前进程注入 UUID 形状的 CODEX_SESSION_ID 与 CODEX_THREAD_ID（本报告只记录是否存在、长度和格式，不记录值）。这提供了当前执行上下文的标识线索，但并无已验证契约证明它们等同于可经 Codex Cloud 列表/Usage API 查询的 thread/session ID。它们本身不含 Token 记录。

因此当前环境无法建立自动采集原型：缺的是可访问的数据入口，不是 usage.py 的解析能力。上一轮合入 main 的 Cloud 0.179.0 最小 task/resume 样本报告用量全零且没有本地 rollout，不能作为真实 Token usage；本报告不重复创建任务或复测该样本。此前历史 Mac 本地 CLI/rollout 证据与本次 Cloud 证据分开。

## A. 网络和 HTTPS 根因

| 检查 | 观察 | 结论 |
|---|---|---|
| Cloud 环境网络配置 | provider cloud，phase running，connectivity connected；网络策略 restricted 且 enforced；有效 allowlist 不含 chatgpt.com | 已确认由平台应用的受限 egress 策略 |
| 本地 DNS | getaddrinfo(chatgpt.com) 返回 gaierror / resolver errno -3；没有地址 | 容器 resolver 没有返回目标域名记录 |
| HTTPS HEAD | 经 Cloud 出口代理到 https://chatgpt.com/ 得 HTTP/2 403；remote IP 172.31.2.189，TLS verify result 0，响应 server: envoy | TLS 验证成功，HTTP 请求被代理拒绝；不是证书验证失败 |
| 官方 CLI 请求 | codex cloud list 对 /backend-api/wham/environments 返回 403，文本 Domain forbidden；stdout 0 bytes | 与环境 allowlist 的缺项一致；失败发生在账户授权结果可观察之前 |
| 响应头 | HTTP/2 403、Envoy、text/plain、content-length 16；日期/原始头在证据文件 | 未发现额外公开错误码或账户权限细节 |

CLI 使用第一方 `codex cloud list` 命令（当前 CLI 将该命令组标为 experimental）；app-server 命令组也标为 experimental。它们不是稳定 API 保证，本任务没有直接调用内部 backend URL。DNS 查询失败和代理 403 是不同事实：容器 resolver 没有返回地址；HTTP 请求则从出口代理收到 Envoy 的拒绝响应。不能据此证明代理已经解析或连接上游主机，也不能把 DNS 失败单独解释成账户或 MAEF 故障。

## B. 本地数据、文件与沙盒

| 项目 | 观察 | 分类 |
|---|---|---|
| 执行身份 | uid=1000、gid=1000，与 .codex 目录 owner 一致 | 不是 Unix 用户所有权不匹配 |
| Codex home | /home/agent/.codex，mode 0700；所在文件系统 overlay 挂载为 read-only | 宿主只读文件系统约束 |
| app-server 数据库 | state_5.sqlite 不存在；WAL、SHM 不存在 | 当前环境没有 app-server 状态数据库 |
| 会话历史目录 | sessions、threads、history 均不存在 | 当前本地环境无此类历史数据 |
| app-server | 正式 CLI 初始化错误为 unable to open database file | 初始化因状态库缺失且挂载只读而失败；没有可用 thread/list 服务 |
| 环境注入 ID | 当前进程有 UUID 形状的 Session/Thread ID；实际 ID 未输出 | 只具备标识线索，不具备 usage 数据或已验证 API 映射 |

Probe 仅检查目录/file metadata 和 statvfs，没有读取 SQLite、WAL、认证文件、config、Session 正文或任意其他用户数据，也没有尝试写入/改权限。完整摘要在 root-cause-summary.json，app-server 原始错误在 app-server-read.stderr.txt。

## C. 官方接口和可达性矩阵

| 入口 | 官方能力证据 | 当前环境实际状态 | 能否用于本轮自动统计 |
|---|---|---|---|
| Codex CLI cloud list | 随 CLI 提供的 Cloud task 查询命令 | 实际调用 403 Domain forbidden | 否；网络策略挡在账户授权检查前 |
| Codex CLI Cloud 0.179.0 任务 | 已合入 #124 的真实最小 Cloud task/resume 记录 | thread/resume 标识可复用，但 usage 全零且没有 rollout | 只能确认最小任务控制路径；不能统计 Token |
| app-server thread/list、thread/read、thread/turns/list | 当前 CLI 生成的公开 protocol schema 有相应方法 | server 在处理 request 前无法初始化本地状态库 | 接口定义存在，当前服务不可用；本 CLI 的 app-server 命令组标为 experimental |
| app-server account/usage/read | CLI protocol schema 与 [OpenAI Codex 公共协议源码](https://github.com/openai/codex/blob/228aae5e05dec4fc82fef2cac39c74659d197b25/codex-rs/app-server-protocol/src/protocol/common.rs)定义此方法；线程 usage schema 包含 Token、model 和 Credits/native USD 等字段 | 当前 app-server 未启动成功，未发出账户/Thread usage 请求 | 不能确认当前账户授权、字段值或 Cloud thread 可见性 |
| 当前运行时注入 Session/Thread ID | 当前进程环境变量有 UUID 形状的值 | 可确认变量存在，未打印其值 | 仅当前执行身份线索；不能枚举 Session 或读 usage |
| 本地 rollout/SQLite | Codex app-server 本地读取需其状态及历史存储 | 文件缺失，根文件系统只读 | 无数据可读 |

schema 和公共源码只证明协议/方法有定义，不证明本环境服务能启动、账户授权有效、Cloud thread 会返回或字段非空。account/usage/read 字段 schema 中的 nativeUsageUsdMicros 不等于已读到实际费用；Credits 或 estimates 也不能代替 Token 或结算金额。字段摘要与精简 schema 原件保存在 docs/reports/g7/cloud-evidence/。

## 用户可访问 Session 与失败分类

- **当前环境没有本地 Session 内容：** 证据为标准 history dirs 与 state DB 不存在。
- **当前环境没有网络权限访问 Cloud task 列表：** 已确认为 egress allowlist 阻断，403 发生于平台代理层。
- **账户授权状态未知：** 网络阻断前没有得到认证/授权响应；不能归类为用户账户缺少权限。
- **平台是否有公开的原始 Cloud usage API：** 公开 app-server protocol 有 account/thread Usage 方法；没有证据显示它是独立的 Cloud 托管 Session 导出 API。官方 CLI Cloud 任务查询命令存在（命令组标为 experimental），但本环境不可达。故“官方接口存在”与“Cloud 原始事件接口公开且当前可用”必须分开。
- **其他用户 Session 可见范围：** 未请求全账户 session listing，未发现当前 thread 到官方 usage endpoint 的映射；保持未知。没有读取任何其他用户 Session。

## 最小所需管理员/宿主能力

不用交付或读取任何凭据。要继续有真实数据的 Cloud 验证，至少需要以下两条路径之一：

1. **官方 CLI Cloud 列表路径：** Cloud 管理员在 egress policy 中允许精确域名 chatgpt.com（当前第一方 CLI 实际目标），并由宿主为此 executor 提供已登录且只限当前用户可见范围的 CLI 调用上下文。不要提供 token 文件或扩大到通配域；先用官方 codex cloud list 验证返回。
2. **官方 app-server 本地/托管路径：** 宿主提供一个可用的 Codex app-server endpoint（优先，最小暴露 metadata-only thread/list/read 与经授权 account/usage/read），或 provision 该 Cloud Session 对应的 app-server state/history 存储供官方 app-server 运行。当前 /home/agent/.codex 位于只读 overlay 且没有 DB/历史；仅改变 Unix 文件 mode 不够，必须由宿主提供持久存储/服务并对当前用户范围授权。

若只开放 CLI list 域名但没有账户可见性，数据仍可能为空；若只提供 SQLite 路径但不提供有效官方 app-server/auth context，也无法查询账户用量。宿主权限满足后，才可做最小真实 Session 读取，验证 event id、turn、model、parent-child 覆盖与 native usage。是否授予这些能力由环境/工作区管理员决定；本次没有发起提权或策略修改。

## 本分支验证产物与复核范围

本轮只增加只读根因 Probe 和范围/隐私测试，没有实现 Cloud Usage Reader：目前没有可访问的真实 Cloud 事件供其读取和独立复算。`scripts/g7_cloud_usage_probe.py` 的 thread/list 请求已限定 `currentAccountOnly=true` 和当前工作区；本轮 app-server 在初始化时失败，因此该请求实际未发送。根因 Probe 复用已保存的官方 Cloud 列表 403 错误证据，不重复把宿主注入的环境标识放入进程参数。测试覆盖标识值不落盘、本地文件内容不读取、Cloud 列表证据复用及账户/工作区过滤。SHA 清单列于证据目录。

## G7 Cloud 现状与下一步

- 当前 Session 标识：PARTIAL（只有宿主注入 ID 形状；稳定 ID 语义和映射未证明）。
- 自动枚举 Session：当前环境 BLOCKED（Cloud list 出口策略）；本地状态源 ABSENT。
- 读取真实 Token/每轮增量/模型/子 Agent：未取得真实记录，保持 UNKNOWN。
- 跨进程恢复：已合入的 0.179 Cloud 最小任务证明 resume 标识可复用，但其 usage 全零；不能说 Cloud usage 恢复通过。当前环境 app-server 无法恢复任何本地 Thread。
- 费用：未取得账户返回；Credits、estimated USD 和 native USD 均 UNKNOWN。
- 持续采集、去重、数据源故障保留已有结果：没有 Cloud 事件/游标，尚不能验证；MAEF 核心已有去重与 unknown 逻辑，不据此宣称 Cloud adapter 可用。

解除管理员级阻断后，再由独立 Reviewer 审查 Cloud 适配器和独立 oracle；本报告没有实现 Cloud reader，因为当前不存在可读取的真实来源。PR #124 已于 2026-12-19 合并到 main，本报告在独立 research/g7-cloud-access-root-cause 分支中追加，不改 main、正式版本或消费项目。
