# MAEF Core P2 — validation report

**Date:** 2026-10-20. **Status:** P2 offline reference MVP validated; production identity / CI / real Codex integration outstanding.

## Verified tests

| Test suite | Result | Coverage |
|---|---:|---|
| P1 core (`tests/test_core.py`) | **18/18 passed** | Project loading, SQLite CAS, idempotency, fencing, Outbox, Fake/Mock Codex adapters, isolated Worktrees |
| P2 (`tests/test_p2.py`) | **15/15 passed**, run in two groups | Signed REQ/Baseline/Task authorization, negative signing cases, quality gate, Git integration, independent reviewer acceptance, tamper prevention, concurrent completion, P1 migration |
| V1.1 unchanged contracts (`contracts/`) | **26/26 passed** | Original 22 Schema + cross-object / reference-store checks |
| **Total** | **59 tests passed** | Each suite independently re-run after final P2 modifications |

The P2 suite was run in partitions due to this container's longer-command timeout, with every P2 test covered: 9 tests in one partition and 6 in another. Do not misrepresent this as a single uninterrupted 59-test run.

## Build and packaging

- `python -m compileall -q maef scripts` — completed successfully.
- `python -m pip wheel --no-deps --no-build-isolation .` — generated `maef_core-0.2.0-py3-none-any.whl` successfully.
- Three new P2 security JSON Schemas included in wheel; V1.1 reference schemas retained.
- `codex` CLI **not present** in this environment; no real Codex API call or end-to-end app-server test performed.

## Negative tests exercised

1. No external trust store: delivery remains planned.
2. Fake Runner result never passes the quality gate.
3. Altered approved requirement digest rejected.
4. Forged detached signature rejected.
5. Altered TaskDefinition after authorization rejected.
6. Trust store located inside project rejected.
7. Failing quality process blocks acceptance.
8. Worktree changed after Runner result rejected.
9. Wrong Git integration commit rejected.
10. Incorrect reviewer signer / insufficient key permission rejected.
11. A later HEAD revision undoing the integration rejected.
12. Changing the externally pinned quality command invalidates old gate.
13. Two concurrent acceptance attempts cannot both transition the task.
14. P1 SQLite database requires explicit migration and backup.

## Validation boundaries

Local Ed25519 signing/verification shows content and operator-key binding; it does **not** verify organizational identity, key custody, or GitHub/SSO role membership. Demo operators are synthetic; no actual human was verified. Worktrees and host-local test subprocesses are not hardened trust boundaries. Production approval/CI demands service-account separation, protected branches, externally signed CI evidence, and stricter application of gate policy to hostile code.

The bundle includes a development-only framework manifest and does not provide signed MAEF framework releases. Task `completed` demonstrates verified integration + acceptance, not a production release or published software artifact.
