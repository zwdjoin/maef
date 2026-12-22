# Fixture 文件说明

每个 B 项的 `B*.json` 定义文件均带 `TEST FIXTURE / NOT APPROVED / NO PRODUCT WRITE` 标记。`*-snapshot.json`、B09-stale.json、B10-ready.json 和损坏 ledger 文本是直接交给 MAEF schema/CLI 的原始 payload；MAEF Progress schema 不允许在这些 payload 中额外加入 marker 字段，否则会把验证变成 schema 拒绝实验。因此 marker 放在与 payload 对应的已标记 fixture 定义文件中。payload 与定义文件均单独计算 SHA-256 并列入 `SHA256SUMS`。
