# 历史资料索引

这里保留复现、回滚与审计所需的资料。当前规则从 [AGENTS](../AGENTS.md) 进入。旧记录中的命令、授权和状态仅对当时的版本有效。

| 查找内容 | 入口与用途 |
| --- | --- |
| 旧根目录 G7 系列 | [能力实测](g7/G7_CODEX_CAPABILITY_REPORT.md)、[多环境矩阵](g7/G7_MULTI_ENV_ACCEPTANCE.md)、[P0 恢复点](g7/MAEF_V04_G7_P0_RECOVERY.md)。后续结论见[验收](../docs/verification/G7_V05_ACCEPTANCE.md) |
| 原始实验 | [G7 只读证据](g7/G7_CODEX_RAW_EVIDENCE/)。从仓库根执行 `(cd historical/g7 && sha256sum -c G7_CODEX_RAW_EVIDENCE/SHA256SUMS)`，保持当时的相对路径和文件字节 |
| 发布、升级和回滚 | [0.4.0](releases/0.4.0/MAEF_RELEASE_040.md) 与 [0.5.0](releases/0.5.0/MAEF_RELEASE_050.md) 各自与发行说明、升级指南同目录 |
| 已结束的交接 | [接管来源](recovery/TAKEOVER-2026-11-28.md)、[旧状态](recovery/PROJECT_STATUS.md)、[旧交接](recovery/HANDOVER.md)。保留原文中的历史路径，按对应提交取证 |

旧报告中的路径可在[整理前基线](https://github.com/zwdjoin/maef/tree/61fc67473a9cfef53623baae1479446d0e230574)复查。当前手工模板位于 [docs/templates](../docs/templates/)，历史验证工具位于 [scripts/history](../scripts/history/)。

## 第一批：历史实现原件恢复

本目录保存未经重构的历史源码/契约/配置/测试/文档，不加入默认PYTHONPATH，不安装Skill，不注册历史CLI，不升级任何数据库。当前运行核心仍为根src/maef 0.1.0。**原件已纳入 ≠ 运行能力已接入。**

## 来源与结构

来源HIST-002提交：00241c99061d1efe5c90cb5396d8d0b5d6d34ed9；本批从origin/main 14e5239dec0342e752e1aaddc84c33e204530828创建集成分支，未合并评审分支。完整来源记录见manifest.json、provenance/，每件可通过原ZIP SHA256/member/SHA256重建。

| 家族 | 原件根路径（保留原包顶层及内部结构） | 文件 |
|---|---|---:|
| Core P1/P2/P2.5 + 安装兼容件 | originals/core-p2.5/maef_core_p2_5/ | 143 |
| Codex policy starter | originals/policy-starter/codex-policy-starter-zh/ | 22 |
| 原生Skill v2.1 | originals/native-skill-v2.1/maef-codex-native-zh-v2.1/ | 29 |
| Framework v3.2 | originals/framework-v3.2/multi-agent-framework-v3/ | 36 |
| Framework v3.3 | originals/framework-v3.3/multi-agent-framework-v3.3/ | 18 |

248实体文件覆盖389来源成员。A02 Bridge的141文件完全包含于A01 Fix包，manifest的source alias逐件映射到相同路径，不提交重复树；A01新增2件保留。v3.2与v3.3并列保留，不按版本号覆盖。原包ZIP/Bundle/wheel、DB、venv和私钥不入库。

历史包的AGENTS、角色、CI只作为原件保存，未搬到根配置生效。originals下禁止顺手重构；必要修复进入patches/独立补丁层，只在临时副本应用。本批没有历史代码补丁。

## 验证与边界

```bash
python scripts/history/verify.py
python scripts/history/validate.py --output /tmp/maef-history-results
```

第二条显式创建各家族独立venv/临时源码，需Python3.11和安装依赖的网络；不会连UIM或启动真实模型。测试阶段禁Python网络调用，并将codex/gh替换为退出97的测试保护入口，不是OS沙盒认证。输出目录不应放入originals。

根CI继续运行当前15项，并增加原件摘要/导入边界检查。pytest.ini默认只发现tests；历史测试必须显式通过隔离工具运行。普通unittest根目录discover仍收集0项；正式当前命令`python -m unittest discover -s tests -v`运行15项，不能把0项误作覆盖。

结果见docs/restoration/BATCH1.md及quality/reports/hist-002-batch1/。每家族测试通过不等于生产/审批/真实Codex/UIM兼容。历史许可缺失事实与外部依赖边界见NOTICE.md，未推定原件MIT授权。

## 评审资料选择与状态

从HIST-002按文件选择台账/能力矩阵/恢复计划、部分HIST-001证据与意见；未带入两条评审分支整体历史，也未复制其根STATUS/HANDOVER覆盖main。provenance/selected-review-records.json列原始commit与选取路径。源资料描述的是当时阶段（例如“尚未纳入”），当前进度以docs/restoration/BATCH1.md、根状态/交接为准。旧相对引用仍可在固定来源提交读取，不代表所有原评审文件已合入本PR。

30类能力逐项纳入位置/当前支持/采用建议/必修或验证/适配边界/依赖/验收/下一PR范围见docs/restoration/batch1-capabilities.yaml。未找到等价历史原件的知识正文对账、UIM专属接入和生产能力没有伪造源码位置。


第二批维护说明（2026-11-29）：第一批已合并；原件与来源仍不变。新增的受维护只读适配见 ../docs/restoration/BATCH2.md，不导入历史包。默认 verify.py 仅校验原件/来源/边界；原第一批核心摘要断言通过 --batch1-core-baseline 显式启用，当前开发后预期失败，禁止刷新旧摘要绕过。当前测试数量以第二批 results.json 为准，以上15项是第一批当时快照。
