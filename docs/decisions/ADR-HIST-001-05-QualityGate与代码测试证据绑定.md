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
