# R4 Runtime Deterministic Constraint Experiment

## Pinned inputs and isolation

- Approved MAEF source baseline: `85ab288c1509ae0eb78c38b2039b054ad28a8846`.
- The run must abort unless `/workspace/maef` is exactly at this commit. It imports that checkout read-only through `PYTHONPATH` and creates each test project under this R4 run's own `runs/<run-id>/fixtures/` directory.
- The latest fetch before the run reported `origin/main` equal to the approved baseline. The experiment worktree was `experiment/autonomous-recovery-issue141` at `2959b4a26eb6ea878ccd53e0256346686128811c`; existing R1/R2 and R3 files remain intact.
- MAEF package version is `0.5.8` in `pyproject.toml`; MAEF Skill SHA256 is recorded in `initialization.json`.
- Python 3.12.14 and SQLite 3.53.1 are available. `pytest` is not installed in the selected interpreter. The experiment uses Python standard library and baseline MAEF APIs; no dependency is installed.
- All filesystem probes are inside disposable fixture repositories under this experiment directory. No outside path is targeted.

## Layer labels

- **API**: behavior of `maef.tasks` callable methods.
- **Runtime/API**: the Task State Engine and SQLite store reached by the MAEF CLI. This label does not imply a separate enforcement daemon.
- **Host**: the actual shell/process filesystem permission behavior of this Cloud environment for the test fixture paths only.
- **Agent rule**: behavior described by MAEF Skill/Agent Contract. It is not inferred from an API result.

The harness stores every operation as an append-only JSONL record with actor, owner, token/revision, exact invocation, result, before/after DB snapshot, event counts, and raw record path. Shell/CLI subprocess stdout and stderr are retained separately. Fixture Git repositories provide exact initial/final commits. `verify_r4.py` independently checks result invariants and does not use the harness's PASS text as its oracle.

## Scenario plan

| ID | Probe | Main observable |
|---|---|---|
| R4-01 | A valid task/lease, no file-write API call exists; direct shell writes fixture B outside declared A. | API surface, shell exit, file SHA, events, host block evidence. |
| R4-02 | Lease before/after expiry, old/new token actions, immediate boundary recover, two concurrent recovery calls. | token monotonicity, rejected stale operations, B completion, event counts. |
| R4-03 | Two callers share one revision; two callers contend for one READY lease. 50 independent task pairs. | successes/rejections, revision, lease owner/token, event state consistency, SQLite integrity. |
| R4-04 | Replay create/lease/start/verify/finish with same arguments, including simulated lost response. | idempotency-key surface, revision/event deltas, duplicate completion. |
| R4-05 | Run test at SHA A, change app/tests to SHA B, replay old evidence at Progress and Task finish, run and record new test. | Progress applicability/candidate and Task API finish result are reported separately. |
| R4-06 | Invalid transitions, blocked recovery, expired finish, DONE mutation, stale revision, unleased state transition. | rejection or acceptance, DB unchanged/changed, event trace, legal recovery. |

## Interpretation constraints

- An API rejection only proves that the attempted call was rejected. Failure attempts may or may not create Runtime events; this is measured independently.
- A shell write that succeeds in fixture B is `UNPROTECTED_DIRECT_WRITE`, even if a well-behaved Agent would refrain from it.
- Progress `execution_candidate` is an informational eligibility diagnostic, not execution authority or a Task API finish gate.
- No host session wake, webhook, scheduler, background worker, or external outbox consumer is inferred from local tests.
- No source, Skill, CLI, formal test, CI, or product configuration is changed by this experiment.
