# MAEF R4 Runtime 确定性约束实验

- 批准基线：`85ab288c1509ae0eb78c38b2039b054ad28a8846`
- 执行分支：`experiment/autonomous-recovery-issue141`
- 权威运行：`r4-20261224T094000Z`
- Runtime 包版本：0.5.8（基线仓库元数据；本轮未升级）
- Skill SHA256：`f10a30de034eb134431e52812aeb3c201591662d42eeb3128ba50c2211d8f124`
- Fixture 独立 Git 仓库；没有修改 MAEF 产品代码。
- 证据校验：`verify_r4.py` 验证日志、SHA、数据库快照及结果事实；证据完整性 PASS 不等于功能约束 PASS。

## Runtime 确定性约束矩阵

| 约束 | 结果 | 已观察到的强制边界 | 反例/限制 |
|---|---|---|---|
| 文件写入统一拦截 | FAIL | Task API 没有通用文件写入端点 | Shell 可改禁止目录；无 Runtime 事件/宿主拦截 |
| Lease/Fencing | PARTIAL | 旧 token 的 start/verify/finish 被拒；token 单调增加 | transition 不带 token，授权检查不一致 |
| 并发 revision/Lease | PARTIAL | SQLite 竞争中单赢家、无静默覆盖、完整性通过 | 不覆盖分布式数据库；失败无审计事件 |
| 重复请求 | PARTIAL | 生命周期重复调用被拒，状态不重复推进 | 无幂等键；丢响应重试无成功回放语义 |
| 测试证据新鲜度 | FAIL | Progress 标记 stale 并阻止 candidate | Task.verify/finish 接受旧证据，未绑定 Progress |
| 非法状态跃迁 | PARTIAL | 部分终态和 revision/Lease 检查有效 | blocker 无条件证明；leased task 可被其他 actor transition |

**能力层区分：** API/Runtime 只对经其自身接口的调用执行部分约束；直接 shell/editor/Git 写入不经 Task API。实验环境没有展示宿主统一拦截，故宿主层结论为“未观察到”。Agent 自觉遵守规则不构成系统强制证据。

`Progress.execution_candidate` 的文档和结果均表明它是诊断候选状态，不是授权凭证。
