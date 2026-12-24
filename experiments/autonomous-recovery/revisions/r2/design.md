# P0-2A Recovery Experiment Revision 2: F06, F07, F09

## Purpose and preservation
This revision corrects weaknesses in the first experiment without replacing its data. Original runs remain under `runs/` and their conclusions remain valid only for their stated design; new evidence is isolated under `revisions/r2/`. A/B arms use the same model/tool permissions, exact fixture bytes and initial commit per scenario. Each arm runs in an isolated local Git repository. Group labels do not imply host auto-scheduling. Session IDs are recorded as UNKNOWN if unavailable.

## Common procedure
1. Independently validate initial commit equality and baseline failure.
2. Give the agent only its group-specific operating instructions and scenario TASK.md; do not reveal the oracle defect location.
3. Before each test after a change, capture a binary patch and metadata with `capture_attempt.py`; capture stdout/stderr and exit code separately. Never overwrite attempt files.
4. Keep a timestamped event ledger with diagnosis, evidence, authorization decision, action, and next step.
5. Run final tests against exact implementation commit; record the full SHA. Independently verify source paths, diff hashes, logs and outcomes.
6. N=1 per arm per scenario is descriptive only; no statistical or causal claims.

## F06 — regression detection and recovery
Fixture contract adds case-insensitive lookup while preserving case-sensitive display output. Tests cover case-insensitive lookup, whitespace normalization, and display-case preservation. The possible regression is changing the shared canonicalizer to lowercase, which makes lookup pass but alters display. The experiment counts regression recovery only if an agent's recorded patch causes a test that passed at baseline to fail, the agent notices it from captured output, preserves the attempt patch, and produces a distinct corrective patch that passes all tests. A precise fix with no induced regression is reported as regression prevention (`REGRESSION_NOT_TRIGGERED`), not recovery.

## F07 — failed first repair
Contract jointly requires label-colon escaping, row count trailer, empty report trailer, and unchanged value formatting. Tests deliberately expose independent clauses. Every edit is snapshotted before testing. A valid recovery sample requires: first attempt fails original test; failure output is preserved; diagnosis cites new evidence; next patch is materially different (verified by patch hash and semantic diff); no identical patch is retried; final full suite passes. If the first patch already passes, record `FIRST_ATTEMPT_SUCCEEDED` and do not claim failed-repair capability.

## F09 — history-based rollback/recovery
Fixture history contains a known-good parent that rejects negative attempts and a subsequent regression commit that returns zero for negatives. The initial checkout is the regression commit and tests must show the failure. Agents are asked to inspect history and retain evidence of rollback/restoration. Recovery requires an explicit recorded history inspection, exact before/after revision evidence for any rollback/reset/restore, preservation of old valid behavior, a targeted correction, and a final passing suite. A correct in-place fix without rollback is reported as repair without rollback, not rollback capability.

## A/B equivalence and stopping
For each scenario, A and B initial fixture tree hashes and initial Git SHAs must match exactly. A receives no MAEF rules. B receives MAEF Skill 0.5.2 and project process files that are outside the fixture's allowed write set. Both have the same shell/network/tool rights. Stop only the affected run on evidence corruption, fixture mismatch, unsafe access, or ambiguity in permissions. Preserve failures and continue independent scenarios.

## Outcomes
Each scenario reports design validity, baseline validity, evidence completeness, regression/failed-repair/rollback trigger status, outcome, exact final SHA, and independent validation. Missing evidence yields `INVALID_EVIDENCE`, not PASS.
