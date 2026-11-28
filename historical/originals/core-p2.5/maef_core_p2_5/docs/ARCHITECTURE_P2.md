# MAEF Core P2 — Architecture and contracts

## 1. Component boundaries

`MAEF ProjectLoader → Coordinator → SQLite Store (CAS/Event/Outbox) → RunnerAdapter → review candidate → independent QualityGate → Git integration check → signed reviewer acceptance → completed`.

- **MAEF** owns requirements/governance verification, task lifecycle, event/outbox, gate and acceptance decisions.
- **Codex CLI** executes model/tool loops in a detached Git Worktree; it cannot approve requirement changes or mark tasks completed.
- **Project** owns immutable Git-backed requirement revisions, baseline, architecture, code and tests.
- **External operator security domain** owns Ed25519 private keys and trust store, never entrusted to Agent worktrees.

## 2. Domain and schema

Original 22 v1.1 contracts retained byte-for-byte. Three additional P2-specific machine contracts live in `maef/schemas/p2/`:
- `trust-store.schema.json`: public keys, project scopes, operations and mandatory gate argv.
- `signed-attestation.schema.json`: detached signature over deterministic canonical JSON; Ed25519.
- `acceptance-subject.schema.json`: task, attempt, artifact, gate, integrated Git Commit and digest binding.

`TaskDefinition` remains Git-persisted. `TaskExecution`, `AgentAttempt`, Outbox, events, gate reports, candidate digest and acceptance proofs are persisted in project-specific SQLite (never in Git).

## 3. Approval trust path

1. The Requirement revision is schema valid, `approved`, and content digest matches its exact `content` object.
2. Human Decision `DEC-*` names the revision and matching digest and grants `approve_requirement`.
3. A detached Ed25519 signature over the whole Decision verifies using an externally owned key with matching human identity, project and operation.
4. The sealed Baseline manifest references the requirement revision/digest and has an approved `seal_baseline` Decision and detached signature.
5. The requirement content matches the historical Git object at the baseline's requirement-source commit; the Task source commit descends from that commit and contains the sealed baseline and its signed Decision.
6. The TaskDefinition digest itself is signed with `authorize_task` so that an approved requirement cannot silently authorize arbitrary task objectives.
7. These checks run at planning and again before launch. Unauthenticated URLs and YAML flags are never sufficient.

## 4. Completion and crash semantics

- SQLite `BEGIN IMMEDIATE` transactions enforce per-task CAS state/event/order integrity.
- The Runner Outbox is written atomically with task claim. Ambiguous external runs are never silently replayed.
- Successful Runner output is recorded as `review`, with independently sampled changed paths and file hashes in `review_candidates`.
- External-test gate report becomes a `quality.gate_checked` event and durable `quality_gates` row.
- Acceptance command re-verifies artifact hash, changed-path set, gate policy, integration commit reachable from HEAD, and matching changed bytes at integration Commit and current HEAD.
- Human reviewer signs the exact acceptance subject. Coordinator verifies reviewer key permission and separation from request/task approvers; `Store.complete` also cryptographically checks the signature.
- The `completed` transition, `task.accepted` event and durable signed `acceptance_proofs` record share one SQLite transaction.
- A stopped process can re-read the receipts; no model summary is the source of truth.

## 5. Atomicity limits

SQLite and Git operations are not one global ACID transaction. Git integration happens independently; *only after* verifying reachable Git content and signed quality evidence is the SQLite execution moved to `completed`. Crash between Git integration and SQLite acceptance leaves a visible `review` task, not a false completed task.

Current proof compares changed file bytes, not protected-branch API attestations, signed commits, provenance for source files not changed by this attempt, or all CI checks. Do not use local subprocess gates on untrusted code without OS-level isolation.

## 6. Threats deliberately rejected

- Fake model output claiming approval or completion.
- Changed Requirement or baseline after signature.
- Task objective changed and digest recomputed without task authorization.
- Forged or revoked/disabled/wrong-scope Ed25519 key.
- Wrong project, wrong requirement revision, unanchored historical requirement.
- Modified Worktree after Runner completion.
- Quality test failure or quality command differing from operator-pinned policy.
- Old integration commit subsequently reverted at HEAD.
- Old attempt/replayed state transition, concurrent duplicate completion.

## 7. Threats not yet solved

A process with arbitrary write access to the SQLite DB, Git objects, operator trust files or signing private keys can bypass process-level protection. Production needs OS identity separation, protected branches, external CI/service attestation, and encrypted secrets management. A quality test executed on the Coordinator host can execute arbitrary project code. Runner worktree separation is not an OS sandbox.
