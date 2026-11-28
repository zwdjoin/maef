# P1 Operations Runbook

## Bootstrap & validation

```bash
python -m pip install -e '.[dev]'
python scripts/create_discovery_demo.py /tmp/maef-p1
python -m maef --project /tmp/maef-p1 doctor
python contracts/tools/validate.py /tmp/maef-p1
```

A project stores `.multiagent/{project.yaml,framework.lock.yaml,policy.yaml}`, `requirements/modules.yaml`, and `work-items/tasks/TASK-NNN.yaml`. The framework is independently versioned. Source commits must exist in project Git before real Codex execution.

## Task execution

```bash
python -m maef --project /tmp/maef-p1 sync
python -m maef --project /tmp/maef-p1 plan
python -m maef --project /tmp/maef-p1 schedule --max 2
python -m maef --project /tmp/maef-p1 dispatch --runner fake
python -m maef --project /tmp/maef-p1 status
python -m maef --project /tmp/maef-p1 outbox
python -m maef --project /tmp/maef-p1 events RUN-101
```

Or execute one bounded batch: `python -m maef --project /tmp/maef-p1 tick --max 2 --runner fake`.

## CLI-based Codex runner

Install/authenticate Codex outside MAEF. Run `python -m maef --project /tmp/maef-p1 probe-codex` first. Use a **fresh** project and `tick --runner codex --timeout 600` for read-only discovery. Do not use the mocked tests as proof of real sandbox enforcement.

## Crash recovery / reconciliation

If an external operation is `in_flight` following a crash, examine `maef status`, `maef outbox`, and `.multiagent/runtime/worktrees/`. Only after confirming no running Codex process should an operator execute:

```bash
python -m maef --project /tmp/maef-p1 recover
```

This records uncertainty and blocks automatic relaunch; it does **not** requeue or erase modifications. An authorized reconciler/retry workflow is not yet implemented. Use a new task through a reviewed decision rather than manually rewriting SQLite rows.

## Upgrades

The framework lock is intentionally strict. An unsupported version or altered build identity results in a startup error. Do not change lock values to make the error disappear. Restore the matching framework release or execute a formally reviewed migration (not yet implemented in P1).

## Operational limitations

- Project-local SQLite is a single-host authority; keep DB and worktrees on a reliable local filesystem.
- Runtime state files and Codex output must be excluded from Git and managed per project.
- Quality gate, permissioned human approvals, Git signature checks, production CI, and automatic retry logic are deliberately not implemented.
- Before real feature work, implement an externally verifiable decision/baseline attestor and a trusted review→complete transition.
