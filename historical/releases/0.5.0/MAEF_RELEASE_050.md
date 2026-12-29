# MAEF 0.5.0 Release Record

## Release identity

- Release: [MAEF 0.5.0](https://github.com/zwdjoin/maef/releases/tag/v0.5.0)
- PR: [#126](https://github.com/zwdjoin/maef/pull/126), merged with a GitHub Merge Commit.
- PR final head: `2ba8a86b56bc8089767224748d5a78740dd8b205`.
- Merge commit, `main` release source, and annotated `v0.5.0` tag target: `aebb5b8cc24efdb6d9a6c8182f53a89192e641ca`.
- Tag verification: tag resolves to the merge commit; the release assets were rebuilt from that commit.
- Independent review: PASS on PR final head; no blocking findings.
- Required PR CI: Base and Contracts passed on Python 3.11, 3.12, 3.13; Docs passed.
- Post-merge CI: Python and Docs workflows passed on the merge commit.

## Release assets

All assets were built from the merged `main` commit above, uploaded to GitHub Release, downloaded again, and checked for byte size and SHA-256.

| Asset | Size | SHA-256 |
|---|---:|---|
| `maef_core-0.5.0-py3-none-any.whl` | 218,034 bytes | `86edbf9e88917a4bd73a21c53c65c4f1a022690a036cae865bfdaa609f95757f` |
| `maef-skill.zip` | 53,783 bytes | `f72d539b9b7f47f567b1b2ae00c6b8448381b3e1817fa30c0d199f45097f7125` |
| `maef-plugin.zip` | 54,614 bytes | `328f612c55a14e639ec26e63bdc209074d96a9679c02b972a5a5f36aa7e2c435` |

The downloaded wheel passed `verify_skill_sync.py --wheel`. The release contains a single canonical Skill source under `skills/maef-native-development`; `.agents/skills/maef-native-development` remains a Git symlink discovery entry.

## Installation checks

A clean Python 3.11 virtual environment installed the wheel built from the merged commit. These commands succeeded:

- `maef --version` → `0.5.0`
- `python -m maef --version` → `0.5.0`
- `maef --help`
- Distribution fixture outside the source checkout (`PASS_WHEEL_OUTSIDE_SOURCE`)

The installed CLI also auto-discovered the three specifically authorized local Codex Thread rollouts without explicit file paths. It examined 19 usage entries and reported input 495,873, cached input 454,510, output 2,405, total 498,278. Completeness remains UNKNOWN because the observed records do not prove full Session starts/lifecycle; these numbers are observed-data totals, not a claim of complete Session usage.

## Upgrade and rollback check

An isolated virtual environment installed the official 0.4.0 wheel, created a synthetic schema-v2 ledger, ran read-only `check` and `recover`, upgraded to the 0.5.0 candidate wheel, then reinstalled 0.4.0. The fixture ledger SHA-256 stayed `69d2bdb64ebe5d424acfb4333777781b723a1f9e2495f453950f8d469d5a2f4c`; `check` remained VALID and the empty synthetic `recover` correctly returned NEEDS_REVALIDATION.

This is a PARTIAL compatibility check: it proves this synthetic ledger was not rewritten during the tested package changes, but does not prove compatibility with every populated historical ledger. Use a dedicated virtual environment per MAEF version and preserve project ledgers before upgrades.

## G1–G7 release status

The release did not promote unresolved capability evidence to PASS. See [G7 v0.5 Acceptance](../../../docs/verification/G7_V05_ACCEPTANCE.md) and the [MAEF v0.4 acceptance matrix](../../../docs/verification/MAEF_V04_ACCEPTANCE.md) for detailed evidence.

- G1: PARTIAL
- G2: PARTIAL
- G3: PARTIAL
- G4: PARTIAL
- G5: PASS for recorded PR/release integration gates; broader capability claims remain evidence-scoped
- G6: PARTIAL
- G7: PARTIAL

Known UNKNOWNs include Codex CLI TUI-specific execution, Cloud Token data, actual fees/Credits, complete Session-start/lifecycle coverage, parent/child usage inclusion semantics, and live Linux/Windows host data behavior. Desktop selected use data is PARTIAL; full lifecycle and automated discovery are UNKNOWN. macOS `read_bytes` counters were unavailable. Windows was not exercised and may fail closed if `O_NOFOLLOW` is unavailable.

## Release scope and follow-up

- This release does not claim actual billing, Credits, complete Session totals, or exact parent/child Agent usage allocation.
- Cloud collection is not claimed. The local collector is on-demand, deterministic, and does not call a model or network service.
- No UIM, IMU Analyzer, AECC, or other consumer project was upgraded.
- No user-wide MAEF installation was changed by release validation.
- Version rollback means reinstalling the earlier wheel in its own environment; project data is not automatically migrated or rewritten.
