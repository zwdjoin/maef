# MAEF v0.5 Token Collection Acceptance

Status is evidence-specific and is not a general guarantee for every Codex build. This matrix is updated against the v0.5 release-candidate SHA before merge.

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
| Python 3.12/3.13 | UNKNOWN | Not installed in this macOS environment; final PR Actions matrix must provide evidence. |
| Python footprint/performance comparison | PARTIAL | Same-host baseline/candidate benchmark captured. Source footprint increased to implement discovery and adapters; cold CLI/usage/progress medians improved modestly; usage CPU and RSS effectively unchanged. No file-level OS read counters on macOS. Archive sizes remain pending final committed build. |
| Candidate package validation | PASS (candidate commit only) | Commit `3f1467ac589fddea768cdd090336e1d0ee721c6b`: wheel passed Skill sync and clean Python 3.11 install/CLI smoke; distribution fixture passed with declared `contracts` extras. Skill ZIP and Plugin ZIP built by `package_skill_plugin.py` from the same commit; package tests 4 passed. Candidate sizes/SHA-256 are in `python-lightweight-benchmark.json`. Final assets must be rebuilt from merged main. |
| 0.4.0 upgrade and rollback | PARTIAL | In an isolated venv, installed official 0.4.0 wheel, initialized a synthetic schema-v2 project ledger, ran read-only check/recover, upgraded to the candidate wheel, then reinstalled 0.4.0. Ledger SHA-256 remained `69d2bdb64ebe5d424acfb4333777781b723a1f9e2495f453950f8d469d5a2f4c` throughout. `check` remained VALID; empty synthetic `recover` returned NEEDS_REVALIDATION as expected. This proves no ledger rewrite for this fixture, not compatibility with every historical populated ledger. |
| Release readiness | UNKNOWN | Requires exact-SHA independent review, remote CI, merged-main rebuild, asset hashes, clean install/upgrade checks and formal Release. |

## Known non-blocking unknowns

- The first observed native snapshot is not proof of the Session start; selected rollout sums are not promoted to complete Session totals.
- Desktop user-facing version hint differs from the rollout `cli_version` (`0.179.0` vs `0.179.0-alpha.5.1`); exact parser compatibility is tied to rollout metadata.
- TUI-specific source discovery, Cloud runtime usage, actual settlement fees, and parent-child usage inclusion semantics remain unknown.
- The platform supports source data discovery only through the local session index and rollout filesystem; this is not a supported public Codex Usage API and can change between host versions.
