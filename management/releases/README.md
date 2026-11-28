# 框架版本管理

Core v0.1.0 原始提交：09c9c8f0e6d973214b873b6fb6feea8b519e6bad。
附注标签对象：1d6d13535984d349ff35570cffe80c09e451d5f4；标签说明明确为 bootstrap / not production approved。

本轮接管改动位于该标签之后，不移动标签、不创建新正式版本。当前源码版本仍为 0.1.0，使用 main commit 精确区分交付。

后续发布必须有：不可变 commit、契约/Schema 版本、测试证据、变更与迁移说明、UIM 隔离兼容验证、回滚步骤和明确批准。历史 0.2.5 不能仅按版本数字替换本仓库。消费项目锁定 commit，并由其自身审批升级。
