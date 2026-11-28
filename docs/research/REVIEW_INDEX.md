# HIST-001 正式评审资料索引

状态：**REVIEW MATERIALS / 未批准**。本索引及原文摘录仅用于正式评审准备；不授予ADR批准、P0-01实施、代码迁移、生产使用或UIM升级权限。

## 当前优先级：HIST-002 历史成果补全

用户已将完整历史恢复置于EVID-04和原型新增开发之前。请优先阅读[HIST-002对账](/Users/zwd/work/project/maef/docs/research/HIST-002-历史成果补全对账.md)、[全量台账](/Users/zwd/work/project/maef/docs/research/HIST-002-全量文件台账.md)、[30能力矩阵](/Users/zwd/work/project/maef/docs/research/HIST-002-能力对照矩阵.yaml)和[恢复优先计划](/Users/zwd/work/project/maef/management/tasks/HIST-002-恢复优先开发计划.md)。

本轮补全v3.2/v3.3/policy starter材料范围；下文HIST-001保留原证据边界，不当作对全部历史成果的否定。先隔离恢复原件/原测试，再做专项验证和真正缺口开发；批准状态不变。

## HIST-001 上轮入口（历史记录）

本轮起点97766e6c07365835c726c6c3f6f6bde031f6b9c6；已重新核对源成果13306414和实际测试，不改变其原文快照。十项ADR原件仍PROPOSED，附录A仍是13306414的逐字原文。

- [证据复核与验收边界](/Users/zwd/work/project/maef/docs/research/HIST-001-证据复核与验收边界.md)：17项逐符号/测试定位、15/49/26重跑、缺陷复现、新C-04和覆盖缺口。
- [十项ADR评审意见](/Users/zwd/work/project/maef/docs/decisions/HIST-001-ADR评审意见.md)：02/08建议接受，01/03/04/05/07/09建议修改后接受，06/10建议暂缓；均非批准。
- [P0-01契约v2](/Users/zwd/work/project/maef/docs/research/HIST-001-P0-01-只读知识对账契约草案.md)：本轮完善身份/版本/重复/来源/过期/幂等/中断/审计及19族33场景。附录B与当前v2原件一致；v1原文仍可从97766e6读取。
- [分阶段执行计划](/Users/zwd/work/project/maef/management/tasks/HIST-001-分阶段执行计划.md)：独立证据/夹具任务可立即开展；每个核心实施任务列出具体Q/ADR条件，不把整个计划笼统等待批准。
- 本轮实际命令/结果：quality/reports/HIST-001/recheck/commands.json；SQLite/知识边界独立探针是研究证据，不是P0实现验收。

当前待裁决最小包：限定ADR-01/02和08/09边界；静止快照+独立audit入口+显式预算/退出码；全.md/关系检查/双摘要策略；另行明确核心实施授权。本轮未迁移或修改核心/UIM，不发布、不合并main。

## 1. Git 绑定与交付定位

- HIST-001 源提交：`13306414b8d9a942dd577ba19166375b8ff749af`。
- 评审分支：`review/hist-001-reuse-migration`；origin：`git@github.com:zwdjoin/maef.git`。
- 准备开始时本地HEAD与远程该分支均为上述源提交，工作区干净。main仍为`14e5239dec0342e752e1aaddc84c33e204530828`，v0.1.0标签对象仍为`1d6d13535984d349ff35570cffe80c09e451d5f4`。
- 源提交的Python CI和Docs CI均已实际核验success；证据见quality/reports/HIST-001/review-preparation-check.json。
- 本次资料准备产生源提交之后的文档提交，不修改源提交；本索引中的历史原文均从`git show 13306414b8d9a942dd577ba19166375b8ff749af:<path>`提取，GitHub链接固定该SHA。
- 本次补充P0-01草案不在源提交中，使用下述SHA256清单绑定内容；承载索引和草案的实际资料提交用`git log -1 --format=%H -- docs/research/REVIEW_INDEX.md`定位，并在交付消息中提供，避免文件内自引用commit hash。

## 2. 十项 ADR：ID、标题与完整路径

全部状态PROPOSED，批准人/证据为空。下表链接为固定源提交的完整原文；附录A逐字摘录同一原文，便于将单个索引交给无法访问仓库的评审会话。摘录是只读评审副本，不构成新的规范；原始文件与其Git blob是权威来源。

| ID | 标题 | 完整本地文件路径 | 固定提交原文 |
|---|---|---|---|
| ADR-HIST-001-01 | Git与SQLite权威边界 | [/Users/zwd/work/project/maef/docs/decisions/ADR-HIST-001-01-Git与SQLite权威边界.md](/Users/zwd/work/project/maef/docs/decisions/ADR-HIST-001-01-Git与SQLite权威边界.md) | [原文](https://github.com/zwdjoin/maef/blob/13306414b8d9a942dd577ba19166375b8ff749af/docs/decisions/ADR-HIST-001-01-Git%E4%B8%8ESQLite%E6%9D%83%E5%A8%81%E8%BE%B9%E7%95%8C.md) |
| ADR-HIST-001-02 | 知识管理与SessionBridge分层 | [/Users/zwd/work/project/maef/docs/decisions/ADR-HIST-001-02-知识管理与SessionBridge分层.md](/Users/zwd/work/project/maef/docs/decisions/ADR-HIST-001-02-知识管理与SessionBridge分层.md) | [原文](https://github.com/zwdjoin/maef/blob/13306414b8d9a942dd577ba19166375b8ff749af/docs/decisions/ADR-HIST-001-02-%E7%9F%A5%E8%AF%86%E7%AE%A1%E7%90%86%E4%B8%8ESessionBridge%E5%88%86%E5%B1%82.md) |
| ADR-HIST-001-03 | 任务状态与Coordinator适配 | [/Users/zwd/work/project/maef/docs/decisions/ADR-HIST-001-03-任务状态与Coordinator适配.md](/Users/zwd/work/project/maef/docs/decisions/ADR-HIST-001-03-任务状态与Coordinator适配.md) | [原文](https://github.com/zwdjoin/maef/blob/13306414b8d9a942dd577ba19166375b8ff749af/docs/decisions/ADR-HIST-001-03-%E4%BB%BB%E5%8A%A1%E7%8A%B6%E6%80%81%E4%B8%8ECoordinator%E9%80%82%E9%85%8D.md) |
| ADR-HIST-001-04 | 签名审批与Agent自述可信边界 | [/Users/zwd/work/project/maef/docs/decisions/ADR-HIST-001-04-签名审批与Agent自述可信边界.md](/Users/zwd/work/project/maef/docs/decisions/ADR-HIST-001-04-签名审批与Agent自述可信边界.md) | [原文](https://github.com/zwdjoin/maef/blob/13306414b8d9a942dd577ba19166375b8ff749af/docs/decisions/ADR-HIST-001-04-%E7%AD%BE%E5%90%8D%E5%AE%A1%E6%89%B9%E4%B8%8EAgent%E8%87%AA%E8%BF%B0%E5%8F%AF%E4%BF%A1%E8%BE%B9%E7%95%8C.md) |
| ADR-HIST-001-05 | QualityGate与代码测试证据绑定 | [/Users/zwd/work/project/maef/docs/decisions/ADR-HIST-001-05-QualityGate与代码测试证据绑定.md](/Users/zwd/work/project/maef/docs/decisions/ADR-HIST-001-05-QualityGate与代码测试证据绑定.md) | [原文](https://github.com/zwdjoin/maef/blob/13306414b8d9a942dd577ba19166375b8ff749af/docs/decisions/ADR-HIST-001-05-QualityGate%E4%B8%8E%E4%BB%A3%E7%A0%81%E6%B5%8B%E8%AF%95%E8%AF%81%E6%8D%AE%E7%BB%91%E5%AE%9A.md) |
| ADR-HIST-001-06 | 原生子Agent与CodexRunner职责 | [/Users/zwd/work/project/maef/docs/decisions/ADR-HIST-001-06-原生子Agent与CodexRunner职责.md](/Users/zwd/work/project/maef/docs/decisions/ADR-HIST-001-06-原生子Agent与CodexRunner职责.md) | [原文](https://github.com/zwdjoin/maef/blob/13306414b8d9a942dd577ba19166375b8ff749af/docs/decisions/ADR-HIST-001-06-%E5%8E%9F%E7%94%9F%E5%AD%90Agent%E4%B8%8ECodexRunner%E8%81%8C%E8%B4%A3.md) |
| ADR-HIST-001-07 | 租约FencingOutbox与异常恢复 | [/Users/zwd/work/project/maef/docs/decisions/ADR-HIST-001-07-租约FencingOutbox与异常恢复.md](/Users/zwd/work/project/maef/docs/decisions/ADR-HIST-001-07-租约FencingOutbox与异常恢复.md) | [原文](https://github.com/zwdjoin/maef/blob/13306414b8d9a942dd577ba19166375b8ff749af/docs/decisions/ADR-HIST-001-07-%E7%A7%9F%E7%BA%A6FencingOutbox%E4%B8%8E%E5%BC%82%E5%B8%B8%E6%81%A2%E5%A4%8D.md) |
| ADR-HIST-001-08 | 框架核心与项目数据隔离 | [/Users/zwd/work/project/maef/docs/decisions/ADR-HIST-001-08-框架核心与项目数据隔离.md](/Users/zwd/work/project/maef/docs/decisions/ADR-HIST-001-08-框架核心与项目数据隔离.md) | [原文](https://github.com/zwdjoin/maef/blob/13306414b8d9a942dd577ba19166375b8ff749af/docs/decisions/ADR-HIST-001-08-%E6%A1%86%E6%9E%B6%E6%A0%B8%E5%BF%83%E4%B8%8E%E9%A1%B9%E7%9B%AE%E6%95%B0%E6%8D%AE%E9%9A%94%E7%A6%BB.md) |
| ADR-HIST-001-09 | 历史项目数据无损迁移 | [/Users/zwd/work/project/maef/docs/decisions/ADR-HIST-001-09-历史项目数据无损迁移.md](/Users/zwd/work/project/maef/docs/decisions/ADR-HIST-001-09-历史项目数据无损迁移.md) | [原文](https://github.com/zwdjoin/maef/blob/13306414b8d9a942dd577ba19166375b8ff749af/docs/decisions/ADR-HIST-001-09-%E5%8E%86%E5%8F%B2%E9%A1%B9%E7%9B%AE%E6%95%B0%E6%8D%AE%E6%97%A0%E6%8D%9F%E8%BF%81%E7%A7%BB.md) |
| ADR-HIST-001-10 | 框架版本升级与UIM兼容 | [/Users/zwd/work/project/maef/docs/decisions/ADR-HIST-001-10-框架版本升级与UIM兼容.md](/Users/zwd/work/project/maef/docs/decisions/ADR-HIST-001-10-框架版本升级与UIM兼容.md) | [原文](https://github.com/zwdjoin/maef/blob/13306414b8d9a942dd577ba19166375b8ff749af/docs/decisions/ADR-HIST-001-10-%E6%A1%86%E6%9E%B6%E7%89%88%E6%9C%AC%E5%8D%87%E7%BA%A7%E4%B8%8EUIM%E5%85%BC%E5%AE%B9.md) |

## 3. P0-01 原始提案与完整契约

**事实缺口**：源提交只有范围提案，没有完整独立契约；不能声称输入输出/错误/状态/只读细则已经获批。

源提交任务条目原文：

```text
| REQ-HIST-P0-01 / P0-01 | P0 | 当前知识只读双向对账：未索引、缺失、正文变化、发布目标关系；不自动修复 | ADR-01/02 中相关检测语义 | C-03改为报告issue；保留全部原件；负向/回归测试与报告 |

仅实施 P0-01，不修改冻结契约、无源数据库写修复、无UIM访问。建议允许范围为 src/maef/knowledge.py 的 reconcile、关联 tests/test_maef.py 与必要文档；实际范围和返回issue契约需先评审确认。本次只提案，不修改源码。验收以真实孤立文件/缺失文件/篡改正文夹具为准，现有15项回归仍需通过。
```

来源：[原始候选计划](https://github.com/zwdjoin/maef/blob/13306414b8d9a942dd577ba19166375b8ff749af/management/tasks/HIST-001-P0-P3%E5%80%99%E9%80%89%E8%AE%A1%E5%88%92.md)，完整本地路径 `/Users/zwd/work/project/maef/management/tasks/HIST-001-P0-P3候选计划.md`。

本次新增完整契约草案唯一原件：[/Users/zwd/work/project/maef/docs/research/HIST-001-P0-01-只读知识对账契约草案.md](/Users/zwd/work/project/maef/docs/research/HIST-001-P0-01-只读知识对账契约草案.md)；完整原文在附录B。该文件明确区分原文来源、候选条款和待裁决问题，不覆盖原有核心契约。

其内容涵盖：输入、扫描范围/快照、正文摘要与审批/发布关系、输出与兼容、错误码/退出码、报告状态、只读边界、AC-01～10及Q-01～07。均为候选，未实现。

## 4. P0-01 依赖关系

| 层级 | 依赖 | 需要裁决的范围 | 不要求的工作 |
|---|---|---|---|
| 直接语义前置 | ADR-HIST-001-01 | Git正文/SQLite索引与报告权威边界，只读发现不授予批准 | 不实施意图日志或双系统迁移 |
| 直接语义前置 | ADR-HIST-001-02 | knowledge与Bridge分层，消息不代替正文/批准 | 不实现Bridge或消息采集 |
| 约束引用（本次显式说明） | ADR-HIST-001-08/09 | 单项目、无UIM访问、只读开库，不原地迁移 | 不要求批准其全部迁移方案 |
| 非功能前置 | ADR-03/04/05/06/07/10 | 可作为风险背景；不把其执行域功能纳入P0-01 | 无Coordinator/签名/Gate/Runner/升级实施 |

关系：ADR-01/02限定条款评审 + ADR-08/09只读边界引用 → P0-01契约裁决 → 单独明确实施授权 → 开发与验收。原始提案只写ADR-01/02；本次附加的约束引用不能追认为旧批准。

## 5. 能力矩阵及其他原始依据

- `/Users/zwd/work/project/maef/docs/research/HIST-001-capability-matrix.yaml`：[固定源提交原文](https://github.com/zwdjoin/maef/blob/13306414b8d9a942dd577ba19166375b8ff749af/docs/research/HIST-001-capability-matrix.yaml)。
- `/Users/zwd/work/project/maef/docs/research/HIST-001-历史能力复用评审.md`：[固定源提交原文](https://github.com/zwdjoin/maef/blob/13306414b8d9a942dd577ba19166375b8ff749af/docs/research/HIST-001-%E5%8E%86%E5%8F%B2%E8%83%BD%E5%8A%9B%E5%A4%8D%E7%94%A8%E8%AF%84%E5%AE%A1.md)。
- `/Users/zwd/work/project/maef/docs/architecture/历史框架迁移设计.md`：[固定源提交原文](https://github.com/zwdjoin/maef/blob/13306414b8d9a942dd577ba19166375b8ff749af/docs/architecture/%E5%8E%86%E5%8F%B2%E6%A1%86%E6%9E%B6%E8%BF%81%E7%A7%BB%E8%AE%BE%E8%AE%A1.md)。
- `/Users/zwd/work/project/maef/quality/reports/HIST-001/probes.py`：[固定源提交原文](https://github.com/zwdjoin/maef/blob/13306414b8d9a942dd577ba19166375b8ff749af/quality/reports/HIST-001/probes.py)。
- `/Users/zwd/work/project/maef/quality/reports/HIST-001/validation.json`：[固定源提交原文](https://github.com/zwdjoin/maef/blob/13306414b8d9a942dd577ba19166375b8ff749af/quality/reports/HIST-001/validation.json)。
- `/Users/zwd/work/project/maef/docs/contracts/CONTRACTS.md`：[固定源提交原文](https://github.com/zwdjoin/maef/blob/13306414b8d9a942dd577ba19166375b8ff749af/docs/contracts/CONTRACTS.md)。

矩阵含17项能力；已有15/49/26测试为HIST-001阶段的实际证据，本轮已重新执行，详见recheck/commands.json；仍不代表新契约已实现或验收通过。

## 6. 独立探针：复现、实际输出与风险

所有输出逐字取自源提交的validation.json；对应probes.py在临时目录内创建合成夹具，不指向UIM或历史原件。复跑仅为复现；脚本退出0表示成功执行探针，**不表示缺陷已修复或安全门禁通过**。本节保留源提交的实际输出；本轮已再次复现，见recheck/commands.json。

| ID | 复现步骤（probes.py原文可查） | 实际风险等级及限制 |
|---|---|---|
| C-01 | 当前夹具任务create→READY→lease→start后直接transition(...VERIFYING, revision=3)，不传token | Major；通用活跃状态转换绕过专用verify租约校验 |
| C-02 | 上述VERIFYING后把夹具lease.expires_at置0，再recover | Major；过期任务恢复被拒绝，可能停滞；不是现场真实时钟故障注入 |
| C-03 | 空知识索引下创建knowledge/inbox/ORPHAN.md，再reconcile | Major；文件尚存但对账漏检，跨会话恢复可能遗漏知识 |
| H-01 | 历史夹具register后Store.transition(...completed,allowed=(planned,),command=task.ready) | Major；acceptance为None亦完成；需库调用/DB权限，非远程未认证漏洞，阻断可信执行域直接采用 |
| H-02 | Bridge.start(client=human,actor=claimed-human,role=reviewer) | 边界说明，不定为认证漏洞；actor是任意元数据，不能作为批准 |

### 当前原型探针

工作目录：`/Users/zwd/work/project/maef`；退出码：`0`。

```bash
/Users/zwd/work/project/maef/.venv/bin/python /Users/zwd/work/project/maef/quality/reports/HIST-001/probes.py current
```

实际stdout（stderr为空）：

```text
C-01: generic transition without token => VERIFYING
C-02: VERIFYING recovery rejected: MAEFError 只有 LEASED / RUNNING 状态可恢复
C-03: reconcile with unindexed inbox file => {"ok": true, "issues": []}
```

### 历史框架探针

工作目录：`/private/tmp/maef-hist-001/source`；退出码：`0`。

```bash
/private/tmp/maef-hist-001/venv/bin/python /Users/zwd/work/project/maef/quality/reports/HIST-001/probes.py historical
```

环境要求：historical venv/bin prepended to PATH。历史临时副本/venv若不存在，先按证据README重新隔离准备，不在原目录安装。

实际stdout（stderr为空）：

```text
H-01: generic Store.transition planned->completed without signature/gate => {'execution_id': 'RUN-001', 'version': 2, 'state': 'completed'}
H-01 acceptance proof => None
H-02: arbitrary actor label accepted (metadata only) => claimed-human
SQLite integrity => ok
```

其他风险：H-03开发manifest不是真实发布来源；H-04真实P1库迁移未验证、Store构造器可能先DDL再拒绝版本。这两项来自资产/代码审查，不冒充独立探针复现。

## 7. 评审裁决清单

| 问题 | 可选方案及影响 | 建议（均未批准） |
|---|---|---|
| 十项ADR分别如何处理 | 逐项接受/限定接受/要求修订/延期；一揽子接受易误扩大后续范围 | 逐项记录ID、精确条款、理由、主体/来源；ADR接受不等于实施授权 |
| Q-01：P0语义前置 | 限定接受ADR-01/02相关条款可先评审P0；等十项全部批准则依赖扩大 | 限定条款评审，约束引用ADR-08/09 |
| Q-02：只读边界 | A静止快照端到端CLI，需要批准最小CLI/读取层改动；B纯函数较小但现有CLI仍可写；C在线库需并发一致快照/sidecar设计 | A，C后置；不自动扩大实施文件范围 |
| Q-03：未索引文件范围 | 全部.md覆盖手写/崩溃残件但有噪声；只MAEF头文件更安静但会漏丢头文件 | 全部盘点，未索引仅待分类WARNING，不导入/删除 |
| Q-04：输出/退出码 | 保留ok/issues并增字段和1/3退出码利于自动Gate但影响脚本；完全保旧兼容但不利错误区分；独立入口隔离影响但多入口 | 明确兼容决定后再实现，禁止偷偷改现有CLI语义 |
| Q-05：检查深度 | 加审批结构/发布字节/全部状态摘要能补盲区但增加工作；只孤立/缺失/正文更小但关系未核验 | 草案范围，trust_status保持NOT_ASSESSED |
| Q-06：失败关闭/预算 | 严格不完整不CLEAN可靠；跳过错误虽减少阻塞却会假成功；默认预算影响大库可用性 | 严格并显式预算；默认值待定，不截断后成功 |
| Q-07：后续授权 | 单独任务明确允许路径和验收能控制范围；把评审接受当执行授权会越界 | 分别记录架构/契约评审结论与P0-01实施授权 |

以上Q项的完整原文在契约第9节。尚无裁决，不以本表建议代替用户决定。

## 8. ChatGPT 正式评审交接

请先核实源提交13306414b8d9a942dd577ba19166375b8ff749af，再读十项ADR原文与17项矩阵。源提交仅有P0-01范围提案；附录B是本次新补充的PROPOSED契约，不是历史已批准基线。评审时逐项处理ADR及Q-01～07，区分可接受检测语义与尚未批准的实施范围。

重点检查：端到端只读不能沿用可写Store构造器；SQLite活动WAL与文件快照不能假称一致；孤立文件不自动导入；普通actor/evidence不变为可信批准；未知/部分失败不得CLEAN。H-01/C-01/C-02/C-03均未修复，本次没有运行代码迁移或触达UIM。

请输出各ADR和P0条款的裁决、待修订项、适用范围、依据和验证要求。没有单独明确实施授权，Codex应继续只整理/修订评审资料。

## 9. 原文摘要清单

摘要用于识别本索引摘录，不提供签名认证。新草案source_commit为空代表本次新增，不是来源丢失；其实际Git承载提交在交付时确认。

```json
{
  "docs/decisions/ADR-HIST-001-01-Git与SQLite权威边界.md": {
    "source_commit": "13306414b8d9a942dd577ba19166375b8ff749af",
    "sha256": "ee0056d4edbae2517f454befa71931f2ec58a21df3135288826473efdcc01b10"
  },
  "docs/decisions/ADR-HIST-001-02-知识管理与SessionBridge分层.md": {
    "source_commit": "13306414b8d9a942dd577ba19166375b8ff749af",
    "sha256": "795e78966a5c92d6f91f47ea890425b741bce7cd35f61a25cbb75b8052b55a87"
  },
  "docs/decisions/ADR-HIST-001-03-任务状态与Coordinator适配.md": {
    "source_commit": "13306414b8d9a942dd577ba19166375b8ff749af",
    "sha256": "97845318d96719e429a8f6913adbeff00b298bce66fd88733b4011fac6479354"
  },
  "docs/decisions/ADR-HIST-001-04-签名审批与Agent自述可信边界.md": {
    "source_commit": "13306414b8d9a942dd577ba19166375b8ff749af",
    "sha256": "ac076cca473fb1a37d40da193be6b6f00e5463af3512d3e14267e4c87db025dc"
  },
  "docs/decisions/ADR-HIST-001-05-QualityGate与代码测试证据绑定.md": {
    "source_commit": "13306414b8d9a942dd577ba19166375b8ff749af",
    "sha256": "ab746726025bcf8a932a5f3f78332712c548c3dd235f175da1081f274bc2ca15"
  },
  "docs/decisions/ADR-HIST-001-06-原生子Agent与CodexRunner职责.md": {
    "source_commit": "13306414b8d9a942dd577ba19166375b8ff749af",
    "sha256": "21861717665c3d53cb3317c988ece7649772fe34e2ead6ecf9a11b97e1c46785"
  },
  "docs/decisions/ADR-HIST-001-07-租约FencingOutbox与异常恢复.md": {
    "source_commit": "13306414b8d9a942dd577ba19166375b8ff749af",
    "sha256": "81c5a640c2eeb4ad88afb8db23619432cd973a725444a17d3baea7b6f92d9b2b"
  },
  "docs/decisions/ADR-HIST-001-08-框架核心与项目数据隔离.md": {
    "source_commit": "13306414b8d9a942dd577ba19166375b8ff749af",
    "sha256": "0aad66cd6dbc314f32c21425e355d510d5ab0e91e4df329c724d5f3f5d519bbd"
  },
  "docs/decisions/ADR-HIST-001-09-历史项目数据无损迁移.md": {
    "source_commit": "13306414b8d9a942dd577ba19166375b8ff749af",
    "sha256": "3ccec6025b28bc11e25e8635be7fa80db800d871f441a840141a5b2f91b0d7f6"
  },
  "docs/decisions/ADR-HIST-001-10-框架版本升级与UIM兼容.md": {
    "source_commit": "13306414b8d9a942dd577ba19166375b8ff749af",
    "sha256": "5d24209002aa312f163537c5a349fd3f68970829aa0dc87a172ab4995ae6e53f"
  },
  "docs/research/HIST-001-P0-01-只读知识对账契约草案.md": {
    "source_commit": null,
    "status": "本次新增PROPOSED，不存在于13306414",
    "sha256": "0ab65aed43375f3f2e9f61e5ce15c855bdedc27fc4713afc8b161705f62eb2b9"
  }
}
```

## 附录 A：十项 ADR 完整原文（源提交逐字摘录）

### ADR-HIST-001-01-Git与SQLite权威边界

来源：`/Users/zwd/work/project/maef/docs/decisions/ADR-HIST-001-01-Git与SQLite权威边界.md`，commit `13306414b8d9a942dd577ba19166375b8ff749af`。

<!-- BEGIN VERBATIM:docs/decisions/ADR-HIST-001-01-Git与SQLite权威边界.md -->
````markdown
# ADR-HIST-001-01：Git与SQLite权威边界

状态：PROPOSED（未批准）
日期：2026-11-28
来源：用户 HIST-001 评审任务
批准人/批准证据：无，待授权流程；本文件不实施决策。

## 背景

Git文件与运行SQLite无法原子提交；当前knowledge先写文件再索引，C-03说明只看索引会漏失。

## 候选决定

Git保管正式原文/定义/批准证据，SQLite管理执行状态和可恢复索引；发布使用显式意图、摘要与只读对账。派生Markdown必须带commit/游标/时间。

## 备选方案与理由

全部放Git难以承担租约事务；全部放SQLite削弱版本评审与跨会话原文恢复；两者均不采用。

## 影响与风险

索引可重建部分与不可丢执行事件必须分别备份；禁止将活跃库纳入Git。

## 验收与待确认

孤立/缺失/正文变化均检测；任意中断能发现不一致且不自动批准。

请确认该候选边界及适用范围；批准后分解实施任务，不视为授权直接迁移或修改UIM。

证据：CAP-05/07/15；src/maef/knowledge.py；探针C-03。原始命令与探针结果见 quality/reports/HIST-001/validation.json。
````
<!-- END VERBATIM:docs/decisions/ADR-HIST-001-01-Git与SQLite权威边界.md -->

### ADR-HIST-001-02-知识管理与SessionBridge分层

来源：`/Users/zwd/work/project/maef/docs/decisions/ADR-HIST-001-02-知识管理与SessionBridge分层.md`，commit `13306414b8d9a942dd577ba19166375b8ff749af`。

<!-- BEGIN VERBATIM:docs/decisions/ADR-HIST-001-02-知识管理与SessionBridge分层.md -->
````markdown
# ADR-HIST-001-02：知识管理与SessionBridge分层

状态：PROPOSED（未批准）
日期：2026-11-28
来源：用户 HIST-001 评审任务
批准人/批准证据：无，待授权流程；本文件不实施决策。

## 背景

当前archive产生知识正文，历史Bridge保存会话消息与游标；它们没有相同生命周期。

## 候选决定

KEEP知识生命周期，MERGE桥接作为非可信协作元数据；显式消息来源引用才生成知识候选，批准沿用独立治理流程。

## 备选方案与理由

用Bridge替代正文会丢失知识生命周期；把每条消息自动发布会绕过审批；均拒绝。

## 影响与风险

需内容保留策略、消息脱敏和显式导出；Bridge actor不认证，快照不授权。

## 验收与待确认

归档/提案/批准互不绕过；消息重放幂等；游标恢复与私信脱敏测试通过。

请确认该候选边界及适用范围；批准后分解实施任务，不视为授权直接迁移或修改UIM。

证据：CAP-10/15/17；session_bridge.py；H-02。原始命令与探针结果见 quality/reports/HIST-001/validation.json。
````
<!-- END VERBATIM:docs/decisions/ADR-HIST-001-02-知识管理与SessionBridge分层.md -->

### ADR-HIST-001-03-任务状态与Coordinator适配

来源：`/Users/zwd/work/project/maef/docs/decisions/ADR-HIST-001-03-任务状态与Coordinator适配.md`，commit `13306414b8d9a942dd577ba19166375b8ff749af`。

<!-- BEGIN VERBATIM:docs/decisions/ADR-HIST-001-03-任务状态与Coordinator适配.md -->
````markdown
# ADR-HIST-001-03：任务状态与Coordinator适配

状态：PROPOSED（未批准）
日期：2026-11-28
来源：用户 HIST-001 评审任务
批准人/批准证据：无，待授权流程；本文件不实施决策。

## 背景

当前DONE和历史completed具有不同验收门槛；H-01通用Store转换存在完成旁路。

## 候选决定

适配历史Coordinator，保留源状态/身份/版本；旧DONE仅待复核；受信状态机统一检查，禁止通用API直达completed。

## 备选方案与理由

整体替换损失现有知识及弱化兼容；双状态机并行写同一任务造成分叉；均拒绝。

## 影响与风险

先冻结候选映射，经批准再开发；所有调用者范围与信任域要明确。

## 验收与待确认

无签名/无Gate的任何公开状态API均不能完成；旧状态无损；双领取单赢家。

请确认该候选边界及适用范围；批准后分解实施任务，不视为授权直接迁移或修改UIM。

证据：CAP-03/04/06；store.py transition/complete；H-01。原始命令与探针结果见 quality/reports/HIST-001/validation.json。
````
<!-- END VERBATIM:docs/decisions/ADR-HIST-001-03-任务状态与Coordinator适配.md -->

### ADR-HIST-001-04-签名审批与Agent自述可信边界

来源：`/Users/zwd/work/project/maef/docs/decisions/ADR-HIST-001-04-签名审批与Agent自述可信边界.md`，commit `13306414b8d9a942dd577ba19166375b8ff749af`。

<!-- BEGIN VERBATIM:docs/decisions/ADR-HIST-001-04-签名审批与Agent自述可信边界.md -->
````markdown
# ADR-HIST-001-04：签名审批与Agent自述可信边界

状态：PROPOSED（未批准）
日期：2026-11-28
来源：用户 HIST-001 评审任务
批准人/批准证据：无，待授权流程；本文件不实施决策。

## 背景

当前actor/evidence文本与历史Bridge actor均可自行声明；历史专用治理验证外部Ed25519签名。

## 候选决定

适配历史TrustStore/ApprovalVerifier，外部操作员保管信任根；批准绑定确切内容、修订、任务与项目。Agent消息只作候选证据，不生成或保管真实批准私钥。

## 备选方案与理由

以approved布尔或Agent共识授权不可信；单纯在CLI验签无法约束库API；均拒绝。

## 影响与风险

本地DB可写主体仍能篡改运行记录；需要受信服务边界及只读查询/写权限设计，不声称密码学解决全部本地权限。

## 验收与待确认

错项目/错摘要/错主体/失效策略/无签名拒绝；完成旁路负向测试；密钥轮换和历史验签规则明确。

请确认该候选边界及适用范围；批准后分解实施任务，不视为授权直接迁移或修改UIM。

证据：CAP-08；governance.py；test_p2.py；H-01/H-02。原始命令与探针结果见 quality/reports/HIST-001/validation.json。
````
<!-- END VERBATIM:docs/decisions/ADR-HIST-001-04-签名审批与Agent自述可信边界.md -->

### ADR-HIST-001-05-QualityGate与代码测试证据绑定

来源：`/Users/zwd/work/project/maef/docs/decisions/ADR-HIST-001-05-QualityGate与代码测试证据绑定.md`，commit `13306414b8d9a942dd577ba19166375b8ff749af`。

<!-- BEGIN VERBATIM:docs/decisions/ADR-HIST-001-05-QualityGate与代码测试证据绑定.md -->
````markdown
# ADR-HIST-001-05：QualityGate与代码测试证据绑定

状态：PROPOSED（未批准）
日期：2026-11-28
来源：用户 HIST-001 评审任务
批准人/批准证据：无，待授权流程；本文件不实施决策。

## 背景

历史Gate绑定artifact/candidate/gate/integration_commit，但仅本地命令与变更集合，不能等同独立CI认证。

## 候选决定

适配Gate并扩展完整source/test树、环境/依赖、命令与退出码证据；独立验证后形成绑定commit和attempt的收据，验收签名与开发/需求批准分离。

## 备选方案与理由

非空证据路径或模型outcome不足；仅跑任意项目指定命令可能降低门槛；均拒绝。

## 影响与风险

执行不可信测试需要外部隔离；不能继承开发者凭据；完整快照可能增加存储成本。

## 验收与待确认

Fake拒绝；失败/超时/改代码/改测试/策略变化/错commit均拒绝；真实独立验证收据可追溯。

请确认该候选边界及适用范围；批准后分解实施任务，不视为授权直接迁移或修改UIM。

证据：CAP-09/14；quality.py；test_p2.py。原始命令与探针结果见 quality/reports/HIST-001/validation.json。
````
<!-- END VERBATIM:docs/decisions/ADR-HIST-001-05-QualityGate与代码测试证据绑定.md -->

### ADR-HIST-001-06-原生子Agent与CodexRunner职责

来源：`/Users/zwd/work/project/maef/docs/decisions/ADR-HIST-001-06-原生子Agent与CodexRunner职责.md`，commit `13306414b8d9a942dd577ba19166375b8ff749af`。

<!-- BEGIN VERBATIM:docs/decisions/ADR-HIST-001-06-原生子Agent与CodexRunner职责.md -->
````markdown
# ADR-HIST-001-06：原生子Agent与CodexRunner职责

状态：PROPOSED（未批准）
日期：2026-11-28
来源：用户 HIST-001 评审任务
批准人/批准证据：无，待授权流程；本文件不实施决策。

## 背景

Skill强调宿主原生委派，历史Coordinator通过CLI启动一次任务；两个入口易双重调度。

## 候选决定

宿主负责原生子Agent组织，执行域负责租约/证据/治理；Runner仅适配显式授权的有界外部任务，不构造子Agent循环。每任务只有一个领取入口。

## 备选方案与理由

完全删除Runner失去可测试执行适配；后台嵌套CLI编排与原生模式冲突；均不采用。

## 影响与风险

原生角色加载需实际探针；worktree和TOML只读说明不构成权限隔离；probe不提供sandbox attestation。

## 验收与待确认

原生角色加载实证；不双领；scope越权拒绝；真实运行权限和结果路径验证后才标兼容。

请确认该候选边界及适用范围；批准后分解实施任务，不视为授权直接迁移或修改UIM。

证据：CAP-11/12/13；runners.py；Native references/delegation.md。原始命令与探针结果见 quality/reports/HIST-001/validation.json。
````
<!-- END VERBATIM:docs/decisions/ADR-HIST-001-06-原生子Agent与CodexRunner职责.md -->

### ADR-HIST-001-07-租约FencingOutbox与异常恢复

来源：`/Users/zwd/work/project/maef/docs/decisions/ADR-HIST-001-07-租约FencingOutbox与异常恢复.md`，commit `13306414b8d9a942dd577ba19166375b8ff749af`。

<!-- BEGIN VERBATIM:docs/decisions/ADR-HIST-001-07-租约FencingOutbox与异常恢复.md -->
````markdown
# ADR-HIST-001-07：租约FencingOutbox与异常恢复

状态：PROPOSED（未批准）
日期：2026-11-28
来源：用户 HIST-001 评审任务
批准人/批准证据：无，待授权流程；本文件不实施决策。

## 背景

两代Outbox语义不同，外部副作用不在SQLite事务内；当前VERIFYING恢复缺陷已复现。

## 候选决定

复用历史CAS/幂等/epoch与未知操作隔离，通知与执行intent分型；显式过期恢复；外部结果不明进入needs_reconciliation，不自动重放。

## 备选方案与理由

at-least-once无条件重试会重复执行；自动宣告失败后重跑无法保证外部效果；拒绝。

## 影响与风险

需要心跳/时钟容差、容量竞争规则、外部操作查询能力；迁移时旧租约作废。

## 验收与待确认

崩溃各阶段故障注入；旧attempt/epoch拒绝；VERIFYING可安全恢复；重启不重复外部副作用。

请确认该候选边界及适用范围；批准后分解实施任务，不视为授权直接迁移或修改UIM。

证据：CAP-06/07/14；store.py；C-02；test_restart_unknown_outbox_never_replayed。原始命令与探针结果见 quality/reports/HIST-001/validation.json。
````
<!-- END VERBATIM:docs/decisions/ADR-HIST-001-07-租约FencingOutbox与异常恢复.md -->

### ADR-HIST-001-08-框架核心与项目数据隔离

来源：`/Users/zwd/work/project/maef/docs/decisions/ADR-HIST-001-08-框架核心与项目数据隔离.md`，commit `13306414b8d9a942dd577ba19166375b8ff749af`。

<!-- BEGIN VERBATIM:docs/decisions/ADR-HIST-001-08-框架核心与项目数据隔离.md -->
````markdown
# ADR-HIST-001-08：框架核心与项目数据隔离

状态：PROPOSED（未批准）
日期：2026-11-28
来源：用户 HIST-001 评审任务
批准人/批准证据：无，待授权流程；本文件不实施决策。

## 背景

历史要求project_id且runtime私有，当前UIM候选集成已避免改旧YAML；框架不能拥有产品批准状态。

## 候选决定

框架仅存通用能力/契约/模板及审阅后的反馈；消费项目拥有业务定义、代码、批准和运行态。反馈去敏并保留来源，跨项目请求拒绝。

## 备选方案与理由

集中收集所有项目库/密钥会扩大信任域与泄漏面；不采用。

## 影响与风险

项目ID、运行目录、Git根和信任根范围都需验证；私钥在两类worktree外。

## 验收与待确认

错project_id拒绝；路径逃逸拒绝；框架CI不依赖真实UIM数据库或私有规范。

请确认该候选边界及适用范围；批准后分解实施任务，不视为授权直接迁移或修改UIM。

证据：CAP-01/05/16；project.py；test_project_db_isolation。原始命令与探针结果见 quality/reports/HIST-001/validation.json。
````
<!-- END VERBATIM:docs/decisions/ADR-HIST-001-08-框架核心与项目数据隔离.md -->

### ADR-HIST-001-09-历史项目数据无损迁移

来源：`/Users/zwd/work/project/maef/docs/decisions/ADR-HIST-001-09-历史项目数据无损迁移.md`，commit `13306414b8d9a942dd577ba19166375b8ff749af`。

<!-- BEGIN VERBATIM:docs/decisions/ADR-HIST-001-09-历史项目数据无损迁移.md -->
````markdown
# ADR-HIST-001-09：历史项目数据无损迁移

状态：PROPOSED（未批准）
日期：2026-11-28
来源：用户 HIST-001 评审任务
批准人/批准证据：无，待授权流程；本文件不实施决策。

## 背景

当前无schema meta，与历史p2.0不同；历史P1迁移测试为P2伪降级，不能证明真实旧数据安全。

## 候选决定

先只读识别格式，明确维护窗口；SQLite一致备份后向新库转换，保留原ID/字段/状态/摘要与映射清单；不能映射则阻断切换。

## 备选方案与理由

用历史Store直接打开旧库可能先DDL；直接改meta或原地覆盖有丢失风险；拒绝。

## 影响与风险

需要获得真实旧库的脱敏样本及来源；源文件和旧库保留只读；切换后新增事件需人工合并再回滚。

## 验收与待确认

所有源行与关系对账，WAL备份校验，重复执行和中断恢复无源写入；零静默丢字段；回滚演练。

请确认该候选边界及适用范围；批准后分解实施任务，不视为授权直接迁移或修改UIM。

证据：CAP-05/14；Store.migrate；test_migration_from_p1_has_backup；迁移设计。原始命令与探针结果见 quality/reports/HIST-001/validation.json。
````
<!-- END VERBATIM:docs/decisions/ADR-HIST-001-09-历史项目数据无损迁移.md -->

### ADR-HIST-001-10-框架版本升级与UIM兼容

来源：`/Users/zwd/work/project/maef/docs/decisions/ADR-HIST-001-10-框架版本升级与UIM兼容.md`，commit `13306414b8d9a942dd577ba19166375b8ff749af`。

<!-- BEGIN VERBATIM:docs/decisions/ADR-HIST-001-10-框架版本升级与UIM兼容.md -->
````markdown
# ADR-HIST-001-10：框架版本升级与UIM兼容

状态：PROPOSED（未批准）
日期：2026-11-28
来源：用户 HIST-001 评审任务
批准人/批准证据：无，待授权流程；本文件不实施决策。

## 背景

当前JSON候选、历史.multiagent/v1.1与UIM engineering YAML并不相同；历史build manifest为开发夹具。

## 候选决定

分离发行/契约/DB/Bridge/Skill版本轴，发布真实commit与构建摘要及能力矩阵；UIM只读映射先行，经授权独立worktree验证迁移/回滚后由项目批准升级。

## 备选方案与理由

按版本数字升级或仅创建配置文件不能证明兼容；全量自动升级不采用。

## 影响与风险

每项目独立锁定，不动v0.1.0；升级不能解锁UIM M0或改变产品规范。

## 验收与待确认

锁摘要错配拒绝；旧接口兼容矩阵、候选映射、隔离升级和回滚都有证据；正式批准明确适用项目。

请确认该候选边界及适用范围；批准后分解实施任务，不视为授权直接迁移或修改UIM。

证据：CAP-01/02/16；asset-check.json；H-03；迁移设计。原始命令与探针结果见 quality/reports/HIST-001/validation.json。
````
<!-- END VERBATIM:docs/decisions/ADR-HIST-001-10-框架版本升级与UIM兼容.md -->

## 附录 B：P0-01 完整契约草案原文（本次新增、未批准）

来源：`/Users/zwd/work/project/maef/docs/research/HIST-001-P0-01-只读知识对账契约草案.md`。以第9节SHA256及承载本索引的实际Git提交固定；原件与本摘录一致。

<!-- BEGIN VERBATIM:docs/research/HIST-001-P0-01-只读知识对账契约草案.md -->
````markdown
# P0-01 只读知识对账契约草案

状态：**PROPOSED / 修订 v2 / 未批准、未实现**。
需求：REQ-HIST-P0-01；任务：P0-01。依据提交：`13306414b8d9a942dd577ba19166375b8ff749af`。

## 1. 原文来源与适用范围

依据提交中不存在独立完整 P0-01 契约，只有以下任务提案。本文件补齐可供评审的候选语义，不将其追认为原先已批准的规范，也不替换 `docs/contracts/CONTRACTS.md`。

原始来源：`management/tasks/HIST-001-P0-P3候选计划.md` 中 REQ-HIST-P0-01 行及“下一阶段最小任务提案”；`docs/research/HIST-001-历史能力复用评审.md` 最后一段；ADR-HIST-001-01/02。完整原文由 REVIEW_INDEX.md 引用并绑定源提交。

目标仅为发现知识文件、索引和发布目标间的不一致并报告；不得修复、迁移、批准或改变业务/运行状态。当前 `knowledge.reconcile` 仅遍历索引，C-03 会漏掉未索引文件。

## 2. 依赖关系

- **直接语义前置：ADR-HIST-001-01**，确认 Git 原文、SQLite 索引和派生报告的权威边界，以及对账不得产生批准。
- **直接语义前置：ADR-HIST-001-02**，确认 knowledge/inbox、knowledge/sessions 属于知识域；Bridge 消息与快照不能替代正文或批准。P0-01 不依赖实现 SessionBridge。
- **约束引用：ADR-HIST-001-08/09**，限定消费项目隔离、只读识别及不原地开库；仅引用相关边界，不要求先实施其整套迁移方案。
- ADR-03/04/05/06/07/10 的执行域、签名、Runner、Gate 与升级不是本任务功能依赖。已有文本审批只做结构/摘要一致性检查，不实现可信身份认证。

依赖图：ADR-01 的权威边界 + ADR-02 的知识域边界 → 本检测契约裁决 → 独立 P0-01 实施授权 → 代码与验收。ADR-08/09 提供只读/隔离约束。当前处于“本检测契约裁决前”，没有自动推进批准。

## 3. 输入契约（候选方案 A：隔离静止快照）

| 输入 | 类型及约束 |
|---|---|
| root | 显式绝对路径；由操作员预先准备的、静止且只读的单个项目快照根；不能为符号链接；不自动寻找或访问 UIM |
| db | 固定 root/.maef/runtime/state.sqlite3；必须已存在，非符号链接、非目录；不允许替代路径越出 root |
| config | root/.maef/project.json；只读解析现有内容，不初始化、补字段或重写。当前配置 name 不是密码学项目身份 |
| 文件范围 | root/knowledge/inbox/ 与 root/knowledge/sessions/ 下递归的普通 .md；DB rel_path 指向的知识正文；仅 PUBLISHED 行所引用的 docs/ 内 .md 发布目标；不扫描整个仓库或外部路径 |
| snapshot_ref | 操作员提供的快照标识、来源项目引用、可用的 Git commit 与生成时间；未知字段为 null；仅来源声明，不认证其真实性 |
| limits | 正整数 max_rows/max_entries/max_total_file_bytes/max_single_file_bytes；调用方显式给出；未裁决 CLI 默认预算，本草案不隐藏截断 |

快照准备不是扫描器职责。要求停止写入后形成一致的文件+数据库快照，DB 已在副本中完成 WAL 合并/关闭，快照中不得有待处理 -wal/-shm/-journal；不满足则拒绝。不得为检查而 checkpoint、backup、复制或修改源数据。备份/封存操作需要另行明确范围，本任务不自动执行。

候选严格只读连接仅用于上述静止、无 sidecar 的快照；可采用 SQLite URI mode=ro、对该快照使用 immutable 并开启连接级 query_only，但不能将 immutable 用于活动库或把 query_only 单独当只读保证。只读检查 sqlite_master/table_info 与现有行，禁止 Store 构造器、DDL、journal_mode 修改、迁移与自动建表。没有快照一致性证明或发现变化则不输出 CLEAN。

未知格式、缺表/列应明确报告，不尝试兼容写入。只接受当前知识/审批表所需字段：knowledge 的 id/category/source/source_ref/sha256/rel_path/state/proposed_target/created；approvals 的 knowledge_id/actor/evidence/sha256/approved_at。历史执行库不当作当前知识库识别。空索引允许，但知识目录内文件仍须盘点。

## 4. 检测语义

- 双向对账：索引引用的正文不存在 → MISSING_SOURCE；扫描范围内未被索引引用的 .md → UNINDEXED_FILE。手写文件也报告为“未索引、待分类”，**不能据此推断损坏或自动导入**；本规则需 Q-03 裁决。
- 全部四种知识状态都核对正文摘要，包括 CAPTURED。采用第10节明确的legacy文本视图校验，并同时保留原始文件字节摘要。旧实现read_text会将CRLF/CR转为LF，不能再将其描述成“不改变换行的哈希”。遇到已知换行歧义单独报告，不改原文或重算入库；不支持的头格式另报问题。
- 检查相同正文路径被多个ID引用、非法/未知状态、缺失来源字段、非法类别/摘要格式；不因同内容不同来源自动去重。格式检查是局部语义，不宣称完整正式 Schema 验证。
- APPROVED/PUBLISHED 应有对应审批行、非空 actor/evidence、与知识记录匹配的 sha256；没有知识记录的审批为 ORPHAN_APPROVAL。其他状态出现审批行报告状态关系异常。这里的 actor/evidence 仅文本一致性，报告 trust_status=NOT_ASSESSED，不把签名/身份可信性标为通过。
- PUBLISHED 检查 proposed_target 存在、在 docs/ 内、为非符号链接普通 .md，并检查目标与当前 publish 生成的“Knowledge/Approval头 + 原始正文”字节关系。缺失 → MISSING_PUBLISHED_TARGET；不匹配 → PUBLISHED_CONTENT_MISMATCH。旧格式无法解释则报告 UNSUPPORTED_FORMAT，不能自动降低规则。
- CAPTURED 不要求发布目标；PROPOSED/APPROVED 只核对候选目标路径/必要字段，不要求目标已经存在；不发布文档。
- 不跟随任意符号链接，不读 root 外内容；引用路径越界、符号链接、路径竞争或非普通文件均报告 UNSAFE_PATH。该部分未能安全读取，扫描不完整，不能给 CLEAN。不能靠先 resolve 再读取而宣称解决所有 TOCTOU 问题；静止只读快照是方案 A 前置条件。

## 5. 输出契约（候选，未冻结）

保留旧 `ok: bool` 与 `issues: list[str]` 的类型，建议追加结构化字段，不把此建议当现行 CLI 输出。拟议报告形态：

```json
{
  "report_version": "p0-01-draft-2",
  "status": "ISSUES",
  "ok": false,
  "complete": true,
  "scope": {
    "root": "/snapshot/project",
    "snapshot_ref": "operator-supplied-reference",
    "source_commit": null,
    "framework_baseline": "13306414b8d9a942dd577ba19166375b8ff749af"
  },
  "trust_status": "NOT_ASSESSED",
  "counts": {
    "knowledge_rows": 0,
    "scanned_markdown": 1,
    "findings": 1
  },
  "issues": [
    "UNINDEXED_FILE: knowledge/inbox/ORPHAN.md"
  ],
  "findings": [
    {
      "code": "UNINDEXED_FILE",
      "severity": "WARNING",
      "knowledge_id": null,
      "path": "knowledge/inbox/ORPHAN.md",
      "message": "未索引，待分类"
    }
  ],
  "errors": [],
  "run_id": "synthetic-example-run",
  "scanner_commit": "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb",
  "contract_sha256": "cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc",
  "input_digest": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
  "options_digest": "dddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddd",
  "semantic_digest": "eeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeee",
  "provenance_assurance": "DECLARED_NOT_AUTHENTICATED",
  "freshness": "NOT_ASSESSED",
  "checks": [
    {
      "rule_id": "source-index-membership",
      "record_key": null,
      "path": "knowledge/inbox/ORPHAN.md",
      "outcome": "MISSING",
      "finding_codes": [
        "UNINDEXED_FILE"
      ]
    }
  ]
}
```

此处为**合成候选输出示例（重复字母摘要和scanner_commit均为占位值），不是现有功能执行结果**。实际 C-03 输出见历史 validation.json。

findings 固定按 (path或空字符串, knowledge_id或空字符串, code) 排序；同一记录可有多个问题。输出路径为 root 内相对路径；不输出正文、审批证据原文或凭据。scope.root 仅在本地显式使用，分享前可脱敏；报告时间/来源声明不参与稳定发现项排序。

counts 统计已实际读取的行/文件；扫描未完成时不是总量。未知或未开始的计数为 null，不能填0冒充全量扫描。预算截断需明确 observed/limit；不把截断尾部忽略后给成功。

## 6. 错误模型与报告状态模型

| 状态 | 条件 | ok / complete | 候选 CLI 退出码 |
|---|---|---|---|
| CLEAN | 预检通过、完整扫描、无任何发现和错误 | true / true | 0 |
| ISSUES | 完整扫描，有一致性/待分类发现，无扫描错误 | false / true | 1 |
| ERROR | 无法建立安全输入边界或无法开始有效扫描 | false / false | 2 |
| INCOMPLETE | 已开始但至少部分范围因读取失败、变化、预算等未核对 | false / false | 3 |

优先级：输入级 ERROR 阻止开始；扫描开始后存在读取/预算错误则 INCOMPLETE，保留已发现问题；否则 ISSUES 或 CLEAN。CLEAN 仅说明本快照在限定检测范围内一致，不表示需求/审批可信、生产验收或最新在线状态。

errors 元素候选字段 code/path/message；path可为空，不含正文或完整低层异常栈。输入错误码：INVALID_ROOT、NOT_INITIALIZED、DB_MISSING、UNSUPPORTED_DB、SNAPSHOT_NOT_QUIESCENT、INVALID_LIMITS、DB_READ_ERROR。扫描错误码：READ_ERROR（含权限/编码）、SNAPSHOT_CHANGED、LIMIT_EXCEEDED、UNSAFE_PATH。缺失被索引文件是发现而非输入级ERROR；路径问题可同时记录发现与不完整扫描错误，但不得将同一错误计数伪装成多个独立缺陷。

该报告状态与知识生命周期 CAPTURED/PROPOSED/APPROVED/PUBLISHED 分离，运行前后知识状态/审批/任务/租约/事件/Outbox 均不变。

## 7. 只读边界与实现范围裁决

扫描器不得 mkdir/create/write/delete/rename/repair、建索引、创建 .gitignore、写DB/日志/报告、触发事件/Outbox、导入/批准/发布知识或访问网络。报告仅返回内存并由 CLI 写 stdout；调用方可另行保存到**被检查快照之外**，不默认重定向进扫描树。文件内容、目录结构、mtime/权限和数据库逻辑内容不变；操作系统可能的读取 atime 变化不是内容写入保证，若要求物理元数据完全不变应使用只读挂载及外部隔离验证。

当前 `cli.execute` 会先 `Store(root)`，其构造器会 mkdir、写 .gitignore、设置 WAL 和 executescript。故原计划仅修改 knowledge.py/tests 的建议范围不够保证“整个 CLI 只读”。待裁决：

- A（推荐）：P0-01定义为静止快照上的端到端只读入口，后续需另行批准 CLI 分流与只读连接/读取层的最小范围，可能涉及 cli.py/storage.py；不复用可写构造器。
- B：只约束纯对账函数，调用方先提供只读数据；工作量较小，但不得称现有 CLI 已全程只读。
- C：支持活动库在线只读检查；需跨文件/SQLite一致快照与 sidecar 行为方案，明显扩大范围，建议后置。

本文件**不授权 A 的代码范围扩展**；也不把 A 的暂定策略标记为已批准。

## 8. 候选验收标准

| ID | 输入夹具/检查 | 必须观察到的结果 |
|---|---|---|
| AC-01 | 一致快照，含四种知识状态合法记录 | CLEAN/complete=true；身份仍NOT_ASSESSED |
| AC-02 | 原C-03：空索引+ORPHAN.md（另含手写无头文件） | UNINDEXED_FILE，非CLEAN；保留文件，不导入 |
| AC-03 | 索引文件缺失；CAPTURED及其他状态正文各自篡改 | MISSING_SOURCE/CONTENT_MISMATCH；无修复 |
| AC-04 | PUBLISHED目标缺失/正文变化/审批关系缺失或摘要错配 | 各自报告发布/审批关系问题，不降级成批准或重发 |
| AC-05 | 未初始化/DB缺失/不支持库格式/只读不可访问 | 明确ERROR，不创建目录/DB/ignore，不运行DDL |
| AC-06 | 越界路径、符号链接、非普通文件、读权限/UTF-8错误 | 不读外部；ERROR或INCOMPLETE按阶段区分，不给CLEAN |
| AC-07 | 预算不足/扫描期间变化/活动WAL快照 | INCOMPLETE或预检ERROR；明确原因和已观察计数 |
| AC-08 | 同一静止输入重复扫描 | 稳定发现项/排序一致；不要求每次时间字段相同 |
| AC-09 | 调用前后快照及DB/目录清单、mtime/模式对比；只读挂载与写调用监控 | 内容和逻辑数据不变，扫描树内无写入尝试，无新增sidecar；内存stdout报告可用 |
| AC-10 | 既有当前15项回归及隔离配置检查 | 真实通过且保留输出；新增API/CLI兼容或变更说明与裁决一致 |

这里全部为未来验收要求，**本次未实现、未执行上述新功能验收**。既有15/49/26测试与探针是源提交证据，不作为本契约实现通过记录。

## 9. 待裁决事项

Q-01：批准 ADR-01/02 哪些具体条款作为检测前提，是否仅限P0-01？允许部分限定批准可避免误授权桥接迁移。
Q-02：选择上文A/B/C哪种只读边界？A保障CLI但需扩展最小范围；B更小但CLI不保证；C扩大并发快照复杂度。建议A、在线后置。
Q-03：扫描所有 .md 还是仅 MAEF 生成头文件？所有文件能覆盖崩溃残件和手写知识，但会报告正常未索引资料；仅生成头减少噪声，却可能漏检丢头文件。建议全量发现、UNINDEXED_FILE为待分类WARNING，不自动判坏。
Q-04：兼容输出如何处理？追加fields并保留ok/issues便于演进，但新退出码1/3会影响脚本；完全保持旧CLI退出0兼容性高但自动Gate难用；独立报告入口隔离影响但多入口需维护。建议新报告字段与显式退出语义，单独批准兼容变更。
Q-05：P0是否包括审批/发布目标字节关系与全部状态摘要？包括可覆盖现有盲区、工作量增加；仅孤立/缺失/正文检测更小，但发布与审批关系仍未验证。建议包含本草案范围，不实现认证。
Q-06：批准路径/格式/预算/部分失败的严格失败关闭语义及CLI默认预算？宽松跳过可减少噪声却可能假成功；严格未完成不CLEAN更可靠。建议严格策略，默认预算值另行确认，不静默截断。
Q-07：本契约被接受后是否另发实施授权、限定文件/验收范围？建议“ADR/契约评审结论”和“P0-01实施授权”分别记录明确主体、来源和摘要。没有实施授权仍不修改代码。


## 10. v2：来源、身份、版本和重复规则

本节和第11～14节为本轮补充的**具体候选要求**；与旧表述冲突时以v2建议为准，但仍未批准。v1原文保存在资料提交97766e6，原始HIST-001依据仍为13306414。冻结核心契约不变；此处只是待实现的只读报告契约。

### 10.1 来源追踪与快照身份

- 新增输入 `snapshot_manifest`：由调用方在被检查树之外提供，列出db/config及本次检查范围内文件的相对路径、类型、长度、原始SHA256和捕获时的模式，以及snapshot_ref/captured_at/source_commit（可null）、project_ref（声明值）。仅支持预先静止、无sidecar的快照；扫描器不制作快照或补全manifest。
- `input_digest`：对manifest所描述的db/config/文件集合按相对路径字典序排序，再对紧凑UTF-8 JSON（sort_keys=true、ensure_ascii=false、allow_nan=false、separators为逗号/冒号无空格）计算SHA256；排除绝对root、run_id和运行时间。文件变化或记录集合变化应产生新input_digest。
- 开始/结束均核对声明清单与实际范围（含新增/删除文件）和摘要，不能仅核对既有文件。manifest不完整、起始不匹配→ERROR/SNAPSHOT_MANIFEST_MISMATCH；运行途中变化→INCOMPLETE/SNAPSHOT_CHANGED。
- manifest只是源数据声明，不是签名证明；`provenance_assurance=DECLARED_NOT_AUTHENTICATED`，`trust_status=NOT_ASSESSED`。捕获过程是否代表源项目同一时刻无法由扫描器单独证明。CLEAN仅限定为“所提供静止快照在本报告规则下完整且一致”，不证明生产源库最新/真实或审批合法。
- source_ref等信息按原SQLite行读取，报告中以记录位置和字段摘要定位；默认不输出正文、完整source_ref或审批evidence原文。丢失source_ref时为`SOURCE_UNKNOWN`发现，不能由文件头/聊天/相同内容补造。
- knowledge正文引用只能位于knowledge/inbox或knowledge/sessions；发布引用仅docs/下.md。root内其他路径也不因DB引用就自动读取；越界/符号链接/别名不安全路径按UNSAFE_PATH处理。

### 10.2 记录身份与版本

- 快照内记录键为 `(input_digest, table, id)`；approvals键为 `(input_digest, approvals, knowledge_id)`。无索引文件只有 `(input_digest, relative_path)` 文件身份，其knowledge_id为null；头部或文件名中的ID仅hint，不能升级为正式记录身份。
- 当前知识表无revision/version列。输出 `record_version={explicit_revision:null, row_sha256:<当前行全部现有字段的规范JSON摘要>}`，不把created时间、任务revision或猜测值填为知识修订号。
- 不同快照跨代关联只能用明确project_ref及原ID作为候选关系；project_ref未知/不可信时，不宣布两条记录同一身份，不跨项目合并。相同ID但row_sha256变化表示“观察版本不同”，不自动判哪版已批准。
- 路径按安全相对路径的POSIX形式比较；拒绝绝对路径、..、反斜线、符号链接；不自动casefold或Unicode归一化，不重命名文件。数据库结构不允许的重复主键/损坏视为DB_READ_ERROR，不通过猜测ID消解。

### 10.3 重复与冲突分类

| 情形 | finding code / 等级 | 必须行为 |
|---|---|---|
| 多个knowledge.id引用同一rel_path | DUPLICATE_SOURCE_PATH / ERROR | 输出所有关联ID，保持原行，不能合并 |
| 多条记录具有相同sha256和source_ref（匹配当前capture去重查询口径） | DUPLICATE_CAPTURE_KEY / WARNING | 报告重复候选；无论正文相同都不删除/批准 |
| sha相同、source_ref不同 | 不是自动重复错误 | 可计同内容分组，但保留独立来源；默认不产生失败finding |
| 多条PUBLISHED记录引用同一proposed_target | TARGET_CONFLICT / ERROR | 列所有关联ID及摘要关系，不选赢家 |
| 生成头ID与索引ID矛盾 | HEADER_ID_CONFLICT / ERROR | 不将文件绑定到另一个ID，保留两者观察值/摘要 |
| 状态与审批行存在性/sha/必需字段矛盾 | STATE_APPROVAL_CONFLICT / ERROR | 不提升或撤回批准，仅报告 |
| 元数据缺失/无来源、非法类别或未知状态 | SOURCE_UNKNOWN / WARNING；INVALID_RECORD / ERROR | 明确UNKNOWN或非法值，不补默认批准状态 |

finding有ERROR并不等于输入级ERROR；扫描完整则status=ISSUES，ok=false。WARNING也会使完整扫描为ISSUES（未索引待分类不等于损坏）。未知或不可读的检查不能伪称“没有冲突”。

### 10.4 字节摘要、legacy正文视图与C-04

按顺序：读取原始bytes并算raw_file_sha256；严格UTF-8解码；将CRLF与单独CR转换LF（Python read_text的legacy视图）；有当前MAEF头和首空行则只剥一层生成头；去结尾LF后算legacy_body_sha256，比较DB sha256。空格和其他字符保持不变。不改文件任何字节。

另对未做换行归一化但同样剥生成头、去结尾LF的正文算raw_body_sha256作诊断。若DB sha不匹配legacy却匹配raw，输出LEGACY_NEWLINE_AMBIGUITY/WARNING，完整扫描为ISSUES，不能输出CONTENT_MISMATCH断言原文被篡改；其他摘要不匹配为CONTENT_MISMATCH/ERROR，仍只能说明“不一致”而非证明恶意。两种摘要及策略标识`legacy-text-v1+raw-diagnostic`进入报告，不重算入库。

发布目标比较保留当前publish生成规则，但必须明确使用哪种legacy正文视图；源发生上述歧义时目标校验标为NOT_ASSESSED并报告关联finding，不把跳过项当成功。Q-08裁决后再实施，不修改当前批准/发布逻辑。

## 11. v2：缺失、过期与不确定信息

- 路径确实不存在→MISSING_SOURCE/MISSING_PUBLISHED_TARGET；权限不足/编码失败不能当缺失，属于READ_ERROR且INCOMPLETE。无法支持格式是UNSUPPORTED_FORMAT finding，相关内容校验NOT_ASSESSED，status=ISSUES，不表示验证成功。
- 报告新增 `checks`：每项含rule_id、record_key、outcome（MATCH/MISMATCH/MISSING/UNKNOWN/NOT_APPLICABLE），关联finding/error；未运行或被歧义阻断的检查必须UNKNOWN。CLEAN要求所有适用检查MATCH，无UNKNOWN/MISSING/MISMATCH。
- 输入可显式带 `evaluation_time`、`max_snapshot_age_seconds` 和 `expected_source_commit`，均来自调用方；两时间/阈值必须同时提供或同时省略。省略则freshness=NOT_ASSESSED，不能声称当前在线状态最新；这不妨碍限定快照一致性的CLEAN。
- 明确时间下快照年龄超过阈值→STALE_SNAPSHOT/WARNING；源commit与声明期望不同→STALE_SOURCE/WARNING；声明捕获时间晚于evaluation_time→INVALID_TIME/WARNING，不擅自使用本机时钟纠正。缺失/不可解析必要捕获时间时freshness=UNKNOWN并报SOURCE_UNKNOWN。
- 普通知识created较旧不等于过期或撤销批准，P0不制定知识过期策略。所有UNKNOWN使用null/枚举表达，不写空字符串、0或“未发现”等冒充事实。

## 12. v2：重复运行、幂等、中断和外部审计

- 扫描无命令写入、无幂等键数据库、不更改任务/知识状态。输入相同、规则版本相同、预算/评价时间相同，则有序checks/findings/errors和counts相同。`semantic_digest`对这些确定性字段连同input_digest、report_version、实际scanner_commit/contract_sha256及选项摘要的规范JSON计算；排除绝对root、run_id和起止时间。
- 每次运行有独立run_id，输出新增 `scanner_commit`（实际实现代码提交）、`contract_sha256`、`input_digest`、`options_digest`、`semantic_digest`；原framework_baseline仅是历史评审依据，不能冒充实际执行版本。输入未安全建立或未完整扫描时semantic_digest=null，不能拿部分结果作成功缓存。
- 不在源快照写checkpoint或resume游标。可控取消/超时应返回INCOMPLETE、complete=false及INTERRUPTED/TIMEOUT，并保留已发现项；未开始扫描的错误仍ERROR。缺陷并未因取消而修复。
- SIGKILL/进程崩溃/截断stdout可能没有完整JSON。调用方只有在正常退出且收到单个完整JSON、run_id与请求对应、input_digest/contract版本正确时才将其作为一次报告；无输出/截断/错误退出与成功报告矛盾→消费方标NO_VALID_REPORT，不复用上次CLEAN冒充本次结果。
- 恢复策略为从头重新扫描同一经校验的快照；如快照变化则新run/input_digest，不拼接旧部分结果。重跑不得形成重复事件/审批/索引。恢复的是“检测过程”，不是写数据或任务执行恢复。
- 扫描器仅返回内存/stdout，不写审计表或日志。调用方在快照外显式保存命令、run_id、实现commit、契约摘要、输入清单摘要、退出码、完整输出摘要、起止时间/中断信息和前后无写验证结果；该外部审计仍是事实记录，不是人类批准。
- 只读验收至少三层：前后字节/目录/mtime/模式与SQL逻辑快照比较；只读挂载/隔离环境上运行真实入口；写调用审计确认没有成功写入或被RO文件系统阻止的写入尝试。仅chmod或哈希不变不能证明未尝试写入/无临时写后删除。OS层验证尚未执行，若环境不可用则标NOT_RUN，不以本轮SQLite原语探针替代。

## 13. v2：补充验收场景（AC-11～19）

机器可读的相同场景定义在 `quality/reports/HIST-001/recheck/p0-01-scenarios.yaml`；它是测试设计，不是实现测试结果。每例未来都要校验输出/退出码以及源无写，不只检查某个字符串存在。

| ID | 夹具/动作 | 明确预期 |
|---|---|---|
| AC-11 | 两ID同正文路径、两PUBLISHED同目标 | DUPLICATE_SOURCE_PATH/TARGET_CONFLICT，完整扫描ISSUES/exit1，列所有关联ID |
| AC-12 | 两行相同(sha,source_ref)；另两行仅sha相同来源不同 | 前者DUPLICATE_CAPTURE_KEY/WARNING且ISSUES；后者独立来源，不自动去重或失败 |
| AC-13 | source_ref丢失、未知状态、冲突生成头ID | SOURCE_UNKNOWN/INVALID_RECORD/HEADER_ID_CONFLICT；不从头部猜批准，无任何行写入 |
| AC-14 | 同快照相同选项重复运行两次 | run_id不同、semantic_digest及确定性结果相同；事件/审批/目录无新增 |
| AC-15 | 显式evaluation_time与年龄/commit期望过期；再省略新鲜度输入 | 前者STALE_SNAPSHOT/STALE_SOURCE，后者freshness=NOT_ASSESSED不伪称最新 |
| AC-16 | 扫描中可控取消，再从头运行同快照 | 第一次INCOMPLETE/exit3；第二次与未中断基准semantic_digest一致；不接续源写游标 |
| AC-17 | 外部强杀或截断stdout，再重跑 | 消费方NO_VALID_REPORT，不接受残片/旧CLEAN；重跑完整结果独立记录 |
| AC-18 | 中断后快照内容或集合变化 | 新input_digest；禁止混用旧部分结果；扫描途中变化INCOMPLETE |
| AC-19 | direct API捕获CRLF后未改文件的C-04夹具 | LEGACY_NEWLINE_AMBIGUITY，不谎称已篡改；仅报告，未批准/发布；raw/legacy摘要可追溯 |

AC-01～10保留并结合本次补充解释。最小实施测试集必须覆盖全部19例；同一AC可拆多个参数化用例。当前15项旧回归不能代替这19例。未来故障注入/只读挂载没有执行时不得称P0验收完成。

## 14. v2：候选接口与预算（便于拆最小任务）

建议新增独立只读报告入口以隔离旧CLI语义，名称候选 `maef knowledge audit --snapshot <root> --manifest <outside.json> ...`；不是当前可用命令。先实现独立读取层/纯检测，后接CLI；旧 `knowledge reconcile` 暂不自动改变退出码或构造器行为。选择该方案需Q-02/Q-04明确裁决，不把这里的命令示例当已安装功能。

调用方须传四个正预算，按DB行、枚举项和原始文件bytes计数；按确定性顺序读取，命中上限前预检下一项，不偷偷跳过；达到“恰好容纳全部输入”可完整，超出则LIMIT_EXCEEDED/INCOMPLETE。默认预算仍不猜测，建议首版强制显式输入，后续根据合成大样本测量制定默认值，不要求用户为推进评审先猜性能参数。

新增错误码：SNAPSHOT_MANIFEST_MISMATCH（输入）；INTERRUPTED/TIMEOUT（扫描中）；NO_VALID_REPORT是外部消费方结果，不是假装扫描器在SIGKILL后还能输出。结构化findings/checks列表及规范摘要字段需随实现单独加Schema与测试；不改历史v1.1/p2冻结Schema。

## 15. v2：本轮建议与尚待决策

Q-01/02：建议限定接受ADR-01/02的P0相关条款，采用A静止快照端到端只读；ADR-08/09仅作为隔离/不原地写入约束，不把十项ADR全批准当P0前置。
Q-03/05/06：建议全.md盘点、未索引WARNING；包含审批结构/发布关系与全部状态摘要，不做身份认证；严格不完整不CLEAN，首版显式预算。纯检测设计/合成场景审查可立即进行。
Q-04：建议新增独立audit入口使用0/1/2/3退出码，保持旧reconcile行为；代价是多一入口，但避免旧脚本无提示破坏。旧返回类型兼容不等于新输出已实现。
Q-07：保持“架构/契约裁决”与“实施范围授权”分别记录；本轮用户已授权资料完善和独立验证，无需等待即可做证据/场景/接口设计，但不据此实现核心代码。
Q-08（新增）：对C-04采用legacy+raw双摘要诊断还是统一新哈希迁移？推荐前者，仅报告歧义且不改现有批准逻辑/原数据；后者要变更已有契约与数据，超出P0范围，应另案评审。

上述均为**建议**。具体可立即执行与需哪项裁决的任务，见management/tasks/HIST-001-分阶段执行计划.md；不将整个计划笼统阻塞于“等待批准”。
````
<!-- END VERBATIM:docs/research/HIST-001-P0-01-只读知识对账契约草案.md -->
