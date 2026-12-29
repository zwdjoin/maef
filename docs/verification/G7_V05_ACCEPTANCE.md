# MAEF v0.5 Token Collection Acceptance

This matrix records evidence from the merged v0.5.0 release commit and final release assets. Statuses are capability-specific, not guarantees for every Codex build.

| Capability | Status | Evidence / boundary |
|---|---|---|
| Automatic local Session discovery | PARTIAL | On-demand `--auto-codex`; reads local index metadata and resolves only selected rollout IDs. Default project filtering uses rollout cwd. Windows/Linux not yet exercised. |
| Version and source recognition | PARTIAL | Exact allowlist: rollout 0.178.0-alpha.5, 0.179.0, 0.179.0-alpha.5.1. Source classification uses explicit metadata. TUI-specific execution remains UNKNOWN. |
| 0.179.0 per-response accounting | PASS (selected evidence) | 25 redacted response rows, unique IDs, three Threads; per-thread response sums equal final Thread snapshots. |
| Cumulative snapshots and first baseline | PASS (selected semantics) | 0.178.0 snapshots remain baseline-only. Exec JSON observations are treated as cumulative, not Turn increments; first snapshot does not prove Session start. |
| Overlap/dedup/conflict behavior | PASS (selected/synthetic regression) | 0.179.0 token_count overlap excluded; exact duplicate Response idempotent, conflicting ID suppresses affected totals. |
| CLI Exec output adapter | PARTIAL | Explicit `--source-format codex-exec-json`; six redacted real stdout events now cover cumulative delta parsing and duplicate snapshots. Four Thread A observations produce 290,004 known interval tokens; first baseline, timestamps, model/Turn and full Session total remain UNKNOWN. Time/rate/task-link filters are rejected. |
| Model/Turn/Thread attribution | PARTIAL | Native rollout fields observed in selected records. Missing values remain unknown; identity/version scope is limited to tested formats. |
| Parent/child Agent attribution | PARTIAL | D sample has native parent Thread metadata; total inclusion semantics remain UNKNOWN and combined totals are withheld. root_turn_id alone is not a relation. |
| Codex Desktop use data | PARTIAL | Supplied 0.179.0-alpha.5.1 evidence has 30 response rows/3 turns and exact response-to-thread reconciliation. Automated Desktop discovery and cross-process completeness UNKNOWN. |
| Codex CLI TUI | UNKNOWN | Repository's prior acceptance explicitly says TUI was not separately exercised; rollout samples were from CLI Exec. |
| Cloud Token data | UNKNOWN | Historical Cloud access had no trustworthy runtime usage events; no retry or synthetic PASS. |
| Actual fees/Credits | UNKNOWN | No settlement record; never inferred from Token count. |
| No body/credential/network access | PASS (implementation inspection and tests) | Allowlisted projection, no-follow reads, no network/model calls; only selected session metadata/usage are parsed. |
| Redacted real-data oracle | PASS | `scripts/recalculate_g7_v05_codex.py --check`; 25 response rows; source and fixture hashes checked. |
| Local Python 3.11 focused tests | PASS (current worktree) | `tests/test_usage.py tests/test_usage_codex.py tests/test_benchmark_usage.py`: 101 passed, 3 subtests. |
| Local Python 3.11 full regression | PASS (current worktree) | `pytest -q tests`: 481 passed, 77 subtests. One earlier run exposed a stale test patch target after CLI lazy imports; test was corrected to patch `maef.storage.Store` and full rerun passed. |
| Python 3.12/3.13 | PASS (final PR CI) | PR #126 final head `2ba8a86b56bc8089767224748d5a78740dd8b205`: Base and Contracts CI passed on Python 3.11, 3.12 and 3.13; Docs CI passed. Post-merge main Python and Docs workflows also passed on merge commit `aebb5b8cc24efdb6d9a6c8182f53a89192e641ca`. |
| Python footprint/performance comparison | PARTIAL | Same-host baseline/candidate benchmark captured. Source footprint increased to implement discovery and adapters; cold CLI/usage/progress medians improved modestly; usage CPU and RSS effectively unchanged. No file-level OS read counters on macOS. Merged-main release archive sizes and SHA-256 are recorded in `MAEF_RELEASE_050.md`. |
| Release package validation | PASS (merged-main assets) | Wheel, Skill ZIP and Plugin ZIP were rebuilt from merge commit `aebb5b8cc24efdb6d9a6c8182f53a89192e641ca`, uploaded to GitHub Release v0.5.0, downloaded and SHA-256/size checked. Downloaded wheel passed `verify_skill_sync.py --wheel`; isolated Python 3.11 installation passed CLI/version/help and an outside-source distribution fixture. Exact hashes and sizes are in `MAEF_RELEASE_050.md`. |
| 0.4.0 upgrade and rollback | PARTIAL | In an isolated venv, installed official 0.4.0 wheel, initialized a synthetic schema-v2 project ledger, ran read-only check/recover, upgraded to the candidate wheel, then reinstalled 0.4.0. This historical test used the candidate build; a separate clean install of the final merged-main release wheel passed CLI/version/help and the out-of-source fixture. Ledger SHA-256 remained `69d2bdb64ebe5d424acfb4333777781b723a1f9e2495f453950f8d469d5a2f4c` throughout. `check` remained VALID; empty synthetic `recover` returned NEEDS_REVALIDATION as expected. This proves no ledger rewrite for this fixture, not compatibility with every historical populated ledger. |
| Release readiness | PASS (v0.5.0 issued) | PR #126 was independently reviewed at final head `2ba8a86b56bc8089767224748d5a78740dd8b205`; required CI passed; merge commit and annotated `v0.5.0` tag resolve to `aebb5b8cc24efdb6d9a6c8182f53a89192e641ca`; GitHub Release and all three verified assets are available at https://github.com/zwdjoin/maef/releases/tag/v0.5.0. This status covers release gates only, not all G1–G7 capabilities. |

## Known non-blocking unknowns

- The first observed native snapshot is not proof of the Session start; selected rollout sums are not promoted to complete Session totals.
- Desktop user-facing version hint differs from the rollout `cli_version` (`0.179.0` vs `0.179.0-alpha.5.1`); exact parser compatibility is tied to rollout metadata.
- TUI-specific source discovery, Cloud runtime usage, actual settlement fees, and parent-child usage inclusion semantics remain unknown.
- The platform supports source data discovery only through the local session index and rollout filesystem; this is not a supported public Codex Usage API and can change between host versions.

## Release provenance

- PR #126 final head: `2ba8a86b56bc8089767224748d5a78740dd8b205`; independent review PASS and required PR CI PASS.
- Merge commit and `v0.5.0` tag target: `aebb5b8cc24efdb6d9a6c8182f53a89192e641ca`; post-merge main Python and Docs CI PASS.
- GitHub Release: https://github.com/zwdjoin/maef/releases/tag/v0.5.0.
- Release asset hashes, sizes, clean install checks, and upgrade/rollback evidence: [MAEF_RELEASE_050.md](../../historical/releases/0.5.0/MAEF_RELEASE_050.md).
