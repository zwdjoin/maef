# MAEF 接力说明

## 给 Codex 的首次任务

1. 阅读 AGENTS.md、CONTEXT.md、PROJECT_STATUS.md、docs/roadmap/UIM_ACTION_MATRIX.md。
2. 检查真实 git 状态，执行 `python -m unittest discover -s tests -v`。
3. 实际检查 UIM Git 工程及其历史 MAEF 适配配置，不以聊天猜测替代代码证据。
4. 实现真实兼容性探针及 Git+SQLite 不一致补偿，补充回归测试与质量门禁。
5. 只在明确批准下更新 UIM 旧版 framework.lock.yaml 和 maef_adapter.yaml。

## 当前交接边界

框架 Git 初始仓库可用于 Codex 接管；UIM 并未在本轮直接修改。没有自动背景运行，也没有将任何 UIM M0 状态标记为验收通过。
