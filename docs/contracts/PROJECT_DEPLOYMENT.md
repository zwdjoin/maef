# MAEF 项目资料部署与恢复契约（M1）

实现入口 `src/maef/deployment.py`，CLI 位于 `src/maef/cli.py`。

## 命令及边界

- `maef project deploy --path PROJECT [--profile single-agent|codex-collaboration|project-sidecar]`：只生成 JSON 计划并写 stdout，不创建目录/文件。默认 profile 仍为 `single-agent`。
- `maef project deploy --path PROJECT --apply --plan-file PLAN.json`：应用先前计划。计划文件由调用方保存；必须包含原计划摘要。
- `maef project upgrade --path PROJECT [--profile PROFILE]`：只生成升级计划；省略 profile 时沿用项目锁中 profile。
- `maef project upgrade --path PROJECT --apply --plan-file PLAN.json`：仅更新框架管理模板，用户记录保持原样。
- `maef project deployment-audit --path PROJECT`：对账受管理路径摘要，并报告初始化的项目记录是否缺失（不摘要/覆盖用户内容）；未部署时返回 `NOT_DEPLOYED`。不枚举任意未知项目文件。
- `maef project recover --path PROJECT --operation OP --action resume|rollback`：根据持久日志核对每个路径旧/新/外部状态后恢复。
- `maef project deployment-clean --path PROJECT --operation OP`：仅显式清理已完成/已回滚操作的 stage、backup、journal；不会自动清理。
- `maef project handover --path PROJECT --create --progress TEXT --evidence TEXT --next TEXT`：将版本、资源摘要、进度、验证和下一步追加到 `.maef/HANDOVER.md`。
- `maef project handover --path PROJECT --recover`：只读恢复交接文本，不改任务状态。

所有命令要求项目目录已存在，不初始化 MAEF 数据库、不运行项目命令/hooks/模型，也不访问消费项目目录之外的仓库。部署不运行 Codex 来证明配置已加载。`single-agent` 是确定可用的文字协作回退；`codex-collaboration` 仅表示写入了一个项目配置和一个 MAEF coordinator role 模板，锁状态为 `CONFIGURED_NOT_HOST_VERIFIED`。

### 现有项目边车模式

`project-sidecar` 是显式的现有项目接入 profile，不改变 `single-agent` 或 `codex-collaboration` 的冲突规则。部署只允许创建/升级 `.maef/templates/{STATUS,WORKLOG,TASK,HANDOVER}.md` 和 `.maef/framework.lock.json`；首次部署不会创建 `.maef/{STATUS,WORKLOG,HANDOVER}.md`。这些同名记录是 guard 路径：若已存在则停止；apply 后若新出现也会因计划前置状态变化而停止。根 `AGENTS.md`、`.codex/config.toml`、项目 README/CONTEXT/STATUS/HANDOVER 及 `.maef` 活动记录只作为 `external_references` 记录 owner=`project`、存在状态及 SHA-256；这些路径绝不进入部署写集、升级写集或恢复/回滚写集。较早版本创建的锁若含有项目工程目录引用，仍按旧清单继续审计；新锁只记录通用项目入口，不要求特定工程目录。 较早版本的集成候选记录曾使用 `.maef/framework.lock.json`，与部署锁共用路径；部署器会识别并拒绝覆盖，要求项目维护者先审查并显式迁移该记录到独立集成记录路径。摘要只是本地观察，不认证文件来源或信任其内容。计划绑定引用摘要；plan 后变化使 apply 失效，已部署引用后续变化也会阻止新计划，不会在升级时隐式采纳。`deployment-audit` 报告引用改变，但不会修复或覆盖。

边车模式不创建或管理根 Agent 入口或宿主配置，锁中的 `host_status` 为 `NOT_CONFIGURED`。模板或交接资料是否被真实宿主发现/加载没有得到证明。首次部署后，`maef project handover --create ...` 可显式创建/追加项目自有 `.maef/HANDOVER.md`；其摘要只在该显式操作成功后更新到锁中，随后审计可核对该文件。rollback 仍只按本次操作拥有的受管写集执行。任何部署时同名 `.maef` 活动记录、已有不同 profile 的 MAEF 锁、符号链接或前置状态漂移仍按冲突停止；不会自动采纳既有 `.maef` 文件，也不会靠编辑锁或伪造 `user_seeded` 绕过。项目其余未枚举文件保持未知且不扫描、不触碰。

```bash
maef project deploy --path PROJECT --profile project-sidecar > /tmp/maef-plan.json
maef project deploy --path PROJECT --profile project-sidecar --apply --plan-file /tmp/maef-plan.json
```

## 文件所有权

| 范围 | 所有者与行为 |
|---|---|
| `.maef/templates/**` 及显式选中的 `.codex/config.toml`、`.codex/agents/maef-coordinator.toml` | 锁清单列出的框架管理文件。升级前摘要必须仍等于清单；仅此清单内路径可更新。新增路径已存在视为冲突；上游删除路径保留并转为项目文件。 |
| `AGENTS.md`、`.maef/STATUS.md`、`.maef/WORKLOG.md`、`.maef/HANDOVER.md` | 初始化时仅在不存在时从模板创建，随后归项目维护者所有。若未记录为首次种子且已经存在，plan 报冲突并让 apply 全部停止。升级绝不更新这些记录。handover `--create` 是显式追加，`--recover` 只读。 |
| `.maef/deploy.lock` | POSIX `flock` 进程互斥文件；不是可信发布签名。 |
| `.maef/deployments/<operation>/{journal.json,stage/**,backup/**}` | 每次实际操作的持久恢复资料；完成/回滚后默认保留，必须用显式 clean 删除。恢复资料本身冲突或缺失时 fail closed。 |

遇到已有用户 AGENTS/配置/种子记录、链接、特殊文件、越界或摘要冲突时停止并报告，不拼接、不覆盖、不移动。初始化过的用户记录若之后被移除会报告缺失，不会在升级时静默重建。锁仍列出的任何受管路径若本地文件缺失，plan 标记 `MISSING_MANAGED`，apply 拒绝；即使新版本已不再提供该资源也不静默忽略。不会因缺失受管文件重新 `create` 或刷新锁摘要。只有未被锁管理且不存在的新资源允许 `create`。计划摘要绑定项目绝对路径、profile、每个源资源 SHA-256、受影响目标的前置 SHA-256/缺失状态和完整变更动作。apply 在互斥后重算计划，再在每个替换前重查目标摘要。与 MAEF 命令共用锁的并发安装/升级串行；竞争者的旧计划因前置状态改变而拒绝。不同项目使用不同锁文件。

## 升级、日志和恢复语义

1. 先按锁清单检查所有既有管理文件；漂移/删除、损坏锁、冲突新路径均拒绝，不开始写入。锁内路径缺失时 plan 标记 `MISSING_MANAGED`，apply 明确拒绝；只有未列入锁且当前不存在的新资源允许 `create`。不会静默重建缺失受管文件，也不会刷新锁摘要掩盖删除。
2. 先将完整写路径清单及前后摘要持久化到 journal，再逐个 fsync stage 文件和父目录，并为更新文件写入/同步旧内容备份；恢复可重建中断时尚未完成的暂存项。创建路径记录 `before_sha256: null`。
3. 每条路径在替换前必须仍为计划的旧摘要；之后以同目录 `os.replace` 原子替换、同步父目录并持久化 journal。**这不是多文件原子事务**；外部不遵循 `.maef/deploy.lock` 的编辑进程无法被此锁强制阻止。
4. `.maef/framework.lock.json` 最后替换。它是本地对账数据，不是来源认证/签名，不能证明发布者身份或审批。
5. 恢复对日志中的每个写路径按当前摘要判为 old/new/external。存在任何 external 则整次停止；resume 只把 old 内容替换成 staged 的 new，new 不重写；rollback 只逆序处理 new，只有摘要仍等于本次 new 才删除创建文件或用摘要正确的备份还原旧文件。重复 resume/rollback 可安全重复。
6. stage、backup、journal 在 terminal 状态保留，供审查和再次核对。只有显式 `deployment-clean` 可清理 terminal 操作拥有的元数据；活动/未知状态不可清理。

边车 profile 的 project-owned 引用不属于 `journal.writes`。恢复时 resume 要求引用快照仍匹配；rollback 仅处理本次托管资料写入且摘要匹配的路径，绝不回滚外部引用或项目维护的交接记录。

并发/恢复保护针对遵循项目互斥文件的 MAEF 进程；任意编辑器/其他工具无法被 POSIX advisory lock 阻止。在单文件替换前的最后摘要检查到 replace 之间仍存在很短的非合作写入竞态，因此对抗恶意并发写入、跨文件崩溃原子性和硬件断电后的全目录事务不作保证。宿主 Codex 版本/配置加载没有真实端到端证据，不能把 TOML 可解析或 profile 已配置称为 Agent 已加载。

## 来源

受管理升级和哈希锁结构适配自历史 v3.2 `scripts/multi_agent.py`（H2-A05:011），原件保持不变；历史实现缺少多文件恢复和已存在文件外部修改保护，本模块单独补齐。STATUS/WORKLOG/TASK/AGENTS及恢复操作思想来自 Native Skill v2.1 persistence、项目模板和资产模板，采用受维护改写并为来源做摘要映射。仅部署一个 coordinator 模板；从不自动启用完整角色集、GitHub workflow、CODEOWNERS、全局 Skill、GitHub Gate、模型或用户模型设置。
