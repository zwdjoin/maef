# MAEF 0.5.0 release candidate

Status: candidate branch only. This document becomes formal release notes only after review, CI, merge, build, installation and upgrade gates pass. No Tag, Release or public upload is made from the candidate branch.

## Product changes

- `maef usage report --auto-codex` discovers recent local Codex Sessions from `CODEX_HOME` (or `~/.codex`) and collects selected rollout usage on demand. Discovery is bounded to Codex session metadata and matching rollout files; it does not start a background service, call a model, or access the network.
- Supported local rollout metadata allowlist: Codex CLI `0.178.0-alpha.5`, `0.179.0`, and Desktop-originated rollout `0.179.0-alpha.5.1`. Response-level usage is deduplicated and checked against final Thread snapshots.
- `--source-format codex-exec-json` accepts explicit `codex exec --json` files and computes observed cumulative intervals in caller-supplied order. The first snapshot is not treated as a Session start.
- CLI imports project storage and command modules on demand. Knowledge category and feedback kind choices use a shared lightweight module.

## Install

After the v0.5.0 Release assets are available, install the wheel in the intended virtual environment:

```bash
python -m pip install maef_core-0.5.0-py3-none-any.whl
maef --version
python -m maef --version
```

Use the Native Skill ZIP or Plugin ZIP only through the corresponding host installation flow. Keep project-level `.agents/skills/` entries separate from user-level Skills, and preserve any project-owned Skill directory before updating it.

## Local usage

```bash
maef usage report --auto-codex --project . --lookback-days 30
maef usage report --auto-codex --all-projects --lookback-days 7 --format json
maef usage report --source session.jsonl --source-format codex-native --format json
maef usage report --source exec-one.jsonl --source exec-two.jsonl \
  --source-format codex-exec-json --format json
```

The default automatic query filters by the current project. `--all-projects` is explicit. Use `--session-id ID` to target known sessions. On macOS/Linux the CLI can be invoked normally; the wheel itself does not configure Codex or register a Skill automatically.

## Compatibility and limits

- Existing project ledgers are not migrated or rewritten by installation. A read-only `progress check` / `recover` compatibility test is required before claiming compatibility with a particular old project ledger.
- Complete Session start/end coverage, active-session finalization, TUI-specific behavior, Cloud usage, actual charges/Credits, and complete parent/child Agent attribution remain UNKNOWN or PARTIAL as recorded in `docs/verification/G7_V05_ACCEPTANCE.md`.
- Automatic local Session discovery was exercised on macOS only. Linux discovery relies on the supported Codex session directory/index and is not separately host-validated. Windows is not validated; platforms without `O_NOFOLLOW` fail closed for safe usage-log reads.
- `exec --json` reports lack verified timestamps and model/Turn identity in the tested sample; date, rate and task-link filters are rejected for this source.
- Local token counts are not API charges, subscription Credits, or cost.
- The local Codex rollout format is a host data format, not a stable public usage API. Only the versions listed in the acceptance matrix are enabled.

## Rollback

Use a dedicated virtual environment per MAEF version. To roll back, activate the previous environment or reinstall the previous wheel into its own environment. Restore a prior project Skill backup only if the MAEF-owned entry was explicitly updated. Do not remove project-owned files or alter Codex global configuration.

## G1–G7

Use the evidence-specific statuses in `docs/verification/G7_V05_ACCEPTANCE.md` and the latest `docs/verification/MAEF_V04_ACCEPTANCE.md`. This release candidate does not upgrade historical UNKNOWN or PARTIAL results to PASS.

Release commit, Tag, asset sizes, SHA-256 values and download links will be added only after actual main merge and Release publication.
