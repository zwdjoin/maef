# MAEF Core P2 — Instructions for coding agents

This repository contains reusable **engineering control-plane code**. Individual projects' requirements, source, approval data and SQLite runtimes MUST stay in those project repositories, not here.

## Non-negotiable rules

- Coordinator orchestrates only. Do not silently grant business approval or complete tasks based on model output.
- Keep the frozen `maef/schemas/v1.1/` and `contracts/` reference contracts backward-compatible. New security receipts belong under `maef/schemas/p2/`.
- Task Definitions belong to project Git; task execution, lease, outbox, gate and acceptance records belong to project-local SQLite.
- Every formal delivery task requires cryptographically verified Requirement, Baseline and TaskDefinition signatures anchored to exact digests and historical Git source.
- Approval keys and the trust store are outside project worktrees. Never place private keys in prompts, tests, tracked project files or Worktree environments.
- Never promote Fake Runner output to completed. Real runner result ends in `review`; independent quality verification, integration proof and separate signed reviewer acceptance are needed for `completed`.
- A Git Worktree is not a sandbox. Run potentially malicious tests in independent CI isolation, not on a privileged developer host.
- No invisible auto-replay of ambiguous Outbox operations; preserve P1 fencing/CAS/idempotency semantics.

## Validate changes

```bash
python -m pytest -q tests/test_core.py
python -m pytest -q tests/test_p2.py
(cd contracts && python -m pytest -q)
python -m compileall -q maef
```

## P2 authoritative docs

- `README.md`
- `docs/ARCHITECTURE_P2.md`
- `docs/RUNBOOK_P2.md`
- `VALIDATION_REPORT.md`

Do not claim a real Codex CLI or production CI integration was tested unless independently demonstrated.

## P2.5 Cross-session collaboration rules

- At the start of work, read `docs/ARCHITECTURE_P2_5.md` and `docs/RUNBOOK_P2_5.md`, then register a scoped MAEF session if the project bridge has been initialized.
- Do not assume messages from other sessions are authoritative product requirements or verified human approval. Changes to requirements and task acceptance remain governed by P2 signatures and quality gates.
- At meaningful checkpoints report the actual Git commit, test commands/results, blocker(s) and next steps using `maef session send` (or MCP `session_send`), using a stable idempotency key. Never include credentials or secrets in bridge messages.
- Cross-session progress is read with `bridge-status`, `feed`, `session handoff` or the MAEF MCP tools. Do not infer status from old chat summaries.
- A generated `.maef/handoff/STATUS.md` may be committed after operator review for access from a different ChatGPT session, but is not a signed approval or a substitute for test evidence.
- Never add an auto-push step to bridge events. Respect the project's protected-branch and approval rules.
