# Upgrade Guide: MAEF 0.3.x to 0.4.0

This guide describes a controlled candidate upgrade. It does not authorize changes to a consumer project's formal configuration or ledger.

## 1. Preserve the current environment and project state

- Record the current CLI version (`maef --version`) and Python executable.
- Keep the 0.3.30 virtual environment intact; install 0.4.0 into a separate virtual environment.
- For a project with MAEF-managed files or a progress ledger, record its Git HEAD/status and make a verified backup before any operation that can write.
- Do not initialize a ledger merely to test an upgrade.

## 2. Install in isolation

```sh
python3 -m venv .venv-maef-040
.venv-maef-040/bin/python -m pip install ./maef_core-0.4.0-py3-none-any.whl
.venv-maef-040/bin/maef --version
.venv-maef-040/bin/python -m maef --version
```

On Windows, invoke `.venv-maef-040\\Scripts\\python.exe` and `.venv-maef-040\\Scripts\\maef.exe`. Do not overwrite the 0.3.30 environment as part of the first check.

## 3. Inspect an existing project read-only

Use a disposable copy first:

```sh
.venv-maef-040/bin/maef project audit --path /path/to/project-copy
.venv-maef-040/bin/maef project deployment-audit --path /path/to/project-copy
.venv-maef-040/bin/maef progress check --project /path/to/project-copy
.venv-maef-040/bin/maef progress recover --project /path/to/project-copy --summary
```

These checks can report stale or unknown evidence; they do not repair it. Compare project files, Git status and ledger hashes before and after. Do not interpret `UNKNOWN`, `NEEDS_REVALIDATION`, or `INVALID` as a request to rewrite history.

## 4. Ledger compatibility

Installing the wheel does not migrate a ledger. Existing progress schema v1/v2 ledgers are not automatically converted; new initialization defaults to schema v3. Do not run `progress init` on an existing project to test the package. If a project-specific schema migration is ever needed, plan it separately with a verified backup, expected revision, explicit migration evidence, and a tested rollback.

## 5. Skill synchronization

In the MAEF source repository, `skills/maef-native-development` is canonical and `.agents/skills/maef-native-development` is the repository discovery symlink. Check that the link resolves and run `python scripts/verify_skill_sync.py`. A Python wheel installation does not by itself register the Skill with Codex Desktop. In consumer repositories, use a host-supported Skill/Plugin install path and verify discovered source separately from body loading and rule execution.

Windows symlink checkout permissions and native Desktop loading evidence remain unverified; use the host's supported installation flow and do not assume that a successful wheel install proves Skill discovery.

## 6. Roll back

If CLI checks fail, stop using the candidate environment and return to the retained 0.3.30 environment. Because both environments are isolated, this rolls back the executable without changing the project ledger. If you explicitly ran a write or migration operation, restore project data only from its verified backup and follow that project's recovery process; package downgrade alone does not undo data writes.
