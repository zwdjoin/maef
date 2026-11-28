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
