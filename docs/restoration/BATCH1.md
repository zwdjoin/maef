# HIST-002 第一批历史实现恢复

更新：2026-11-29（Asia/Shanghai）。

状态：原件恢复和适用隔离验证完成，待PR审查；不代表main已合并、运行接入或生产批准。

## Git关系与选择性纳入

开始时工作区干净。fetch后origin/main为14e5239dec0342e752e1aaddc84c33e204530828；1330641→97766e6→3a7662a为HIST-001三个提交，00241c99061d1efe5c90cb5396d8d0b5d6d34ed9为其后HIST-002提交。共同祖先是上述main。

本集成分支从该origin/main直接创建，只按文件纳入HIST-002台账/矩阵/关系及必要旧证据，不merge/cherry-pick整条评审分支。根交接在main版本之上追加最新恢复结果，并保留评审来源，避免较旧阶段的建议覆盖最新用户范围。正式标签v0.1.0对象不移动。

## 原件完整性

六包389来源成员→五家族248实体文件；原包顶层与相对路径、字节内容、可用文件模式均保留。A02全部141件映射A01相同成员；v3.2/v3.3独立存放。manifest.json保留每包完整SHA256、成员摘要/CRC/模式、存储路径与包含别名；provenance保留原HIST-002关系/重复/台账。未提交压缩包、依赖安装包、运行库、venv或凭据。

原件摘要/导入边界检查通过；src/maef与main基线逐字节相同，pyproject运行依赖/入口/版本未改。新增pytest.ini阻止默认递归历史套件；根CI额外核验原件。历史包自带的CI/AGENTS/Skill未激活。

## 本轮真实测试

Python3.11.17；每家族独立venv/临时源码目录，不共享同名maef/CLI。测试阶段网络/真实模型保护入口启用，仅临时项目/DB/Git checkout；保护措施不是OS强隔离声明。

| 验证 | 实际结果 | 局限 |
|---|---|---|
| origin/main当前套件 | 15通过；配置烟测重试通过 | 首次设施导出缺.git失败已保留，非源代码失败 |
| 候选当前套件 | 15通过；配置烟测通过 | 未替换任何核心实现 |
| P2.5 Core/P2/Bridge | 49通过 | Fake/Mock/PatchRunner，不是真实Codex |
| contracts参考层 | 26通过 | 不等于真实业务库迁移 |
| policy starter | 7 policy + 1示例 + 1契约，合计9通过 | Mock范围/结构，不是真实GitHub人审配置 |
| v3.2 | 3通过 | 原始部署/阶段/Worktree夹具；平台网络接口未实跑 |
| v3.3 | 5通过 | 本地文本治理控制，不等于审批认证/生产Gate |
| Native v2.1 | 7 TOML解析、shell语法通过；空模板指标正确输出N/A | 没有Python测试套件，未安装/加载Skill或用真实指标 |
| 默认发现 | pytest仅15项；unittest根discover为0，显式-s tests为15 | 无意外历史混跑；0不是功能通过数 |
| 原件/边界 | 389映射/248文件摘要与当前core保持检查通过 | 来源hash不是发布者身份认证 |

原始命令、cwd、解释器、安装版本、stdout/stderr和退出码：quality/reports/hist-002-batch1/commands.json。首次设施失败汇总仍为exit1；main-checkout-retry/commands.json保留修正后的全量main命令，final-results.json明确选择最终结果与失败原因。没有修改历史代码才能跑通测试，没有删测试或降低断言。

第一次main配置烟测失败原因：仅导出文件缺Git元数据，项目根检查正确拒绝。修正为真实临时clone+checkout基线SHA后重跑通过；变化只在tools/history/validate.py，不是历史原件补丁。所有初次输出保留。没有将失败覆盖成通过。

## 许可/第三方保留

仓库当前为private，六个交付包未发现独立许可证/NOTICE或元数据许可声明。原文件头/文本原样保留，根MIT不改写，也不替这些历史来源推定MIT；详见historical/NOTICE.md及license-audit.json。没有vendoring第三方依赖源码/二进制；只在隔离venv安装并记录版本。生产/对外发布及许可来源澄清不属于本PR完成状态。

## 默认行为与未完成接入

`maef`仍指向src/maef.cli:main，版本0.1.0；没有新增运行CLI、默认历史后端、升级现有DB、初始化真实项目或修改UIM。历史原件含示例批准标志，只是旧fixture，不产生新的批准事实。P2已有H-01、当前C-01～C-04等既有发现未因恢复原件而修复；真实Runner/sandbox、跨机恢复、GitHub平台身份流、UIM兼容及生产来源仍未验收。

30类能力状态见batch1-capabilities.yaml，明确“原件存储位置”和“当前运行支持”两列。本PR不将RESTORED_UNCHANGED标成runtime integrated。

## 范围最小的第二批建议

建议第二批只接入H2-C16：**显式、只读的`maef project scope-audit`**，复用policy-starter的policy_gate.py算法，从指定Git base读取Task-ID/allowed_paths并检查diff，输出结构化范围结果。其收益是交付可直接运行的保护基线范围检查，而非继续只加归档目录。

候选范围：小适配模块、CLI一个独立project子命令及相关测试/文档；不动任务DB、签名审批、Coordinator、默认现有命令、历史原件或UIM。采用受控隔离调用/明确cwd，不向全局PYTHONPATH加入历史scripts。Task-ID/base/event内容仅数据，不执行项目命令；PASS只证明路径符合指定基线，不宣称真实人审或需求验收。

验收：合法范围通过；缺Task/未批准Task/多Task/越界路径/治理路径/删除重命名绕过/错误base均拒绝；原件hash不变；仅临时Git项目测试；当前15项不回归。先补原policy测试未覆盖的真实Git/base/rename/delete夹具，不替原件“修正”而失去来源。独立PR评审其命令与信任边界后再接入，不能本轮暗中实施。

原件保留了其既有Markdown尾空格/末尾空行，完整git diff --check因此有诊断；未为“消除告警”重写原件。自有新增文件的空白检查通过，原件以完整摘要校验；诊断与范围见staging-checks.json。这不是修改测试或放宽运行验收。
