# Upgrade MAEF CLI to 0.5.0

This guide is for an isolated CLI upgrade. It does not migrate a consumer project, change Codex settings, or install/replace Skills automatically.

## 1. Record the current version and keep isolation

```bash
maef --version
python -m maef --version
python -m venv .venv-maef-050
. .venv-maef-050/bin/activate
python -m pip install /path/to/maef_core-0.5.0-py3-none-any.whl
maef --version
```

Keep the previous MAEF environment available until the new one passes local checks. Do not replace a shared or system Python installation.

## 2. Preserve and inspect existing project data

Installation does not rewrite `.maef/`, progress ledgers, requirement records, or evidence. Before using the new CLI against an existing project:

1. Make the project's normal backup or confirm its versioned backup exists.
2. Run `maef progress check --project /path/to/project` and `maef progress recover --project /path/to/project` only if supported by that project's recorded CLI contract.
3. Compare the working tree and ledger file checksums before and after the read-only checks.
4. Preserve historical `UNKNOWN`, `FAILED`, and unresolved evidence exactly as recorded.

If a project uses a format not accepted by the current CLI, stop and retain the old MAEF environment. Do not initialize, migrate, reconcile, or repair the ledger as part of an installation check.

## 3. Install host resources separately

The wheel installs framework files under its virtual environment's `share/maef/skills/`; it does not register project Skills. For a project-level Skill, inspect `<project>/.agents/skills/maef-native-development` first. If it is MAEF-owned and the project owner intends to update it, create a dated backup, install the published Skill ZIP, verify the archive manifest, and reopen the project. Keep unrelated/project-owned Skills intact. User-level Skill installation is a separate choice and is not required for project-level discovery.

Install the Plugin ZIP through the supported host/plugin flow. Do not overwrite an existing plugin cache or mutate global Codex configuration as an upgrade shortcut.

## 4. Verify use of local Codex data

```bash
maef usage report --auto-codex --project /path/to/project --lookback-days 30 --format json
```

The command is offline and read-only. Review the reported source type, selected rollout count, completeness, and warnings. A complete Session total is UNKNOWN unless the source proves its start and full lifecycle. Do not add an Exec JSON report to a rollout report for the same Thread.

Local discovery was exercised on macOS. Linux and Windows host discovery remain unverified; Windows Python builds without `O_NOFOLLOW` fail closed when opening local usage files. The regular CLI and wheel installation are separate from that usage-collector platform limitation.

## 5. Roll back

For CLI rollback, deactivate `.venv-maef-050` and use the retained prior virtual environment (or reinstall the previous wheel into a separate environment). For a project Skill, move the updated MAEF-owned directory aside and restore the dated backup. Leave project-owned Skill files and Codex global/user configuration untouched. No ledger rollback should be necessary because upgrade checks are read-only.
