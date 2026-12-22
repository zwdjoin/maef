# V2-A 证据审计矩阵

结论词：PASS / PARTIAL / FAIL / UNKNOWN / NOT_APPLICABLE。哈希均指已归档 `docs/reports/issue-136-v2-deterministic-gate/`。

| 审查对象 | 原始证据 | 独立复核动作 | 结论 | 限制 |
|---|---|---|---|---|
| 源码 SHA | `ENVIRONMENT.md`; `/tmp/maef-v2-source` | 复读 HEAD 和 clean status，`756d72c` 匹配 | PASS | 仅当前仍可访问的临时环境 |
| Python/MAEF 版本 | env log, `pip show`, `maef --version` | 复查 Python 3.12.14、maef-core/CLI 0.5.7 | PASS | 版本不等于来源 |
| 安装来源 | env log/direct_url; current direct_url | 发现归档 cat 路径错误；正确路径现读得 `file:///tmp/maef-v2-source` | PARTIAL | 原 log 失败；wheel 不保留，无法独立重算 wheel SHA |
| SHA 清单 | 主 SHA256SUMS / fixtures/SHA256SUMS | 在各自目录运行 `sha256sum -c`，142/142、50/50 | PASS | 从 repo root 用相对路径调用会失败；清单约定从所属目录运行 |
| fixture 标记与输入 | fixtures 定义、snapshot、SHA 清单 | 核对所有定义有 marker；23 个 CLI input 字节与归档 payload 相同 | PASS | raw schema payload 通过配套标记定义文件标记，因额外字段会违反 Progress schema |
| B01–B10 命令/输出 | 各 `logs/B*.log`、`B*.md` | 核对精确 argv、stdout/stderr/退出码/状态 | PASS | B02 的授权因果范围另见 F-02 |
| B01 就绪候选 | B01 fixture/log/manifests | 核对 VALID/OK、candidate true、查询前后不变 | PASS | candidate 是诊断信息 |
| B02 授权状态 | B02 fixture/log | 发现 PROPOSED+PLANNED 阶段混杂；补测 B02-R1/R2/R3 | PARTIAL | R1 未落账可 query；R3 unsupported |
| B03 依赖 | B03 raw log | 核对 blocked false 与独立 READY true；recover 1 有明确原因 | PASS | 不代表 Agent 会自主选择 |
| B04 verification inputs | 两个 fixture/log | 未声明为 UNKNOWN/false；明示空列表 CURRENT/true | PASS | 范围限当前记录模型 |
| B05 required tests | 三 fixture/log + 既有测试 | NOT_RUN/FAIL false、PASS current true；既有测试扩展覆盖 stale/unknown/missing | PASS | 未执行 fixture test 命令 |
| B06 七阶段 | 七个 fixture/log | 逐项 stage/candidate 与报告一致 | PASS | 只检验本地 candidate 映射 |
| B07 read-only | B07 before/after | 查询不改 fixture 文件；authority note 保留 | PASS | 未验证宿主写入阻止 |
| B08 五子项 | B08a–e logs/manifests | valid/no-ledger/malformed/independent/repeat 查询一致 | PASS | recover 缺 checkpoint 是 needs revalidation |
| B09 atomic refusal | stale revision raw log + ledger SHA | 同一 SHA、revision 1、最终 valid | PASS | 仅 stale-revision 冲突路径 |
| B10 explicit query | 两次 tasks 输出 | revision 1→2 由显式 fixture update 引发 | PASS | 不验证自动触发/调度 |
| 14 targeted tests | `regression-targeted.log` | 对照命令、Ran 14、OK | PASS | 不是 V2-B 宿主测试 |
| 153 Progress tests | `regression-full-progress.log` | 对照命令、Ran 153、OK；无 skip/error | PASS | 不是全仓/宿主测试 |
| 副作用 | before/after manifests、side-effect report | 对照 B01–09 hash/status 一致；B10 变更来自显式 record | PASS | 合成项目范围 |
| L1 模型能力 | V1 decisions | 只存在当次决策记录 | PARTIAL | 非 MAEF 确定性能力 |
| L2 MAEF 规则支持 | Skill/Progress docs | 可指导/记录行为 | PARTIAL | 不证明运行时实际加载或强制 |
| L3 确定性门禁 | 本轮 CLI+测试 | Progress ledger/task-local checks 可复核 | PASS（所测范围） | 不能覆盖 GATE/Runner 未实现机制 |
| L4 runtime 强制 | 无实际执行/Lease telemetry | 未观察宿主执行链 | UNKNOWN | 必须有真实 Runtime 和可审计执行拦截 |
