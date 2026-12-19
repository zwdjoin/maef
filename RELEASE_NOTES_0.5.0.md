# MAEF 0.5.0

Released 2026-12-19 from main merge commit `aebb5b8cc24efdb6d9a6c8182f53a89192e641ca`, tagged `v0.5.0`. Detailed asset provenance and validation are recorded in [MAEF_RELEASE_050.md](MAEF_RELEASE_050.md).

## Product changes

- `maef usage report --auto-codex` discovers recent local Codex Sessions from `CODEX_HOME` (or `~/.codex`) and collects selected rollout usage on demand. Discovery is bounded to Codex session metadata and matching rollout files; it does not start a background service, call a model, or access the network.
- Supported local rollout metadata allowlist: Codex CLI `0.178.0-alpha.5`, `0.179.0`, and Desktop-originated rollout `0.179.0-alpha.5.1`. Response-level usage is deduplicated and checked against final Thread snapshots.
- `--source-format codex-exec-json` accepts explicit `codex exec --json` files and computes observed cumulative intervals in caller-supplied order. The first snapshot is not treated as a Session start.
- CLI imports project storage and command modules on demand. Knowledge category and feedback kind choices use a shared lightweight module.

## Install

Download the v0.5.0 wheel from the [GitHub Release](https://github.com/zwdjoin/maef/releases/tag/v0.5.0) and install it in the intended virtual environment:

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

The default automatic query filters by the current project. `--all-projects` is explicit. Use `--session-id ID` to target known sessions. The wheel itself does not configure Codex or register a Skill automatically.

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

Use the evidence-specific statuses in `docs/verification/G7_V05_ACCEPTANCE.md` and `docs/verification/MAEF_V04_ACCEPTANCE.md`. This release does not upgrade historical UNKNOWN or PARTIAL results to PASS.

## Release assets

| Asset | Size | SHA-256 |
|---|---:|---|
| `maef_core-0.5.0-py3-none-any.whl` | 218,034 bytes | `86edbf9e88917a4bd73a21c53c65c4f1a022690a036cae865bfdaa609f95757f` |
| `maef-skill.zip` | 53,783 bytes | `f72d539b9b7f47f567b1b2ae00c6b8448381b3e1817fa30c0d199f45097f7125` |
| `maef-plugin.zip` | 54,614 bytes | `328f612c55a14e639ec26e63bdc209074d96a9679c02b972a5a5f36aa7e2c435` |

Download all assets from [GitHub Release v0.5.0](https://github.com/zwdjoin/maef/releases/tag/v0.5.0). The `v0.5.0` tag dereferences to the merge commit above.
