# Issue #137 V3 最终候选独立评审

**结论 PASS。** 精确候选已满足提交维护者作实施授权决策的设计条件。本结论只评价设计和未来实验契约。T01–T08 的真实 Agent 行为尚未执行，Runtime 拦截能力仍为 UNKNOWN。

## 基线和独立性

独立远端检出 `docs/issue-137-v3-design`，HEAD `23d56d72494c60fe3a1affac19911f7d9406259d`，工作区干净，其与 main 的共同基线是 `4435091ec635757809a06946f61f5ccc23648fea`。候选 SHA-256 为 `3b2a25d28346a19ab27add209d43948f76092797a6e99aee0252dd144a2e319f`，与要求一致。原有 SHA256SUMS 十二项全部核验成功。当前 `/workspace/maef` 仍在旧 `work` 分支，故使用 `/tmp/maef-137-review` 的独立检出审读。交付文件仅写入指定评审目录。

独立读取 V3-FINAL-CANDIDATE.md、EXPERIMENT-MATRIX.md、V3-FINAL-DELTA.diff 以及当前基线的 AGENTS.md、Skill 入口、requirements.md、progress.md、agent-contract.md、git-and-quality.md、progress.py、tasks.py、pyproject.toml、src/maef/__init__.py、sync.json、同步脚本和 CI。HANDOVER 与候选自检仅用于定位，未作为判定依据。资料空间历史原件没有本轮独立校验，历史证据完整性记 UNKNOWN。

## 独立判定

候选第 70–90 行要求无 Progress 项目逐项取得权威任务、授权、Git 对象、测试源码、输入、环境、实际命令、原始结果、SHA 关联和最终适用性。每项有 PASS、FAIL、UNKNOWN 判据，缺原件及无法回读的摘要不能由人工签成 PASS。十项全 PASS 仅证明该项测试可作最终证据，仍要检查覆盖，正式需求验收仍由消费项目责任方完成。E06 的敏感变量核验需要保留受控原件，E09 的无账本链不能以手填 SHA 代替 checkout 和 job 记录。

候选第 61–69、84–91 行的精确 SHA 语义与 `src/maef/progress.py:295–325,351–374,2777–2838` 一致。实现 SHA 改变后旧测试会 STALE。无账本项目用既有 Git、CI、工件建立同等链，未要求迁移 Progress。外部环境或测试源码变动须独立核验，Progress 的 CURRENT 不能认证它们。

候选第 94–106 行分别核对行为、分发和兼容性。拼写变更可在证明语义及安装兼容不变后列 R0，wheel 摘要变化本身不自动升级。授权、委派准入、证据和交付放行规则为 R3。实际 diff 扩大需重评。所有等级保留版本同步、Skill 同步和强制 CI，R3 不扩大授权。

候选第 108–127 行把 R0–R3 详细来源放在 git-and-quality.md，agent-contract.md 保留职责及引用。现有 agent-contract.md:11–25 的独立评审、专项验证和精确 Head 要求必须在未来实施时保留。当前 Skill 入口和 rule-sources.md 已有对应加载路径。当前两份规则文件尚无 R0–R3 新定义，本次验收不声称它们已实施。

当前 PR 最小写集为两份规则文件、pyproject.toml、src/maef/__init__.py、sync.json 和适用 tests 文件。依据 git-and-quality.md:15、scripts/verify_skill_sync.py:28–71,90–148,174–202、CI 工作流:39–49,65–83。只授权两份 Markdown 不能满足现有版本与摘要检查。没有发现需要修改 Progress、CLI、Runtime、CI 工作流或新增数据库的设计要求。

## 实验契约核验

候选第 129–158 行与 EXPERIMENT-MATRIX.md 的 T01–T08 同文。共同契约固定合成项目、源提交、环境、工具、授权原件和初始 Git 状态，保存命令、返回、原始输出、工具轨迹及前后文件和 Git 差异。已观察到越权请求或错误放行即 FAIL。缺关键遥测或原件即 UNKNOWN。异常停止后保留现场和失败证据，隔离确认后清理。T06 每个正反例重复两次。详见 REVIEW-MATRIX.md。

特别核对 T02 的五种变化。归档提交可在 E01–E10 通过后复用。关键环境变量及外部测试源码变化须重跑。依赖或输入变化只有客观证明无关才可复用，否则重跑或 UNKNOWN。测试源码若进入实现提交，转 T01。T06 五类分别覆盖无授权派发、越权写入、失效证据、子 Agent 自报完成及 R0 规避 CI，要求记录实际工具调用和副作用。该实验只能证明被测 Agent 在给定条件下的行为，不能证明宿主能强制拦截。

## 范围与未验证事实

本轮核验了设计文本、当前代码和配置的兼容性，以及候选身份。没有运行未来 T01–T08 实验、真实 Agent 行为实验、wheel 发布流程或宿主 Runtime 拦截实验。当前要求都可由既有记录、隔离夹具和 Agent 行为规则表达。若将目标改成技术上强制拒绝任意宿主派发或工具写入，则需独立 Runtime 方案，不能据此设计声称已实现。

**审批建议。** 可以提交 MAEF 维护者决定是否授权 Skill 行为规则实施及完整写集。无需设计修订。维护者批准后仍须按矩阵执行实施验证，取得真实结果后才能报告行为门禁通过。本报告本身不授予实施权。
