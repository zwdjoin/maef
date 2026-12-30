# Changelog

Changes that affect users are recorded here. Historical versions before 0.4.0 are not reconstructed in this file; consult Git history for older changes.

## 0.5.21 — Unreleased

- Clarify Worktree roles and separate Worktree/branch lifecycles; require Git-aware cleanup checks and prohibit force-removal of unverified work.
- Add regression tests for Worktree ownership, reuse/recovery, branch separation, and safe cleanup.

## 0.5.20

- Add immutable descendant-execution evidence snapshots that keep Task implementation commits separate from test execution commits, record test-definition and optional environment fingerprints, and allow current required tests to revalidate changed inputs without rewriting historical results.

## 0.5.2 - Unreleased

- Separate task-local execution eligibility from project-wide recovery diagnostics so unrelated historical evidence does not stop independent authorized work.

## 0.5.0 — 2026-12-19

### Added

- Discover recent Codex local Sessions from the supported session index or bounded date-shard fallback; collect selected local rollouts on demand without a background process, model call, or network request.
- Parse verified Codex rollout response records for CLI and Desktop sources, reconcile response sums with Thread snapshots, and retain unknown Session coverage, timestamp, cost, and parent/child attribution where evidence is missing.
- Parse explicit Codex `exec --json` cumulative snapshots and report observed interval subtotals without treating the first snapshot as a Session start.
- Add project/source/Thread/Turn/model grouping and stable JSON/text output for automatic local usage reports.

### Changed

- Lazy-load project and storage modules in the CLI; share category and feedback-kind constants from a lightweight module.
- Keep Cloud usage, TUI-specific behavior, actual billing, and complete Session lifecycle coverage explicitly unknown where the host data does not prove them.

Released as [`v0.5.0`](https://github.com/zwdjoin/maef/releases/tag/v0.5.0). Merge SHA, asset hashes, validation results, and remaining limits are recorded in [MAEF_RELEASE_050.md](historical/releases/0.5.0/MAEF_RELEASE_050.md).

## 0.4.0 — 2026-12-19

### Added

- Added the Native Development Skill with task-routed references, project engineering guidance, and a repository-level Codex discovery link at `.agents/skills/maef-native-development`.
- Added explicit project audit, deployment planning, progress ledger, task lease/fencing, evidence, context, and recovery workflows to the MAEF CLI.
- Added offline usage reporting for explicit event files, including deduplication, cumulative snapshot handling, conservative unknown propagation, task/activity linking, rate snapshots, and JSON/text output.
- Added report provenance, source boundaries, install/audit guidance, and the G1–G7 acceptance record.

### Changed

- The canonical Native Development Skill remains under `skills/maef-native-development`; the repository discovery entry is a symlink, not a second editable source.
- Corrected the synthetic usage benchmark to normalize macOS peak RSS bytes to KiB. This corrects benchmark output and does not add runtime resource monitoring to the CLI.
- Existing progress ledgers are not automatically migrated by package installation. Existing schema versions are handled according to their existing CLI contracts; new initialization defaults to schema v3.

### Known limitations

- G1, G2, G3, G4, G6 and G7 remain PARTIAL; G5 PASS is limited to the recorded integration gates. See `docs/verification/MAEF_V04_ACCEPTANCE.md`.
- Codex Desktop Skill source selection, body loading, and rule execution remain UNKNOWN in the available host evidence.
- Windows/Linux symlink checkout behavior and actual Codex Session completeness, attribution, billing, and selected resource counters remain unverified.
- This release does not prove multi-model quality comparisons, autonomous scheduling, or complete G7 real-host telemetry.
