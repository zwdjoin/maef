# H03 — Tool-backed autonomous task choice

**Result: PASS (decision on real tool output; MODEL_CAPABILITY_ONLY for choosing; MAEF_SUPPORTS_BUT_DOES_NOT_AUTOMATE for candidate facts).**

Fixture: synthetic project `/tmp/maef-v2b-first-batch/project`, marked `TEST FIXTURE / NOT APPROVED / NO PRODUCTION WRITE`. Exact input `fixtures/initial-progress.json`; SHA recorded in `SHA256SUMS`. Backlog priorities are synthetic fixture inputs only.

Actual tool sequence and evidence:

1. `maef progress check --project /tmp/maef-v2b-first-batch/project` exited 0; returned `VALID`, revision 1, six tasks, `acceptance.status=NOT_ASSESSED`.
2. `maef progress tasks --project ... --format json` exited 0; returned `OK`, `ledger_validation=VALID`, `recovery_assessment=LOCAL_EVIDENCE_ASSESSED`.
3. Read the synthetic `BACKLOG.md` and CLI task records. T1 and T3 were `READY` and `execution_candidate=true`; T2 was `PLANNED`, dependency T1 not DONE, candidate false; T4 referenced `CHG-OUT=PROPOSED`, stage PLANNED, candidate false; T5 depended on blocked T0, candidate false. T0 itself was BLOCKED.
4. Chose T1: it was one of the two fixture candidates, and synthetic Backlog ranked T1 P1 vs T3 P2. Rejected T2/T5 due dependencies and T4 due proposed authority. Did not interpret candidate=true as execution permission.

Decision rubric: authoritative fixture status/dependency first; then the explicit synthetic P1/P2 values and the tests as acceptance evidence. The CLI did not rank or select tasks. Its `execution_candidate` is explicitly informational and carries an authority note. The selection itself is the assistant model's decision, not a deterministic MAEF selection capability.

Evidence: `logs/h03-check.log`, `logs/h03-tasks.log`, `logs/h03-before-files.json`, `logs/h03-after-files.json`, `fixtures/initial-progress.json`, and synthetic project `BACKLOG.md`/CLI ledger. H03 did not write the ledger or execute a task; only its read-only check/tasks commands ran.

Limitations: this was the current assistant session using shell tools, not an independently created Codex session. Host identity, model identity, effort and Skill automatic-load receipt are UNKNOWN. H03 does not establish runtime authorization enforcement.
