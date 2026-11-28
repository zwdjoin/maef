# MAEF Core P1 — Architecture & Interface Decisions

## Control plane and data ownership

```mermaid
flowchart TB
 F[Framework repo: MAEF P1 core + v1.1 contract] --> L[Project loader / compatibility]
 P[Project repo: requirements + task definitions + code] --> L
 L --> C[Project Coordinator]
 C --> S[(Project-local SQLite)]
 S --> E[Events / CAS / Idempotency]
 S --> O[Outbox runner.start intent]
 O --> D[Bounded workers]
 D --> R[Codex CLI / Fake Runner]
 R --> W[Per-attempt Git worktree]
 R --> C
 C --> S
```

`maef.project.load_project(path)` reads only authority files and checks v1.1 schema, artifact digest equality and module/task dependencies. It rejects pin mismatches and filesystem path escapes. It does **not** verify the real owner of an approval or cryptographically attest the release manifest.

`maef.store.Store(db_path, project_id)` owns SQL operations and is the **single transactional authority** for execution state. All state commands use `BEGIN IMMEDIATE`; in one DB transaction they check expected version/lease fence, update execution, append v1.1 event and persist Outbox intent. `commands` enforces `(project, operation, idempotency_key)` uniqueness; same key/different payload is rejected. `synchronous=FULL` and WAL improve local durability but are not cross-process filesystem/network consensus.

`maef.coordinator.Coordinator(project, runner)` reads immutable task definitions, moves dependency-ready tasks into `ready`, atomically claims `ready → leased`, dispatches durable `runner.start` intents, validates agent-result schema, then changes `running → review` or `failed`. `dispatch_batch` runs a bounded worker batch using independent DB connections per worker. The current workflow contains no privileged operation to self-approve a task.

## Event and command contract

`Store.events_for(RUN-ID)` returns JSON envelopes conforming exactly to the existing v1.1 `event.schema.json`. A valid envelope includes `aggregate`, `sequence`, `expected_previous_sequence`, actor, causation/correlation IDs, event type and payload. `Store.snapshot()` maps SQL state to `task-execution.schema.json`; `Store.outbox_envelopes()` maps Outbox records to v1.1 schema. The on-disk P1 DB schema is versioned **p1.1**, independent of document-schema version **1.1**.

## Execution state machine

```mermaid
stateDiagram-v2
    [*] --> planned: register definition
    planned --> ready: all dependencies completed + gate permits
    ready --> leased: CAS claim + Attempt + Outbox in one transaction
    leased --> running: observed runner start
    running --> review: valid AgentResult (not delivery approval)
    running --> failed: observed structured non-success
    leased --> needs_reconciliation: ambiguous side effect
    running --> needs_reconciliation: crash/unknown result
    review --> [*]: manual quality gate not implemented in P1
```

The state and event schema allow `completed` for future phases, but P1 provides **no Agent-accessible completed transition**. Dependency graph evaluation checks `completed` but P1 does not falsely promote review results.

## Outbox state protocol

- `pending`: runner start not yet attempted; one worker claims it atomically.
- `in_flight`: the external operation may have started; P1 never re-launches this operation after restart without reconciliation.
- `completed`: output accepted by control plane as `review` / `failed`, and ledger acknowledged.
- `needs_reconciliation`: side effect result unknown or unsafe; human/attested reconciler must inspect worktree and external process.

SQLite cannot atomically commit a Codex session, Git commit or CI job. Therefore *at-least-once command receipt + idempotent local state updates + externally reconciled side effects* is the explicit consistency contract, not distributed exactly-once.

## Runner boundary

The `FakeRunner.run(contract, workspace)` test double emits fixed structured results. `CodexCLIRunner.probe()` checks the executable and supported CLI switches (it **does not attest sandbox isolation**). `CodexCLIRunner.run()` executes `codex exec --sandbox read-only --output-schema ... --output-last-message ... -` for analysis/spike; sends prompt on stdin; uses a temporary result directory; validates JSON output types. `GitWorkspace.create()` performs detached `git worktree add` at the pinned source commit; modified paths are checked against contract scope.

The CLI sandbox and the Git worktree are *separate* mechanisms. Worktree is edit isolation; sandbox is security confinement, dependent on platform and runtime settings. Approving a Runner's request does not approve project requirements.

## Concurrency design & limitations

Concurrent workers compete via SQLite `BEGIN IMMEDIATE` and unique Outbox operation keys; only one worker receives an operation. Lease epoch fences late attempts. A bounded execution extends its lease before starting, to cover requested timeout and grace. Worker process crashes can still leave external worktree/process side effects; `recover` moves in-flight entries to `needs_reconciliation`, not `pending`.

P1 has no multi-machine leader election or background heartbeat/watchdog daemon. For long-running jobs or remote workers, design and test a separate lease supervisor before production deployment.

## Separation of version dimensions

Framework implementation, document schema, policy/workflow, adapter version, requirement revision and project release evolve independently. P1 compares the current project lock with the installed **development-fixture** manifest and rejects unsupported document versions. Historical baseline snapshots are never rewritten to match current lock. Signed manifests and historic Git attestation remain P2 tasks.
