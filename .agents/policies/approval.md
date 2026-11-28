# 可信审批边界

Codex 执行沙盒权限与 MAEF 工程审批独立。`approval_policy = never` 不能授予需求、架构、基线批准权。审批须有明确 actor + 来源证据，重大基线的正式批准应由 UIM 既有门禁实现（当前尚未自动对接）。
