# Changelog

Changes that affect users are recorded here. Historical versions before 0.4.0 are not reconstructed in this file; consult Git history for older changes.

## 0.4.1 - Unreleased

- Record the MAEF 0.4.0 release, verified assets, and Mac/cloud upgrade and rollback instructions. No 0.4.1 release artifact or tag is created by this documentation update.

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
