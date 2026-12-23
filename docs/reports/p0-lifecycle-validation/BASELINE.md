# P0 Lifecycle Validation — Baseline

## Result

Baseline established from the repository and live GitHub facts available on 2026-12-23. This report contains evidence inventory and scoped experiments; it does not claim complete real-agent validation.

| Item | Observed fact | Evidence |
|---|---|---|
| Repository main | `85ab288c1509ae0eb78c38b2039b054ad28a8846`, 2026-12-23 14:51 +08:00 | `git fetch origin --tags`; `origin/main` |
| Local checkout before report | `4435091ec635757809a06946f61f5ccc23648fea` | initial `git rev-parse HEAD` |
| Source version | 0.5.8 | `pyproject.toml` at main |
| Latest formal tag | v0.5.2 at `8baca18c066a05018a0ee173887ab88f73544c0f` | `git tag --sort=-version:refname`; `git rev-parse v0.5.2` |
| Issue #140 | OPEN, `status:proposed`; explicitly authorizes read-only inventory/design/validation but prohibits MAEF product, Skill, runtime, release, consumer-project edits and product PR | live GitHub issue fetch |
| Design artifact | Issue links `docs/reports/issue-140-lifecycle-design`; that directory is absent from fetched main | `rg --files docs/reports/issue-140-lifecycle-design` returned ENOENT |
| PROJECT_STATUS / HANDOVER | Current entry dates 2026-12-08; says #48 open/verifying and #75 independent session experiment not started | files at main, top sections |
| MAEF skill | Current Cloud skill copy was readable; repository `AGENTS.md` says activation is mandatory before development/debug/test/Git writes. No host activation record available | Cloud skill read + repository `AGENTS.md` |
| Host/runtime identity | Current session exposes an agent, but model/runtime build identifier and actual installed MAEF release are unavailable | environment status and session-visible metadata |

The source checkout, Git tag, release notes, and any package installed in a host are separate facts. No host package inventory was exposed, so “host actually loaded v0.5.8” is **UNKNOWN**. v0.5.8 source does not prove v0.5.8 was formally released.

## Related issues

- #48: recovery reconciliation and current project summary staleness; existing reports contain historical CLI evidence. Current status remains OPEN/VERIFYING in PROJECT_STATUS and HANDOVER.
- #75: full design knowledge persistence and cross-session handoff; prior independent session experiment explicitly not started.
- #119: ordinary technical decisions within an existing authorization; backlog, not implementation authorization.
- #135: autonomous planning/goal-driven continuous development; proposed design, no implementation authorization.
- #136: V1 decision validation of #135, with explicit requirement that model-only evidence not be represented as MAEF runtime capability.
- #137: delegation/delivery rules; PR #138 is reflected at main; Issue #137 remains proposed. These rules are behavior requirements, not proof of host enforcement.

Live GitHub fetches were performed for #140, #75, #119, #135, #136 and #137. The detailed API response for #140 is preserved in conversation tool output; no issue was modified.

## Existing artifacts sampled

`PROJECT_STATUS.md`, `HANDOVER.md`, `docs/reports/issue-48-final-acceptance/report.md`, `tests/test_progress_recovery_diagnostics.py`, `tests/test_progress.py`, `src/maef/progress.py`, `src/maef/tasks.py`, and `src/maef/candidate_evidence.py`.

Historical #48 report records that recovery can reconcile some stale HANDOVER/checkpoint and PR/main facts, but previously missed a stale current PROJECT_STATUS claim in one consumer project. The later report text describes a proposed recheck; this is not a fresh test on current main or a live consumer project. Historical tests are unit/fixture or recorded CLI evidence, not evidence that an independent agent resumed work.

