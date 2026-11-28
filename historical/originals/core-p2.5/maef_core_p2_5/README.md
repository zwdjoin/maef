# MAEF Core P2.5 — Session Bridge / Cross-Session Collaboration

**Status:** Runnable additive P2.5 extension of MAEF P2. The same SQLite task authority, P2 signatures, Worktree and Outbox remain in place.

**New:** Session Registry, heartbeats, global incremental project feed, idempotent direct/broadcast session messages, durable inbox cursors, per-session handoff context, safe Git-shareable STATUS.md, CLI and dependency-free minimal MCP stdio endpoint. No autonomous connection into an existing ChatGPT chat.

See [P2.5 Architecture](docs/ARCHITECTURE_P2_5.md) and [P2.5 Runbook](docs/RUNBOOK_P2_5.md).

Quick start:

```bash
python -m pip install -e '.[dev]'
python scripts/create_discovery_demo.py /tmp/maef-demo
maef --project /tmp/maef-demo bridge-init
maef --project /tmp/maef-demo session start --client codex-cli --actor codex --role developer
maef --project /tmp/maef-demo bridge-status
maef --project /tmp/maef-demo export-status
```

Run regression tests:

```bash
python -m pytest -q tests/test_bridge.py
python -m pytest -q tests/test_core.py
python -m pytest -q tests/test_p2.py
(cd contracts && python -m pytest -q)
```

---

# MAEF Core P2 — Trusted approvals, quality gates, delivery closure

**Status:** Runnable P2 reference implementation, **not production security hardened**. Based on P1 and **unchanged v1.1 JSON schemas** plus three additive P2 attestation schemas. Framework is reusable; all business data and code live in each project's Git repository; project-local runtime data is in a Git-ignored SQLite database.

## P2 additions

1. **Signed governance:** operator-held Ed25519 approval of exact Requirement revision, Baseline manifest, and *TaskDefinition digest*. Signatures are detached and committed with governance records; trust roots stay outside the project repository. Neither `approved: true` nor external URLs count as evidence without the matching verified signature.
2. **Mandatory delivery authorization:** formal design/development/test/bugfix/integration/review tasks fail closed in `plan`, `schedule`, and `dispatch` unless trusted approval, immutable requirement history, approved baseline, and task authorization all check out.
3. **Independent artifact capture:** runner output reaches `review`, never directly `completed`; actual changed files and content hashes are captured by MAEF in an atomic SQLite candidate record. The Fake Runner can never be accepted.
4. **Operator-pinned quality gate:** tests execute in a distinct subprocess, using an argv list from the *external* trust store, not Agent output or editable project policy. Failure blocks acceptance. Full result and gate digest remain in the DB.
5. **Integrated-code verification:** before acceptance, a reachable integration Git commit must contain exactly the reviewed changed file bytes; current HEAD must not have reverted them.
6. **Independent signed acceptance:** an authorized reviewer key (different from requirement/task approvers) signs `execution + attempt + candidate + artifact + gate + integration commit`. SQLite atomically records signature/receipt, event and the state `completed`. Old signatures and concurrent duplicate completions are rejected.
7. **P1→P2 explicit SQLite migration:** only with `maef migrate`, creating an SQLite backup. No silent version conversion.

## Install & test

```bash
python -m pip install -e '.[dev]'
python -m pytest -q tests/test_core.py             # P1 regression
python -m pytest -q tests/test_p2.py               # P2 offline integration/security
(cd contracts && python -m pytest -q)             # v1.1 contracts regression
```

Run discovery as before:

```bash
python scripts/create_discovery_demo.py /tmp/maef-discovery
maef --project /tmp/maef-discovery tick --runner fake --max 2
maef --project /tmp/maef-discovery status
```

## Complete delivery workflow

See [P2 Runbook](docs/RUNBOOK_P2.md) for signing, trust key custody and Git file layout.

```bash
# Requires a project with signed REQ, sealed signed baseline and signed task digest
maef --project PROJECT --trust-store /secure/operator/trust.json verify-approval TASK-201
maef --project PROJECT --trust-store /secure/operator/trust.json sync
maef --project PROJECT --trust-store /secure/operator/trust.json plan
maef --project PROJECT --trust-store /secure/operator/trust.json schedule --max 1
maef --project PROJECT --trust-store /secure/operator/trust.json dispatch --runner codex
maef --project PROJECT --trust-store /secure/operator/trust.json gate RUN-201
# An independent reviewer checks evidence, and the reviewed patch is integrated in Git.
maef --project PROJECT --trust-store /secure/operator/trust.json acceptance-subject RUN-201 --integration-commit COMMIT > /secure/review-subject.json
python scripts/operator_sign.py sign --private-key /secure/reviewer.pem --key-id reviewer --payload /secure/review-subject.json --output /secure/acceptance.sig.json
maef --project PROJECT --trust-store /secure/operator/trust.json accept RUN-201 --integration-commit COMMIT --signature /secure/acceptance.sig.json
maef --project PROJECT acceptance-receipt RUN-201
```

**The operator must manually review and merge code**; MAEF does not auto-merge untrusted model changes. Gate subprocesses run project-supplied code; only run them in a trusted local repo or an externally isolated CI/container. Worktrees alone are not sandboxes.

## Repositories and package boundaries

- **Reusable framework repository:** `maef/`, schemas, CLI, agents/runner adapters, migrations, reusable tests. No business-specific project data or signing keys.
- **Project Git repository:** `requirements/revisions`, `requirements/baselines`, `requirements/decisions`, `.multiagent/attestations` (public signatures), `work-items/tasks`, `src`, `tests`, and Git-ignored `.multiagent/runtime`.
- **Operator security boundary outside project:** `trust.json` and private Ed25519 keys, owned by trusted OS/CI identities; never mounted inside Codex task worktrees.

## Known limitations (must not be misrepresented)

- Framework build lock in the bundled demo is still a **development fixture**, not a signed MAEF release. Public keys in `trust.json` are secure only under correct out-of-band identity and key-custody procedures.
- Local subprocess gates are *not* hostile-code sandboxes. Production environments need hardened CI isolation, signed CI receipts, protected-branch verification, and process/OS separation between Agent, Coordinator, runtime DB and signing authority.
- No real Codex CLI or external GitHub/CI approval identity flow was run here; offline local runners exercise the Runner API only.
- No automatic CI/PR merge, long-running worker supervision, automatic ambiguous side-effect recovery, organization-level RBAC, nor production release signing. An accepted Task is not a signed product Release.
- P1's `maef/framework-build.json` is illustrative and **must be replaced** with verified release provenance before production adoption.

For actual implementation constraints see [P2 Architecture](docs/ARCHITECTURE_P2.md), [P2 Runbook](docs/RUNBOOK_P2.md), and [Validation Report](VALIDATION_REPORT.md).
