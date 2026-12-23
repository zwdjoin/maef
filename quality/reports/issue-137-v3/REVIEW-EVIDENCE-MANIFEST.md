# 独立评审证据清单

候选远端分支 docs/issue-137-v3-design，提交 `23d56d72494c60fe3a1affac19911f7d9406259d`。独立临时检出 `/tmp/maef-137-review` 的工作区干净。共同基线 `4435091ec635757809a06946f61f5ccc23648fea`。候选 SHA-256 `3b2a25d28346a19ab27add209d43948f76092797a6e99aee0252dd144a2e319f`。提交内原 SHA256SUMS 十二项全部 OK。

独立阅读 `V3-FINAL-CANDIDATE.md`、`EXPERIMENT-MATRIX.md`、`V3-FINAL-DELTA.diff`。核对当前 AGENTS.md、Skill 入口及 references 的 requirements、progress、agent-contract、git-and-quality、rule-sources，以及 `src/maef/progress.py`、`src/maef/tasks.py`、`pyproject.toml`、`src/maef/__init__.py`、`skills/maef-native-development/sync.json`、`scripts/verify_skill_sync.py` 和 `.github/workflows/ci.yml`。历史报告未以设计者自检结论替代独立核验。

验证命令包括 `git rev-parse HEAD`、`git status --short`、`git merge-base 4435091ec635757809a06946f61f5ccc23648fea HEAD`、`sha256sum` 和从仓库根运行的 `sha256sum -c quality/reports/issue-137-v3/SHA256SUMS`。评审结束重新核对候选 SHA、临时检出状态与报告摘要。未运行 T01–T08 的未来实验，未声称 Agent 行为或宿主拦截已验证。

本目录 SHA256SUMS 在保留原十二条的基础上追加本次三份报告的摘要。原候选和原证据未改。
