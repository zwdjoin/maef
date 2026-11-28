# MAEF P2.5 Validation Report

**Version:** maef-core 0.2.5  
**Scope:** P2.5 cross-session collaboration added to P2 implementation  
**Date:** 2026-10-20

## Verified results

| Test suite | Result | Method |
|---|---:|---|
| P2.5 Session Bridge / stdio MCP tests | **16 / 16 passed** | `python -m pytest -q tests/test_bridge.py` |
| P1 regression | **18 / 18 passed** | `python -m pytest -q tests/test_core.py` |
| P2 regression | **15 / 15 passed** | Two groups: 8 passed + 7 passed; whole-file run exceeded execution timeout before split |
| V1.1 contracts regression | **26 / 26 passed** | `(cd contracts && python -m pytest -q)` |
| **Total** | **75 / 75 passed in validated groups** | Multiple isolated invocations |

## Additional smoke test

On a freshly initialized, real Git demo project:

1. `bridge-init` installed project-local bridge tables and feed trigger.
2. `session start` created two independent sessions.
3. `tick --runner fake --max 2` ran two discovery tasks into review state.
4. `session send` wrote a direct progress message; `session inbox` read it.
5. `bridge-status` reported active sessions, event cursor and task states.
6. `export-status` wrote `.maef/handoff/STATUS.md` with Git HEAD and both tasks in review.

## Security and concurrency checks

- Historic task events backfilled; future P2 events appear atomically via SQLite trigger (including explicit transaction rollback test).
- Concurrent session message writes yield unique, ordered global cursor entries.
- Messages use idempotency keys and reject key reuse with modified content.
- Sender session must be active; closed sessions cannot send.
- Inbox cursor survives database restart and rejects impossible future acknowledgements.
- Targeted message bodies are redacted for unrelated sessions in the global feed.
- Cross-project database and session identities are isolated.
- MCP tool list does **not** expose task completion or approval mutations.
- Status export omits raw message bodies and refuses symlink overwrite of project files.
- JSON Schema examples validate against P2.5 add-on contracts.
- Python wheel built successfully and includes new modules and schemas.

## Known limits / next integrations

- Real Codex CLI/MCP runtime **not installed/tested** here; MCP stdio interaction tested with simulated JSON-RPC messages.
- No direct, automatic event posting into this ChatGPT conversation; ChatGPT can read a reviewed GitHub status commit through an appropriate connection.
- No real GitHub push or remote webhook listener implemented.
- No strong authenticated session identity; actors and roles are advisory local metadata.
- Worktree isolation is not OS sandboxing. Session messages remain untrusted.
- No production resilience tests for network partitions/large scale; SQLite assumes one local project host.
- Existing P2 framework build manifest is still a development fixture, not a signed artifact.
